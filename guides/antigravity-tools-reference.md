---
name: "Antigravity Tools & CLI Reference"
description: "Comprehensive synthesis of Google Antigravity built-in tools (SDK BuiltinTools, App/CLI runtime, orchestration, MCP, browser, IDE/legacy aliases), permission/hook matchers, sandbox modes, CLI flags, and slash commands."
tags: [antigravity, tools, sdk, cli, hooks, permissions, reference]
metadata:
  author: "directive"
  sources:
    - "https://antigravity.google/docs/sdk/tools"
    - "https://antigravity.google/docs/permissions"
    - "https://antigravity.google/docs/subagents"
    - "https://antigravity.google/docs/learn/how-agents-work"
    - "https://antigravity.google/docs/cli/reference"
    - "https://antigravity.google/docs/browser"
    - "https://antigravity.google/docs/hooks"
---

# Antigravity Tools & CLI Reference

## 1. Overview & Tool Naming Layers

Google Antigravity exposes built-in tools across three distinct naming surfaces depending on whether an agent runs through the Python SDK, the App/CLI runtime, or an IDE extension. Treating these layers as interchangeable causes silent failures in `hooks.json` matchers, permission rules, and subagent `tools` allowlists.

| Layer | Where Used | Primary File / Config Surface | Naming Characteristics |
| --- | --- | --- | --- |
| **SDK `BuiltinTools`** | Python SDK (`google.antigravity.types.BuiltinTools`) | `LocalAgentConfig`, `CapabilitiesConfig` | Uses `view_file` / `create_file` for file I/O alongside shared names (`edit_file`, `run_command`, `schedule`, `invoke_subagent`, `run_workflow`, `search_web`, `read_url_content`, `generate_image`, `ask_question`, `finish`) |
| **App/CLI Active Runtime** | Antigravity App (`v2.30+`), CLI (`agy`), custom subagents, hooks, permissions | `.agents/agents/`, `.agents/hooks.json`, `/permissions` | Active runtime verbs (`read_file`, `write_file`, `edit_file`, `run_command`, `manage_task`, `define_subagent`, `call_mcp_tool`) |
| **IDE & Editor Extensions** | Antigravity IDE (`v2.6+`), VS Code extension, newer editor profiles | IDE tool schemas, slash commands | Specialized IDE/CLI search tools (`view_file_outline`, `grep_search`, `find_by_name`, `browser_subagent`, `notify_user`) and PascalCase-argument editor tools (`write_to_file`, `replace_file_content`, `multi_replace_file_content`) |

### Cross-Layer Equivalence Map

| Capability | SDK `BuiltinTools` | App/CLI Runtime & Hooks | IDE / Editor Variant | Permission Verb |
| --- | --- | --- | --- | --- |
| Read file | `view_file` | `read_file` | `view_file` / `view_file_outline` | `read_file(...)` |
| Create / overwrite file | `create_file` | `write_file` | `write_to_file` | `write_file(...)` |
| Edit existing file | `edit_file` | `edit_file` | `replace_file_content` / `multi_replace_file_content` | `write_file(...)` |
| Run shell command | `run_command` | `run_command` | `run_command` | `command(...)` |
| Fetch URL | `read_url_content` | `read_url_content` | `read_url_content` | `read_url(...)` |
| Search code / files | `search_directory`, `find_file` *(off)* | `run_command` / IDE tools | `grep_search`, `find_by_name` | `read_file(...)` |

