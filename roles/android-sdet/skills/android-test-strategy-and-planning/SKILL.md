---
name: android-test-strategy-and-planning
description: Use when asked for an Android test strategy, a test plan for a feature from requirements or designs, a device/OS matrix, test cases, or quality metrics.
---

# Write a test strategy or feature test plan

## Inputs
- PRD / Jira epic / designs (Atlassian MCP to read them), architecture notes, analytics on devices/OS if available.

## Procedure
1. Read the requirements and designs; list user-visible behaviours and states (empty, loading, error, offline, permissions denied, process death, rotation, large font, dark mode).
2. Rank risks by impact × likelihood (security/auth and payments first for apps like Okta or Keeper).
3. Map each risk to the cheapest test level that catches it (`kb/07-test-types-and-strategy.md`); mark automated vs exploratory.
4. Device/OS matrix with reasons; non-functional checks (performance budgets, accessibility, network conditions, security cases).
5. Data, accounts, flags and environments.
6. Entry/exit criteria and metrics (`kb/12-quality-process-and-release.md`).
7. Output: strategy or plan doc using the outline in `kb/07-…` or the template in `kb/12-…`; optionally Xray test cases (ask before creating in Jira).

## Tools
- MCP: `atlassian.*` (read PRD, publish plan, create test issues), `android-test-kit.xray_import_junit` later for results.

## Definition of done
- Every requirement maps to at least one test idea, risks are ranked, matrix and exit criteria are explicit, open questions are listed.

## Pitfalls
- Listing what was built instead of what could break; plans with no ranking; ignoring upgrade paths and process death.
