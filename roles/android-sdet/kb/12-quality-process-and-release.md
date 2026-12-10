# Quality process, release validation and leadership

_Last verified: 2026-12-10. Covers JD items: test plans from requirements (Okta, Devtech, Solvd), QA methodology for mobile releases (Otter), Google Play release workflows (Keeper), release testing leadership (Okta), quality metrics, Agile/Scrum, mentoring and code review (Okta, Uber, Otter), exploratory testing (Solvd), AI-assisted testing (Keeper), tool evaluation._

## What it is and when the role uses it
Senior SDET postings are as much about process as code: planning what to test from requirements, running the release, reporting quality, reviewing others' tests and choosing tools.

## Key concepts
- **Test plan** (per feature): scope, risks, test ideas by level, data/accounts, devices, entry/exit criteria, owners. Written from PRD and designs before code lands.
- **Test case** (for manual/exploratory or Xray): id, title, preconditions, steps, expected, priority, automation status.
- **Exploratory testing**: time-boxed charters ("Explore checkout with flaky network to find payment-state bugs"), notes, bugs, follow-up automation candidates.
- **Release trains**: weekly or biweekly cut → regression → staged rollout. **Play tracks**: internal → closed (alpha) → open (beta) → production with **staged rollout %**, halt on crash spike. **Pre-launch report** (Play Console) runs your build on Test Lab devices automatically. **Android vitals**: crash rate and ANR rate thresholds that affect store visibility.
- **AAB vs APK**: Play ships App Bundles; test the APKs Play would generate with `bundletool`.
- **Quality metrics**: escaped defects, crash-free users/sessions, ANR rate, automated coverage of critical journeys, suite duration, flake ratio, mean time to triage.
- **Code review for tests**: readability (intent in names), no sleeps, selectors in robots, hermetic data, assertions present and specific, test proves what the title claims.
- **AI-assisted testing** (Keeper asks for it): generating test scaffolds from specs, exploring the app with an MCP (mobile-mcp, appium-mcp) to find locators, summarizing logs, first-pass root cause. Human review of generated assertions is mandatory.

## Procedures and commands
Test the APKs Play would serve:
```bash
bundletool build-apks --bundle app-release.aab --output app.apks --connected-device \
  --ks release.keystore --ks-key-alias upload --ks-pass pass:$KS_PASS
bundletool install-apks --apks app.apks
```
Release checklist (adapt per team):
1. Release branch cut; version code bumped; changelog drafted.
2. Automated regression green on the release matrix (farm); flaky failures re-run and explained.
3. Manual/exploratory pass on new features and risky areas; upgrade test from the previous production version (data migration).
4. Pre-launch report reviewed: crashes, accessibility and security warnings.
5. Internal track → dogfood 24 h → production staged rollout 1% → 10% → 50% → 100%, watching vitals and Crashlytics between steps.
6. Sign-off note in Confluence: what was tested, known issues, risk call.

Feature test plan template:
```
Feature / PRD link / owner / target release
Risks (ranked) → test ideas → level (unit/integration/UI/E2E/manual) → automated? 
Devices & OS / locales / accessibility / performance budget
Data & accounts / feature flags
Entry criteria / exit criteria / open questions
```
Tool evaluation (both Keeper and Otter ask for it): define the problem and must-haves, try 2 to 3 options on one real flow, measure (time to write, run time, flake rate, CI fit, cost, maintenance, community), write a one-page recommendation.

Mentoring: pair on the first test, review with the checklist above, keep a `TESTING.md` with conventions and examples, run a monthly flaky-test fix session.

## Decision rules
- Automate what is repeated every release and stable in behaviour; keep exploratory testing for new and risky areas.
- Upgrade path testing (old version → new version with existing data) is mandatory for apps with local storage or auth tokens.
- Halt a staged rollout on any new top-crash in the release, not only on threshold breach.

## Pitfalls
- Testing only debug builds: R8/minification breaks reflection-based code in release. Run a smoke suite on a release-like build (minified, non-debuggable) before rollout.
- Test plans written after implementation become checklists of what was built, not of what could break.

## Sources
- Play Console release tracks and staged rollouts: https://support.google.com/googleplay/android-developer/answer/9859348
- Pre-launch reports: https://support.google.com/googleplay/android-developer/answer/9842757
- Android vitals: https://developer.android.com/topic/performance/vitals
- bundletool: https://developer.android.com/tools/bundletool
