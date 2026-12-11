# Schema & Tool Mapping Reference

Distilled schema, field-validation, and tool-mapping reference for Antigravity, Claude Code, Codex and VS Code GitHub Copilot.

Evidence labels describe only the claim stated in each row, not all related behavior. `documentation-verified` does not establish runtime activation. `unverified` means the full mapping lacks recorded verification and must remain under review. The helper validates supported artifact formats and explicitly blocks VS Code rule and skill conversion; the caller supplies mapping evidence in each decision, and the CLI rejects missing or unverified declarations. The CLI checks declarations rather than independently verifying their truth.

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
| VS Code project instructions | Copilot recognizes `.github/copilot-instructions.md` and `.github/instructions/*.instructions.md` with `applyTo`. The adapter inventories these files but rejects conversion until runtime inclusion and glob matching are verified. | `documentation-verified` for location; runtime `unverified`, conversion disabled |
| VS Code skill package | Copilot's documented project location is `.github/skills/`. The adapter inventories the entire package but rejects transfer until a live session verifies skill discovery and loads a bundled resource. | `documentation-verified` for location; runtime `unverified`, conversion disabled |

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
