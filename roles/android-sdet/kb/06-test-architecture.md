# Test framework architecture and design

_Last verified: 2026-12-10. Covers JD items: designing scalable frameworks (all senior postings), page-object/robot patterns, stable selectors, test seams and debug hooks (Apple MapKit), SOLID, BDD/TDD (Mercury), Kakao/Kaspresso (Devtech), test apps and harnesses for SDKs (Apple Maps), Hilt testing, fakes._

## What it is and when the role uses it
Seniority in every posting shows up as owning the framework: structure, conventions, data, seams and the CI contract. A good framework makes a new test cheap to write and hard to make flaky.

## Key concepts
- **Layers**: tests (intent: what the user does) → robots/screens (how, per screen) → drivers (Espresso, Compose, UI Automator) → test infrastructure (rules, fakes, data builders, DI overrides).
- **Robot pattern**: `login { email("a@b.com"); password("x"); submit() } home { isShown() }`. Page/Screen objects are the same idea; Kakao and Kaspresso provide it as a DSL.
- **Kaspresso** (KasperskyLab): wraps Espresso + UI Automator (Kautomator) with built-in flaky-safety (retries interceptors), steps with logs/screenshots, ADB server for device commands, and Kakao `KScreen` objects. Good for teams wanting structure without building it.
- **Test seams**: places where tests swap behaviour: DI (Hilt `@TestInstallIn`, Koin modules), build-type source sets (`src/debug`), feature flags overridable in tests, `IdlingResource` hooks, fake clocks (`java.time.Clock` injected).
- **Hermetic tests**: no real network. `MockWebServer` (OkHttp) serving recorded JSON, or fake repositories via DI. A small set of live-backend E2E tests runs separately.
- **Test data builders**: `aUser(name = "x")` factories with defaults; one place to change when models change.
- **SDK test harness apps** (Apple Maps role): a minimal sample app in `:sdk-test-app` that embeds the SDK like a partner would, with screens per API surface, used by instrumented tests and as living documentation.
- **SOLID in tests**: single-purpose robots, interfaces for drivers so a test can run on Espresso or Appium backends, no inheritance pyramids of base test classes (use JUnit rules instead).
- **BDD**: Gherkin features (Cucumber-Android) only when product people actually read them; otherwise Given/When/Then naming in Kotlin is enough. **TDD**: test-first for framework utilities themselves.

## Procedures and commands
Robot:
```kotlin
fun login(block: LoginRobot.() -> Unit) = LoginRobot().apply(block)
class LoginRobot {
  fun email(v: String) = onView(withId(R.id.email)).perform(replaceText(v))
  fun password(v: String) = onView(withId(R.id.password)).perform(replaceText(v), closeSoftKeyboard())
  fun submit() = onView(withId(R.id.login)).perform(click())
  fun errorShown(@StringRes msg: Int) = onView(withText(msg)).check(matches(isDisplayed()))
}
@Test fun wrongPassword_showsError() { login { email("a@b.com"); password("bad"); submit(); errorShown(R.string.bad_creds) } }
```
Hilt instrumented test:
```kotlin
// build.gradle: testInstrumentationRunner = "com.example.HiltTestRunner"
class HiltTestRunner : AndroidJUnitRunner() {
  override fun newApplication(cl: ClassLoader?, name: String?, ctx: Context?) =
    super.newApplication(cl, HiltTestApplication::class.java.name, ctx)
}
@HiltAndroidTest class CheckoutTest {
  @get:Rule(order = 0) val hilt = HiltAndroidRule(this)
  @get:Rule(order = 1) val compose = createAndroidComposeRule<MainActivity>()
  @Before fun init() = hilt.inject()
}
@Module @TestInstallIn(components = [SingletonComponent::class], replaces = [NetworkModule::class])
object FakeNetworkModule { @Provides fun api(): Api = FakeApi() }
```
MockWebServer:
```kotlin
val server = MockWebServer().apply { start(8080) }
server.enqueue(MockResponse().setResponseCode(200).setBody(readAsset("feed.json")))
server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AT_START))   // network failure
server.enqueue(MockResponse().setBody(big).throttleBody(1024, 1, TimeUnit.SECONDS))   // slow network
```
Suggested module layout:
```
:app                       production
:app/src/androidTest       instrumented tests (thin; use robots)
:test-robots               robots/screens shared by tests (androidTest dependency)
:test-fixtures             builders, JSON fixtures, fakes (testFixtures or a library module)
:sdk-test-app              harness app (SDK teams)
```
Conventions to write down in `TESTING.md`: naming (`method_condition_expected` or Given/When/Then), tags/annotations (`@SmallTest/@MediumTest/@LargeTest`, `@FlakyTest`, custom `@Smoke`, `@Regression`), where fixtures live, how to add a selector (testTag naming), review checklist.

## Decision rules
- Build vs adopt: if no framework exists and the team is small, adopt Kaspresso; if there is a mature in-house layer, add robots on top rather than rewriting.
- Put selectors in robots only; tests never call `withId` directly.
- Fakes over mocks for app layers you own; mocks (MockK/Mockito) for verifying interactions with boundaries.
- Shared state between tests is forbidden; orchestrator `clearPackageData` or explicit reset per test.
- Test size annotations drive CI tiers: small/medium on every PR, large/E2E on merge or nightly.

## Pitfalls
- Base-class hierarchies (`BaseTest → BaseUiTest → BaseLoginTest`) make setup implicit; prefer rules and composition.
- Robots that assert inside actions hide failures' intent; separate `do` from `verify` methods.
- Fixtures drifting from the real API; regenerate from contract tests or record from staging periodically.
- Over-mocking: a test that mocks the ViewModel no longer tests the screen.

## Sources
- Android testing fundamentals: https://developer.android.com/training/testing/fundamentals
- Hilt testing: https://developer.android.com/training/dependency-injection/hilt-testing
- Kaspresso: https://github.com/KasperskyLab/Kaspresso
- Kakao: https://github.com/KakaoCup/Kakao
- MockWebServer: https://github.com/square/okhttp/tree/master/mockwebserver
