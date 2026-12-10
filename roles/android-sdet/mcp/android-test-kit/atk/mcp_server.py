"""MCP server over the same core functions as the atk CLI.

Run: atk-mcp   (stdio). Works with the MCP Python SDK 2.x (MCPServer) and 1.x (FastMCP).
Tools that spend money or write to an outside system return the exact command
or request unless confirm=True.
"""
from __future__ import annotations

try:  # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from .core import avd, ftl, gradle, logcat, results, xray

server = _Server(
    "android-test-kit",
    instructions=(
        "Android test tooling: summarize JUnit XML, track flaky tests across runs, triage "
        "logcat, manage emulators, run Gradle test tasks, run Firebase Test Lab matrices and "
        "import results to Xray. Pair with mobile-mcp for on-device interaction. ftl_run and "
        "xray_import_junit only act when confirm=true; otherwise they return what they would do."
    ),
)


@server.tool()
def results_summarize(paths: list[str], max_failures: int = 50) -> dict:
    """Summarize JUnit XML results. paths: files, directories (searched recursively) or globs,
    e.g. ["app/build/outputs/androidTest-results/connected"]. Returns totals and failures."""
    return results.summary_dict(results.summarize(paths, max_failures))


@server.tool()
def results_record(paths: list[str], history: str, run_id: str | None = None,
                   meta: dict | None = None) -> dict:
    """Append one run's per-test outcomes to a JSONL history file (for flake tracking)."""
    return results.record(paths, history, run_id, meta)


@server.tool()
def results_flaky(history: str | None = None, run_dirs: list[str] | None = None,
                  last_runs: int | None = None, quarantine_threshold: float | None = None) -> dict:
    """Classify tests as flaky (mixed outcomes), broken (always failing) or stable across runs.
    Give a history JSONL and/or one results directory per run. With quarantine_threshold
    (e.g. 0.02) also returns quarantine candidates."""
    rep = results.flaky_report(history, run_dirs, last_runs)
    if quarantine_threshold is not None:
        rep["quarantine"] = results.quarantine_candidates(rep, quarantine_threshold)
    return rep


@server.tool()
def logcat_triage(file: str, package: str | None = None) -> dict:
    """Extract Java crashes, ANRs, native crashes, OOMs, StrictMode violations and test-runner
    failures from a saved logcat/bugreport text file. package focuses on one app."""
    with open(file, encoding="utf-8", errors="replace") as fh:
        return logcat.triage(fh.read(), package)


@server.tool()
def emulator_list() -> dict:
    """List AVDs and attached devices/emulators (adb devices -l)."""
    return {"avds": avd.list_avds(), "devices": avd.devices()}


@server.tool()
def emulator_create(name: str, api: int = 34, tag: str = "google_apis", abi: str = "x86_64",
                    device: str = "pixel_6", dry_run: bool = False) -> dict:
    """Install a system image and create an AVD."""
    return avd.create(name, api, tag, abi, device, dry_run)


@server.tool()
def emulator_boot(name: str, headless: bool = True, wipe: bool = False,
                  port: int | None = None) -> dict:
    """Boot an AVD in the background, wait for sys.boot_completed, then disable animations."""
    import subprocess
    cmd = avd.boot_cmd(name, headless, wipe, port)
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    serial = f"emulator-{port}" if port else None
    boot = avd.wait_for_boot(serial)
    return {"ok": boot.get("ok", False), "boot": boot,
            "prepare": avd.prepare_for_tests(serial) if boot.get("ok") else None}


@server.tool()
def device_prepare_for_tests(serial: str | None = None) -> dict:
    """Disable the three animation scales, keep the screen on, dismiss keyguard."""
    return avd.prepare_for_tests(serial)


@server.tool()
def gradle_test(project_dir: str = ".", kind: str = "connected", module: str = "app",
                variant: str = "debug", test_class: str | None = None,
                annotation: str | None = None, not_annotation: str | None = None,
                shards: int | None = None, shard_index: int | None = None,
                managed_device: str | None = None, tests_filter: str | None = None,
                dry_run: bool = False) -> dict:
    """Run Android tests via Gradle and summarize the resulting JUnit XML.
    kind: unit | connected | managed (Gradle Managed Device, name in managed_device)."""
    res = gradle.run_tests(project_dir, dry_run, kind=kind, module=module, variant=variant,
                           test_class=test_class, annotation=annotation,
                           not_annotation=not_annotation, shards=shards,
                           shard_index=shard_index, managed_device=managed_device,
                           tests_filter=tests_filter)
    if not dry_run:
        d = res.get("result_dirs", {}).get(kind)
        if d:
            res["summary"] = results.summary_dict(results.summarize([d]))
        res["stdout"] = res.get("stdout", "")[-3000:]
    return res


@server.tool()
def ftl_models(project: str | None = None, filter_expr: str | None = None) -> dict:
    """List Firebase Test Lab Android device models and supported API levels."""
    return ftl.models(project, filter_expr=filter_expr)


@server.tool()
def ftl_run(app: str, test: str | None = None, devices: list[str] | None = None,
            test_type: str = "instrumentation", shards: int | None = None,
            flaky_attempts: int = 0, timeout: str = "30m",
            test_targets: list[str] | None = None, results_bucket: str | None = None,
            results_dir: str | None = None, project: str | None = None,
            confirm: bool = False) -> dict:
    """Run a Firebase Test Lab matrix (billed). Without confirm=True returns the gcloud
    command only. devices like "model=MediumPhone.arm,version=34"."""
    return ftl.run_matrix(dry_run=not confirm, app=app, test=test, devices=devices,
                          test_type=test_type, shards=shards, flaky_attempts=flaky_attempts,
                          timeout=timeout, test_targets=test_targets,
                          results_bucket=results_bucket, results_dir=results_dir,
                          project=project)


@server.tool()
def xray_import_junit(file: str, project_key: str, test_plan: str | None = None,
                      test_exec: str | None = None, test_env: str | None = None,
                      revision: str | None = None, confirm: bool = False) -> dict:
    """Import a JUnit XML file into Xray as a Test Execution. Without confirm=True returns the
    request it would send. Needs XRAY_CLIENT_ID/XRAY_CLIENT_SECRET (Cloud) or
    XRAY_SERVER_URL/JIRA_PAT (Server/DC)."""
    return xray.import_junit(file, project_key, test_plan, test_exec, test_env, revision,
                             dry_run=not confirm)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
