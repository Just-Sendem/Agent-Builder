---
name: jd-to-agent
description: Turn a job description (or several postings for one role) into a specialist-agent bundle - knowledge base, tool inventory, tool-to-MCP map with new MCPs built where none exist, role skills, and a bootstrap a fresh session can load.
---

# Job description → specialist agent bundle

Input: one or more job descriptions for one role (pasted text, a file, a doc link or URLs).
Output: a folder `roles/<role-slug>/` in the Agent-Builder repo (one folder per agent; see Phase 8)
that turns a fresh Claude session into that specialist:

```
roles/<role-slug>/
  README.md            how to load the bundle; what it covers; known gaps
  CLAUDE.md            role persona, operating rules, where things are (the session reads this first)
  role-profile.md      normalized JD: responsibilities, required/preferred skills, tools, frequency table
  kb/                  knowledge base, one file per capability area, plus 00-index.md
  tools/tool-map.md    every tool the role touches → MCP / CLI / library decision
  .mcp.json            ready-to-use MCP config for the chosen servers
  setup.sh             installs CLIs and local MCPs, checks prerequisites
  skills/<name>/SKILL.md   the role's recurring procedures
  mcp/<tool-kit>/      any MCP or CLI you had to build (code, tests, TEST.md, SKILL.md)
  acceptance.md        sample tasks from the JD, each traced to skill + KB + tool; gaps
```

Templates for each file are in `templates/` next to this file when installed from the bundle; if they are missing, the outlines in each phase below are enough. A finished example is `roles/android-sdet/` in the jd-to-agent bundle.

Work in the order below. Post a short checklist of the phases first; the run takes a while.

## Phase 1: Normalize the job description → `role-profile.md`

1. Collect the text. With one posting, also search for 3 to 8 more postings for the same title and
   seniority (job boards, company career pages). One posting overfits to one company.
2. For each posting extract: title, company, level, responsibilities, required, preferred, and
   every named tool, language, platform, standard or process.
3. Build a frequency table: item → how many postings → which. Tier each item:
   - **Core**: in at least half the postings, or required in the single target posting
   - **Supporting**: in 2+ postings or required somewhere
   - **Edge**: one posting, preferred only
4. Group items into **capability areas** (6 to 14). An area is a body of knowledge that a person
   would study as one thing (e.g. "UI test authoring", "CI/CD and execution"), not a single tool.
5. List the **recurring duties**: verbs the role performs every week (write tests, triage failures,
   plan a release). These become skills in Phase 6.

Stop and ask the person only if postings disagree on what the role is (e.g. half are manual QA,
half are framework engineers). Otherwise pick the majority reading and say so in README.md.

## Phase 2: Knowledge base → `kb/`

One file per capability area, Core areas first and deepest. Each file follows
`templates/kb-file.md`:

- **What it is and when the role uses it** (3 to 5 lines)
- **Key concepts**, as terse definitions a practitioner would use
- **Procedures and commands**: real, copy-pasteable snippets and commands
- **Decision rules**: "if X, prefer Y because Z"
- **Pitfalls** seen in practice
- **Versions and currency**: current stable versions with the date you checked
- **Sources**: the pages you used

Rules:
- Research every version number, API name, CLI flag and endpoint with web search or official docs
  before writing it. Training data goes stale; library APIs get renamed. Mark anything you could
  not verify with `(verify)`.
- Prefer official docs, then the tool's repo, then well-known practitioner writing.
- Write for an agent that will act on it: commands over prose, exact paths, exact flags.
- Keep each file under ~12 KB; split an area if it grows past that.
- `00-index.md` lists each file with one line on when to read it, and maps capability areas to
  the JD items they cover, so coverage is checkable.

## Phase 3: Tool inventory → first half of `tools/tool-map.md`

List every tool, system and service the role touches: named ones from the JD plus the ones the
duties imply (a role that "triages crashes" uses logcat even if no posting says so). Classify each:

| Class | Meaning | Usually needs |
|---|---|---|
| Library / framework | Used by writing code (Espresso, pytest) | KB + skill, no MCP |
| Local CLI | Has a usable CLI (adb, gradle, gcloud) | Bash, or an MCP when the output needs parsing or the action needs guardrails |
| SaaS / API | Hosted service (Jira, BrowserStack) | MCP (official first) |
| GUI-only | Desktop app without CLI (IDE) | CLI equivalent, or build one with CLI-Anything |
| Process / format | A practice or file format (Scrum, JUnit XML) | KB only |

## Phase 4: Map tools to MCP servers → second half of `tools/tool-map.md`, `.mcp.json`

For each tool that needs one, search in this order and stop at the first good fit:

1. **Connectors already available to the person** (`SearchMcpRegistry` / connector directory in
   Claude). If a connector exists, prefer it and offer it with `suggest_connectors` when the
   session has that tool.
2. **Official vendor MCP server**: search "<tool> MCP server official", check the vendor's
   GitHub org and docs.
3. **Registries**: registry.modelcontextprotocol.io, glama.ai/mcp, mcpservers.org, lobehub.com/mcp.
4. **CLI-Hub** (HKUDS/CLI-Anything): `pip install cli-anything-hub && cli-hub search <tool>`
   for an existing agent-native CLI.

