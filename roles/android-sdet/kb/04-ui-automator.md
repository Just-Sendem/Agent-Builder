# UI Automator (system-level and cross-app UI tests)

_Last verified: 2026-12-10. Covers JD items: UI Automator (7 of 9 postings), system dialogs, cross-app flows, notifications._

## What it is and when the role uses it
UI Automator drives the whole device through the accessibility layer: system permission dialogs, notifications, settings, the launcher, other apps, and your app as a black box. It works with both Views and Compose (with `testTagsAsResourceId`). It is also the engine under Appium's UiAutomator2 driver and under Macrobenchmark interactions.

## Key concepts
- **UiDevice**: entry point; `UiDevice.getInstance(InstrumentationRegistry.getInstrumentation())`. Press home/back, open notifications, rotate, take screenshots, run shell commands (`executeShellCommand`).
- **BySelector / UiObject2**: `device.findObject(By.res(pkg, "login"))`, `By.text("Allow")`, `By.desc(...)`, `By.clazz(...)`; `UiObject2.click()`, `.text`, `.scroll()`, `.fling()`.
- **Until / wait**: `device.wait(Until.hasObject(By.text("Welcome")), 5_000)`; `obj.wait(Until.enabled(true), 2_000)`.
- **UiAutomator 2.4 API** (stable 2.4.1, Nov 2026): a Kotlin `uiAutomator { }` test scope with `onElement { predicate }`, `onElements`, `onElementOrNull` (built-in wait, default 10 s), `startApp(...)`, `waitForStable`, `waitForAppToBeVisible`, multi-window access and built-in screenshots. Use it for new tests; check the guide for exact predicate syntax.

## Procedures and commands
```kotlin
androidTestImplementation("androidx.test.uiautomator:uiautomator:2.4.1")
```
Classic API (works on all 2.x):
```kotlin
val device = UiDevice.getInstance(InstrumentationRegistry.getInstrumentation())

@Test fun grantsCameraFromSystemDialog() {
  // app shows the permission request
  onView(withId(R.id.scan)).perform(click())
  val allow = device.wait(Until.findObject(By.res("com.android.permissioncontroller",
      "permission_allow_foreground_only_button")), 5_000)
  allow?.click() ?: error("permission dialog not shown")
  onView(withId(R.id.camera_preview)).check(matches(isDisplayed()))
}

@Test fun notificationOpensDetail() {
  device.openNotification()
  device.wait(Until.hasObject(By.text("Your order shipped")), 10_000)
  device.findObject(By.text("Your order shipped")).click()
  device.wait(Until.hasObject(By.pkg("com.example.app").depth(0)), 5_000)
}
```
2.4 style (sketch; confirm names against the guide):
```kotlin
@Test fun smoke() = uiAutomator {
  startApp("com.example.app")
  onElement { viewIdResourceName == "login" }.click()
  onElement { textAsString() == "Welcome" }
}
```
Inspect the tree: `adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml`; or Appium Inspector / Android Studio Layout Inspector.

## Decision rules
- In-app assertions → Espresso/Compose (faster, synchronized). Reach for UI Automator only for steps outside the app process, or for black-box tests of a release build.
- Selectors: resource ID (`By.res`) > content description > text. Permission dialog IDs differ across API levels and OEMs; match by text as a fallback and keep the mapping in one helper.
- Always wait with `Until`, never sleep.
- For Compose apps, enable `testTagsAsResourceId` in debug builds so `By.res(tag)` works.

## Pitfalls
- UI Automator is not synchronized with your app; flakiness comes from missing waits.
- Permission dialog package moved over time (`com.android.packageinstaller` → `com.google.android.permissioncontroller` / `com.android.permissioncontroller`).
- Coordinates and swipe distances differ across screen sizes; use `UiObject2.scroll/fling` instead of raw coordinates.
- `executeShellCommand` runs as shell user, not root; some settings need `adb root` on userdebug/emulator only.

## Versions and currency
| Artifact | Stable | Checked |
|---|---|---|
| uiautomator | 2.4.1 (2026-11-04) | 2026-12-10 |

## Sources
- Release notes: https://developer.android.com/jetpack/androidx/releases/test-uiautomator
- Guide: https://developer.android.com/training/testing/other-components/ui-automator
