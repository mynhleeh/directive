---
name: agents-index
description: "Index, capabilities catalog, lifecycle state, and trust classification for agent specifications under instructions/agents/ (active, archive). Read to discover available specialized agents."
version: 1.9.0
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
| [`archive/`](archive/) | Retired in-house agent specifications kept for historical reference | `Tier 6` | 3 agents | Historical reference only; excluded from active workspace scaffolding |

## Agent Catalog by State

**Workspace Reference Packaging Only:** `Skill Families` and `Rules` columns serve solely as workspace setup references for human maintainers and `directive-architect` (not for runtime agent self-lookup). Note that `active/` and `archive/` reside as subfolders under `instructions/agents/` and `instructions/rules/`.

### Active Agents

| Agent | Archetype / Focus | Description | Skill Families | Rules |
| --- | --- | --- | --- | --- |
| [`academic-mentor`](active/academic-mentor/agent.md) | Academic Mentor & Examiner | Extensible IT/CS `3×3` mentor & examiner across `LEARN` (Core-First & forward repo walkthroughs), `PRACTICE & INSPECT` (`mastery-loop` parameter routing & `1`-turn artifact reviews), and `GUIDE` (user-directed `GUIDED`/`DIRECT` coaching & skill orchestration) | [`active/`](../skills/active/)<br>`superpowers/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md) |
| [`cv-architect`](active/cv-architect/agent.md) | Career & Resume Strategist | High-impact CV, resume, and technical portfolio architect using STAR/XYZ methods | [`active/`](../skills/active/)<br>`humanizer/`<br>`anthropics/`<br>`superpowers/`<br>`Auto-Empirical-Research-Skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md) |
| [`directive-architect`](active/directive-architect/agent.md) | Repository Architect & Librarian | Living repository librarian, researcher, and `.agents/` workspace architect for the directive knowledge base and target deployments | [`active/`](../skills/active/)<br>`superpowers/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`file-folder-organization`](../rules/active/file-folder-organization.rule.md) |
| [`ktct-lecturer`](active/ktct-lecturer/agent.md) | PTIT Political Economy Lecturer & Examiner | Specialized 3-mode (`LEARN`, `PRACTICE & INSPECT`, forced-`GUIDED` `GUIDE`) lecturer, `mastery-loop` Review/Exam/Oral examiner, `1`-turn answer/draft inspector, and Ch. 2-3 formula verifier for Marxist-Leninist Political Economy | [`active/`](../skills/active/)<br>`andrej-karpathy/`<br>`anthropics/`<br>`deeptutor-eduhub/`<br>`scientific-agent-skills/` | Module workspace rules in `kinh-te-chinh-tri-mac-lenin/.agents/rules/` (adapted charter & grounding; excluded from `instructions/rules/`) |
| [`os-lecturer`](active/os-lecturer/agent.md) | PTIT OS Lecturer & Examiner | Specialized 3-mode (`LEARN`, `PRACTICE & INSPECT`, forced-`GUIDED` `GUIDE`) Operating Systems lecturer, Written Essay & `mastery-loop` MCQ/Viva (`Nhịp A`) examiner, `1`-turn trace/code/essay inspector, visual lab orchestrator, and opt-in retention coach | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`anthropics/`<br>`deeptutor-eduhub/`<br>`scientific-agent-skills/` | Module workspace rules in `operating-system/.agents/rules/` (adapted charter & grounding; excluded from `instructions/rules/`) |

### Archived Agents

| Agent | Archetype / Focus | Description | Skill Families | Rules |
| --- | --- | --- | --- | --- |
| [`database-architect`](archive/database-architect/agent.md) | Data & SQL Architect | Retired relational data modeler and SQL engineer for ER/EER design, 1NF-BCNF normalization, DDL/triggers, and parity audits | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`diagram-skills-package/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md)<br>[`task-workflow-and-construction`](../rules/active/task-workflow-and-construction.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |
| [`omni`](archive/omni/agent.md) | Meta-Orchestrator | Retired domain-agnostic meta-orchestrator replaced by platform default main agent and `directive-architect` | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`humanizer/`<br>`anthropics/`<br>`diagram-skills-package/`<br>`scientific-agent-skills/`<br>`ui-ux-pro-max-skill/`<br>`reuseforge-standalone-bundle-v1.0.0/`<br>`orca/`<br>`ppt-master/`<br>`AI-Research-SKILLs/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`task-workflow-and-construction`](../rules/active/task-workflow-and-construction.rule.md)<br>[`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`file-folder-organization`](../rules/active/file-folder-organization.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |
| [`software-lifecycle-architect`](archive/software-lifecycle-architect/agent.md) | Systems Architect | Retired systems architect governing requirements, OOA/OOD architecture, inside-out coding, and reviews | [`active/`](../skills/active/)<br>`superpowers/`<br>`andrej-karpathy/`<br>`anthropics/`<br>`diagram-skills-package/`<br>`reuseforge-standalone-bundle-v1.0.0/`<br>`scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md)<br>[`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md)<br>[`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md)<br>[`task-workflow-and-construction`](../rules/active/task-workflow-and-construction.rule.md)<br>[`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md)<br>[`file-folder-organization`](../rules/active/file-folder-organization.rule.md)<br>[`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |

## Maintenance Rules

1. Register each new agent specification in `Agent Catalog by State` under its corresponding lifecycle state table (`active/` or `archive/`).
2. Manage source tiers exclusively within this `INDEX.md` document (`Tier 5` for `active/`, `Tier 6` for `archive/`). Never record tier metadata inside individual `agent.md` files or frontmatter.
3. Mirror active agent definitions from `active/` to `.agents/agents/` when target workspace scaffolding is required; keep `archive/` definitions out of active scaffolding.
4. Keep `Skill Families` and `Rules` strictly as workspace setup guidance (recommend matching skills/families from `instructions/skills/INDEX.md` for manual per-repo installation and copy special local or vendored families such as `active/` or `deeptutor-eduhub/` only when requested); operating agents must use runtime dynamic skill discovery with conflict suppression rather than reading static packaging columns as routing rules.
