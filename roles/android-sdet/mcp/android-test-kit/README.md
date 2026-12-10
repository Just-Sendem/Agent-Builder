# android-test-kit (`atk` CLI + `atk-mcp` server)

Built because no existing MCP covered these Android SDET jobs (checked 2026-12-10):

| Gap | Why existing MCPs miss it |
|---|---|
| Firebase Test Lab runs | The Firebase MCP (`firebase-tools mcp`) has Crashlytics, Remote Config etc. but no Test Lab tools |
| JUnit XML summary, run history, flaky vs broken classification, quarantine list | Gradle MCP returns one run's results; nothing tracks flakiness across runs |
| Logcat triage (crash, ANR, native, runner failure) from a saved file | mobile-mcp reads live device logs but does not classify them |
| Emulator lifecycle (create AVD, headless boot, wait, disable animations) | mobile-mcp / appium-mcp drive an already-running device |
| Xray result import | Only an unverified community server exists |

Design follows the CLI-Anything method (HKUDS/CLI-Anything): CLI first with Click,
human output by default and `--json` for agents, non-zero exit on failure,
tests with synthetic data plus subprocess tests, then a thin MCP layer over the
same core functions, and a `SKILL.md` so agents can discover it.

## Install

```bash
pip install -e .            # or: pipx install .
atk --help
atk-mcp                     # stdio MCP server (SDK 2.x MCPServer or 1.x FastMCP)
```

Claude Code: `claude mcp add android-test-kit -- atk-mcp`

## Commands

| CLI | MCP tool | Notes |
|---|---|---|
| `atk results summarize PATHS…` | `results_summarize` | files, dirs (recursive), globs |
| `atk results record PATHS… --history h.jsonl` | `results_record` | one line per test per run |
| `atk results flaky --history h.jsonl [--threshold 0.02]` | `results_flaky` | flaky / broken / stable + quarantine |
| `atk logcat triage FILE [--package p]` | `logcat_triage` | |
| `atk emu list / create / boot / prepare` | `emulator_*`, `device_prepare_for_tests` | needs ANDROID_HOME |
| `atk gradle test --kind connected --class …` | `gradle_test` | runs, then summarizes XML |
| `atk ftl models`, `atk ftl run … [--yes]` | `ftl_models`, `ftl_run(confirm)` | billed: dry-run unless `--yes`/`confirm` |
| `atk xray import-junit FILE --project KEY [--yes]` | `xray_import_junit(confirm)` | writes to Jira: dry-run unless confirmed |

Environment: `ANDROID_HOME`; `gcloud` authenticated for Test Lab;
`XRAY_CLIENT_ID`/`XRAY_CLIENT_SECRET` (Cloud) or `XRAY_SERVER_URL`/`JIRA_PAT` (Server/DC).

## Tests

`pip install -e '.[test]' && pytest -q` (24 tests; see TEST.md).
