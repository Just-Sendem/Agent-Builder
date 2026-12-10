"""Build Gradle commands for Android test runs and find their result files.

Instrumentation runner arguments go through
-Pandroid.testInstrumentationRunnerArguments.<key>=<value>.
"""
from __future__ import annotations

import os

from .shell import run

RA = "-Pandroid.testInstrumentationRunnerArguments."


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def build_cmd(kind: str = "connected", module: str = "app", variant: str = "debug",
              test_class: str | None = None, package: str | None = None,
              annotation: str | None = None, not_annotation: str | None = None,
              shards: int | None = None, shard_index: int | None = None,
              managed_device: str | None = None, tests_filter: str | None = None,
              extra: list[str] | None = None, gradlew: str = "./gradlew") -> list[str]:
    """kind: 'unit' (JVM, incl. Robolectric), 'connected' (attached devices),
    'managed' (Gradle Managed Device or group name in managed_device)."""
    prefix = f":{module}:" if module else ""
    if kind == "unit":
        task = f"{prefix}test{_cap(variant)}UnitTest"
        cmd = [gradlew, task]
        if tests_filter:
            cmd += ["--tests", tests_filter]
    else:
        if kind == "managed":
            if not managed_device:
                raise ValueError("managed_device is required for kind='managed'")
            task = f"{prefix}{managed_device}{_cap(variant)}AndroidTest"
        else:
            task = f"{prefix}connected{_cap(variant)}AndroidTest"
        cmd = [gradlew, task]
        if test_class:
            cmd.append(f"{RA}class={test_class}")
        if package:
            cmd.append(f"{RA}package={package}")
        if annotation:
            cmd.append(f"{RA}annotation={annotation}")
        if not_annotation:
            cmd.append(f"{RA}notAnnotation={not_annotation}")
        if shards:
            cmd.append(f"{RA}numShards={shards}")
            cmd.append(f"{RA}shardIndex={shard_index or 0}")
    cmd += ["--continue", "--stacktrace"]
    cmd += extra or []
    return cmd


def result_dirs(project_dir: str = ".", module: str = "app") -> dict:
    base = os.path.join(project_dir, module, "build")
    cands = {
        "unit": os.path.join(base, "test-results"),
        "connected": os.path.join(base, "outputs", "androidTest-results", "connected"),
        "managed": os.path.join(base, "outputs", "androidTest-results", "managedDevice"),
        "html_reports": os.path.join(base, "reports"),
    }
    return {k: v for k, v in cands.items() if os.path.isdir(v)} | {"_checked": cands}


def run_tests(project_dir: str = ".", dry_run: bool = False, timeout: int = 3600,
              **kwargs) -> dict:
    cmd = build_cmd(**kwargs)
    res = run(cmd, dry_run=dry_run, timeout=timeout, cwd=project_dir)
    if not dry_run:
        res["result_dirs"] = result_dirs(project_dir, kwargs.get("module", "app"))
    return res
