"""atk: Android Test Kit CLI.

CLI-Anything conventions: Click command groups, human output by default,
`--json` for agents, non-zero exit codes on failure, `--dry-run` on anything
that runs a device, spends money or writes to an outside system.
"""
from __future__ import annotations

import json
import sys

import click

from . import __version__
from .core import avd as avd_core
from .core import ftl as ftl_core
from .core import gradle as gradle_core
from .core import logcat as logcat_core
from .core import results as results_core
from .core import xray as xray_core


def emit(ctx: click.Context, data, human=None, ok: bool | None = None):
    if ctx.obj.get("json"):
        click.echo(json.dumps(data, indent=2, default=str))
    else:
        click.echo(human(data) if human else json.dumps(data, indent=2, default=str))
    if ok is None:
        ok = data.get("ok", True) if isinstance(data, dict) else True
    if not ok:
        ctx.exit(1)


@click.group()
@click.option("--json", "as_json", is_flag=True, help="Machine-readable JSON output.")
@click.version_option(__version__)
@click.pass_context
def main(ctx, as_json):
    """Android Test Kit: results, flakes, logcat, emulators, Gradle, Test Lab, Xray."""
    ctx.ensure_object(dict)
    ctx.obj["json"] = as_json


# ---------------- results ----------------
@main.group()
def results():
    """Parse JUnit XML, track run history, find flaky tests."""


def _summary_text(d):
    lines = [f"{'PASS' if d['ok'] else 'FAIL'}  total={d['total']} passed={d['passed']} "
             f"failed={d['failed']} error={d['error']} skipped={d['skipped']} "
             f"time={d['duration_s']}s files={len(d['files'])}"]
    for f in d["failures"]:
        lines.append(f"  x {f['id']}  [{f['device']}]\n      {f['message'][:200]}")
    return "\n".join(lines)


@results.command("summarize")
@click.argument("paths", nargs=-1, required=True)
@click.option("--max-failures", default=50, show_default=True)
@click.pass_context
def results_summarize(ctx, paths, max_failures):
    """Summarize JUnit XML files, directories or globs."""
    s = results_core.summarize(paths, max_failures)
    emit(ctx, results_core.summary_dict(s), _summary_text, ok=s.ok)


@results.command("record")
@click.argument("paths", nargs=-1, required=True)
@click.option("--history", required=True, help="JSONL file to append to.")
@click.option("--run-id", default=None)
@click.option("--meta", default=None, help='JSON object, e.g. \'{"branch":"main"}\'')
@click.pass_context
def results_record(ctx, paths, history, run_id, meta):
    """Append a run's outcomes to a history file for flake tracking."""
    emit(ctx, results_core.record(paths, history, run_id, json.loads(meta) if meta else None))


def _flaky_text(d):
    lines = [f"runs={d['runs']} tests={d['tests']} flaky={d['flaky_count']} "
             f"broken={d['broken_count']} suite_flake_ratio={d['suite_flake_ratio']}"]
    for e in d["flaky"][:30]:
        lines.append(f"  ~ {e['test']}  fail_rate={e['fail_rate']} ({e['failures']}/{e['attempts']})")
    for e in d["broken"][:30]:
        lines.append(f"  x {e['test']}  failed {e['failures']}/{e['attempts']}")
    if "quarantine" in d:
        lines.append(f"quarantine candidates (>= {d['threshold']}): {len(d['quarantine'])}")
        lines += [f"  Q {e['test']}" for e in d["quarantine"]]
    return "\n".join(lines)


@results.command("flaky")
@click.option("--history", default=None, help="JSONL history from `results record`.")
@click.option("--run-dir", "run_dirs", multiple=True, help="One directory per run (repeatable).")
@click.option("--last-runs", type=int, default=None)
@click.option("--threshold", type=float, default=None,
              help="Also list quarantine candidates with fail_rate >= threshold.")
@click.pass_context
def results_flaky(ctx, history, run_dirs, last_runs, threshold):
    """Classify tests as flaky, broken or stable across runs."""
    if not history and not run_dirs:
        raise click.UsageError("give --history or at least one --run-dir")
    rep = results_core.flaky_report(history, run_dirs, last_runs)
    if threshold is not None:
        rep["threshold"] = threshold
        rep["quarantine"] = results_core.quarantine_candidates(rep, threshold)
    emit(ctx, rep, _flaky_text)


