# Acceptance: Android SDET

Tasks taken from the postings' responsibilities. Each is traced to the skill, KB and tools that cover it.

| # | Task from the JD (posting) | Skill | KB | Tools | Covered? |
|---|---|---|---|---|---|
| 1 | Build automation with Espresso, UI Automator and Compose testing in Kotlin (Okta) | android-ui-test-authoring | 02, 03, 04 | atk `gradle_test`, mobile-mcp | Yes |
| 2 | Define and own the test automation strategy and framework architecture (Okta, Otter) | android-test-strategy-and-planning, android-test-framework-design | 06, 07 | Atlassian MCP | Yes |
| 3 | Set and track flakiness rates and CI pipeline health (Okta) | android-flaky-test-triage | 10 | atk `results_record`, `results_flaky` | Yes |
| 4 | Integrate Android automation into CI/CD with GitHub Actions or Bitrise (Keeper) | android-ci-test-pipeline | 08 | GitHub MCP, Bitrise connector | Yes |
| 5 | Run tests on emulators and physical devices; validate across Android versions (Keeper) | android-device-farm-runs, android-ui-test-authoring | 01, 08, 09 | atk `emulator_*`, `ftl_run`, BrowserStack, Sauce | Yes |
| 6 | Investigate failures, find root causes, improve stability (Keeper) | android-test-failure-triage | 11, 10 | atk `logcat_triage`, `results_summarize` | Yes |
| 7 | Build custom test apps and harnesses that simulate partner apps (Apple Maps) | android-test-framework-design | 06 | Gradle | Yes (procedure; no generator tool) |
| 8 | Design patterns that reduce brittleness: stable selectors, sync, test seams (Apple MapKit) | android-test-framework-design, android-test-code-review | 06, 02, 03 | n/a | Yes |
| 9 | Triage failures from logs, screenshots and repro steps (Apple MapKit) | android-test-failure-triage | 11 | mobile-mcp logs/screenshots, atk | Yes |
| 10 | Flake detection, retry strategy, quarantine workflows, signal metrics (Apple MapKit) | android-flaky-test-triage | 10 | atk, Test Lab flaky attempts | Yes |
| 11 | REST API testing and backend-integrated flows (Apple MapKit, Keeper) | android-test-strategy-and-planning | 07, 06 | MockWebServer (library) | Partly: KB and plan only, no API-testing skill |
| 12 | Write test plans and cases from requirements and designs (Okta, Devtech, Solvd) | android-test-strategy-and-planning | 12, 07 | Atlassian MCP, atk `xray_import_junit` | Yes |
| 13 | Review automation PRs; mentor engineers (Otter, Okta, Uber) | android-test-code-review | 12, 06 | GitHub MCP | Yes |
| 14 | Lead release testing; Google Play release validation (Okta, Keeper) | android-release-validation | 12 | bundletool, Firebase MCP, farms | Yes |
| 15 | Automated E2E on iOS and Android with Appium (Uber, Keeper) | appium-e2e-testing | 05 | appium-mcp | Android yes; iOS/XCUITest not covered |
| 16 | Security and auth testing: biometrics, passkeys, MFA, Keystore (Okta, Keeper) | android-test-strategy-and-planning | 01, 07 | emulator fingerprint via adb | Partly: KB only |
| 17 | Performance and accessibility testing (Okta, Keeper) | android-test-strategy-and-planning | 07 | Macrobenchmark, ATF (libraries) | Partly: KB only |
| 18 | Use AI tools for test development, debugging and root-cause analysis (Keeper) | all | 12 | the bundle itself | Yes |

## Core items coverage
| Core item (role-profile.md) | KB | Tool map | Task # |
|---|---|---|---|
| Kotlin | 13 | library | 1 |
| CI/CD integration | 08 | GitHub, Bitrise, CircleCI, Jenkins, Buildkite, GitLab MCPs | 4 |
| Espresso | 02 | library | 1 |
| UI Automator | 04 | library | 1, 5 |
| Java | 13 | library | 15 |
| Appium | 05 | appium-mcp | 15 |
| Framework design | 06 | n/a | 2, 7, 8 |
| Cloud device farms | 09 | atk ftl, BrowserStack, Sauce, AWS CLI | 5 |
| REST/API testing | 07 | library | 11 |
| Failure investigation | 11 | atk, mobile-mcp | 6, 9 |
| Android internals | 01 | adb, mobile-mcp | 5, 16 |
| Test strategy and plans | 07, 12 | Atlassian | 2, 12 |

## Gaps
- **API / contract testing skill**: add a skill for REST API test suites (OkHttp/REST Assured, schema checks) if the target team owns backend-flow tests.
- **iOS / XCUITest** (Uber posting): out of scope for an Android SDET bundle; run jd-to-agent on an iOS SDET posting set to cover it.
- **Performance and accessibility**: covered as knowledge; a dedicated skill (Macrobenchmark setup, ATF in CI) would make them executable.
- **Security/biometric automation**: KB has commands; no skill or tool yet for scripted biometric enrollment on emulators.
- **Real-device verification of the built kit**: `emu`, `gradle test`, a billed Test Lab run and a real Xray import are untested here (no SDK/accounts in the build environment). Run the smoke steps in `mcp/android-test-kit/TEST.md` once on a workstation.
