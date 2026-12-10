---
name: android-test-code-review
description: Use when reviewing a pull request that adds or changes Android tests or test infrastructure, or when mentoring someone on test code quality.
---

# Review Android test code

## Procedure
1. Read the PR (GitHub MCP / `gh api`): which behaviours it claims to test.
2. Check each test against the list below; comment with the fix, not only the problem.
3. Run the changed tests 10 times if they are UI tests (`gradle_test --class …`) and report stability.
4. Summarize: blocking issues, suggestions, what is good (mentoring matters: Okta, Uber, Otter ask for it).

## Checklist
- Name states condition and expected result; one behaviour per test.
- Assertions exist, are specific, and would fail if the feature broke.
- No `Thread.sleep`; proper idling/wait APIs.
- Selectors live in robots/screens; IDs or testTags, not display text.
- Hermetic: no real network or shared accounts in PR-tier tests; data via builders.
- No shared mutable state; works with orchestrator `clearPackageData`.
- Correct size/tier annotation; not tagged `@FlakyTest` without a ticket.
- Kotlin: no hard-coded dispatchers; coroutine tests use `runTest`.
- CI impact: added duration acceptable; artifacts still uploaded.

## Tools
- MCP: `github.*`, `android-test-kit.gradle_test`, `results_summarize`.