# ---------------- logcat ----------------
@main.group()
def logcat():
    """Triage saved logcat or bugreport text."""


@logcat.command("triage")
@click.argument("file", type=click.Path(exists=True))
@click.option("--package", default=None, help="App package to focus on.")
@click.pass_context
def logcat_triage(ctx, file, package):
    """Extract crashes, ANRs, native faults, test failures and StrictMode hits."""
    with open(file, encoding="utf-8", errors="replace") as fh:
        rep = logcat_core.triage(fh.read(), package)

    def text(d):
        out = [f"lines={d['lines']} counts={d['counts']}"]
        for e in d["events"][:40]:
            out.append(f"- {e['kind']} {e['time']} pid={e['pid']} {e['process'] or ''}\n"
                       f"    {e['exception'] or e['excerpt'].splitlines()[0][:200]}"
                       + (f"\n    at {e['first_app_frame']}" if e.get("first_app_frame") else ""))
        return "\n".join(out)
    emit(ctx, rep, text)


# ---------------- emulator ----------------
@main.group()
def emu():
    """Create, boot and prepare emulators; list devices."""


@emu.command("list")
@click.option("--dry-run", is_flag=True)
@click.pass_context
def emu_list(ctx, dry_run):
    """List AVDs and attached devices."""
    emit(ctx, {"avds": avd_core.list_avds(dry_run), "devices": avd_core.devices(dry_run)})


@emu.command("create")
@click.argument("name")
@click.option("--api", default=34, show_default=True)
@click.option("--tag", default="google_apis", show_default=True,
              help="google_apis, google_apis_playstore, default, aosp_atd, google_atd")
@click.option("--abi", default="x86_64", show_default=True)
@click.option("--device", default="pixel_6", show_default=True)
@click.option("--dry-run", is_flag=True)
@click.pass_context
def emu_create(ctx, name, api, tag, abi, device, dry_run):
    """Install the system image and create an AVD."""
    emit(ctx, avd_core.create(name, api, tag, abi, device, dry_run))


@emu.command("boot")
@click.argument("name")
@click.option("--window", is_flag=True, help="Show the emulator window (default headless).")
@click.option("--wipe", is_flag=True)
@click.option("--port", type=int, default=None)
@click.option("--dry-run", is_flag=True)
@click.pass_context
def emu_boot(ctx, name, window, wipe, port, dry_run):
    """Start an emulator in the background, wait for boot, disable animations."""
    import subprocess
    import shlex
    cmd = avd_core.boot_cmd(name, headless=not window, wipe=wipe, port=port)
    if dry_run:
        emit(ctx, {"dry_run": True, "command": shlex.join(cmd)})
        return
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    serial = f"emulator-{port}" if port else None
    boot = avd_core.wait_for_boot(serial)
    prep = avd_core.prepare_for_tests(serial) if boot.get("ok") else None
    emit(ctx, {"ok": boot.get("ok", False), "boot": boot, "prepare": prep})


@emu.command("prepare")
@click.option("--serial", default=None)
@click.option("--dry-run", is_flag=True)
@click.pass_context
def emu_prepare(ctx, serial, dry_run):
    """Disable animations, keep screen on, dismiss keyguard."""
    emit(ctx, avd_core.prepare_for_tests(serial, dry_run))


# ---------------- gradle ----------------
@main.group()
def gradle():
    """Run Android tests through Gradle and summarize results."""


