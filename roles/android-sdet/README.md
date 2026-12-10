# Android SDET agent bundle

Produced by the `jd-to-agent` meta-skill from 9 real Android SDET postings (2026-12-10).
Hand this folder to a fresh Claude Code session and it works as a senior Android SDET.

## What's inside
| Part | Count | Where |
|---|---|---|
| Role profile (frequency table, tiers, duties) | 1 | `role-profile.md` |
| Knowledge base | 13 files + index | `kb/` |
| Tool map (tool → MCP / CLI / library decision) | 20 tools mapped | `tools/tool-map.md` |
| MCP config | 7 servers + 2 optional | `.mcp.json`, `.mcp.optional.json` |
| Built MCP + CLI (gaps no existing server covers) | 1 kit, 13 tools, 24 tests | `mcp/android-test-kit/` |
| Role skills | 11 | `skills/` |
| Persona and rules | 1 | `CLAUDE.md` |
| Acceptance trace and gaps | 18 tasks | `acceptance.md` |

## Load it into a session
```bash
# from the Android project you want the agent to work in
/path/to/roles/android-sdet/setup.sh "$PWD"
claude            # CLAUDE.md, skills and .mcp.json are picked up; run /mcp to sign in to remote servers
```
`setup.sh` checks prerequisites (JDK, Android SDK, adb, Node, gcloud, Appium, KVM), installs
`android-test-kit`, copies skills to `.claude/skills/`, the KB to `.sdet/`, and writes `.mcp.json`
and `CLAUDE.md` if they don't exist. For GitHub, set `GITHUB_PAT` or replace the entry with the GitHub
connector / `gh` CLI. In Claude (web/desktop), BrowserStack, Atlassian, Bitrise and CircleCI are also
available as connectors.

## Defaults chosen
- Role reading: framework-owning automation engineer (majority of postings), not manual QA.
- Device interaction: mobile-mcp over community ADB servers (wider adoption, Android + iOS).
- Test Lab, flake tracking, logcat triage, emulator lifecycle and Xray import: built (`atk`), because
  no official MCP covers them. Billed or outward-facing actions are dry-run unless confirmed.
- Xray: built a small import tool instead of enabling the unverified community server.
- Gradle: `atk gradle test` + plain `./gradlew`; the community Gradle MCP is listed but not enabled.

## Known gaps
See `acceptance.md`: API-testing skill, iOS/XCUITest, performance/accessibility skills, and a
real-device run of the built kit.
