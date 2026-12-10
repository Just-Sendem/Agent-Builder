---
name: android-ui-test-authoring
description: Use when asked to write or fix an Android UI test (Espresso, Jetpack Compose, UI Automator) for a screen, flow or bug, in Kotlin.
---

# Write an Android UI test

## Inputs
- The behaviour to cover (story, bug, or screen) and the module/package of the app.
- Whether the screen is Views, Compose, or mixed. Check with `grep -r "@Composable" <feature dir>` or the layout files.

## Procedure
1. Read the screen's code: IDs / `testTag`s, ViewModel, what async work it starts, what it injects.
2. Pick the driver: Views → Espresso; Compose → Compose test rule; system UI or other apps → UI Automator inside the same test. (`kb/02-espresso.md`, `kb/03-compose-testing.md`, `kb/04-ui-automator.md`)
3. Make it hermetic: fake the network (MockWebServer or a Hilt `@TestInstallIn` fake) and seed data with builders (`kb/06-test-architecture.md`).
4. Explore the live screen if a device is available: mobile-mcp `mobile_launch_app`, `mobile_list_elements_on_screen`, `mobile_take_screenshot`. Note missing IDs/tags and add them to the app (debug-safe) rather than matching on text.
5. Write the test through the existing robots/screens. If none exist, add a robot for this screen. Name: `condition_expectedResult` or Given/When/Then.
6. Synchronize properly: idling resources, `waitUntil…` for Compose, `Until` for UI Automator. No `Thread.sleep`.
7. Run it: `atk gradle test --class <fqcn>#<method>` (MCP `gradle_test`), or managed device with `--kind managed --managed-device <name>`.
8. Run it 10 times to check stability before calling it done: shell loop from `kb/13-languages-and-scripting.md` or Test Lab with repeated devices.
9. Make it fail on purpose once (break the assertion or the app logic) to prove it can catch the bug.

## Tools
- MCP: `android-test-kit.gradle_test`, `results_summarize`, `logcat_triage`; `mobile-mcp.*` for exploration.
- CLI: `./gradlew connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.class=…`

## Definition of done
- Test passes 10/10 locally or on CI emulator, fails when the behaviour breaks, uses robots and stable selectors, and needs no network.

## Pitfalls
- Text matchers that break on localization; `assertIsDisplayed` on not-yet-composed lazy items; missing `closeSoftKeyboard()`; animations left on.
