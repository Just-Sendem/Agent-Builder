"""Firebase Test Lab via the gcloud CLI.

The Firebase MCP server (firebase-tools mcp) has no Test Lab tools, so this
wraps `gcloud firebase test android ...`. Requires gcloud with an authenticated
account or service account and a project with Test Lab enabled.
"""
from __future__ import annotations

import json

from .shell import run

# Documented gcloud firebase test exit codes
EXIT_CODES = {
    0: "all test executions passed",
    1: "general error (bad arguments, auth, quota)",
    10: "one or more test cases failed",
    15: "inconclusive: Test Lab could not determine pass or fail",
    18: "incompatible environment or architecture for the requested devices",
    19: "test matrix was cancelled",
    20: "test infrastructure error",
}


def models(project: str | None = None, dry_run: bool = False,
           filter_expr: str | None = None) -> dict:
    cmd = ["gcloud", "firebase", "test", "android", "models", "list", "--format=json"]
    if filter_expr:
        cmd.append(f"--filter={filter_expr}")
    if project:
        cmd.append(f"--project={project}")
    res = run(cmd, dry_run=dry_run, timeout=120)
    if res.get("ok"):
        try:
            data = json.loads(res["stdout"] or "[]")
            res["models"] = [{
                "id": m.get("id"), "name": m.get("name"), "form": m.get("form"),
                "manufacturer": m.get("manufacturer"),
                "versions": m.get("supportedVersionIds", []),
                "virtual": m.get("form") == "VIRTUAL",
            } for m in data]
            res.pop("stdout", None)
        except json.JSONDecodeError:
            pass
    return res


def build_run_cmd(app: str, test: str | None = None, devices: list[str] | None = None,
                  test_type: str = "instrumentation", shards: int | None = None,
                  flaky_attempts: int = 0, use_orchestrator: bool = True,
                  clear_package_data: bool = True, timeout: str = "30m",
                  results_bucket: str | None = None, results_dir: str | None = None,
                  test_targets: list[str] | None = None, env: dict | None = None,
                  directories_to_pull: list[str] | None = None,
                  project: str | None = None, record_video: bool = True) -> list[str]:
    cmd = ["gcloud", "firebase", "test", "android", "run", f"--type={test_type}",
           f"--app={app}", f"--timeout={timeout}", "--format=json"]
    if test:
        cmd.append(f"--test={test}")
    for d in devices or ["model=MediumPhone.arm,version=34"]:
        cmd += ["--device", d]
    if test_type == "instrumentation":
        cmd.append("--use-orchestrator" if use_orchestrator else "--no-use-orchestrator")
        envs = dict(env or {})
        if clear_package_data and use_orchestrator:
            envs.setdefault("clearPackageData", "true")
        if envs:
            cmd.append("--environment-variables=" + ",".join(f"{k}={v}" for k, v in envs.items()))
        if shards:
            cmd.append(f"--num-uniform-shards={shards}")
        for t in test_targets or []:
            cmd += ["--test-targets", t]
    if flaky_attempts:
        cmd.append(f"--num-flaky-test-attempts={flaky_attempts}")
    if results_bucket:
        cmd.append(f"--results-bucket={results_bucket}")
    if results_dir:
        cmd.append(f"--results-dir={results_dir}")
    if directories_to_pull:
        cmd.append("--directories-to-pull=" + ",".join(directories_to_pull))
    if not record_video:
        cmd.append("--no-record-video")
    if project:
        cmd.append(f"--project={project}")
    return cmd


def run_matrix(dry_run: bool = False, **kwargs) -> dict:
    cmd = build_run_cmd(**kwargs)
    res = run(cmd, dry_run=dry_run, timeout=None)
    if dry_run:
        return res
    code = res.get("exit_code")
    res["meaning"] = EXIT_CODES.get(code, "unknown exit code")
    try:
        outcomes = json.loads(res.get("stdout") or "[]")
        res["outcomes"] = outcomes
        res["failed_axes"] = [o for o in outcomes
                              if str(o.get("outcome", "")).lower() not in ("passed", "flaky")]
        res["flaky_axes"] = [o for o in outcomes if str(o.get("outcome", "")).lower() == "flaky"]
        res.pop("stdout", None)
    except json.JSONDecodeError:
        pass
    # gcloud prints the console and GCS results links on stderr
    links = [ln.strip() for ln in res.get("stderr", "").splitlines()
             if "console.firebase.google.com" in ln or "gs://" in ln
             or "storage/browser" in ln]
    res["links"] = links[:10]
    return res
