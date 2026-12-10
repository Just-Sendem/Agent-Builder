# Test types, strategy and coverage

_Last verified: 2026-12-10. Covers JD items: test strategy at platform level (Okta, Uber), unit/snapshot/E2E (Otter), functional/regression/performance/E2E (Okta), accessibility/performance/network-condition testing (Keeper), REST/API testing (5 of 9), security and auth testing (Okta, Keeper), coverage gaps, Kotlin coroutine testing._

## What it is and when the role uses it
The SDET decides *which kind* of test catches each risk at the lowest cost, and writes that down as a strategy. Most postings ask for this explicitly ("define and own the test automation strategy").

## Key concepts
- **Pyramid / test sizes**: many small JVM tests (unit, Robolectric), fewer medium (integration, single-screen instrumented), few large (E2E journeys, real backend). Android maps these to `@SmallTest/@MediumTest/@LargeTest`.
- **Unit (JVM)**: JUnit4/5, MockK, Truth/AssertK, Turbine for Flows, `kotlinx-coroutines-test` (`runTest`, `StandardTestDispatcher`, `Dispatchers.setMain`).
- **Robolectric**: runs Android framework code on the JVM; good for Compose/View screen tests without a device. `@RunWith(AndroidJUnit4::class)` + `@Config(sdk = [34])`.
- **Screenshot (snapshot) tests**: Roborazzi (Robolectric-based, Compose + Views), Paparazzi (layoutlib, no device), Compose Preview Screenshot Testing (Google AGP plugin), Shot (on device). Catch visual regressions; record goldens on one fixed environment.
- **Integration**: real Room DB in-memory, real repository with MockWebServer, WorkManager test driver.
- **E2E**: release-like build, real or staging backend, a handful of critical journeys (sign-in, purchase, core feature).
- **API/contract testing**: REST Assured / OkHttp / Retrofit with a test client against staging; JSON schema checks; consumer-driven contracts (Pact) where backend teams agree.
- **Performance**: Jetpack Macrobenchmark (startup, scroll jank, `StartupTimingMetric`, `FrameTimingMetric`), Baseline Profiles, Microbenchmark for hot code, Perfetto traces, Android vitals in Play Console.
- **Accessibility**: Accessibility Test Framework checks via `AccessibilityChecks.enable()` (Espresso) and Compose accessibility checks; manual TalkBack pass; font scale 2.0; contrast.
- **Network conditions**: offline, slow, flaky, captive portal. Emulator console (`network speed edge`, `network delay gprs`), `svc wifi/data disable`, MockWebServer throttling and socket policies, device-farm network profiles (Sauce `setNetworkConditions`, BrowserStack network simulation).
- **Security/auth** (Okta, Keeper): biometric success/failure/lockout, passkeys (Credential Manager), MFA/OTP flows, Keystore key invalidation after new biometric enrollment, screenshot blocking (`FLAG_SECURE`), root/emulator detection behaviour, deep-link hijack attempts, data at rest (no secrets in logs/backups: `adb backup` disabled, `allowBackup=false`).
- **Coverage**: JaCoCo for unit + instrumented (`enableUnitTestCoverage`/`enableAndroidTestCoverage = true` on the build type → `createDebugCoverageReport`). Use coverage to find untested risk, not as a target.

## Procedures and commands
Coroutine/Flow unit test:
```kotlin
@get:Rule val main = MainDispatcherRule()          // sets Dispatchers.Main to a TestDispatcher
@Test fun loadsFeed() = runTest {
  val vm = FeedViewModel(FakeRepo(items = listOf(item1)))
  vm.state.test {                                   // Turbine
    assertThat(awaitItem()).isEqualTo(Loading)
    assertThat(awaitItem()).isEqualTo(Loaded(listOf(item1)))
  }
}
```
Roborazzi (Robolectric):
```bash
./gradlew recordRoborazziDebug   # write goldens
./gradlew verifyRoborazziDebug   # compare in CI
```
Macrobenchmark:
```kotlin
@get:Rule val rule = MacrobenchmarkRule()
@Test fun coldStartup() = rule.measureRepeated(
  packageName = "com.example.app", metrics = listOf(StartupTimingMetric()),
  iterations = 5, startupMode = StartupMode.COLD) { pressHome(); startActivityAndWait() }
```
Coverage:
```kotlin
buildTypes { debug { enableUnitTestCoverage = true; enableAndroidTestCoverage = true } }
```
`./gradlew createDebugCoverageReport` (instrumented) and the unit test JaCoCo task.

Strategy document outline (one per product area):
1. Scope and risks (top 10 user/business risks, ranked)
2. Test levels and what each owns (table: risk → level → owner)
3. Device/OS matrix and why
4. Environments and data (fakes, staging, seeded accounts)
5. CI tiers (PR, merge, nightly, release) with time budgets
6. Non-functional: performance budgets, accessibility bar, security cases
7. Metrics and exit criteria (pass rate, flake rate, crash-free sessions, open P1s)
8. Release testing process and sign-off

## Decision rules
- Push every check to the lowest level that can catch it. A validation rule belongs in a unit test, not in an E2E test.
- Screenshot tests for design-system components and key screens in several states; not for every screen.
- Performance tests run on physical devices or dedicated farm devices, never on shared CI emulators.
- API tests run against staging in a separate job; failures there should not block app PRs unless contracts changed.

## Pitfalls
- Goldens recorded on a developer laptop differ from CI rendering; record in CI or a pinned container.
- `runTest` with real `Dispatchers.IO` inside the code under test: test passes or hangs randomly; inject dispatchers.
- Coverage numbers inflated by generated code (Hilt, Compose); exclude generated classes.

## Sources
- Testing strategies: https://developer.android.com/training/testing/fundamentals/strategies
- Coroutines testing: https://developer.android.com/kotlin/coroutines/test
- Macrobenchmark: https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview
- Roborazzi: https://github.com/takahirom/roborazzi
- Compose Preview Screenshot Testing: https://developer.android.com/studio/preview/compose-screenshot-testing
- Accessibility testing: https://developer.android.com/guide/topics/ui/accessibility/testing
