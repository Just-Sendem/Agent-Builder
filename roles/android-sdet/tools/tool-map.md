# Tool map: Android SDET

_Checked 2026-12-10. Tiers come from `role-profile.md` (Core = in at least 5 of 9 postings)._

## Tools that get an MCP server or CLI

| Tool / system | Tier | Class | Decision | Server / CLI | Install / connect | Covers duties |
|---|---|---|---|---|---|---|
| Devices and emulators (ADB) | Core | Local CLI | **Use MCP** + Bash | `mobile-mcp` (mobile-next; widely used, Android + iOS) | `npx -y @mobilenext/mobile-mcp@latest` | explore the app, tap/type/swipe, screenshots, list elements, install/launch apps, device logs and crashes |
| Emulator lifecycle (avdmanager, emulator) | Core | Local CLI | **Built**: `android-test-kit` | `atk emu …` / `emulator_*` tools | `pip install -e mcp/android-test-kit` | create AVD, headless boot, wait for boot, disable animations |
| Appium | Core | Local server | **Use MCP** | `appium-mcp` (official, appium org) | `npx -y appium-mcp@latest` (env `ANDROID_HOME`, optional `CAPABILITIES_CONFIG`) | sessions, element finding, locator generation, gestures, page source |
| Gradle test runs | Core | Local CLI | **Built** + Bash | `atk gradle test` / `gradle_test` (runs and summarizes JUnit XML); plain `./gradlew` for builds | bundled | run unit / connected / managed-device tests with class, annotation and shard filters |
| JUnit XML results, flake history, quarantine | Core | File format | **Built** | `atk results …` / `results_*` tools | bundled | summarize failures, record runs, flaky vs broken, quarantine candidates |
| Logcat triage | Core (implied) | Local CLI | **Built** + mobile-mcp for live logs | `atk logcat triage` / `logcat_triage` | bundled | crashes, ANRs, native faults, runner failures, StrictMode |
| Firebase Test Lab | Core (farms) | gcloud CLI | **Built** (Firebase MCP has no Test Lab tools) | `atk ftl …` / `ftl_models`, `ftl_run(confirm)` | needs `gcloud` authenticated | device catalog, matrix runs with shards/retries, outcome + links |
| Firebase Crashlytics | Supporting | SaaS | **Use MCP** | Firebase MCP (official) | `npx -y firebase-tools@latest mcp --only crashlytics` | field crashes tied to test failures |
| BrowserStack | Core (farms) | SaaS | **Use MCP** (Claude connector available) | BrowserStack (official) | Claude connector, or `claude mcp add --transport http browserstack https://mcp.browserstack.com/mcp` | app uploads, real-device runs, test management, accessibility scans |
| Sauce Labs | Core (farms) | SaaS | **Use MCP** | `sauce-api-mcp` + `sauce-api-mcp-rdc` (official) | `pip install sauce-api-mcp`; env `SAUCE_USERNAME`, `SAUCE_ACCESS_KEY`, `SAUCE_REGION` | jobs, builds, real-device sessions, network conditions, logs/HAR |
| AWS Device Farm | Edge (1 posting) | SaaS | **CLI via Bash** | `aws devicefarm …` | AWS CLI | schedule runs, fetch artifacts |
| GitHub + GitHub Actions | Core (CI) | SaaS | **Use MCP** or `gh` | GitHub MCP (official, `github/github-mcp-server`, `--toolsets actions`) | remote `https://api.githubcopilot.com/mcp/` or Docker image; `gh` CLI also fine | PRs, workflow runs, job logs, re-runs |
| Bitrise | Supporting | SaaS | **Use MCP** (Claude connector available) | Bitrise MCP (official) | Claude connector, or see github.com/bitrise-io/bitrise-mcp (PAT) | builds, logs, pipelines, artifacts, testers |
| CircleCI | Edge | SaaS | **Use MCP** (Claude connector available) | CircleCI (official, `CircleCI-Public/mcp-server-circleci`) | Claude connector | failed job logs, flaky test insights, reruns |
| Jenkins | Supporting | Self-hosted | **Use MCP** | Jenkins MCP Server plugin (official, `jenkinsci/mcp-server-plugin`) | install plugin on the controller; connect over HTTP | jobs, builds, console logs |
| Buildkite | Edge | SaaS | **Use MCP** | `buildkite/buildkite-mcp-server` (official) | see repo | builds, job logs, test analytics |
| GitLab CI | Edge | SaaS | **Use MCP** | GitLab built-in MCP (verify for your GitLab version) | GitLab docs | pipelines, jobs |
| Jira + Confluence | Core (process) | SaaS | **Use MCP** (Claude connector available) | Atlassian Rovo MCP (official) | Claude connector, or `claude mcp add --transport http atlassian https://mcp.atlassian.com/v2/mcp` | bugs, test plans, release notes, docs |
| Xray | Supporting | SaaS (Jira app) | **Built** (import only) | `atk xray import-junit` / `xray_import_junit(confirm)` | env `XRAY_CLIENT_ID`/`XRAY_CLIENT_SECRET` or `XRAY_SERVER_URL`/`JIRA_PAT` | results → Test Executions. A community server (`mcp-xray`) also covers tests/plans; unverified, so not enabled by default |
| Git | Core | Local CLI | **CLI via Bash** | `git` | preinstalled | branches, bisect, history |

