---
name: android-release-validation
description: Use when validating an Android release candidate: regression on the release matrix, AAB checks, Play tracks, staged rollout monitoring and sign-off.
---

# Validate an Android release

## Inputs
- Release branch / build (AAB + APKs), changelog, known issues, previous production version.

## Procedure
1. Build the release-like test target (minified, non-debuggable) and the androidTest APK; for AAB, generate device APKs with `bundletool` (`kb/12-quality-process-and-release.md`).
2. Run the regression suite on the release matrix (android-device-farm-runs; ask before billed runs). Re-run flaky failures and explain each.
3. Upgrade test: install previous production version, create data, upgrade, verify data/auth survive.
4. Exploratory charters on new features and risky areas; accessibility and large-font pass.
5. Review the Play pre-launch report and Crashlytics for the beta/internal build (Firebase MCP).
6. Write the sign-off: what was tested, results with links, known issues with severity, risk call. Publish in Confluence/Jira (ask before posting).
7. During staged rollout: watch crash-free rate and new top crashes at each step; recommend halt on a new top crash.

## Tools
- MCP: `android-test-kit.*`, `firebase.crashlytics_*`, `atlassian.*`, farm MCPs; CLI: `bundletool`.

## Definition of done
- Sign-off published with evidence; no untriaged failures; rollout plan with halt criteria.

## Pitfalls
- Testing only debug builds; skipping upgrade tests; signing off with unexplained flaky failures.
