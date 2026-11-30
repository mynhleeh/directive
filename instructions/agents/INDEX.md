---
name: agents-index
description: "Index, capabilities catalog, lifecycle state, and trust classification for agent specifications under instructions/agents/ (active, archive). Read to discover available specialized agents."
version: 1.6.0
tags: [agents, index, tiers, lifecycle, orchestration, capabilities]
metadata:
  author: "directive"
  scope: "All active and archived agent definitions under instructions/agents/"
---

# Agents Index

Catalog, lifecycle state, and source-trust classification for agent specifications under `instructions/agents/`. Canonical definitions of the 6-tier trust scale live in [README.md](../../README.md).

## Lifecycle State & Source Trust Overview

| Lifecycle State | Focus & Provenance | Tier | Count | Notes |
| --- | --- | --- | --- | --- |
| [`active/`](active/) | Maintained in-house agent personas and tool definitions | `Tier 5` | 5 agents | Operational Role: Workspace Governance; eligible for `.agents/agents/` mirroring |
| [`archive/`](archive/) | Retired in-house agent specifications kept for historical reference | `Tier 6` | 2 agents | Historical reference only; excluded from active workspace scaffolding |

## Agent Catalog by State

**Human Workspace Packaging Only (`directive-cli`):** `Skill Families` and `Rules` columns serve solely as workspace bundling recipes for human maintainers (not for runtime agent self-lookup). Note that `active/` and `archive/` reside as subfolders under `instructions/agents/` and `instructions/rules/`.

### Active Agents

| Agent | Archetype / Focus | Description | Skill Families | Rules |
| --- | --- | --- | --- | --- |
| [`academic-mentor`](active/academic-mentor/agent.md) | Academic Examiner & Coach | Read-only Socratic tutor and defense examiner for software, database, and CS capstone projects | [`active/`](../skills/active/)<br>`superpowers/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |
| [`cv-architect`](active/cv-architect/agent.md) | Career & Resume Strategist | High-impact CV, resume, and technical portfolio architect using STAR/XYZ methods | [`active/`](../skills/active/)<br>`humanizer/`<br>`anthropics/`<br>`superpowers/`<br>`Auto-Empirical-Research-Skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md) |
| [`directive-encyclopedia`](active/directive-encyclopedia/agent.md) | Living Repository Librarian | Master librarian and living encyclopedia for the directive knowledge base and external grounding | [`active/`](../skills/active/)<br>`superpowers/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`file-folder-organization`](../rules/active/file-folder-organization.rule.md) |
| [`omni`](active/omni/agent.md) | Meta-Orchestrator | Domain-agnostic meta-orchestrator for multi-faceted tasks, dynamic skill discovery, and subagents | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`humanizer/`<br>`anthropics/`<br>`diagram-skills-package/`<br>`scientific-agent-skills/`<br>`ui-ux-pro-max-skill/`<br>`reuseforge-standalone-bundle-v1.0.0/`<br>`orca/`<br>`ppt-master/`<br>`AI-Research-SKILLs/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`task-workflow-and-construction`](../rules/active/task-workflow-and-construction.rule.md)<br>[`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`file-folder-organization`](../rules/active/file-folder-organization.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |
| [`os-lecturer`](active/os-lecturer/agent.md) | PTIT OS Lecturer & Coach | Specialized Operating Systems lecturer, dual-mode problem solver, examiner, visual lab orchestrator, and spaced-repetition study coach | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`anthropics/`<br>`deeptutor-eduhub/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md) |

### Archived Agents

| Agent | Archetype / Focus | Description | Skill Families | Rules |
| --- | --- | --- | --- | --- |
| [`database-architect`](archive/database-architect/agent.md) | Data & SQL Architect | Retired relational data modeler and SQL engineer for ER/EER design, 1NF-BCNF normalization, DDL/triggers, and parity audits | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`diagram-skills-package/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md)<br>[`task-workflow-and-construction`](../rules/active/task-workflow-and-construction.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |
| [`software-lifecycle-architect`](archive/software-lifecycle-architect/agent.md) | Systems Architect | Retired systems architect governing requirements, OOA/OOD architecture, inside-out coding, and reviews | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`anthropics/`<br>`diagram-skills-package/`<br>`reuseforge-standalone-bundle-v1.0.0/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md)<br>[`task-workflow-and-construction`](../rules/active/task-workflow-and-construction.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`file-folder-organization`](../rules/active/file-folder-organization.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |

## Maintenance Rules

1. Register each new agent specification in `Agent Catalog by State` under its corresponding lifecycle state table (`active/` or `archive/`).
2. Manage source tiers exclusively within this `INDEX.md` document (`Tier 5` for `active/`, `Tier 6` for `archive/`). Never record tier metadata inside individual `agent.md` files or frontmatter.
3. Mirror active agent definitions from `active/` to `.agents/agents/` when target workspace scaffolding is required; keep `archive/` definitions out of active scaffolding.
4. Keep `Skill Families` and `Rules` strictly as human scaffolding guidance (such as when bundling via `directive-cli`); operating agents must use runtime dynamic skill discovery rather than reading static packaging columns as routing rules.
