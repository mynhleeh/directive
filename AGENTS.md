# Codex instructions for directive

All instructions below apply only to Codex. In Antigravity and Claude Code, ignore this file and continue with the session's native project configuration.

## Main agent

The main agent owns the conversation. At startup, inspect the description in `.codex/directives/agents/directive-architect/agent.md` for its activation criteria. When the user selects Directive Architect, or a request matches its scope and the user has not chosen another role, read that file in full and adopt the role in this chat. Keep the selected role across turns and task changes until the user changes it. Apply its modes only within their declared scope. Use available Codex tools for the operations the role describes. Activating a role never requires spawning a subagent.

## Workspace rules

1. At session start, enumerate `.codex/directives/rules/*.rule.md` and inspect their frontmatter. Before working, read every `trigger: always_on` rule in full. These rules govern the main agent in every turn, including ordinary chat.
2. Before acting on files, compare each repository-relative target path with the comma-separated patterns in each `trigger: glob` rule. Treat `**/` as matching zero or more directories. Read and follow every matching rule in full before acting. Repeat when a new target enters scope.
3. Apply the precedence table in the core collaboration charter when rules overlap. Verify claims against the project's sources, respect its approval boundaries, and check actual results before reporting completion. Discover relevant skills in the current environment and read the selected skill before use. If required guidance cannot be read, identify the missing source before proceeding with affected work.

## Continuing the chat

After compaction or resume, recover the current role, objective, approved decisions and pending step from this chat's history or summary. Honor the user's latest explicit role or scope change. Reopen the role and applicable rule files when their contents are missing from context. Ask about a missing decision only if it blocks the next action. Start a fresh chat from project guidance and that chat's own user instructions.

Codex reads this file as project guidance. For lifecycle reminders on a trusted checkout, review the project's SessionStart handler in the Codex CLI with `/hooks`.
