# Schema & Tool Mapping Reference

Distilled schema, field-validation, and tool-mapping reference for Antigravity, Claude Code, Codex and VS Code GitHub Copilot.

Evidence labels describe only the claim stated in each row, not all related behavior. `documentation-verified` does not establish runtime activation. `unverified` means the full mapping lacks recorded verification and must remain under review. The helper validates supported artifact formats, blocks VS Code skill conversion, and only writes VS Code project guidance from a reviewed `always_on` rule; the caller supplies mapping evidence in each decision, and the CLI rejects missing or unverified declarations. The CLI checks declarations rather than independently verifying their truth.

## Artifact & Frontmatter Mapping

| Category | `.agents/` Schema | `.claude/` Schema | Sync Behavior | Evidence |
| --- | --- | --- | --- | --- |
| Agents | `<name>/agent.md` or `<name>.md`; `name`, `description`, `tools`, `version`, `tags`, `mainAgent`, `subagent`, `model` | `<name>/agent.md` or `<name>.md`; `name`, `description`, optional `tools`, `disallowedTools`, `model`, `effort`, `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory`, `background`, `isolation` | Split-ownership: sync `name`, `description`, `11` tool pairs, and body tool tokens; preserve platform-pinned fields per side | `unverified` |
| Rules (`always_on`) | `trigger: always_on`, `description` | No frontmatter | Strip/restore frontmatter cleanly; reject `model_decision` and `manual` | `unverified` |
| Rules (`glob`) | `trigger: glob`, `globs`, `description` | `paths:` YAML list | Bidirectional `globs` <-> `paths` (brace-aware `{a,b}`) | `unverified` |
| Skills | `<name>/SKILL.md` + `scripts/`, `references/`, `examples/`, `resources/` | `<name>/SKILL.md` + bundled folders | 1:1 byte copy excluding `__pycache__/`, `*.pyc`, `*.pyo`, `.pytest_cache/`, `.DS_Store`, `Thumbs.db`, `desktop.ini` | `unverified` |

## Codex and VS Code project mappings

