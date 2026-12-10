import json
import os
import stat
import subprocess
import sys

import pytest
from click.testing import CliRunner

from atk.cli import main
from atk.core import ftl, gradle, logcat, results, xray

FX = os.path.join(os.path.dirname(__file__), "fixtures")


# ---------- results ----------
def test_summarize_counts_and_failures():
    s = results.summarize([os.path.join(FX, "run2")])
    assert (s.total, s.passed, s.failed, s.skipped) == (4, 1, 2, 1)
    assert not s.ok
    ids = {f["id"] for f in s.failures}
    assert ids == {"com.example.app.LoginTest#loginSucceeds", "com.example.app.FeedTest#feedScrolls"}
    assert all(f["device"].startswith("Pixel_6_API_34") for f in s.failures)


def test_glob_and_missing_paths():
    cases, files = results.parse([os.path.join(FX, "run*", "*.xml"), "/nope"])
    assert len(files) == 3 and len(cases) == 12


def test_flaky_from_run_dirs():
    rep = results.flaky_report(run_dirs=[os.path.join(FX, d) for d in ("run1", "run2", "run3")])
    assert rep["runs"] == 3
    assert [e["test"] for e in rep["flaky"]] == ["com.example.app.FeedTest#feedScrolls"]
    assert rep["flaky"][0]["fail_rate"] == pytest.approx(1 / 3, abs=1e-3)
    assert [e["test"] for e in rep["broken"]] == ["com.example.app.LoginTest#loginSucceeds"]
    assert rep["stable_count"] == 1
    assert results.quarantine_candidates(rep, 0.3)[0]["test"].endswith("feedScrolls")
    assert results.quarantine_candidates(rep, 0.5) == []


def test_record_then_flaky_with_last_runs(tmp_path):
    h = str(tmp_path / "hist" / "h.jsonl")
    for i, d in enumerate(("run1", "run2", "run3")):
        results.record([os.path.join(FX, d)], h, run_id=f"r{i}", meta={"branch": "main"})
    rows = [json.loads(l) for l in open(h)]
    assert len(rows) == 9 and rows[0]["branch"] == "main"
    assert results.flaky_report(h)["flaky_count"] == 1
    # only the last run: nothing mixed, loginSucceeds failed once -> needs more runs
    last = results.flaky_report(h, last_runs=1)
    assert last["flaky_count"] == 0 and last["broken_count"] == 0
    assert len(last["failed_once_needs_more_runs"]) == 1


def test_retry_within_single_run_counts_as_flaky(tmp_path):
    h = tmp_path / "h.jsonl"
    h.write_text("\n".join(json.dumps(r) for r in [
        {"run": "a", "test": "C#t", "status": "failed"},
        {"run": "a", "test": "C#t", "status": "passed"},
    ]))
    rep = results.flaky_report(str(h))
    assert rep["flaky"][0]["retried_within_run"] is True


def test_malformed_xml_is_skipped(tmp_path):
    (tmp_path / "bad.xml").write_text("<testsuite><testcase")
    assert results.summarize([str(tmp_path)]).total == 0


# ---------- logcat ----------
def test_logcat_triage_all_kinds():
    rep = logcat.triage(open(os.path.join(FX, "logcat.txt")).read())
    assert rep["counts"] == {"java_crash": 1, "anr": 1, "test_failed": 1, "native_crash": 2}
    crash = rep["events"][0]
    assert crash["process"] == "com.example.app"
    assert crash["exception"].startswith("java.lang.IllegalStateException")


def test_logcat_package_focus():
    rep = logcat.triage(open(os.path.join(FX, "logcat.txt")).read(), package="com.example.app")
    kinds = [e["kind"] for e in rep["events"]]
    assert "native_crash" not in kinds and "java_crash" in kinds and "anr" in kinds
    assert rep["events"][0]["first_app_frame"].startswith("com.example.app.feed.FeedViewModel.load")


# ---------- gradle ----------
def test_gradle_connected_cmd():
    cmd = gradle.build_cmd(test_class="com.x.LoginTest", not_annotation="androidx.test.filters.FlakyTest",
                           shards=4, shard_index=2)
    assert cmd[1] == ":app:connectedDebugAndroidTest"
    assert "-Pandroid.testInstrumentationRunnerArguments.class=com.x.LoginTest" in cmd
    assert "-Pandroid.testInstrumentationRunnerArguments.notAnnotation=androidx.test.filters.FlakyTest" in cmd
    assert "-Pandroid.testInstrumentationRunnerArguments.shardIndex=2" in cmd


def test_gradle_unit_and_managed():
    assert gradle.build_cmd(kind="unit", variant="release", tests_filter="*Repo*")[1:4] == \
        [":app:testReleaseUnitTest", "--tests", "*Repo*"]
    assert gradle.build_cmd(kind="managed", managed_device="phones")[1] == ":app:phonesDebugAndroidTest"
    with pytest.raises(ValueError):
        gradle.build_cmd(kind="managed")


# ---------- Firebase Test Lab ----------
def test_ftl_cmd_defaults():
    cmd = ftl.build_run_cmd(app="a.apk", test="t.apk", shards=3, flaky_attempts=2,
                            test_targets=["notAnnotation androidx.test.filters.FlakyTest"])
    s = " ".join(cmd)
    assert "--use-orchestrator" in cmd and "--environment-variables=clearPackageData=true" in cmd
    assert "--num-uniform-shards=3" in cmd and "--num-flaky-test-attempts=2" in cmd
    assert "--device model=MediumPhone.arm,version=34" in s
    assert "--test-targets notAnnotation androidx.test.filters.FlakyTest" in s