> [!IMPORTANT]
> Per [`docs/hooks`](https://antigravity.google/docs/hooks), hook matchers compare against active runtime tool names **verbatim** (`read_file`, `write_file`, `edit_file`, `run_command`) and do **not** automatically rewrite retired or SDK-only names such as `view_file` or `create_file`.

### Scope & Primary Sources

This reference consolidates all official Google Antigravity documentation covering built-in tools, browser automation, permissions, lifecycle hooks, terminal sandboxing, execution modes, CLI flags, and slash commands:

- SDK tools, subagents, policies, and lifecycle: [`docs/sdk/tools`](https://antigravity.google/docs/sdk/tools), [`docs/sdk/subagents`](https://antigravity.google/docs/sdk/subagents), [`docs/sdk/policies`](https://antigravity.google/docs/sdk/policies), [`docs/sdk/lifecycle`](https://antigravity.google/docs/sdk/lifecycle)
- App/CLI runtime, permissions, hooks, sandbox, and browser: [`docs/permissions`](https://antigravity.google/docs/permissions), [`docs/hooks`](https://antigravity.google/docs/hooks), [`docs/sandbox`](https://antigravity.google/docs/sandbox), [`docs/subagents`](https://antigravity.google/docs/subagents), [`docs/learn/how-agents-work`](https://antigravity.google/docs/learn/how-agents-work), [`docs/browser`](https://antigravity.google/docs/browser), [`docs/ide/browser`](https://antigravity.google/docs/ide/browser), [`docs/ide/allowlist-denylist`](https://antigravity.google/docs/ide/allowlist-denylist)
- CLI reference, modes, MCP, artifacts, and slash commands: [`docs/cli/reference`](https://antigravity.google/docs/cli/reference), [`docs/cli/modes`](https://antigravity.google/docs/cli/modes), [`docs/mcp`](https://antigravity.google/docs/mcp), [`docs/artifacts`](https://antigravity.google/docs/artifacts), [`docs/slash-commands`](https://antigravity.google/docs/slash-commands)

## 2. SDK `BuiltinTools` Reference (`docs/sdk/tools`)

The Antigravity Python SDK defines `15` built-in system tools in `google.antigravity.types.BuiltinTools`. Filtering tools via `CapabilitiesConfig` strips omitted tool schemas from the model prompt so they consume zero tokens and cannot be invoked.

| Identifier | Enum Constant | Category | Default Status & Notes |
| --- | --- | --- | --- |
| `view_file` | `BuiltinTools.VIEW_FILE` | File I/O | Active default; reads file contents |
| `create_file` | `BuiltinTools.CREATE_FILE` | File I/O | Active default; creates a new file |
| `edit_file` | `BuiltinTools.EDIT_FILE` | File I/O | Active default; modifies an existing file |
| `list_directory` | `BuiltinTools.LIST_DIR` | File I/O | Legacy; **off by default** |
| `search_directory` | `BuiltinTools.SEARCH_DIR` | File I/O | Legacy; **off by default** |
| `find_file` | `BuiltinTools.FIND_FILE` | File I/O | Legacy; **off by default** |
| `run_command` | `BuiltinTools.RUN_COMMAND` | Execution | Active default; executes a shell command |
| `schedule` | `BuiltinTools.SCHEDULE` | Execution | Active default; schedules a one-shot timer or recurring cron job |
| `invoke_subagent` | `BuiltinTools.INVOKE_SUBAGENT` | Orchestration | Active default; spawns a child subagent (`START_SUBAGENT` is a deprecated alias) |
| `run_workflow` | `BuiltinTools.RUN_WORKFLOW` | Orchestration | Active default; executes a multi-agent workflow script |
| `finish` | `BuiltinTools.FINISH` | Orchestration | Active default; returns final output and completes the execution loop |
| `search_web` | `BuiltinTools.SEARCH_WEB` | Web & Media | Active default; performs web search |
| `read_url_content` | `BuiltinTools.READ_URL_CONTENT` | Web & Media | Active default; fetches and reads URL content |
| `generate_image` | `BuiltinTools.GENERATE_IMAGE` | Web & Media | Active default; generates or edits images |
| `ask_question` | `BuiltinTools.ASK_QUESTION` | Interaction | **Opt-in**; excluded from `BuiltinTools.default()` to prevent headless hangs |

### SDK Tool Configuration Helpers

- `BuiltinTools.default()`: Returns the standard SDK toolset excluding legacy directory tools (`list_directory`, `search_directory`, `find_file`) and interactive `ask_question`.
- `BuiltinTools.read_only()`: Returns a restricted read-only capability subset for audit or inspection agents.
- `CapabilitiesConfig(enabled_tools=..., disabled_tools=..., enable_subagents=...)`: Restricts or extends the active tool list on `LocalAgentConfig` (see [`docs/sdk/tools`](https://antigravity.google/docs/sdk/tools) and [`docs/sdk/subagents`](https://antigravity.google/docs/sdk/subagents)):

```python
from google.antigravity import LocalAgentConfig
from google.antigravity.types import BuiltinTools, CapabilitiesConfig

config = LocalAgentConfig(
    capabilities=CapabilitiesConfig(
        enabled_tools=[*BuiltinTools.default(), BuiltinTools.ASK_QUESTION],
        enable_subagents=True,
    )
)
```

## 3. App/CLI Runtime, Orchestration, Plugin & MCP Tools

The Antigravity App and CLI expose active runtime tool names across file manipulation, shell execution, background task control, subagent orchestration, web retrieval, plugins, and Model Context Protocol (MCP) integrations ([`docs/permissions`](https://antigravity.google/docs/permissions), [`docs/hooks`](https://antigravity.google/docs/hooks), [`docs/subagents`](https://antigravity.google/docs/subagents), [`docs/learn/how-agents-work`](https://antigravity.google/docs/learn/how-agents-work), [`docs/mcp`](https://antigravity.google/docs/mcp)).

### 3.1. Active File, Shell & Research Tools

| Tool Name | Domain | Primary Role & Notes |
| --- | --- | --- |
| `read_file` | File I/O | Reads file contents; active verb matched by `hooks.json` and `permissions` rules |
| `write_file` | File I/O | Creates or overwrites files; allowing `write_file` implicitly grants `read_file` on the same path |
| `edit_file` | File I/O | Applies targeted edits to existing files; matched verbatim by `hooks.json` |
| `run_command` | Execution | Executes shell/terminal commands inside the configured sandbox (`command(...)` in permissions) |
| `search_web` | Research | Queries live web search results |
| `read_url_content` | Research | Fetches and parses text content from a URL |
| `generate_image` | Media | Generates or edits images |
| `ask_question` | Interaction | Prompts the user with structured questions or options |

### 3.2. Task Management, Scheduling & Multi-Agent Orchestration Tools

| Tool Name | Key Parameters / Actions | Primary Role & Notes |
| --- | --- | --- |
| `manage_task` | `Action` (`list`, `status`, `send_input`, `kill`), `TaskId`, `Input` | Inspects, interacts with, and terminates running background tasks |
| `schedule` | `DurationSeconds` or `CronExpression`, `Prompt`, `TimerCondition`, `IsDaemon`, `ExactTiming`, `MaxIterations` | Schedules one-shot timers or recurring cron triggers in-session |
| `invoke_subagent` | `TypeName`, `Role`, `Prompt`, `Model`, `Workspace` | Spawns a defined or built-in subagent in its own context window |
| `define_subagent` | `Name`, `Description`, `SystemPrompt`, `EnableMCPTools`, `EnableWriteTools`, `EnableSubagentTools` | Programmatically defines a reusable subagent type at runtime |
| `manage_subagents` | `Action` (`list`, `kill`, `kill_all`), `ConversationIds` | Lists or terminates active direct subagents and their descendants |
| `send_message` | `Recipient`, `Message` | Sends messages between a parent agent, subagents, or peers |
| `run_workflow` | Workflow script / pipeline | Executes scripted multi-agent orchestration (`parallel()`, `pipeline()`) |

### 3.3. Plugin & MCP Integration Tools

External tools and resources from `mcp_config.json` (`.agents/mcp_config.json` or `~/.gemini/config/mcp_config.json`) and installed plugins are surfaced through standardized runtime dispatchers:

| Tool Name | Key Parameters | Primary Role & Notes |
| --- | --- | --- |
| `call_mcp_tool` | `ServerName`, `ToolName`, `Arguments` | Invokes a tool exposed by a connected MCP server |
| `list_resources` | `ServerName` | Lists available resources exposed by an MCP server |
| `read_resource` | `ServerName`, `Uri` | Reads the contents of an MCP resource by URI (including MCP Apps UI resources) |
| `list_plugin_accounts` | *(none)* | Lists connected plugin auth providers, sign-in status, and account identifiers |
| `search_marketplace` | `queries`, `kind`, `limit` | Searches the Agent Marketplace catalog for plugins and skills |

### 3.4. IDE, Editor-Profile & Legacy Tool Identifiers

Antigravity IDE surfaces, newer editor profiles, and historical SDK configurations expose specialized or legacy tool names distinct from Section 3.1. Verify active runtime names before using any identifier below in `hooks.json`:

| Identifier | Surface / Status | Equivalent or Purpose |
| --- | --- | --- |
| `view_file_outline` | IDE agent toolset (active) | Inspects file symbol outlines (classes, functions, line ranges) without reading full content |
| `grep_search` | IDE & CLI workspace search (active) | Regex and text content search across workspace files |
| `find_by_name` | IDE & CLI file search (active) | Pattern-based file path discovery across workspace trees |
| `browser_subagent` | IDE & App browser delegation (active) | Spawns a browser subagent session (also invoked via `/browser`; matches `browser_.*` in `PreToolUse` hooks) |
| `notify_user` | Planning / task-mode IDE tool (active) | Surfaces artifacts (`implementation_plan.md`) or blocking questions to the user |
| `write_to_file` | Editor agent profile (active) | Creates or overwrites files using PascalCase arguments (`TargetFile`, `CodeContent`, `Overwrite`) |
| `replace_file_content` | Editor agent profile (active) | Replaces a single contiguous line-range block (`TargetFile`, `StartLine`, `EndLine`) |
| `multi_replace_file_content` | Editor agent profile (active) | Applies multiple non-adjacent block replacements in one call |
| `list_directory`, `search_directory`, `find_file` | Legacy SDK `BuiltinTools` (off by default) | Legacy directory listing/search/find tools; disabled by default in SDK |
| `start_subagent` | Deprecated SDK alias | Deprecated alias for `BuiltinTools.INVOKE_SUBAGENT` (`invoke_subagent`) |

## 4. Browser Automation (`/browser` & `docs/browser`)

Antigravity provides browser automation through a dedicated browser subagent triggered naturally in the App or explicitly via `/browser <task>` in the IDE and CLI ([`docs/browser`](https://antigravity.google/docs/browser), [`docs/ide/browser`](https://antigravity.google/docs/ide/browser), [`docs/ide/allowlist-denylist`](https://antigravity.google/docs/ide/allowlist-denylist)).

### 4.1. Browser Capabilities & Actions

| Action / Capability | Description | Notes |
| --- | --- | --- |
| `navigate` | Opens target URLs such as local dev servers (`http://localhost:3000`) or live pages | Governed by `execute_url` / Browser Actuation Rules |
| `click` & form input | Clicks UI elements, fills fields, and steps through user flows | Captures inspectable recordings and screenshots |
| `screenshot` | Captures visible viewport or DOM element snapshots | Rendered inline as conversation thumbnails and artifacts |
| Console & network audit | Reads browser console errors, network traffic, and Lighthouse metrics | Supports frontend verification loops |
| `evaluate_script` | Executes custom JavaScript inside the active page context | Controlled by `Browser JavaScript Execution Policy` (`Request Review`, `Always Proceed`, `Disabled`) |

### 4.2. Surface Requirements & Browser Actuation Rules

- **Antigravity App (`v2.30.0+`, personal accounts):** Uses a built-in side-panel browser supporting parallel tabs, live cursor feedback, sign-in handoffs, and automatic subagent dispatch from natural language prompts.
- **Antigravity IDE (`v2.6.0+`), VS Code (`v1.9.0+`), & CLI (local workspaces):** Controls local **Google Chrome (`v144+`)** via the **Chrome DevTools MCP** server (`npx` on `PATH` and Chrome remote debugging enabled at `chrome://inspect/#remote-debugging`). Not supported in Remote-SSH or containerized remote sessions.
- **Browser Actuation Rules (`Settings > Browser`):** Separately govern **Execute URLs** (`execute_url`) and **Download files** (`download_url`, where `data:`/`blob:` downloads always prompt and executable/active-markup downloads are blocked). Unmatched URLs prompt with *Yes, allow this time*, *Yes, allow domain in this conversation*, *Yes, always allow domain*, or *No, Denies the request*.

## 5. Permissions, Execution Modes, Hooks & Terminal Sandbox

### 5.1. Granular Permission Matchers (`docs/permissions`)

Permission rules evaluate with strict precedence **`Deny > Ask > Allow`**. Two built-in implication rules apply to filesystem paths: allowing `write_file` implicitly grants `read_file` on the same path, and explicitly denying `read_file` blocks `write_file` on that path. Under the `Default` permission posture, workspace `read_file` and `write_file` calls are permitted inside the project workspace (while CLI `default` execution mode still presents an interactive diff review before applying file edits, unlike `accept-edits` or `auto`).

| Permission Verb | Target Specifier Syntax | Default Posture |
| --- | --- | --- |
| `read_file` | `read_file(/path)`, `read_file(dir)`, `read_file(*)` | Ask (allowed inside workspace) |
| `write_file` | `write_file(/path)`, `write_file(*)` | Ask (allowed inside workspace; also covers edits) |
| `command` | `command(prefix)`, `command(regex:pattern)`, `command(*)` | Ask (sandboxed under Default/Auto) |
| `read_url` | `read_url(domain)`, `read_url(*)` | Ask |
| `execute_url` | `execute_url(domain)`, `execute_url(*)` | Ask |
| `download_url` | `download_url(domain)`, `download_url(*)` | Ask (blocks executables; prompts on `data:`/`blob:`) |
| `mcp` | `mcp(server/tool)`, `mcp(server/*)`, `mcp(*)` | Ask |

### 5.2. Execution Modes (`docs/cli/modes`)

Cycle execution modes mid-session in the CLI with `Shift + Tab`:

| Mode | File Creation & Edits | Shell Commands | Behavior |
| --- | --- | --- | --- |
| `default` | Interactive diff prompt | Interactive prompt | Full manual review |
| `accept-edits` | Auto-approved inside workspace | Interactive prompt | Fast code editing with shell guardrails |
| `auto` | Auto-approved inside workspace | Auto-approved when sandboxed/reversible | Autonomous execution; prompts only on irreversible actions |
| `plan` | Prepends `/plan` analysis | Interactive after planning | Outlines implementation plan before coding |

### 5.3. Lifecycle Hooks (`docs/hooks`)

Hook definitions live in `.agents/hooks.json` (workspace) or `~/.gemini/config/hooks.json` (user). Antigravity supports `6` lifecycle events across two schema shapes, and treats non-zero hook exit codes as execution failures (prefer JSON responses with exit code `0` unless intentionally aborting).

| Event Name | When It Fires | Schema Shape & Matcher Behavior |
| --- | --- | --- |
| `SessionStart` | Once on new session start before first model call | Flat handler array (`matcher` ignored) |
| `PreInvocation` | Immediately before each model request (`injectSteps`, `terminationBehavior`) | Flat handler array (`matcher` ignored) |
| `PostInvocation` | Immediately after each model response completes | Flat handler array (`matcher` ignored) |
| `PreToolUse` | Before tool execution (`allow`, `deny`, `auto_approve`) | Nested `matcher` regex + `hooks` array (`read_file`, `run_command`, `browser_.*`, `*`) |
| `PostToolUse` | Immediately after tool execution finishes | Nested `matcher` regex + `hooks` array |
| `Stop` | When the main agent loop prepares to terminate | Flat handler array (`matcher` ignored) |

Example `hooks.json` structure showing flat (`SessionStart`) vs. matcher-grouped (`PreToolUse`) syntax:

```json
{
  "workspace-guards": {
    "enabled": true,
    "SessionStart": [
      { "type": "command", "command": "echo Session started" }
    ],
    "PreToolUse": [
      {
        "matcher": "run_command|read_file",
        "hooks": [
          { "type": "command", "command": "python3 check_tool.py" }
        ]
      }
    ]
  }
}
```

### 5.4. Terminal Sandbox (`docs/sandbox`)

Shell commands executed via `run_command` run inside OS-native isolation without requiring Docker or VMs (`kernel namespaces` on Linux, `sandbox-exec` Seatbelt profiles on macOS, and `AppContainer` on Windows). Read-permitted paths mount read-only, write-permitted paths mount read-write, and sensitive credential paths (`~/.ssh`, `.env`, credential stores) are isolated with network access restricted by default.

## 6. CLI (`agy`) Flags, Shortcuts, Slash Commands & Multi-Agent Patterns

### 6.1. Antigravity CLI (`agy`) Launch Flags & Config

CLI preferences live in `~/.gemini/antigravity-cli/settings.json` ([`docs/cli/reference`](https://antigravity.google/docs/cli/reference)).

| Flag / Shortcut | Scope | Behavior |
| --- | --- | --- |
| `agy` | Launch | Starts interactive TUI session in the current working directory |
| `-p`, `--prompt <text>` | Launch | Runs non-interactive / headless mode for scripts and CI |
| `-c`, `--continue` | Launch | Resumes the latest conversation thread in the active workspace |
| `--agent <name>` | Launch | Boots a custom agent from `.agents/agents/` or `~/.gemini/config/agents/` |
| `--sandbox` | Launch | Enforces terminal sandbox isolation |
| `--dangerously-skip-permissions` | Launch | Bypasses confirmation prompts (`always-proceed` posture) |
| `@<path>` | Prompt box | Autocompletes and injects file references into context |
| `!<command>` | Prompt box | Runs a local shell command directly when placed at prompt start |
| `Shift + Tab` | TUI shortcut | Cycles execution modes (`default`, `accept-edits`, `auto`, `plan`) |
| `Esc` (twice) | TUI shortcut | Clears the active prompt box when streaming is idle |
| `Alt + J` | App / Teamwork | Jumps directly to a subagent awaiting approval |

### 6.2. Slash Commands & Multi-Agent Patterns

| Category | Slash Commands | Primary Purpose |
| --- | --- | --- |
| **Planning & Execution** | `/plan`, `/planning`, `/fast`, `/goal`, `/grill-me`, `/boost` | Structured planning, rapid execution, autonomous goal loops, adversarial review, and deep multi-agent reasoning |
| **Multi-Agent & Automation** | `/teamwork`, `/swarm`, `/run-workflow`, `/schedule`, `/automation`, `/tasks` | Autonomous multi-agent teams, shared-board worker swarms, scripted `parallel()`/`pipeline()` dynamic workflows, and timers/cron automations |
| **Browser & Interactive UI** | `/browser`, `/generative_ui`, `/mcp-app-development`, `/artifact` | Browser verification subagent, interactive HTML widgets, MCP Apps development, and artifact inspection |
| **Customization & Knowledge** | `/agy-customizations`, `/antigravity-guide`, `/learn`, `/hooks`, `/keybindings`, `/mcp`, `/permissions`, `/skills`, `/agents` | Managing rules/skills/hooks/MCP/permissions, querying docs, and distilling session fixes into persistent rules |
| **Session & Utilities** | `/btw`, `/clear` (`/new`), `/compact`, `/resume` (`/switch`, `/conversation`), `/rewind` (`/undo`), `/fork`, `/config` (`/settings`), `/add-dir`, `/changelog`, `/codesearch`, `/context`, `/copy`, `/credits`, `/diff`, `/effort`, `/statusline`, `/title`, `/usage`, `/voice` | Side questions, session branching/rewind/compaction, workspace search, diffs, effort/usage controls, and voice dictation |

### 6.3. Official Source Links

- SDK & API references: [`docs/sdk/tools`](https://antigravity.google/docs/sdk/tools), [`docs/sdk/subagents`](https://antigravity.google/docs/sdk/subagents), [`docs/sdk/policies`](https://antigravity.google/docs/sdk/policies), [`docs/sdk/lifecycle`](https://antigravity.google/docs/sdk/lifecycle)
- App, CLI, & IDE tooling: [`docs/permissions`](https://antigravity.google/docs/permissions), [`docs/hooks`](https://antigravity.google/docs/hooks), [`docs/sandbox`](https://antigravity.google/docs/sandbox), [`docs/subagents`](https://antigravity.google/docs/subagents), [`docs/learn/how-agents-work`](https://antigravity.google/docs/learn/how-agents-work), [`docs/mcp`](https://antigravity.google/docs/mcp), [`docs/artifacts`](https://antigravity.google/docs/artifacts), [`docs/browser`](https://antigravity.google/docs/browser), [`docs/ide/browser`](https://antigravity.google/docs/ide/browser), [`docs/ide/allowlist-denylist`](https://antigravity.google/docs/ide/allowlist-denylist)
- CLI & commands: [`docs/cli/reference`](https://antigravity.google/docs/cli/reference), [`docs/cli/modes`](https://antigravity.google/docs/cli/modes), [`docs/slash-commands`](https://antigravity.google/docs/slash-commands), [`docs/teamwork`](https://antigravity.google/docs/teamwork), [`docs/swarm`](https://antigravity.google/docs/swarm), [`docs/dynamic-workflows`](https://antigravity.google/docs/dynamic-workflows), [`docs/boost`](https://antigravity.google/docs/boost), [`docs/commands/btw`](https://antigravity.google/docs/commands/btw), [`docs/commands/learn`](https://antigravity.google/docs/commands/learn), [`docs/commands/goal`](https://antigravity.google/docs/commands/goal), [`docs/commands/schedule`](https://antigravity.google/docs/commands/schedule)
