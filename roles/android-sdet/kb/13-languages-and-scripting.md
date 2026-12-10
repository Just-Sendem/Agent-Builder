# Kotlin, Java, Python and Bash for test engineering

_Last verified: 2026-12-10. Covers JD items: Kotlin (9 of 9), Java (7 of 9), Python and Bash scripting (Okta), JavaScript (Uber), OOP/design patterns/SOLID (Mercury), concurrency (Apple MapKit interview focus)._

## What it is and when the role uses it
Kotlin is the default for Android tests; Java for older suites and Appium Java clients; Python/Bash for tooling, CI glue and log processing.

## Kotlin essentials for tests
- Null safety, data classes (test fixtures), extension functions (custom matchers, robots), scope functions (`apply` for builders), DSLs with lambdas-with-receiver (`login { … }`).
- **Coroutines**: structured concurrency, `Dispatchers.Main/IO/Default`, `viewModelScope`; in tests `runTest`, `StandardTestDispatcher` (queues work; advance with `advanceUntilIdle()`/`runCurrent()`), `UnconfinedTestDispatcher` (eager), `Dispatchers.setMain`. Inject dispatchers instead of hard-coding `Dispatchers.IO`.
- **Flow**: cold vs hot (`StateFlow`, `SharedFlow`), test with Turbine `flow.test { awaitItem() }`.
- **Concurrency topics** likely in interviews: race conditions, main-thread confinement, `Mutex`, `withTimeout`, cancellation, why `Thread.sleep` is wrong in UI tests, how Espresso decides the app is idle.

```kotlin
class MainDispatcherRule(val d: TestDispatcher = StandardTestDispatcher()) : TestWatcher() {
  override fun starting(desc: Description) = Dispatchers.setMain(d)
  override fun finished(desc: Description) = Dispatchers.resetMain()
}
```
Custom matcher:
```kotlin
fun withItemCount(n: Int) = object : BoundedMatcher<View, RecyclerView>(RecyclerView::class.java) {
  override fun describeTo(d: Description) { d.appendText("RecyclerView with $n items") }
  override fun matchesSafely(rv: RecyclerView) = rv.adapter?.itemCount == n
}
```

## Java
Same AndroidX APIs; Appium java-client; JUnit 4 rules. Interop gotchas: Kotlin `object` → `INSTANCE`, default args need `@JvmOverloads`, top-level functions in `FileNameKt`.

## Python and Bash for tooling
```bash
# Run one test N times and count failures
n=0; for i in $(seq 20); do ./gradlew -q connectedDebugAndroidTest \
  -Pandroid.testInstrumentationRunnerArguments.class="$1" >/dev/null 2>&1 || n=$((n+1)); done; echo "$n/20 failed"
# Wait for emulator boot
adb wait-for-device; until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 2; done
# All devices: install and grant
for s in $(adb devices | awk 'NR>1 && $2=="device"{print $1}'); do adb -s "$s" install -r -g app.apk; done
```
Python: `xml.etree.ElementTree` for JUnit XML, `subprocess` for adb, `requests` for farm/Xray APIs, pytest for tooling tests. The bundle's `atk` kit is a worked example (Click CLI + MCP).

## Design patterns in test code
Page/Screen object and Robot (structure), Builder (test data), Factory (driver per platform), Strategy (retry policies, device selection), Decorator/Interceptor (Kaspresso interceptors: logging, screenshots, flaky-safety). SOLID mostly means: robots with one responsibility, depend on driver interfaces, no god base classes.

## Sources
- Kotlin coroutines testing: https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/
- Android coroutines testing: https://developer.android.com/kotlin/coroutines/test
- Turbine: https://github.com/cashapp/turbine
