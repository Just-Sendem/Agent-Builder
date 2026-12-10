---
name: android-ci-test-pipeline
description: Use when setting up, speeding up or fixing Android test stages in CI (GitHub Actions, Bitrise, CircleCI, Jenkins, GitLab CI, Buildkite), including emulators, sharding and quality gates.
---

# Build or improve the Android test pipeline

## Inputs
- CI system in use and current config file; time budget for PR checks; available device options (KVM runners, Test Lab, BrowserStack).

## Procedure
1. Read the current pipeline and the last 20 runs' durations and failures (CI MCP or `gh api`).
2. Define tiers (`kb/08-gradle-and-ci.md`): PR (unit + lint + smoke UI, ≤ 15 min), merge (wider UI suite), nightly (full matrix on farm), release.
3. Add or fix the emulator step: GitHub Actions → KVM enable + `reactivecircus/android-emulator-runner@v2` with `disable-animations: true`; or Gradle Managed Devices with ATD images; or offload to Test Lab (`atk ftl run`) / Bitrise `virtual-device-testing-for-android`.
4. Shard when the UI stage exceeds budget: CI matrix with `numShards`/`shardIndex`, or GMD `numManagedDeviceShards`, or Test Lab `--num-uniform-shards`.
5. Always upload JUnit XML, HTML reports, logcat and screenshots as artifacts (`if: always()`).
6. Add the flake loop: a step that runs `atk results record` with the commit SHA into a persisted history (artifact or cache), and a scheduled job that runs `atk results flaky`.
7. Make required checks match the PR tier only; exclude `@FlakyTest` from gating.
8. Open the change as a PR in the app repo (only when asked); verify with one green run and report before/after durations.

## Tools
- MCP: `github.*` (Actions), Bitrise / CircleCI connectors, Jenkins plugin, `android-test-kit.ftl_run`, `results_*`.

## Definition of done
- PR tier within budget, artifacts uploaded, flake history recorded, docs updated in `TESTING.md`.

## Pitfalls
- No `/dev/kvm`; `connectedAndroidTest` with several devices attached runs every test on each; HTML-only reports.