| Artifact | Native representation and conversion | Evidence |
| --- | --- | --- |
| Custom subagent | One TOML file under `.codex/agents/`. Identity comes from `name`; map description and instructions to `description` and `developer_instructions`. Model choices are platform-owned. Check inherited permissions, sandbox and MCP before migration. [OpenAI subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents.md) | `unverified` |
| Project guidance | Propose independently stored, reviewed guidance in `AGENTS.md`. Check the effective directory scope; do not reference another harness to inherit its content. [OpenAI project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md.md) | `unverified` |
| Skills | Project-scoped skills use `.agents/skills/`. Preserve each package's relative resource paths. [OpenAI skills](https://learn.chatgpt.com/docs/build-skills.md) | `unverified` |
| Command policy | Codex command rules control execution outside the sandbox. Review command meaning and project trust when porting policy. [OpenAI rules](https://learn.chatgpt.com/docs/agent-configuration/rules.md) | `unverified` |
| Hooks | Review event, matcher, command, handler, platform and trust for the target. Verify the selected event in the runtime when available. [OpenAI hooks](https://learn.chatgpt.com/docs/hooks.md) | `unverified` |
| VS Code custom agent | Copilot workspace agents use `.github/agents/*.agent.md`. The adapter requires an explicit `name` matching the file stem, `description`, and body; it transfers those shared fields, preserves destination-owned fields such as `model`, and rejects unmapped tools or restrictions. The native `name`, `description`, and instruction body are described by the [Antigravity subagent reference](https://antigravity.google/docs/subagents) and [VS Code agent reference](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference), checked 2026-12-11 for workspace scope. Review other fields separately. | `documentation-verified` for these three fields; client-version and runtime activation `unverified` |
| VS Code project instructions | Copilot reads project instructions from `.github/copilot-instructions.md` and targeted instructions from `.github/instructions/*.instructions.md` with `applyTo`. An `always_on` rule maps to `copilot-instructions.md` and requires caller-reviewed content, because the destination is one file that must merge all reviewed sections. A rule with real glob paths maps to one `.instructions.md` file; the documented `**` pattern means all files and stays a glob, never `always_on`. `.github/copilot-instructions.md` decomposes to no single rule, so it has no reverse mapping. [VS Code custom instructions](https://code.visualstudio.com/docs/agent-customization/custom-instructions) documents `applyTo` as optional with no default pattern, and [Copilot custom instructions reference](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference) states that in Copilot sessions `applyTo` targets the files the agent works with. | `documentation-verified` for locations, `applyTo` semantics and `**`; project-wide inclusion of targeted instructions in a live session `unverified` |
| VS Code skill package | Copilot's documented project location is `.github/skills/`. The adapter inventories the entire package but rejects transfer until a live session verifies skill discovery and loads a bundled resource. | `documentation-verified` for location; runtime `unverified`, conversion disabled |

In this repository the copies under `.github/instructions/rules/` carry `applyTo: '**'` even when their `.agents` source is `trigger: always_on`. That is the correct, intentional mapping for an always-on rule, not drift: `render_vscode` cannot derive it, so the field is hand-maintained and must be preserved as written. Report a change to that value as a conflict, never as a stale copy to re-render.

`instructions/rules/active/` holds the neutral rule body. The `.agents`, `.codex`, `.claude` and `.github` stores extend that body with their own frontmatter only, so a body edit is copied verbatim to all five copies and only the frontmatter is permitted to differ.

For Codex schema research start with the repository's `knowledge/guides/codex-docs-index.md` when present and check the current [official documentation index](https://learn.chatgpt.com/docs/llms.txt). Cite the specialized page that supports the actual mapping. The Antigravity/Claude mappings below are maintained for the legacy adapter.

## Validated Frontmatter Enums & Typo Guards

- **Agents (`name`):** Lowercase kebab-case (`^[a-z0-9]+(?:-[a-z0-9]+)*$`, `<= 64` chars) matching parent directory (`<name>/agent.md`) or file stem (`<name>.md`).
- **Claude Code optional enums:** `permissionMode` in `{default, acceptEdits, auto, dontAsk, bypassPermissions, plan, manual}`; `effort` in `{low, medium, high, xhigh, max}`; `memory` in `{user, project, local}`; `isolation` in `{worktree}`; `maxTurns` positive integer; `background` boolean; `model` must not use Antigravity values (`flash`, `flash_lite`, `pro`, `gemini-*`).
- **Antigravity optional fields:** `mainAgent`/`subagent` booleans; `model` must not use Claude values (`sonnet`, `opus`, `haiku`, `claude-*`).
- **Rejected typo keys:** `tool`, `descriptions`, `triggers`, `glob`, `path`, `allowed_tools`, `disallowed_tools`, `permission_mode`, `max_turns`, `mcp_servers`, `skill`.
- **Skills (`SKILL.md`):** Frontmatter required; `name` matches folder name (`^[a-z0-9]+(?:-[a-z0-9]+)*$`); non-empty `description`; rejects `trigger:`/`tools:` typos.

## Bidirectional App/CLI <-> Claude Code Tool Pairs

| Antigravity App/CLI | Claude Code | Notes | Evidence |
| --- | --- | --- | --- |
| `read_file` | `Read` | File read | `unverified` |
| `write_file` | `Write` | File create/overwrite | `unverified` |
| `edit_file` | `Edit` | Targeted edit | `unverified` |
| `run_command` | `Bash` | Shell command | `unverified` |
| `search_web` | `WebSearch` | Web search | `unverified` |
| `read_url_content` | `WebFetch` | Fetch URL content | `unverified` |
| `ask_question` | `AskUserQuestion` | Interactive user prompt | `unverified` |
| `invoke_subagent` | `Agent` | Subagent dispatch | `unverified` |
| `send_message` | `SendMessage` | Agent/session messaging | `unverified` |
| `list_resources` | `ListMcpResourcesTool` | List MCP resources | `unverified` |
| `read_resource` | `ReadMcpResourceTool` | Read MCP resource | `unverified` |

**Cross-Layer Guard:** Antigravity IDE/SDK-only tool names (`grep_search`, `find_by_name`, `view_file`, `create_file`, `write_to_file`, `replace_file_content`, `multi_replace_file_content`, `view_file_outline`, `list_directory`, `search_directory`, `find_file`, `notify_user`, `start_subagent`) are rejected on both sides. Claude-only tools (`Skill`, `Glob`, `Grep`, `PowerShell`, `LSP`, `CronCreate`, `ExitPlanMode`, `mcp__*`, `Agent(...)`) stay pinned to `.claude/`.

## Official Documentation Sources

### Master Documentation Indexes (`llms.txt` — Tier 2 Lookup)

- Claude Code Master Index: `https://code.claude.com/docs/llms.txt`
- Antigravity Master Index: `https://antigravity.google/llms.txt`

### Specialized Official Pages (Tier 1 Lookup)

- Claude Code Subagents: `https://code.claude.com/docs/en/sub-agents.md`
- Claude Code Memory & Rules: `https://code.claude.com/docs/en/memory.md`
- Claude Code Skills: `https://code.claude.com/docs/en/skills.md`
- Claude Code Tools Reference: `https://code.claude.com/docs/en/tools-reference.md`
- Claude Code `.claude` Directory: `https://code.claude.com/docs/en/claude-directory.md`
- Antigravity Rules: `https://antigravity.google/docs/rules`
- Antigravity Custom Subagents: `https://antigravity.google/docs/subagents`
- Antigravity Agent Skills: `https://antigravity.google/docs/skills`
- Antigravity SDK Tools: `https://antigravity.google/docs/sdk/tools`
- Antigravity Customization Discovery: `https://antigravity.google/docs/customization-discovery`
- VS Code Custom Agents: `https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference`
- VS Code Custom Instructions: `https://code.visualstudio.com/docs/agent-customization/custom-instructions`
- VS Code Agent Skills: `https://code.visualstudio.com/docs/agents/reference/agent-skills-reference`
