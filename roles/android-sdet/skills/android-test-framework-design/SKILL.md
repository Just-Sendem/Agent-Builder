---
name: android-test-framework-design
description: Use when asked to design, build from scratch, restructure or review the architecture of an Android test automation framework, or a test harness app for an SDK.
---

# Design an Android test framework

## Inputs
- The app/SDK repo, current tests (if any), team size, CI, and the strategy's priorities.

## Procedure
1. Survey: count tests by type and size, find base classes, selectors, sleeps, fixtures, DI setup, flaky history (`results_flaky`), and run time.
2. Decide build vs adopt (`kb/06-test-architecture.md`): Kaspresso/Kakao vs in-house robots; Compose + Espresso + UI Automator mix; Appium only for black-box/cross-platform.
3. Write a short design doc (Confluence via Atlassian MCP, ask before publishing): layers (tests → robots → drivers → infra), module layout, DI overrides (`@TestInstallIn`), network strategy (MockWebServer/fakes), data builders, annotations and CI tiers, naming, selector rules (IDs/testTags), reporting.
4. Build the skeleton: test modules, Hilt test runner, `MainDispatcherRule`, idling resource hooks, robot base helpers, fixtures, orchestrator config, `animationsDisabled`.
5. Migrate 2 to 3 representative tests to prove the design; measure run time and stability (10 repeats).
6. For SDKs: create `:sdk-test-app` that integrates the SDK like a partner, one screen per API surface, and instrumented tests against it.
7. Write `TESTING.md` (conventions, how to add a test, how to run locally/CI) and a review checklist.

## Tools
- MCP: `android-test-kit.gradle_test`, `results_*`; `atlassian.*` for the design doc; `github.*` for PRs.

## Definition of done
- Design doc agreed, skeleton merged, example tests green and stable, TESTING.md present.

## Pitfalls
- Deep base-class hierarchies; selectors outside robots; real backends in PR tests; designing for every platform before one works.
