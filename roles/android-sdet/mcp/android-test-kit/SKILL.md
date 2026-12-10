---
name: android-test-kit
description: Use the atk CLI or atk-mcp tools to summarize Android JUnit results, find flaky tests across runs, triage logcat, manage emulators, run Gradle tests, run Firebase Test Lab and import results to Xray.
---

# android-test-kit

Prefer the MCP tools when `android-test-kit` is connected; otherwise call `atk --json …` via Bash.

## Common flows
- After any test run: `results_summarize` on the run's result dir, then read failures' `stack_head`.
- Every CI or local run you care about: `results_record` into `.atk/history.jsonl` with a run id
  (commit SHA) so `results_flaky` has data. Flaky = mixed outcomes; broken = failed every run.
- Crash during a test: save `adb logcat -v threadtime -d > logcat.txt`, then `logcat_triage` with the app package.
- Fresh emulator: `emulator_create` (aosp_atd or google_atd images are fastest for CI), `emulator_boot`.
- Test Lab: call `ftl_models` to pick devices, call `ftl_run` without confirm, show the command to the person, and only then call it with `confirm=true`. The run is billed.
- Xray: `xray_import_junit` without confirm first; confirm only when the person agreed to write to Jira.

## Result locations
- Unit / Robolectric: `<module>/build/test-results/test<Variant>UnitTest/`
- Connected: `<module>/build/outputs/androidTest-results/connected/<variant>/`
- Gradle Managed Devices: `<module>/build/outputs/androidTest-results/managedDevice/<variant>/<device>/`
