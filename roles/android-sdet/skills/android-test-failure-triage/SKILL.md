---
name: android-test-failure-triage
description: Use when an Android test run or CI build is red and you need the root cause, the owner and a bug report.
---

# Triage a failing Android test run

## Inputs
- CI run link or local results directory; app package name.

## Procedure
1. Get results: CI artifacts (GitHub/Bitrise/CircleCI/Jenkins MCP) or local `build/outputs/androidTest-results`. `results_summarize` for the failure list and stack heads.
2. Group failures by message/first app frame. One cause often fails many tests.
3. For "Process crashed" / "Instrumentation run failed": get logcat (artifact, or `adb logcat -v threadtime -d`), run `logcat_triage --package <pkg>`; read the Java exception or ANR reason.
4. Check history (`results_flaky`): new or known flaky? Check other devices/API levels in the same run.
5. Reproduce once locally on the same API (`emulator_create`/`emulator_boot` if needed, then `gradle_test --class …`).
6. Classify: app bug / test bug / environment / infra (`kb/11-triage-debugging-reporting.md`).
7. Route: app bug → Jira bug with the template in `kb/11-…` (ask before creating); test bug → fix (use android-ui-test-authoring); infra → note to CI owner. If a field crash matches, link Crashlytics (Firebase MCP `crashlytics_get_issue`).
8. Summarize for the team: what failed, why, who owns it, what's next.

## Tools
- MCP: `android-test-kit.results_summarize`, `results_flaky`, `logcat_triage`, `emulator_*`, `gradle_test`; `mobile-mcp.mobile_get_device_logs`, `mobile_take_screenshot`; `firebase.crashlytics_*`; `atlassian.*`; CI MCPs.

## Definition of done
- Every failure has a class, an owner and either a fix, a ticket or a quarantine; evidence is attached.

## Pitfalls
- Reading only the first failure; ignoring logcat when the runner says the process crashed; filing one bug per failing test.