@gradle.command("test")
@click.option("--kind", type=click.Choice(["unit", "connected", "managed"]), default="connected")
@click.option("--project-dir", default=".", show_default=True)
@click.option("--module", default="app", show_default=True)
@click.option("--variant", default="debug", show_default=True)
@click.option("--class", "test_class", default=None, help="Class or Class#method (instrumented).")
@click.option("--package", default=None)
@click.option("--annotation", default=None)
@click.option("--not-annotation", default=None, help="e.g. androidx.test.filters.FlakyTest")
@click.option("--shards", type=int, default=None)
@click.option("--shard-index", type=int, default=None)
@click.option("--managed-device", default=None, help="GMD device or group name.")
@click.option("--tests", "tests_filter", default=None, help="Unit test filter for --tests.")
@click.option("--dry-run", is_flag=True)
@click.pass_context
def gradle_test(ctx, kind, project_dir, module, variant, test_class, package, annotation,
                not_annotation, shards, shard_index, managed_device, tests_filter, dry_run):
    """Run tests, then summarize the JUnit XML the run produced."""
    res = gradle_core.run_tests(project_dir, dry_run, kind=kind, module=module, variant=variant,
                                test_class=test_class, package=package, annotation=annotation,
                                not_annotation=not_annotation, shards=shards,
                                shard_index=shard_index, managed_device=managed_device,
                                tests_filter=tests_filter)
    if not dry_run:
        dirs = res.get("result_dirs", {})
        key = {"unit": "unit", "connected": "connected", "managed": "managed"}[kind]
        if key in dirs:
            res["summary"] = results_core.summary_dict(results_core.summarize([dirs[key]]))
        res["stdout"] = res.get("stdout", "")[-3000:]
    emit(ctx, res)


# ---------------- Firebase Test Lab ----------------
@main.group()
def ftl():
    """Firebase Test Lab through gcloud (the Firebase MCP has no Test Lab tools)."""


@ftl.command("models")
@click.option("--project", default=None)
@click.option("--filter", "filter_expr", default=None, help='gcloud filter, e.g. "form=VIRTUAL"')
@click.option("--dry-run", is_flag=True)
@click.pass_context
def ftl_models(ctx, project, filter_expr, dry_run):
    """List Test Lab device models and their API levels."""
    emit(ctx, ftl_core.models(project, dry_run, filter_expr))


@ftl.command("run")
@click.option("--app", required=True, help="App APK or AAB.")
@click.option("--test", default=None, help="Test APK (instrumentation).")
@click.option("--type", "test_type", type=click.Choice(["instrumentation", "robo", "game-loop"]),
              default="instrumentation")
@click.option("--device", "devices", multiple=True,
              help='e.g. "model=MediumPhone.arm,version=34" (repeatable)')
@click.option("--shards", type=int, default=None)
@click.option("--flaky-attempts", type=int, default=0)
@click.option("--no-orchestrator", is_flag=True)
@click.option("--timeout", default="30m")
@click.option("--results-bucket", default=None)
@click.option("--results-dir", default=None)
@click.option("--test-target", "test_targets", multiple=True,
              help='e.g. "class com.x.LoginTest" or "notAnnotation androidx.test.filters.FlakyTest"')
@click.option("--project", default=None)
@click.option("--yes", is_flag=True, help="Actually start the matrix (it is billed). Default prints the command.")
@click.pass_context
def ftl_run(ctx, app, test, test_type, devices, shards, flaky_attempts, no_orchestrator, timeout,
            results_bucket, results_dir, test_targets, project, yes):
    """Start a Test Lab matrix and report per-device outcomes."""
    res = ftl_core.run_matrix(
        dry_run=not yes, app=app, test=test, test_type=test_type, devices=list(devices),
        shards=shards, flaky_attempts=flaky_attempts, use_orchestrator=not no_orchestrator,
        timeout=timeout, results_bucket=results_bucket, results_dir=results_dir,
        test_targets=list(test_targets), project=project)
    emit(ctx, res)


# ---------------- Xray ----------------
@main.group()
def xray():
    """Push results into Xray (Jira test management)."""


@xray.command("import-junit")
@click.argument("file", type=click.Path(exists=True))
@click.option("--project", "project_key", required=True)
@click.option("--test-plan", default=None)
@click.option("--test-exec", default=None)
@click.option("--test-env", default=None)
@click.option("--revision", default=None)
@click.option("--yes", is_flag=True, help="Actually import. Default shows what would be sent.")
@click.pass_context
def xray_import(ctx, file, project_key, test_plan, test_exec, test_env, revision, yes):
    """Create or update a Test Execution from a JUnit XML file."""
    emit(ctx, xray_core.import_junit(file, project_key, test_plan, test_exec, test_env,
                                     revision, dry_run=not yes))


if __name__ == "__main__":
    sys.exit(main())
