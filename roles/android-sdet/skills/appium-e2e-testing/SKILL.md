---
name: appium-e2e-testing
description: Use when writing or debugging Appium end-to-end tests for Android (or shared Android/iOS journeys), or running them on a device farm.
---

# Write an Appium E2E test

## Inputs
- Release-like APK, the journey to cover, the client language the suite uses (Kotlin/Java, Python, JS).

## Procedure
1. Start Appium 3 with the UiAutomator2 driver (`kb/05-appium.md`); `appium driver doctor uiautomator2` if anything fails.
2. Explore with `appium-mcp`: `select_device`, `appium_session_management` (create), `appium_get_page_source`, `generate_locators`. Prefer accessibility id and resource-id; record missing ones as app testability tickets.
3. Write the test with screen objects per platform locator map; explicit waits only.
4. Reset state via capabilities or `mobile: clearApp`, not UI steps.
5. Run locally, then on the farm (BrowserStack / Sauce hub URL and vendor options; ask before billed runs).
6. Stabilize: 10 repeats; replace XPath; add waits on the right conditions.

## Tools
- MCP: `appium-mcp.*`, `mobile-mcp.*`, `browserstack.*`, `sauce-rdc.*`.

## Definition of done
- Journey test green 10/10 locally and once on the farm, with stable locators and no sleeps.

## Pitfalls
- XPath-heavy locators; Compose elements without tags; stale UiAutomator2 server APKs; implicit waits mixed with explicit waits.
