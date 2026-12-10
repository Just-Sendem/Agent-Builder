# Cloud device farms

_Last verified: 2026-12-10. Covers JD items: Firebase Test Lab, BrowserStack, Sauce Labs, AWS Device Farm, Bitbar, Digital.ai (5 of 9 postings), execution at scale, release validation across devices._

## What it is and when the role uses it
Farms run your test APKs (or Appium sessions) on many real and virtual devices in parallel. Use them for OEM/OS breadth, physical-only features (biometrics hardware, StrongBox, camera) and release validation; use local/CI emulators for fast PR feedback.

## Key concepts
- **Inputs**: app APK/AAB + androidTest APK (Espresso/UI Automator), or app + Appium session, or Robo crawl (Test Lab), or XCUITest for iOS.
- **Matrix**: devices × API levels × locales × orientations. Cost scales with device-minutes.
- **Sharding**: split one test APK across devices (Test Lab `--num-uniform-shards`, Flank, Marathon, BrowserStack `shards`).
- **Flaky retries**: Test Lab `--num-flaky-test-attempts` reruns failed executions and reports "Flaky".
- **Artifacts**: JUnit XML, logcat, video, screenshots, performance (CPU, memory, network), test-case logs.

## Procedures and commands
Firebase Test Lab (gcloud; the Firebase MCP has no Test Lab tools, so the bundle's `atk ftl` wraps this):
```bash
gcloud firebase test android models list --filter="form=VIRTUAL" --format=json
gcloud firebase test android run --type instrumentation \
  --app app/build/outputs/apk/debug/app-debug.apk \
  --test app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk \
  --device model=MediumPhone.arm,version=34 --device model=<physical-id>,version=33 \
  --use-orchestrator --environment-variables clearPackageData=true \
  --num-uniform-shards 4 --num-flaky-test-attempts 2 --timeout 30m \
  --test-targets "notAnnotation androidx.test.filters.FlakyTest" \
  --results-bucket gs://<bucket> --results-dir run-$GITHUB_SHA
```
Exit codes: 0 pass, 10 test failures, 15 inconclusive, 18 incompatible environment, 19 cancelled, 20 infrastructure error. Results: console link printed on stderr; JUnit XML in the results bucket.
Robo test (no test code; crawls the app): `--type robo --robo-directives text:email_field=a@b.com`.
Flank (open source, YAML config, smart sharding by past durations) drives Test Lab at scale: `flank android run` with `flank.yml`.

BrowserStack App Automate (Espresso):
```bash
curl -u "$BS_USER:$BS_KEY" -X POST https://api-cloud.browserstack.com/app-automate/espresso/v2/app -F "file=@app-debug.apk"
curl -u "$BS_USER:$BS_KEY" -X POST https://api-cloud.browserstack.com/app-automate/espresso/v2/test-suite -F "file=@app-debug-androidTest.apk"
curl -u "$BS_USER:$BS_KEY" -X POST https://api-cloud.browserstack.com/app-automate/espresso/v2/build \
  -H "Content-Type: application/json" \
  -d '{"app":"bs://<app>","testSuite":"bs://<suite>","devices":["Google Pixel 8-14.0"],"shards":{"numberOfShards":2},"deviceLogs":true,"video":true}'
```
Agent route: official BrowserStack MCP (`@browserstack/mcp-server`) for app uploads, real-device sessions, test management and accessibility scans.

Sauce Labs: Real Device Cloud via `saucectl` (Espresso: `saucectl run` with `.sauce/config.yml`, `kind: espresso`) or Appium to `ondemand.<region>.saucelabs.com`. Agent route: official `sauce-api-mcp` (jobs, builds, devices, logs, HAR) and `sauce-api-mcp-rdc` (sessions, app install, network conditions, shell).

AWS Device Farm: `aws devicefarm create-upload` (APK and test package) → upload to the pre-signed URL → `aws devicefarm schedule-run --project-arn ... --app-arn ... --device-pool-arn ... --test type=INSTRUMENTATION,testPackageArn=...` → `get-run`, `list-artifacts`. No dedicated MCP; use the AWS CLI.

## Decision rules
- PR: virtual devices (Test Lab virtual, ATD emulators). Nightly/release: a curated physical matrix covering top devices by user share, minSdk, latest API, one large screen, one low-RAM device.
- Pick one farm as primary to keep reporting in one place; use a second only for gaps (a device only one vendor has).
- Always set a timeout and a result directory naming convention (commit SHA) so runs are traceable.
- Ask before starting paid runs; show the matrix and estimated device-minutes.

## Pitfalls
- Test Lab virtual device IDs change over time (`MediumPhone.arm` style replaced older `Pixel2` virtual IDs); list models before hard-coding.
- Orchestrator `clearPackageData` wipes login state between tests; set up accounts per test or via test fixtures.
- Hidden cost: video + performance capture lengthen runs; disable where not needed (`--no-record-video`, `--no-performance-metrics`).
- Device-farm failures that are infra (code 20, device offline) must not count as test failures in flake metrics.

## Sources
- gcloud firebase test android run: https://cloud.google.com/sdk/gcloud/reference/firebase/test/android/run
- Test Lab exit codes and results: https://firebase.google.com/docs/test-lab/android/command-line
- Firebase MCP server tools (no Test Lab): https://firebase.google.com/docs/ai-assistance/mcp-server
- BrowserStack Espresso: https://www.browserstack.com/docs/app-automate/espresso/getting-started
- BrowserStack MCP: https://github.com/browserstack/mcp-server
- Sauce Labs MCP: https://github.com/saucelabs/sauce-api-mcp
- Flank: https://github.com/Flank/flank
