# Appium (black-box and cross-platform E2E)

_Last verified: 2026-12-10. Covers JD items: Appium (6 of 9), Selenium, XCUITest awareness (Uber), Kakao/Kaspresso alternatives._

## What it is and when the role uses it
Appium is a WebDriver server that drives real apps from outside, in any language (Java/Kotlin, Python, JS). It suits release-build E2E suites, shared iOS+Android suites (Uber, Solvd) and device-farm runs. It is slower and less synchronized than Espresso, so keep Appium suites thin and focused on journeys.

## Key concepts
- **Server + drivers**: Appium 3 (Aug 2025) is the current major; drivers are installed separately: `appium driver install uiautomator2` (Android), `espresso` (Android, in-process), `xcuitest` (iOS).
- **Capabilities** (W3C, vendor prefix `appium:`): `platformName`, `appium:automationName` (`UiAutomator2`), `appium:app` or `appium:appPackage` + `appium:appActivity`, `appium:udid`, `appium:noReset`, `appium:autoGrantPermissions`, `appium:newCommandTimeout`.
- **Locators** (best first): accessibility id (content-desc / Compose contentDescription), id (resource-id), `-android uiautomator` (`new UiSelector().text("Allow")`), class; XPath last (slow, brittle).
- **Mobile commands**: `driver.executeScript("mobile: shell", ...)` (needs server `--allow-insecure adb_shell`), `mobile: deepLink`, `mobile: startActivity`, `mobile: swipeGesture`, `mobile: scrollGesture`.
- **Appium Inspector**: desktop app to inspect the tree and record locators (Appium Desktop is retired).

## Procedures and commands
```bash
npm i -g appium                     # Appium 3 needs a current Node LTS (20.19+ / 22.12+ / 24+; verify)
appium driver install uiautomator2
appium driver doctor uiautomator2   # checks ANDROID_HOME, JAVA_HOME, adb
appium --address 127.0.0.1 --port 4723
```
Kotlin/Java client (java-client 9.x):
```kotlin
val opts = UiAutomator2Options()
  .setApp("/abs/path/app-release.apk")
  .setAutoGrantPermissions(true)
  .setNewCommandTimeout(Duration.ofSeconds(120))
val driver = AndroidDriver(URL("http://127.0.0.1:4723"), opts)
driver.findElement(AppiumBy.accessibilityId("login")).click()
WebDriverWait(driver, Duration.ofSeconds(10))
  .until(ExpectedConditions.visibilityOfElementLocated(AppiumBy.id("com.example.app:id/home")))
driver.quit()
```
Python client:
```python
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy
opts = UiAutomator2Options().load_capabilities({"app": "/abs/app.apk", "autoGrantPermissions": True})
d = webdriver.Remote("http://127.0.0.1:4723", options=opts)
d.find_element(AppiumBy.ACCESSIBILITY_ID, "login").click()
```
Agent use: the official `appium-mcp` server (`npx -y appium-mcp@latest`) lets the agent explore the app, find elements and generate locators before writing code.
Device farms: point `Remote` at the vendor hub (BrowserStack `https://hub.browserstack.com/wd/hub`, Sauce `https://ondemand.<region>.saucelabs.com/wd/hub`) with their `bstack:options` / `sauce:options` capabilities.

## Decision rules
- Same app, in-repo tests, need speed → Espresso/Compose. Black-box release build, multi-app, or shared iOS/Android journeys → Appium.
- Use explicit waits (`WebDriverWait`), never implicit-wait plus sleep.
- One driver session per test class at most; reset state with `mobile: clearApp` or `noReset=false` rather than UI steps.
- Page-object or screen-object pattern with platform-specific locator maps for cross-platform suites.

## Pitfalls
- UiAutomator2 server APKs get stuck after crashes: `adb uninstall io.appium.uiautomator2.server io.appium.uiautomator2.server.test`.
- Compose elements invisible to Appium without `testTagsAsResourceId` or content descriptions.
- Appium 2 → 3 removed deprecated endpoints and old protocol fallbacks; old client libraries may break. Upgrade clients with the server.
- XPath on deep trees takes seconds per call; it is a common cause of "slow and flaky".

## Versions and currency
| Component | State | Checked |
|---|---|---|
| Appium server | 3.x (3.0 released 2025-08-07) | 2026-12-10 |
| uiautomator2 driver | 6.x for Appium 3 (5.x for Appium 2) | 2026-12-10 (verify) |
| appium-mcp | npm `appium-mcp`, official appium org | 2026-12-10 |

## Sources
- Appium 3 announcement: https://appium.io/docs/en/3.0/blog/2025/08/07/-appium-3/
- Migrating 2 → 3: https://appium.io/docs/en/3.0/guides/migrating-2-to-3/
- appium-mcp: https://github.com/appium/appium-mcp
