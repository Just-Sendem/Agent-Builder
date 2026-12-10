---
name: android-flaky-test-triage
description: Use when Android tests fail intermittently, when asked for a flaky test report, or when deciding what to quarantine, retry or fix.
---

# Find, quarantine and fix flaky Android tests

## Inputs
- Results from several runs: CI artifacts (JUnit XML per run) or an existing `.atk/history.jsonl`.

## Procedure
1. Build history if missing: download the last N CI runs' JUnit XML (GitHub MCP / Bitrise / CircleCI tools or `gh run download`), then `results_record` each with its commit SHA as run id.
2. `results_flaky` with `last_runs=50`, `quarantine_threshold=0.02`. Separate **flaky** (mixed) from **broken** (always failing: route as regressions, not flakes).
3. For each top flaky test, collect failure messages across runs (`results_summarize` on failing runs) and group by message. Different messages usually mean different causes.
4. Reproduce: run the single test 20 to 30 times (`kb/10-flakiness-and-reliability.md`). Capture logcat on failure and run `logcat_triage`.
5. Classify with the symptom table in `kb/10-…` (sync, shared state, animations, network, time, device, infra) and fix at the source. App-side race conditions are bugs: file them.
6. If not fixable now: add `@FlakyTest(bugId=…, detail=…)`, make sure gating runs exclude `notAnnotation=androidx.test.filters.FlakyTest`, and a non-blocking job still runs it. File a ticket with owner and due date (Atlassian MCP; ask before creating).
7. Verify the fix with 30 green repeats, then remove the annotation.
8. Report: suite flake ratio, top flaky tests with fail rates, broken tests, actions taken, quarantine size/age.

## Tools
- MCP: `android-test-kit.results_record`, `results_flaky`, `results_summarize`, `logcat_triage`, `gradle_test`, `ftl_run` (repeat runs; ask first, billed); `atlassian.*` for tickets.

## Definition of done
- Every flaky test above threshold is fixed or quarantined with an owner; the report is posted.

## Pitfalls
- Counting infra failures (device offline, Test Lab exit 20) as flakes; retrying until green without recording it; deleting tests that expose real app races.
