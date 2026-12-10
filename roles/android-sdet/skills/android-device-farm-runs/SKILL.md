---
name: android-device-farm-runs
description: Use when running Android tests on Firebase Test Lab, BrowserStack, Sauce Labs or AWS Device Farm, choosing a device matrix, or reading farm results.
---

# Run tests on a device farm

## Inputs
- App APK/AAB and androidTest APK (`./gradlew assembleDebug assembleDebugAndroidTest`), or an Appium suite; the farm the team uses; the goal (PR smoke, release matrix, repro on a specific device).

## Procedure
1. Choose the matrix (`kb/09-device-farms.md`): minSdk, top devices by user share, latest API, one large screen, one low-RAM. List what exists first: `ftl_models` or BrowserStack `searchCapability`.
2. Estimate device-minutes; **ask the person before starting a billed run**, showing the exact command or request.
3. Test Lab: `ftl_run` without confirm to show the command; then `confirm=true`. Use orchestrator + `clearPackageData`, shards, `flaky_attempts` 1 to 2, results dir = commit SHA.
   BrowserStack: connector tools (`runAppTestsOnBrowserStack`) or the Espresso REST API. Sauce: `sauce-api-mcp` / `saucectl`. AWS: `aws devicefarm schedule-run`.
4. Read outcomes: Test Lab exit code meaning (`ftl_run` returns it), failed and flaky axes, console link. Download JUnit XML from the results bucket (`gsutil cp -r`) and run `results_summarize`; record into flake history.
5. Separate infra problems (exit 20, device offline) from test failures.
6. Triage failures with android-test-failure-triage.

## Tools
- MCP: `android-test-kit.ftl_models`, `ftl_run`, `results_*`; `browserstack.*`; `sauce.*`; CLI: `gcloud`, `gsutil`, `aws devicefarm`.

## Definition of done
- Results summarized per device/API with links, failures routed, history recorded, cost noted.

## Pitfalls
- Hard-coded virtual device IDs that were retired; video/perf capture inflating cost; treating flaky passes as clean passes.
