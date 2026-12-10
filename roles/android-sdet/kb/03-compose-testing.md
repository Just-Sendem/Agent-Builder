# Jetpack Compose UI testing

_Last verified: 2026-12-10. Covers JD items: Jetpack Compose testing (Okta, Keeper, Apple MapKit, Otter)._

## What it is and when the role uses it
Compose UI has no Views, so Espresso view matchers do not see it. Compose tests query the **semantics tree**. The same test APIs run on device (instrumented) and on the JVM with Robolectric.

## Key concepts
- **Semantics tree**: what tests and accessibility see. Nodes are merged by default (a Button merges its Text children); pass `useUnmergedTree = true` to reach children.
- **Finders**: `onNodeWithTag`, `onNodeWithText`, `onNodeWithContentDescription`, `onAllNodes(matcher)`, `onNode(hasText("x") and hasClickAction())`.
- **Actions / assertions**: `performClick()`, `performTextInput()`, `performScrollToNode()`, `performTouchInput { swipeUp() }`; `assertIsDisplayed()`, `assertTextEquals()`, `assertIsEnabled()`, `assertCountEquals()`.
- **Synchronization**: the rule waits for recomposition and idling resources. `waitUntil(timeoutMillis) { cond }`, `waitUntilExactlyOneExists(matcher)`, `waitUntilDoesNotExist(matcher)`.
- **Clock control**: `mainClock.autoAdvance = false; mainClock.advanceTimeBy(500)` for animations.
- **Test tags**: `Modifier.testTag("login_button")`. To expose tags as resource IDs to UI Automator/Appium, set `Modifier.semantics { testTagsAsResourceId = true }` on a root composable.
- **v1 vs v2 test APIs**: Compose UI test 1.11 (alpha in late 2026) adds `androidx.compose.ui.test.junit4.v2.createComposeRule` and `androidx.compose.ui.test.v2.runComposeUiTest`. v2 uses `StandardTestDispatcher` (coroutines queue until the clock advances); v1 uses `UnconfinedTestDispatcher`. On migration, add `waitForIdle()` / `runOnIdle {}` before asserting on work the test just launched.

## Procedures and commands
```kotlin
dependencies {
  androidTestImplementation(platform("androidx.compose:compose-bom:<current>"))  // check the BOM page
  androidTestImplementation("androidx.compose.ui:ui-test-junit4")
  debugImplementation("androidx.compose.ui:ui-test-manifest")
}
```
```kotlin
class LoginScreenTest {
  @get:Rule val rule = createAndroidComposeRule<MainActivity>()   // or createComposeRule() + setContent

  @Test fun errorShownForBadEmail() {
    rule.onNodeWithTag("email").performTextInput("not-an-email")
    rule.onNodeWithTag("submit").performClick()
    rule.onNodeWithText("Enter a valid email").assertIsDisplayed()
  }

  @Test fun listLoads() {
    rule.waitUntilAtLeastOneExists(hasTestTag("feed_item"), timeoutMillis = 5_000)
    rule.onNodeWithTag("feed").performScrollToNode(hasText("Item 40"))
  }
}
```
Isolated component test:
```kotlin
@get:Rule val rule = createComposeRule()
@Test fun counter() {
  rule.setContent { Counter() }
  rule.onNodeWithText("+").performClick()
  rule.onNodeWithText("1").assertExists()
}
```
Debugging: `rule.onRoot().printToLog("TREE")` (add `useUnmergedTree = true` to see children); read with `adb logcat -s TREE`.
Interop: Espresso `onView` and Compose `onNode` can be mixed in one test for hybrid screens.
Accessibility: Compose ships accessibility check APIs (`androidx.compose.ui.test.accessibility`); see the Compose accessibility testing page for enabling ATF checks in a rule (verify exact call for your version).

## Decision rules
- Find by semantics a user would perceive (text, content description, role) for behaviour tests; use `testTag` where text is dynamic or localized.
- Keep tags in a shared `object Tags` used by both app and tests; reviewers should reject tests that invent tags not in the app.
- Component-level tests (setContent) for states and edge cases; few full-activity tests for navigation.
- Run Compose UI tests on the JVM with Robolectric for speed where the screen has no device dependency; keep a smaller set instrumented.

## Pitfalls
- "Expected exactly 1 node but found 2": merged trees or a lazy list showing the same text twice; narrow with `and hasParent(...)` or `onAllNodes(...)[0]`.
- `assertIsDisplayed` fails for items not yet composed in a `LazyColumn`; scroll first with `performScrollToNode`.
- Infinite animations block idleness; use `mainClock.autoAdvance = false` or disable in tests.
- Tests that rely on v1's eager dispatcher break on v2; add explicit `waitForIdle()`.
- Missing `ui-test-manifest` gives "No activity found" for `createComposeRule()`.

## Versions and currency
| Artifact | State | Checked |
|---|---|---|
| Compose BOM | check https://developer.android.com/develop/ui/compose/bom/bom-mapping | 2026-12-10 (verify) |
| v2 test APIs | ui-test 1.11.0-alpha03+; ComposeUiTestConfig needs 1.13.0-alpha01+ | 2026-12-10 |

## Sources
- Testing Compose: https://developer.android.com/develop/ui/compose/testing
- v2 migration: https://developer.android.com/develop/ui/compose/testing/migrate-v2
- Accessibility testing: https://developer.android.com/develop/ui/compose/accessibility/testing
