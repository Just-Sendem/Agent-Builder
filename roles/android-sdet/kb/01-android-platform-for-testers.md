# Android platform knowledge for testers

_Last verified: 2026-12-10. Covers JD items: Android internals, app lifecycle, permissions, background processes, instrumentation, ADB, OS-version and form-factor differences, Keystore/StrongBox/BiometricPrompt (Okta, Keeper, Apple)._

## What it is and when the role uses it
Every Android SDET posting asks for "Android specifics": how apps start, die, get permissions and run in the background. Tests that ignore these pass on a dev phone and fail on CI or on API 35. You use this knowledge when designing scenarios (process death, permission denial, doze), when debugging failures, and when reviewing testability.

## Key concepts
- **Activity lifecycle**: `onCreate → onStart → onResume → onPause → onStop → onDestroy`. Config changes (rotation, dark mode, locale, font scale) destroy and recreate the activity unless handled. `ActivityScenario.recreate()` and `scenario.moveToState(Lifecycle.State.CREATED)` drive these in tests.
- **Process death**: the OS kills a backgrounded process; user returns and the app restores from `SavedStateHandle`/`onSaveInstanceState`. Classic bug source. Reproduce: background the app, `adb shell am kill <pkg>`, reopen from recents. Or Developer options → "Don't keep activities".
- **Instrumentation**: tests run in the app's process via `AndroidJUnitRunner`; `InstrumentationRegistry.getInstrumentation()` gives context and `UiAutomation`. The test APK and app APK are separate packages (`<pkg>.test`).
- **Test Orchestrator**: runs each test in its own `Instrumentation` invocation; with `clearPackageData=true` state is wiped between tests. Slower, but one crash no longer kills the whole run.
- **Runtime permissions** (API 23+): dangerous permissions are granted at runtime. API 30+ one-time permissions and auto-reset; API 33 adds `POST_NOTIFICATIONS` and granular media permissions; API 34 adds partial photo access (`READ_MEDIA_VISUAL_USER_SELECTED`).
- **Background execution**: Doze and App Standby buckets defer work; WorkManager is the standard for deferrable work; foreground services need a declared type on API 34+.
- **Intents and deep links**: explicit vs implicit intents; App Links verification. Test deep links with `adb shell am start -W -a android.intent.action.VIEW -d "<uri>" <pkg>`.
- **Security features**: Android Keystore (keys never leave secure hardware), StrongBox (dedicated secure element, `setIsStrongBoxBacked(true)`, not on every device), TEE, `BiometricPrompt` (class 3 strong vs class 2 weak authenticators), `FLAG_SECURE` blocks screenshots (your screenshot-on-failure will be black).
- **Form factors**: phones, foldables (posture changes, `WindowSizeClass`), tablets, ChromeOS, Wear, TV, Auto. Large-screen layouts break tests that hard-code coordinates.

## Procedures and commands
```bash
adb devices -l                                   # list devices with model and transport id
adb -s emulator-5554 shell getprop ro.build.version.sdk   # API level
adb install -r -g app-debug.apk                  # -g grants all runtime permissions
adb shell pm grant  com.example.app android.permission.CAMERA
adb shell pm revoke com.example.app android.permission.CAMERA
adb shell pm clear  com.example.app              # wipe app data
adb shell am start -W -n com.example.app/.MainActivity     # cold start with timing
adb shell am force-stop com.example.app
adb shell am kill com.example.app                # only kills if backgrounded (process-death test)
adb shell dumpsys deviceidle force-idle          # enter Doze
adb shell dumpsys deviceidle unforce && adb shell dumpsys battery reset
adb shell am set-standby-bucket com.example.app rare
adb shell cmd uimode night yes                   # dark mode
adb shell settings put system font_scale 2.0     # large fonts
adb shell wm size 1080x2400 && adb shell wm density 420   # resize; "wm size reset" to undo
adb shell svc wifi disable; adb shell svc data disable    # offline
adb -e emu finger touch 1                        # emulator fingerprint (enroll one first in Settings)
adb shell am instrument -w -r -e class com.example.app.LoginTest \
  com.example.app.test/androidx.test.runner.AndroidJUnitRunner
adb shell am instrument -w -e debug true ...     # wait for debugger
```
In tests:
```kotlin
@get:Rule val perms = GrantPermissionRule.grant(Manifest.permission.CAMERA)
val scenario = ActivityScenario.launch(MainActivity::class.java)
scenario.recreate()                               // config change
scenario.moveToState(Lifecycle.State.CREATED)     // backgrounded
```
WorkManager: `WorkManagerTestInitHelper.initializeTestWorkManager(context)` then `getTestDriver(context)!!.setAllConstraintsMet(id)`; unit-test workers with `TestListenableWorkerBuilder`.

## Decision rules
- Testing permission dialogs (system UI) → UI Automator, not Espresso. Testing app behaviour *after* a grant → `GrantPermissionRule` or `adb install -g`.
- Restore-from-process-death matters for any screen with user input; add one test per such screen.
- Matrix choice: minSdk, the most-used API in analytics, latest stable API, plus one large screen. Add the newest API preview before each Android release.
- Biometrics: test the app's fallback and error paths on emulators; test real hardware-backed behaviour (StrongBox, class 3) on physical devices or a device farm.

## Pitfalls
- `pm grant` fails for non-dangerous permissions and for permissions not declared in the manifest.
- Tests that pass with animations on a dev phone and time out on CI: always disable the three animation scales (`testOptions { animationsDisabled = true }`).
- `FLAG_SECURE` screens produce black screenshots on failure; disable it in debug builds.
- API 34+ foreground service type crashes appear only on new devices; include the latest API in CI.
- Emulator images without Google Play lack Play Services; use `google_apis` targets for apps that need them.

## Versions and currency
| Item | State | Checked |
|---|---|---|
| Latest stable Android | Android 16 (API 36); check developer.android.com/about/versions for newer | 2026-12-10 (verify) |
| Target SDK requirement for Play | rises yearly; check Play Console policy | (verify) |

## Sources
- Activity lifecycle: https://developer.android.com/guide/components/activities/activity-lifecycle
- Permissions: https://developer.android.com/guide/topics/permissions/overview
- ADB: https://developer.android.com/tools/adb
- Test orchestrator: https://developer.android.com/training/testing/instrumented-tests/androidx-test-libraries/runner
- Keystore: https://developer.android.com/privacy-and-security/keystore
