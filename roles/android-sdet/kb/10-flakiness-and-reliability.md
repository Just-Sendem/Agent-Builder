# Flakiness, reliability and test signal

_Last verified: 2026-12-10. Covers JD items: flake detection, retry strategy, quarantine workflows, signal metrics (Apple MapKit), flakiness rates and CI pipeline health (Okta), investigate failures and improve stability (Keeper), dashboards and result aggregation._

## What it is and when the role uses it
A suite people don't trust gets ignored. The SDET measures flakiness, removes it at the source, and runs a quarantine process so a flaky test never blocks a merge silently or gets deleted silently.

## Key concepts
- **Flaky test**: same code, different outcomes. Measured per test as fail rate over N runs on unchanged code, or "failed then passed on retry".
- **Broken test**: fails every time; it is a real regression or an outdated test, not flakiness.
- **Suite flake ratio**: flaky tests / total tests in the window. **Pipeline flake rate**: CI runs that failed only because of flaky tests / all runs.
- **Retry**: hides symptoms; always record that a retry happened. Test Lab `--num-flaky-test-attempts`, Flank/Marathon retry strategies, Kaspresso `flakySafely`, a JUnit `RetryRule` as last resort.
- **Quarantine**: mark the test (`@FlakyTest` from `androidx.test.filters`, or a custom annotation), exclude it from gating runs (`notAnnotation`), still run it in a non-blocking job, file a ticket with an owner and a deadline.
- **Root-cause classes** (most common first): missing synchronization (no idling resource, sleeps), shared state between tests, test order dependence, animations, real network/backends, time and timezone, device resources (low storage, keyboard, dialogs like "System UI isn't responding"), emulator infra.

## Procedures and commands
Track history (bundle tool `atk`):
```bash
atk results record app/build/outputs/androidTest-results --history .atk/history.jsonl --run-id "$GIT_SHA" \
    --meta '{"branch":"main","ci":"gha"}'
atk results flaky --history .atk/history.jsonl --last-runs 50 --threshold 0.02 --json
```
Stress a suspect test locally (reproduce before fixing):
```bash
for i in $(seq 1 30); do ./gradlew connectedDebugAndroidTest \
  -Pandroid.testInstrumentationRunnerArguments.class=com.example.FeedTest#feedScrolls -q || echo "FAIL $i"; done
```
or on Test Lab with `--test-targets "class com.example.FeedTest#feedScrolls"` and several identical `--device` entries, or Flank `num-test-runs`.
Quarantine:
```kotlin
@FlakyTest(bugId = 12345, detail = "feed race; JIRA QA-321")   // androidx.test.filters.FlakyTest
@Test fun feedScrolls() { ... }
```
Gating run excludes it: `-Pandroid.testInstrumentationRunnerArguments.notAnnotation=androidx.test.filters.FlakyTest`; a separate non-blocking job runs `annotation=androidx.test.filters.FlakyTest` and records history so you know when it is fixed.

Fix playbook by symptom:
| Symptom | Likely cause | Fix |
|---|---|---|
| NoMatchingView right after an action | async work not tracked | IdlingResource / injected test dispatcher / Compose `waitUntil` |
| Passes alone, fails in suite | shared state | orchestrator + `clearPackageData`, reset DI singletons, unique test data |
| Fails only on CI emulator | animations, slow device, dialogs | disable animations, dismiss ANR dialogs, ATD images, more memory |
| Fails at specific times | timezone/clock | inject `Clock`, fix `TimeZone` in test setup |
| Random network errors | real backend | MockWebServer or fakes; separate live E2E job |
| "Test run failed: Instrumentation run failed due to Process crashed" | app crash kills run | logcat triage (`atk logcat triage`), orchestrator so other tests continue |

## Decision rules
- Quarantine threshold: fail rate ≥ 2% over the last 50 runs, or 2 flaky failures on main in a week. Owner fixes within one sprint or deletes the test with a written reason.
- Retries allowed in gating runs only if the retry count is reported and flaky passes feed the flake tracker.
- Never count infra failures (device offline, Test Lab exit 20) as test failures; tag them separately.
- Report weekly: suite flake ratio, top 10 flaky tests, pipeline flake rate, median and p90 suite duration, quarantine size and age.

## Pitfalls
- Retrying until green and calling it fixed.
- Quarantine without an owner grows forever; cap its size and review it weekly.
- Deleting a flaky test can delete the only coverage of a real race condition in the app; check whether the app is flaky, not the test.

## Sources
- Google Testing Blog on flaky tests: https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html
- androidx.test.filters.FlakyTest: https://developer.android.com/reference/androidx/test/filters/FlakyTest
- Test Lab flaky attempts: https://cloud.google.com/sdk/gcloud/reference/firebase/test/android/run
- Marathon runner: https://github.com/MarathonLabs/marathon
