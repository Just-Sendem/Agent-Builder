# TEST.md

## Plan
- Unit, synthetic data: JUnit parsing (AGP device property, skipped, malformed XML), globbing,
  run history JSONL, flaky/broken/stable classification, retries within one run,
  quarantine threshold, logcat event extraction and package focus, Gradle command
  construction (connected, unit, managed, sharding, annotations), Test Lab command
  construction (instrumentation vs robo), Xray URL building and auth flow (HTTP mocked).
- Subprocess / fake binaries: fake `gcloud` on PATH for `models list` parsing and the
  exit-code-10 failure path with console link extraction.
- CLI: Click runner for `--json` output, exit codes, dry-run defaults on billed actions.
- MCP: server imports and registers every tool; stdio round trip checked manually with
  the MCP client (`results_flaky` call returned the expected flaky test).

## Not covered here (needs a real SDK, device or account)
- `emu create/boot` against a real Android SDK, `gradle test` against a real project,
  a real billed Test Lab matrix, a real Xray tenant. Run these once on a workstation:
  `atk emu create t34 && atk emu boot t34 && atk gradle test --class <a test>`.

## Results (2026-12-10, Python 3.13, mcp 2.3.0, click 8)
24 passed in 0.67s.
