---
name: second-brain-workspace
description: "Active Second Brain bundle mirroring the live `.agents/` and `.opencode/` configuration trees."
tags: [workspace, second-brain, para, notion, opencode, active]
---

# Second Brain Workspace

Active configuration bundle for the Second Brain workspace. The live vault combines a PARA file system with five canonical Notion databases. This repository stores synchronized configuration copies for the deployed harnesses.

## Workspace scope

The steward administers Second Brain structure, metadata, lifecycle, and schema parity. It does not perform coursework, application development, financial analysis, or other subject-matter work. Its operational boundaries and data contracts are defined in the linked agent and rules.

| Resource | Purpose |
| --- | --- |
| [Second Brain steward](.agents/agents/second-brain-steward/agent.md) | Canonical domain scope, modes, Notion database contract, and confirmation gates |
| [Second Brain governance](.agents/rules/second-brain-governance.rule.md) | Notion-first updates, vault safety, legacy preservation, and approval requirements |
| [File and folder organization](.agents/rules/file-folder-organization.rule.md) | Vault-specific naming and structure constraints |
| [Second Brain workflows](.agents/skills/second-brain-workflows/SKILL.md) | Project-specific lifecycle and audit procedures |

## Harness configuration

The two directories mirror the corresponding configuration trees in the live workspace. `.agents/` remains the semantic source for the Second Brain rules and workflows; `.opencode/` contains the OpenCode-native agent and project configuration adapted for that harness.

| Path | Role |
| --- | --- |
| `.agents/` | Source agent, rules, workflow skill, and existing MCP configuration |
| `.opencode/agents/second-brain-steward.md` | OpenCode-native steward profile |
| `.opencode/opencode.jsonc` | OpenCode instructions and Notion MCP declaration |

Keep each bundle tree synchronized with its matching live tree. Do not create additional copies or add Codex configuration under this approved scope.

## Notion MCP

The OpenCode configuration starts `@notionhq/notion-mcp-server` and reads `NOTION_TOKEN` from the process environment. It does not embed the token. MCP connectivity has not been verified when the environment variable is absent.

The mirrored [.agents/mcp_config.json](.agents/mcp_config.json) is retained verbatim as requested and contains a credential. Treat this bundle and that file as sensitive; never copy the credential into this README, logs, or chat.

The steward targets the five canonical databases: `areas.db`, `groups.db`, `modules.db`, `resources.db`, and `actions.db`. Inline databases are excluded unless the user names one explicitly.

## Used skills

The bundle includes the project-specific `second-brain-workflows` skill inside `.agents/skills/`. It is not registered as a shared skill in the Directive skill catalog, so it remains with the mirrored project configuration. Do not copy catalog-owned shared skill directories into this bundle.

See the [shared skills catalog](../../../skills/INDEX.md) for reusable skills.

## Maintenance

1. Update the live harness configuration only within the approved workspace scope.
2. Mirror changes to the matching `.agents/` or `.opencode/` tree here.
3. Compare file lists and content hashes after synchronization.
4. Update the workspace catalog when the bundle's lifecycle or description changes.

OpenCode files: [agent](.opencode/agents/second-brain-steward.md) and [project configuration](.opencode/opencode.jsonc).
