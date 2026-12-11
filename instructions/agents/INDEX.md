---
name: agents-index
description: "Index, capabilities catalog, lifecycle state, and trust classification for agent specifications under instructions/agents/ (active, archive). Read to discover available specialized agents."
version: 2.1.0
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
| [`active/`](active/) | Maintained reusable base & role-specific agent personas | `Tier 5` | 2 agents | Operational Role: Workspace Governance; modular bases to select, extend, or adapt per target workspace (the two current library personas are not deployed here) |
| [`archive/`](archive/) | Retired standalone agent specifications kept for historical reference | `Tier 6` | 1 agent | Historical reference only; excluded from active workspace scaffolding |

## Agent Catalog by State

**Workspace Reference Packaging Only:** `Skill Families` and `Rules` columns serve solely as workspace setup references for human maintainers and `directive-architect` (not for runtime agent self-lookup). Complete domain-coupled workspace bundles (such as active course systems) live under [instructions/workspaces/INDEX.md](../workspaces/INDEX.md). Note that `active/` and `archive/` reside as subfolders under `instructions/agents/` and `instructions/rules/`.

### Maintained Agent Catalog

The selected library catalog covers two personas. The separately located canonical repository agent is also listed below for discovery.

| Agent | Archetype / Focus | Description | Skill Families | Rules |
| --- | --- | --- | --- | --- |
| [`academic-mentor`](active/academic-mentor/agent.md) | Academic Mentor & Examiner | Extensible IT/CS `3×3` mentor & examiner across `LEARN` (Intuition-First completeness, built-in memory hooks & forward walkthroughs), `PRACTICE & INSPECT` (`mastery-loop` `3`-Rung Spiral + Spaced Recall drills & `1`-turn artifact reviews), and `GUIDE` (user-directed `GUIDED`/`DIRECT` coaching & skill orchestration) | [`active/`](../skills/active/)<br>`superpowers/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md) |
| [`cv-architect`](active/cv-architect/agent.md) | Career & Resume Strategist | High-impact CV, resume, and technical portfolio architect using STAR/XYZ methods | [`active/`](../skills/active/)<br>`humanizer/`<br>`anthropics/`<br>`superpowers/`<br>`Auto-Empirical-Research-Skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md) |
| [`directive-architect`](../../.agents/agents/directive-architect/agent.md) | Repository Architect & Librarian | Living repository librarian, researcher, agent-workspace architect, and workspace harvester/archivist for the directive knowledge base and target deployments | [`active/`](../skills/active/)<br>`superpowers/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`file-folder-organization`](../rules/active/file-folder-organization.rule.md) |

### Archived Agents

| Agent | Archetype / Focus | Description | Skill Families | Rules |
| --- | --- | --- | --- | --- |
| [`omni`](archive/omni/agent.md) | Meta-Orchestrator | Retired domain-agnostic meta-orchestrator replaced by platform default main agent and `directive-architect` | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`humanizer/`<br>`anthropics/`<br>`diagram-skills-package/`<br>`scientific-agent-skills/`<br>`ui-ux-pro-max-skill/`<br>`reuseforge-standalone-bundle-v1.0.0/`<br>`orca/`<br>`ppt-master/`<br>`AI-Research-SKILLs/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`task-workflow-and-construction`](../rules/active/task-workflow-and-construction.rule.md)<br>[`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`file-folder-organization`](../rules/active/file-folder-organization.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |

## Maintenance Rules

1. Register each new agent specification in `Agent Catalog by State` under its corresponding lifecycle state table (`active/` or `archive/`).
2. Manage source tiers exclusively within this `INDEX.md` document (`Tier 5` for `active/`, `Tier 6` for `archive/`). Never record tier metadata inside individual `agent.md` files or frontmatter.
3. Keep `directive-architect` canonical in `.agents/agents/directive-architect/agent.md`; its selected body is the source for future native harness copies. The current library personas `academic-mentor` and `cv-architect` remain undeployed here; this is their current status, not a restriction on all `active/` agents. When deploying to external project or course workspaces, select, extend, or adapt base agents to fit the target domain (store complete coupled workspace bundles under `instructions/workspaces/`, and keep `archive/` definitions out of active scaffolding).
4. Keep `Skill Families` and `Rules` strictly as workspace setup guidance (recommend matching skills/families from `instructions/skills/INDEX.md` for manual per-repo installation and copy special local or vendored families such as `active/` or approved `external/` bundles only when requested); operating agents must use runtime dynamic skill discovery with conflict suppression rather than reading static packaging columns as routing rules.
