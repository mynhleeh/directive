---
name: second-brain-workspace
description: "Active Second Brain bundle with copies of the live `.agents/` and `.opencode/` configuration."
tags: [workspace, second-brain, para, notion, opencode, active]
---

# Second Brain Workspace

Active configuration bundle for the Second Brain workspace. The live workspace uses a PARA file system and five main Notion databases.

## Purpose and Scope

This workspace manages the Second Brain structure, metadata, lifecycle, and schema. It does not handle coursework, software development, or financial analysis.

| Resource | Purpose |
| --- | --- |
| [Second Brain steward](.agents/agents/second-brain-steward/agent.md) | Defines the scope, modes, Notion database rules, and approval steps |
| [Second Brain governance](.agents/rules/second-brain-governance.rule.md) | Covers Notion updates, vault safety, legacy data, and approvals |
| [File and folder organization](.agents/rules/file-folder-organization.rule.md) | Defines naming and folder rules for the vault |
| [Second Brain workflows](.agents/skills/second-brain-workflows/SKILL.md) | Provides project-specific workflows |

The `.agents/` tree holds the source instructions and workflows. The `.opencode/` tree contains the OpenCode setup. Keep each tree in sync with its matching live copy. Do not add another copy or add Codex configuration under this bundle.

## Skills

The project-specific `second-brain-workflows` skill stays in this bundle. Shared skills belong in the Directive catalog and should not be copied here.

See the [shared skills catalog](../../../instructions/skills/INDEX.md) for available shared skills.

## Maintenance

1. Change live configuration only within the approved scope.
2. Copy approved changes to the matching `.agents/` or `.opencode/` tree here.
3. Compare file lists and content hashes after syncing.
4. Update the workspace catalog when this bundle's status or description changes.

## Workspace-Specific Details

The OpenCode setup starts `@notionhq/notion-mcp-server` and reads `NOTION_TOKEN` from the environment. It does not store the token in its configuration. MCP access has not been checked when the token is unavailable.

The mirrored [.agents/mcp_config.json](.agents/mcp_config.json) is kept as requested and contains a credential. Treat this bundle and that file as sensitive. Do not copy the credential into this README, logs, or chat.

The steward works with five main databases: `areas.db`, `groups.db`, `modules.db`, `resources.db`, and `actions.db`. It excludes inline databases unless the user names one.