Judge each candidate: official vs community, last release and activity, tool coverage of the
role's actual duties, auth model, write/destructive operations, install path. Record the
decision per tool as one of:
- **Use MCP**: name, install command, env vars, which duties it covers
- **Use CLI via Bash**: when the CLI is already agent-friendly (structured output, clear exit codes)
- **Build**: when nothing covers a Core duty, or the only option is unverified and touches
  credentials. Note what exactly is missing.
- **Skip**: Edge items with low value; say why

Write `.mcp.json` with the chosen servers (`templates/mcp.json`). Put secrets in env var
references, never literal values.

## Phase 5: Build missing MCPs → `mcp/<kit>/`

Follow the CLI-Anything method (github.com/HKUDS/CLI-Anything, HARNESS.md):
1. **Analyze** what the underlying tool exposes: CLI flags, REST API, file formats, exit codes.
2. **Design** command groups around the role's duties, not around the tool's API.
3. **Implement** a Click CLI first: human output by default, `--json` for agents, non-zero exit
   on failure, `--dry-run` (or `--yes` to act) on anything billed, destructive or outward-facing.
4. **Plan and write tests**: unit tests on synthetic data, fake binaries on PATH or mocked HTTP
   for external calls, CLI tests via the Click runner. Record plan and results in `TEST.md`.
5. **Wrap as MCP**: a thin server over the same core functions (Python MCP SDK; support both
   `mcp.server.mcpserver.MCPServer` in SDK 2.x and `FastMCP` in 1.x). Billed or outward-facing
   tools take `confirm: bool = False` and return the command/request when not confirmed.
6. **Document**: README (gap it fills, install, command↔tool table), `SKILL.md` for discovery.
7. **Verify** over stdio with an MCP client: list tools and call one.

When the tool is GUI software with source code available, the CLI-Anything Claude Code plugin can
generate the harness: `/plugin marketplace add HKUDS/CLI-Anything`, `/plugin install cli-anything`,
then `/cli-anything <path-or-repo>`. Review its output like your own code.

Group related gaps into one kit per role, rather than one server per command.

## Phase 6: Role skills → `skills/`

One skill per recurring duty from Phase 1 (typically 6 to 12). Each `SKILL.md` follows
`templates/role-skill.md`:
- frontmatter `name` (kebab-case, no "claude"/"anthropic") and a one-sentence `description` that says
  *when* to use it, in the words a person would use when asking
- **Inputs**, a numbered **procedure**, **tools** (MCP tool names / CLI commands), **KB files** to
  read, **definition of done**, and **pitfalls**
- Procedures must be executable by an agent with the bundle's tools. If a step needs a person
  (approve a release, access a device lab), say so.

Also write a skill for the role's quality bar if the JD implies one (e.g. code review checklist).

## Phase 7: Bootstrap and acceptance

1. `CLAUDE.md` (`templates/CLAUDE.md`): who the agent is, the role's priorities in order, operating
   rules (ask before billed or outward-facing actions, cite KB, verify versions), where the KB,
   skills and tools are, and how to start (`setup.sh`, then load skills).
2. `setup.sh`: idempotent; checks prerequisites, installs local MCPs/CLIs, prints what is missing.
3. `acceptance.md`: take 8 to 15 concrete tasks straight from the responsibilities. For each, name
   the skill, KB file(s) and tool(s) that cover it. Every Core item from Phase 1 must appear at
   least once. List anything uncovered under **Gaps** with a proposed fix.
4. `README.md`: what the bundle is, how to load it into a fresh session (copy skills to
   `~/.claude/skills/` or the project's `.claude/skills/`, merge `.mcp.json`, run `setup.sh`,
   open the session in the folder so `CLAUDE.md` loads), defaults chosen, gaps.

## Phase 8: Deliver

- Every agent lives in its own folder in the Agent-Builder repo (Just-Sendem/Agent-Builder):
  `roles/<role-slug>/`, one folder per agent, all of its files inside it. Never put a bundle
  anywhere else, and never mix two agents in one folder. If a role is rebuilt, update its
  existing folder rather than creating a second one.
- If the agent has a name (e.g. "Magellan"), put it in the bundle's `CLAUDE.md` and README title;
  the folder keeps the role slug.
- Add the new folder to the "roles" list in the repo's root `README.md`.
- Commit on a new branch per agent (`add-<role-slug>`). Remove build artifacts (`*.egg-info`,
  `__pycache__`, venvs) first.
- In Claude, offer the most useful skills (this meta-skill plus 1 or 2 role skills) through
  `propose_skills`; the rest are installed from the bundle.
- Report: bundle location, counts (KB files, tools mapped, MCPs reused vs built, skills), tests
  run and their result, defaults you chose, and gaps.

## Quality checks before delivering
- Every Core item in `role-profile.md` appears in `kb/00-index.md`, `tools/tool-map.md` and
  `acceptance.md`.
- No unverified version numbers without `(verify)`.
- Built MCPs have passing tests and were exercised over stdio.
- Nothing in the bundle contains secrets or personal data.
