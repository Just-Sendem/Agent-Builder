# Role profile: Android SDET

_Source: 9 postings from 2026 (Okta, Keeper Security, Apple Maps ×2, Otter.ai, Devtech, Mercury Development, Solvd, Uber), captured in the project doc "Android SDET job descriptions" (https://claude.ai/artifact/5ar2gr4aZAr2X1swTezCeF), opened 2026-12-10._

**Role reading:** a framework-owning test engineer for native Android apps and SDKs: writes Kotlin UI and integration tests, owns the automation architecture, runs tests in CI and on device farms, keeps the signal reliable, and leads test strategy and release quality. Mostly mid to senior (3 to 5+ years). Manual testing appears in one posting (Devtech) only.

## Frequency table and tiers
| Item | Postings (of 9) | Tier | KB |
|---|---|---|---|
| Kotlin | 9 | Core | 13 |
| CI/CD integration | 9 | Core | 08 |
| Espresso | 8 | Core | 02 |
| UI Automator | 7 | Core | 04 |
| Java | 7 | Core | 13 |
| Appium | 6 | Core | 05 |
| Framework design / architecture | 8 | Core | 06 |
| Cloud device farms (Test Lab, BrowserStack, Sauce, AWS, Bitbar) | 5 | Core | 09 |
| REST/API and backend-flow testing | 5 | Core | 07 |
| Failure investigation / root cause | 6 | Core | 11 |
| Android internals (lifecycle, permissions, background, instrumentation) | 5 | Core | 01 |
| Test strategy and test plans | 6 | Core | 07, 12 |
| Jetpack Compose testing | 4 | Supporting | 03 |
| Gradle and Android build workflows | 4 | Supporting | 08 |
| Git | 5 | Supporting | 08 |
| Flake detection, retry, quarantine, metrics | 3 | Supporting | 10 |
| Jira / Confluence / Xray, Agile/Scrum | 4 / 6 | Supporting | 11, 12 |
| Mentoring and code review | 4 | Supporting | 12 |
| Emulators and physical devices | 4 | Supporting | 01, 08 |
| Unit / snapshot / performance / accessibility / network-condition tests | 3 | Supporting | 07 |
| Security and auth testing (Keystore, biometrics, passkeys, MFA) | 2 | Supporting | 01, 07 |
| Python, Bash, JavaScript scripting | 2 | Edge | 13 |
| Kakao / Kaspresso | 1 | Edge | 06 |
| Google Play release workflows | 1 | Edge | 12 |
| SDK test harness apps | 2 | Edge | 06 |
| AI-assisted testing | 1 | Edge | 12 |
| BDD / TDD / SOLID | 1 | Edge | 06, 13 |

CI platforms named: GitHub Actions, Bitrise, CircleCI, Jenkins, GitLab CI, Buildkite.

## Capability areas
1. Android platform knowledge → `kb/01`
2. UI test authoring (Espresso, Compose, UI Automator, Appium) → `kb/02` to `kb/05`
3. Framework architecture and design → `kb/06`
4. Test types, strategy, coverage → `kb/07`
5. Build and CI/CD → `kb/08`
6. Execution at scale on device farms → `kb/09`
7. Reliability and flakiness → `kb/10`
8. Triage, debugging and reporting → `kb/11`
9. Process, release and leadership → `kb/12`
10. Languages and scripting → `kb/13`

## Recurring duties → skills
| Duty (from responsibilities) | Skill |
|---|---|
| Write/expand UI tests in Kotlin | android-ui-test-authoring |
| Black-box and cross-platform E2E | appium-e2e-testing |
| Design, build or extend the framework; SDK harness apps | android-test-framework-design |
| Integrate into CI, emulators, sharding, gates | android-ci-test-pipeline |
| Run on device farms across devices/OS | android-device-farm-runs |
| Investigate failures, root cause, bug reports | android-test-failure-triage |
| Flake detection, retries, quarantine, metrics | android-flaky-test-triage |
| Test strategy, plans from requirements, matrices | android-test-strategy-and-planning |
| Release testing and validation | android-release-validation |
| Review automation PRs, mentor | android-test-code-review |
| Operate the bundle's own tooling | android-test-kit |
