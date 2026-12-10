"""Logcat triage: pull the signal (crashes, ANRs, native faults, test runner
failures, StrictMode) out of a saved logcat or bugreport text file.

Capture first, then triage:
    adb logcat -v threadtime -d > logcat.txt
    adb logcat -b crash -d >> logcat.txt
"""
from __future__ import annotations

import re

# threadtime: "12-10 18:29:16.123  1234  1250 E AndroidRuntime: FATAL EXCEPTION: main"
LINE = re.compile(
    r"^(?P<date>\d\d-\d\d)\s+(?P<time>[\d:.]+)\s+(?P<pid>\d+)\s+(?P<tid>\d+)\s+"
    r"(?P<level>[VDIWEFA])\s+(?P<tag>[^:]*?)\s*:\s?(?P<msg>.*)$"
)

PATTERNS = {
    "java_crash": re.compile(r"FATAL EXCEPTION"),
    "anr": re.compile(r"\bANR in\b|Application Not Responding"),
    "native_crash": re.compile(r"\*\*\* \*\*\* \*\*\*|Fatal signal \d+"),
    "test_failed": re.compile(r"TestRunner.*failed:|^failed:"),
    "strictmode": re.compile(r"StrictMode policy violation"),
    "oom": re.compile(r"OutOfMemoryError"),
    "process_died": re.compile(r"Process .* has died|Killing \d+:.*"),
}


def _parse(line: str) -> dict | None:
    m = LINE.match(line)
    return m.groupdict() if m else None


def triage(text: str, package: str | None = None, context: int = 25) -> dict:
    lines = text.splitlines()
    events: list[dict] = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        hit = next((k for k, p in PATTERNS.items() if p.search(raw)), None)
        if not hit:
            i += 1
            continue
        head = _parse(raw) or {}
        block = [raw]
        j = i + 1
        # follow-on lines of the same pid/tag form the stack
        while j < len(lines) and len(block) < context:
            nxt = _parse(lines[j])
            if head and nxt and (nxt["pid"] != head.get("pid") or nxt["tag"] != head.get("tag")):
                break
            if not head and nxt:
                break
            block.append(lines[j])
            j += 1
        msg_lines = [(_parse(b) or {}).get("msg", b) for b in block]
        joined = "\n".join(msg_lines)
        proc = (re.search(r"Process: ([\w.:]+), PID: (\d+)", joined)
                or re.search(r"ANR in ([\w.:]+)", joined)
                or re.search(r">>> ([\w.:]+) <<<", joined))
        exc = re.search(r"^\s*([\w.$]+(?:Exception|Error)[^\n]*)", joined, re.M)
        ev = {
            "kind": hit,
            "time": f"{head.get('date', '')} {head.get('time', '')}".strip(),
            "pid": head.get("pid"),
            "tag": head.get("tag"),
            "process": proc.group(1) if proc else None,
            "exception": exc.group(1).strip() if exc else None,
            "first_app_frame": None,
            "excerpt": joined[:3000],
        }
        if package:
            fr = re.search(r"at (" + re.escape(package) + r"[\w.$<>]+\([^)]*\))", joined)
            ev["first_app_frame"] = fr.group(1) if fr else None
        events.append(ev)
        i = j
    if package:
        # keep runner failures plus anything that names the package
        events = [e for e in events
                  if e["kind"] == "test_failed" or package in e["excerpt"]
                  or (e["process"] or "").startswith(package)]
    counts: dict[str, int] = {}
    for e in events:
        counts[e["kind"]] = counts.get(e["kind"], 0) + 1
    return {"lines": len(lines), "counts": counts, "events": events}