## Tools that need only KB and skills (libraries, frameworks, practices)
Kotlin, Java, Python, Bash, JavaScript · Espresso, Espresso-Intents, espresso-contrib · Jetpack Compose UI test · UI Automator · JUnit 4/5, AndroidX Test (runner, rules, orchestrator), Truth · Kakao, Kaspresso · Robolectric, Roborazzi, Paparazzi, Compose Preview Screenshot Testing · Macrobenchmark, Baseline Profiles · MockWebServer, MockK, Turbine, Hilt testing · JaCoCo · bundletool · Flank, Marathon · Agile/Scrum, BDD/TDD.

## Tools that are GUI-only
- **Android Studio**: replaced by CLI equivalents the agent can run (`./gradlew`, `sdkmanager`, `avdmanager`, `emulator`, `adb`, Layout Inspector → `uiautomator dump`, Profiler → Perfetto/Macrobenchmark).
- **Appium Inspector**: replaced by `appium-mcp` (`appium_get_page_source`, `generate_locators`) and `mobile-mcp` (`mobile_list_elements_on_screen`).

## Built
| Kit | Fills gap | Tools |
|---|---|---|
| `mcp/android-test-kit` (`atk`, `atk-mcp`) | Test Lab runs, results/flake history, logcat triage, emulator lifecycle, Gradle test runs with summaries, Xray import | 13 MCP tools, 24 tests passing |

## Skipped
- **Bitbar, Digital.ai**: one posting each, no official MCP found; use their REST APIs via curl, or build a CLI with CLI-Anything if a team adopts them.
- **Separate Gradle MCP** (`IlyaGulya/gradle-mcp-server`): early (v1.0.0, unvalidated) and its test runner targets JVM tests; `atk gradle test` covers instrumented runs. Worth trying for Gradle project introspection.
- **Community ADB servers** (`android-mcp-server`, `adb-mcp`): mobile-mcp covers the same ground with wider adoption.

## Sources
- mobile-mcp: https://github.com/mobile-next/mobile-mcp
- appium-mcp: https://github.com/appium/appium-mcp
- Firebase MCP tools: https://firebase.google.com/docs/ai-assistance/mcp-server
- BrowserStack MCP: https://github.com/browserstack/mcp-server
- Sauce Labs MCP: https://github.com/saucelabs/sauce-api-mcp
- Atlassian Rovo MCP: https://support.atlassian.com/rovo/docs/getting-started-with-the-atlassian-remote-mcp-server/
- Jenkins MCP plugin: https://plugins.jenkins.io/mcp-server/
- Bitrise MCP: https://bitrise.io/blog/post/chat-with-your-builds-ci-and-more-introducing-the-bitrise-mcp-server
- CI/CD MCP overview: https://dev.to/grove_chatforest/cicd-pipeline-mcp-servers-jenkins-circleci-github-actions-argo-cd-buildkite-and-more-32hg
- CLI-Anything: https://github.com/HKUDS/CLI-Anything
