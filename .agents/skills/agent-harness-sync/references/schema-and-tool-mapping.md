# Schema & Tool Mapping Reference

Distilled schema, field-validation, and tool-mapping contract between Antigravity (`.agents/`) and Claude Code (`.claude/`).

## Artifact & Frontmatter Mapping

| Category | `.agents/` Schema | `.claude/` Schema | Sync Behavior |
| --- | --- | --- | --- |
| Agents | `<name>/agent.md` or `<name>.md`; `name`, `description`, `tools`, `version`, `tags`, `mainAgent`, `subagent`, `model` | `<name>/agent.md` or `<name>.md`; `name`, `description`, optional `tools`, `disallowedTools`, `model`, `effort`, `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory`, `background`, `isolation` | Split-ownership: sync `name`, `description`, `11` tool pairs, and body tool tokens; preserve platform-pinned fields per side |
| Rules (`always_on`) | `trigger: always_on`, `description` | No frontmatter | Strip/restore frontmatter cleanly; reject `model_decision` and `manual` |
| Rules (`glob`) | `trigger: glob`, `globs`, `description` | `paths:` YAML list | Bidirectional `globs` <-> `paths` (brace-aware `{a,b}`) |
| Skills | `<name>/SKILL.md` + `scripts/`, `references/`, `examples/`, `resources/` | `<name>/SKILL.md` + bundled folders | 1:1 byte copy excluding `__pycache__/`, `*.pyc`, `*.pyo`, `.pytest_cache/`, `.DS_Store`, `Thumbs.db`, `desktop.ini` |

## Codex project mappings

| Artifact | Native representation and conversion |
| --- | --- |
| Custom subagent | One TOML file under `.codex/agents/`. Identity comes from `name`; map description and instructions to `description` and `developer_instructions`. Model choices are platform-owned. Check inherited permissions, sandbox and MCP before migration. [OpenAI subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents.md) |
| Project guidance | Propose a reviewed edit to `AGENTS.md` or a reference to an existing source rule. Check the effective directory scope. [OpenAI project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md.md) |
| Skills | Project-scoped skills use `.agents/skills/`. Preserve each package's relative resource paths. [OpenAI skills](https://learn.chatgpt.com/docs/build-skills.md) |
| Command policy | Codex command rules control execution outside the sandbox. Review command meaning and project trust when porting policy. [OpenAI rules](https://learn.chatgpt.com/docs/agent-configuration/rules.md) |
| Hooks | Review event, matcher, command, handler, platform and trust for the target. Verify the selected event in the runtime when available. [OpenAI hooks](https://learn.chatgpt.com/docs/hooks.md) |

For Codex schema research start with the repository's `knowledge/guides/codex-docs-index.md` when present and check the current [official documentation index](https://learn.chatgpt.com/docs/llms.txt). Cite the specialized page that supports the actual mapping. The Antigravity/Claude mappings below are maintained for the legacy adapter.

## Validated Frontmatter Enums & Typo Guards

- **Agents (`name`):** Lowercase kebab-case (`^[a-z0-9]+(?:-[a-z0-9]+)*$`, `<= 64` chars) matching parent directory (`<name>/agent.md`) or file stem (`<name>.md`).
- **Claude Code optional enums:** `permissionMode` in `{default, acceptEdits, auto, dontAsk, bypassPermissions, plan, manual}`; `effort` in `{low, medium, high, xhigh, max}`; `memory` in `{user, project, local}`; `isolation` in `{worktree}`; `maxTurns` positive integer; `background` boolean; `model` must not use Antigravity values (`flash`, `flash_lite`, `pro`, `gemini-*`).
- **Antigravity optional fields:** `mainAgent`/`subagent` booleans; `model` must not use Claude values (`sonnet`, `opus`, `haiku`, `claude-*`).
- **Rejected typo keys:** `tool`, `descriptions`, `triggers`, `glob`, `path`, `allowed_tools`, `disallowed_tools`, `permission_mode`, `max_turns`, `mcp_servers`, `skill`.
- **Skills (`SKILL.md`):** Frontmatter required; `name` matches folder name (`^[a-z0-9]+(?:-[a-z0-9]+)*$`); non-empty `description`; rejects `trigger:`/`tools:` typos.

## Bidirectional App/CLI <-> Claude Code Tool Pairs

| Antigravity App/CLI | Claude Code | Notes |
| --- | --- | --- |
| `read_file` | `Read` | File read |
| `write_file` | `Write` | File create/overwrite |
| `edit_file` | `Edit` | Targeted edit |
| `run_command` | `Bash` | Shell command |
| `search_web` | `WebSearch` | Web search |
| `read_url_content` | `WebFetch` | Fetch URL content |
| `ask_question` | `AskUserQuestion` | Interactive user prompt |
| `invoke_subagent` | `Agent` | Subagent dispatch |
| `send_message` | `SendMessage` | Agent/session messaging |
| `list_resources` | `ListMcpResourcesTool` | List MCP resources |
| `read_resource` | `ReadMcpResourceTool` | Read MCP resource |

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
