"""JUnit XML parsing, run history and flake analysis.

Works with any JUnit-style XML: Gradle unit tests (build/test-results/**),
instrumented tests (build/outputs/androidTest-results/**), Firebase Test Lab,
Flank, Marathon, BrowserStack and Sauce exports.
"""
from __future__ import annotations

import glob
import json
import os
import time
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from typing import Iterable

PASSED, FAILED, ERROR, SKIPPED = "passed", "failed", "error", "skipped"


@dataclass
class TestCase:
    classname: str
    name: str
    status: str
    time: float = 0.0
    message: str = ""
    details: str = ""
    source: str = ""
    device: str = ""

    @property
    def id(self) -> str:
        return f"{self.classname}#{self.name}"


@dataclass
class Summary:
    total: int = 0
    passed: int = 0
    failed: int = 0
    error: int = 0
    skipped: int = 0
    duration_s: float = 0.0
    files: list[str] = field(default_factory=list)
    failures: list[dict] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.failed == 0 and self.error == 0


def find_xml(paths: Iterable[str]) -> list[str]:
    """Expand files, directories (recursive) and glob patterns into XML files."""
    out: list[str] = []
    for p in paths:
        if os.path.isdir(p):
            out.extend(glob.glob(os.path.join(p, "**", "*.xml"), recursive=True))
        elif any(c in p for c in "*?["):
            out.extend(glob.glob(p, recursive=True))
        elif os.path.isfile(p):
            out.append(p)
    return sorted(set(out))


def _device_from(root: ET.Element, suite: ET.Element) -> str:
    # AGP writes <property name="device" value="Pixel_6_API_34(AVD) - 14"/>
    for el in (suite, root):
        for prop in el.iter("property"):
            if prop.get("name") == "device":
                return prop.get("value", "")
    return suite.get("hostname", "") or ""


def parse_file(path: str) -> list[TestCase]:
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return []
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    cases: list[TestCase] = []
    for suite in suites:
        device = _device_from(root, suite)
        for tc in suite.findall("testcase"):
            status, message, details = PASSED, "", ""
            for tag, st in (("failure", FAILED), ("error", ERROR), ("skipped", SKIPPED)):
                el = tc.find(tag)
                if el is not None:
                    status = st
                    message = (el.get("message") or "").strip()
                    details = (el.text or "").strip()
                    break
            if status in (FAILED, ERROR) and not message and details:
                message = details.splitlines()[0][:300]
            try:
                t = float(tc.get("time") or 0)
            except ValueError:
                t = 0.0
            cases.append(TestCase(
                classname=tc.get("classname") or suite.get("name") or "",
                name=tc.get("name") or "",
                status=status, time=t, message=message,
                details=details[:4000], source=path, device=device,
            ))
    return cases


def parse(paths: Iterable[str]) -> tuple[list[TestCase], list[str]]:
    files = find_xml(paths)
    cases: list[TestCase] = []
    for f in files:
        cases.extend(parse_file(f))
    return cases, files


def summarize(paths: Iterable[str], max_failures: int = 50) -> Summary:
    cases, files = parse(paths)
    s = Summary(files=files)
    for c in cases:
        s.total += 1
        s.duration_s += c.time
        setattr(s, c.status, getattr(s, c.status) + 1)
        if c.status in (FAILED, ERROR) and len(s.failures) < max_failures:
            s.failures.append({
                "id": c.id, "status": c.status, "message": c.message,
                "device": c.device, "source": c.source,
                "stack_head": "\n".join(c.details.splitlines()[:8]),
            })
    s.duration_s = round(s.duration_s, 3)
    return s


def summary_dict(s: Summary) -> dict:
    d = asdict(s)
    d["ok"] = s.ok
    return d


# ---------- history and flakiness ----------

def record(paths: Iterable[str], history: str, run_id: str | None = None,
           meta: dict | None = None) -> dict:
    """Append one run's per-test outcomes to a JSONL history file."""
    cases, files = parse(paths)
    run_id = run_id or time.strftime("%Y%m%dT%H%M%S")
    os.makedirs(os.path.dirname(os.path.abspath(history)), exist_ok=True)
    with open(history, "a", encoding="utf-8") as fh:
        for c in cases:
            if c.status == SKIPPED:
                continue
            fh.write(json.dumps({
                "run": run_id, "test": c.id, "status": c.status,
                "device": c.device, "time": c.time, **(meta or {}),
            }) + "\n")
    return {"run": run_id, "recorded": sum(1 for c in cases if c.status != SKIPPED),
            "files": files, "history": history}


def _load_history(history: str) -> list[dict]:
    rows = []
    with open(history, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return rows


def flaky_report(history: str | None = None, run_dirs: Iterable[str] | None = None,
                 last_runs: int | None = None, min_runs: int = 2) -> dict:
    """Classify tests across runs.

    - flaky: both passed and failed outcomes in the window
    - broken: failed in every run of the window
    - stable: passed in every run
    flake_rate = failures / runs for flaky tests. Within a single run, a test
    that appears more than once (retries) with mixed outcomes also counts as flaky.
    """
    rows: list[dict] = []
    if history:
        rows.extend(_load_history(history))
    for i, d in enumerate(run_dirs or []):
        cases, _ = parse([d])
        rows.extend({"run": f"dir{i}:{d}", "test": c.id, "status": c.status}
                    for c in cases if c.status != SKIPPED)
    if last_runs:
        order: list[str] = []
        for r in rows:
            if r["run"] not in order:
                order.append(r["run"])
        keep = set(order[-last_runs:])
        rows = [r for r in rows if r["run"] in keep]
    per: dict[str, dict] = {}
    for r in rows:
        t = per.setdefault(r["test"], {"runs": set(), "pass": 0, "fail": 0,
                                       "run_outcomes": {}})
        t["runs"].add(r["run"])
        ok = r["status"] == PASSED
        t["pass" if ok else "fail"] += 1
        t["run_outcomes"].setdefault(r["run"], set()).add(ok)
    flaky, broken, stable, insufficient = [], [], [], []
    for test, t in sorted(per.items()):
        n = t["pass"] + t["fail"]
        entry = {"test": test, "runs": len(t["runs"]), "attempts": n,
                 "passes": t["pass"], "failures": t["fail"],
                 "fail_rate": round(t["fail"] / n, 4) if n else 0.0}
        mixed_in_run = any(len(v) > 1 for v in t["run_outcomes"].values())
        if t["pass"] and t["fail"]:
            entry["retried_within_run"] = mixed_in_run
            flaky.append(entry)
        elif t["fail"] and len(t["runs"]) >= min_runs:
            broken.append(entry)
        elif t["fail"]:
            insufficient.append(entry)
        else:
            stable.append(test)
    flaky.sort(key=lambda e: -e["fail_rate"])
    total_tests = len(per)
    return {
        "runs": len({r["run"] for r in rows}),
        "tests": total_tests,
        "flaky_count": len(flaky),
        "broken_count": len(broken),
        "suite_flake_ratio": round(len(flaky) / total_tests, 4) if total_tests else 0.0,
        "flaky": flaky, "broken": broken,
        "failed_once_needs_more_runs": insufficient,
        "stable_count": len(stable),
    }


def quarantine_candidates(report: dict, threshold: float = 0.02) -> list[dict]:
    """Flaky tests whose fail rate is at or above threshold (default 2%)."""
    return [e for e in report["flaky"] if e["fail_rate"] >= threshold]