def test_ftl_robo_has_no_instrumentation_flags():
    cmd = ftl.build_run_cmd(app="a.apk", test_type="robo")
    assert not any(c.startswith(("--use-orchestrator", "--environment-variables")) for c in cmd)


@pytest.fixture
def fake_gcloud(tmp_path, monkeypatch):
    script = tmp_path / "gcloud"
    script.write_text(
        "#!/bin/sh\n"
        "case \"$*\" in\n"
        "  *'models list'*) echo '[{\"id\":\"MediumPhone.arm\",\"form\":\"VIRTUAL\",\"supportedVersionIds\":[\"33\",\"34\"]}]';;\n"
        "  *) echo 'Test results will be streamed to [https://console.firebase.google.com/project/p/testlab/x].' >&2;\n"
        "     echo '[{\"axis_value\":\"MediumPhone.arm-34-en-portrait\",\"outcome\":\"Failed\",\"test_details\":\"1 test cases failed\"}]'; exit 10;;\n"
        "esac\n")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")


def test_ftl_models_parsed(fake_gcloud):
    res = ftl.models()
    assert res["ok"] and res["models"][0]["virtual"] and "34" in res["models"][0]["versions"]


def test_ftl_run_exit_code_meaning(fake_gcloud):
    res = ftl.run_matrix(app="a.apk", test="t.apk")
    assert res["exit_code"] == 10 and "failed" in res["meaning"]
    assert len(res["failed_axes"]) == 1
    assert res["links"] and "console.firebase.google.com" in res["links"][0]


def test_ftl_run_dry_run_does_not_execute(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))  # no gcloud at all
    res = ftl.run_matrix(dry_run=True, app="a.apk", test="t.apk")
    assert res["dry_run"] and res["command"].startswith("gcloud firebase test android run")


# ---------- Xray ----------
def test_xray_dry_run_by_default():
    res = xray.import_junit(os.path.join(FX, "run1", "TEST-Pixel_6_API_34-_app-.xml"), "QA",
                            test_plan="QA-12")
    assert res["dry_run"] and "projectKey=QA" in res["url"] and "testPlanKey=QA-12" in res["url"]


def test_xray_cloud_flow(monkeypatch):
    calls = []

    def fake_post(url, data, headers, timeout=60):
        calls.append((url, headers))
        if url.endswith("/authenticate"):
            return 200, '"tok123"'
        return 200, '{"key":"QA-99"}'
    monkeypatch.setattr(xray, "_post", fake_post)
    monkeypatch.setenv("XRAY_CLIENT_ID", "id")
    monkeypatch.setenv("XRAY_CLIENT_SECRET", "s")
    monkeypatch.delenv("XRAY_SERVER_URL", raising=False)
    res = xray.import_junit(os.path.join(FX, "run1", "TEST-Pixel_6_API_34-_app-.xml"), "QA",
                            dry_run=False)
    assert res["ok"] and res["response"]["key"] == "QA-99"
    assert calls[1][1]["Authorization"] == "Bearer tok123"


def test_xray_missing_creds(monkeypatch):
    for k in ("XRAY_CLIENT_ID", "XRAY_CLIENT_SECRET", "XRAY_SERVER_URL"):
        monkeypatch.delenv(k, raising=False)
    res = xray.import_junit(os.path.join(FX, "run1", "TEST-Pixel_6_API_34-_app-.xml"), "QA",
                            dry_run=False)
    assert res["ok"] is False and "XRAY_CLIENT_ID" in res["error"]


# ---------- CLI ----------
def test_cli_summarize_json_and_exit_code():
    r = CliRunner().invoke(main, ["--json", "results", "summarize", os.path.join(FX, "run1")])
    assert r.exit_code == 1  # loginSucceeds fails
    assert json.loads(r.output)["failed"] == 1


def test_cli_flaky_human():
    args = ["results", "flaky", "--threshold", "0.2"] + \
        sum((["--run-dir", os.path.join(FX, d)] for d in ("run1", "run2", "run3")), [])
    r = CliRunner().invoke(main, args)
    assert r.exit_code == 0 and "Q com.example.app.FeedTest#feedScrolls" in r.output


def test_cli_ftl_run_without_yes_is_dry():
    r = CliRunner().invoke(main, ["--json", "ftl", "run", "--app", "a.apk", "--test", "t.apk"])
    assert r.exit_code == 0 and json.loads(r.output)["dry_run"] is True


def test_cli_gradle_dry_run():
    r = CliRunner().invoke(main, ["--json", "gradle", "test", "--class", "com.x.A", "--dry-run"])
    assert "connectedDebugAndroidTest" in json.loads(r.output)["command"]


def test_cli_emu_boot_dry_run():
    r = CliRunner().invoke(main, ["--json", "emu", "boot", "Pixel_6", "--dry-run"])
    cmd = json.loads(r.output)["command"]
    assert "-avd Pixel_6" in cmd and "-no-window" in cmd


# ---------- MCP ----------
def test_mcp_server_lists_tools():
    code = (
        "import asyncio, json\n"
        "from atk.mcp_server import server\n"
        "tools = asyncio.run(server.list_tools())\n"
        "print(json.dumps(sorted(t.name for t in tools)))\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    names = json.loads(out.stdout.strip().splitlines()[-1])
    assert {"results_summarize", "results_flaky", "logcat_triage", "ftl_run",
            "xray_import_junit", "gradle_test", "emulator_boot"} <= set(names)
