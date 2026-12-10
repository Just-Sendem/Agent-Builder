# Espresso (View-based UI tests)

_Last verified: 2026-12-10. Covers JD items: Espresso (8 of 9 postings), AndroidX Test, JUnit, idling resources, stable selectors, synchronization._

## What it is and when the role uses it
Espresso is the in-process UI test framework for View-based screens. It synchronizes automatically with the main thread looper and AsyncTask pool, and with anything else you register as an `IdlingResource`. Use it for in-app flows on View UI; use Compose testing for Compose UI (they interoperate) and UI Automator for anything outside the app.

## Key concepts
- **ViewMatcher / ViewAction / ViewAssertion**: `onView(matcher).perform(action).check(assertion)`.
- **onData**: for `AdapterView` (ListView/Spinner). For RecyclerView use `RecyclerViewActions` from `espresso-contrib`.
- **Idling resources**: tell Espresso when background work is busy. `CountingIdlingResource`, `IdlingRegistry.getInstance().register(r)`. For OkHttp use the `okhttp3-idling-resource` library; for coroutines inject a dispatcher you can wrap or replace.
- **Espresso-Intents**: `intended(hasComponent(...))` verifies outgoing intents; `intending(...).respondWith(ActivityResult(...))` stubs them.
- **ActivityScenario / ActivityScenarioRule**: launch activities; replaces deprecated `ActivityTestRule`.
- **Root matchers**: `inRoot(isDialog())` / `inRoot(isPlatformPopup())` for dialogs and popups.

## Procedures and commands
Gradle (versions current as of 2026-12-10):
```kotlin
android { defaultConfig { testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner" }
  testOptions { animationsDisabled = true; execution = "ANDROIDX_TEST_ORCHESTRATOR" } }
dependencies {
  androidTestImplementation("androidx.test.espresso:espresso-core:3.7.0")
  androidTestImplementation("androidx.test.espresso:espresso-contrib:3.7.0")
  androidTestImplementation("androidx.test.espresso:espresso-intents:3.7.0")
  androidTestImplementation("androidx.test.ext:junit:1.3.0")
  androidTestImplementation("androidx.test:rules:1.7.0")
  androidTestUtil("androidx.test:orchestrator:1.6.1")
}
```
Typical test:
```kotlin
@RunWith(AndroidJUnit4::class)
class LoginTest {
  @get:Rule val scenario = ActivityScenarioRule(LoginActivity::class.java)

  @Test fun validCredentials_showsHome() {
    onView(withId(R.id.email)).perform(typeText("a@b.com"), closeSoftKeyboard())
    onView(withId(R.id.password)).perform(typeText("secret"), closeSoftKeyboard())
    onView(withId(R.id.login)).perform(click())
    onView(withText(R.string.welcome)).check(matches(isDisplayed()))
  }
}
```
RecyclerView:
```kotlin
onView(withId(R.id.feed)).perform(
  RecyclerViewActions.actionOnItem<RecyclerView.ViewHolder>(hasDescendant(withText("Item 7")), click()))
```
Idling resource for app background work:
```kotlin
object EspressoIdling { val resource = CountingIdlingResource("global") }
// app code (debug only): EspressoIdling.resource.increment() / decrement()
@Before fun reg() { IdlingRegistry.getInstance().register(EspressoIdling.resource) }
@After  fun unreg() { IdlingRegistry.getInstance().unregister(EspressoIdling.resource) }
```
Intents:
```kotlin
@get:Rule val intents = IntentsRule()
intending(hasAction(MediaStore.ACTION_IMAGE_CAPTURE)).respondWith(Instrumentation.ActivityResult(RESULT_OK, data))
intended(hasComponent(DetailsActivity::class.java.name))
```
Accessibility checks on every ViewAction: `AccessibilityChecks.enable()` (`espresso-accessibility`).

## Decision rules
- Match on IDs first, then content description, then text resources (`withText(R.string.x)`), never on hard-coded display strings that localization changes.
- Never `Thread.sleep`. If you need to wait, an idling resource is missing; add one or inject a test dispatcher.
- Interacting with a system dialog or another app → UI Automator (`UiDevice`) inside the same test.
- Prefer Hilt test modules / fakes over mocking Espresso-visible state.
- For readable suites, wrap Espresso in robots/screens (see `06-test-architecture.md`) or use Kakao/Kaspresso.

## Pitfalls
- `PerformException: ... at least 90 percent of the view's area is displayed`: scroll first (`scrollTo()` for ScrollView, `RecyclerViewActions.scrollTo` for lists) or the keyboard covers it (`closeSoftKeyboard()`).
- `NoMatchingViewException` after navigation: often async work without an idling resource.
- `AmbiguousViewMatcherException`: same ID in several list items; add `isDescendantOfA` or `hasSibling`.
- Infinite animations (shimmer, progress) prevent idle in some cases; disable in debug or test builds.
- Espresso cannot touch other processes; multi-process apps need UI Automator.

## Versions and currency
| Artifact | Stable | Checked |
|---|---|---|
| espresso-* | 3.7.0 (Jul 2025); 3.8.0 alphas in late 2026 raise minSdk to 24 | 2026-12-10 |
| androidx.test core/runner/rules | 1.7.0 | 2026-12-10 |
| ext.junit | 1.3.0 | 2026-12-10 |
| orchestrator | 1.6.1 | 2026-12-10 |

## Sources
- Espresso: https://developer.android.com/training/testing/espresso
- AndroidX Test releases: https://developer.android.com/jetpack/androidx/releases/test
- Idling resources: https://developer.android.com/training/testing/espresso/idling-resource
