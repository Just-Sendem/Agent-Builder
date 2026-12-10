# Failure triage, debugging and bug reporting

_Last verified: 2026-12-10. Covers JD items: investigate failures and find root causes (Keeper, Apple), triage from logs/screenshots/repro steps (Apple MapKit), system-level debugging (Apple Maps), clear bug reports and write-ups, Jira/Confluence/Xray (Okta, Solvd), cross-team triage (Solvd)._

## What it is and when the role uses it
Every red build lands on the SDET first. The job: decide quickly whether it is the app, the test or the infrastructure, collect evidence, and route it with a report a developer can act on without asking questions.

## Key concepts
- **Evidence set**: failing test id, device/API, build/commit, stack trace, logcat window around the failure, screenshot/video, the UI tree at failure, network log, repro rate.
- **Signals in logcat**: `FATAL EXCEPTION` (Java/Kotlin crash), `ANR in` (main thread blocked ≥ 5 s input), `Fatal signal 11 (SIGSEGV)` + tombstone (native crash), `StrictMode policy violation`, `OutOfMemoryError`, `TestRunner: failed:`.
- **bugreport**: `adb bugreport` zip with all logs, ANR traces, tombstones, dumpsys; heavy but complete.
- **Classification**: app bug / test bug / environment (device, backend, data) / infra (CI, farm). Each has a different owner.
- **Severity vs priority**: severity = user impact; priority = order to fix. Crash in sign-in is S1 regardless of how rare.

## Procedures and commands
```bash
adb logcat -c                                       # clear before reproducing
adb logcat -v threadtime > logcat.txt &             # stream to file while reproducing
adb logcat -v threadtime -d > logcat.txt            # or dump after
adb logcat -b crash -d >> logcat.txt                # crash buffer
adb logcat --pid=$(adb shell pidof -s com.example.app) -v color   # one process
atk logcat triage logcat.txt --package com.example.app            # bundle tool: crashes, ANRs, native, runner failures
adb exec-out screencap -p > fail.png
adb shell screenrecord --time-limit 30 /sdcard/r.mp4 && adb pull /sdcard/r.mp4
adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml
adb bugreport bugreport.zip
adb shell dumpsys activity activities | grep -i resumed    # what is on screen
adb shell dumpsys package com.example.app | grep -A3 "runtime permissions"
```
Native crash symbolication: `ndk-stack -sym app/build/intermediates/merged_native_libs/<variant>/out/lib/<abi> -dump tombstone.txt`.
Crashlytics (production): Firebase MCP `crashlytics_get_report`, `crashlytics_get_issue`, `crashlytics_list_events` to tie a test failure to field crashes.

Triage flow:
1. Read the failure message and the first app frame. Assertion failure vs exception vs instrumentation crash vs timeout.
2. Check history: new failure or flaky? (`atk results flaky`). Same failure on other devices/APIs?
3. Reproduce locally once on the same API; if it only fails on CI, compare environments (animations, locale, timezone, Play Services).
4. Classify and route: app → Jira bug to the feature team; test → fix or quarantine; infra → CI/farm owner.

Bug report template (Jira):
```
Summary: [Area] <what fails> on <device/API> when <condition>
Environment: build <version/sha>, device <model, API>, account/type, network
Steps to reproduce: 1. … 2. … 3. …
Expected: …
Actual: … (quote the exception line)
Repro rate: 5/5 local, 3/20 CI
Evidence: logcat excerpt (attach full), screenshot/video, test id and CI link
Notes: suspected cause / first bad commit if bisected
```
Xray: import JUnit XML into a Test Execution (`atk xray import-junit results.xml --project QA --test-plan QA-12 --yes`), link failed tests to bugs. Atlassian Rovo MCP covers creating/updating Jira issues and Confluence pages.

## Decision rules
- One bug per root cause, not per failing test; link the failing tests to it.
- Attach evidence, don't paste 500 lines of logcat in the description; quote the 5 lines that matter.
- If you can't reproduce in 30 minutes, report with repro rate and evidence anyway, tagged "intermittent".
- Bisect (`git bisect run ./gradlew ... -Pandroid.testInstrumentationRunnerArguments.class=...`) when a regression has a clear pass/fail and the build is fast.

## Pitfalls
- Treating "Process crashed" as a test bug: it is usually an app crash; read logcat.
- Logcat ring buffer overwritten on long runs; stream to a file during the run or increase buffer (`adb logcat -G 16M`).
- Screenshots from `FLAG_SECURE` screens are black.

## Sources
- Logcat: https://developer.android.com/tools/logcat
- Bug reports: https://developer.android.com/studio/debug/bug-report
- ANRs: https://developer.android.com/topic/performance/vitals/anr
- Xray Cloud REST import: https://docs.getxray.app/display/XRAYCLOUD/Import+Execution+Results+-+REST+v2
- Atlassian Rovo MCP: https://support.atlassian.com/rovo/docs/getting-started-with-the-atlassian-remote-mcp-server/
