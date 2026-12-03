---
name: pfms-oop-workspace-archive
description: "Archived .agents/ workspace snapshot for the Personal Finance Management System (PFMS) OOP course project (2 coordinated agents, 10 numbered Java/OOAD/financial rules, srs-audit project skill, and deduplicated skill manifest)."
version: 1.0.0
tags: [workspace, archive, pfms-oop, java, ooad, snapshot]
---

# PFMS OOP Project Management Workspace (`pfms-oop`)

Archived snapshot of the `.agents/` configuration from `pfms_oop-prj_mng` (`Tier 6`, historical architecture reference only). The project separated resource management (`pfms_oop-prj_mng`) from the Java/JavaFX application source repository (`pfms-oop`) so coursework references, textbooks, and AI governance stayed outside application Git history.

## Context & System Coupling

- **Dual-Agent Coordination (`agents/`):** `finance-expert` acts as Chief Systems Architect & Lead Software Engineer across 4 lifecycle modes (`ANALYZE & SPECIFY`, `DESIGN`, `CODE & MENTOR`, `ARCHITECTURE REVIEW`), while `academic-mentor` acts as Socratic OOP Tutor & 100-point Defense Examiner; `finance-expert` executes directly by default and delegates to `academic-mentor` only on explicit request.
- **Interconnected 10-Rule Governance (`rules/`):** Rules `00-core-charter` through `09-pedagogical-code-implementation` cross-reference one another to enforce 4-tier academic grounding, `WHAT`/`OOA`/`OOD` abstraction boundaries, Inside-Out Java layering (`BigDecimal` + `RoundingMode.HALF_EVEN` + JUnit 5 5-group matrix), micro-unit turns, and scaffold-first authoring.
- **External Workspace Directories Referenced at Runtime:** `academic/` (rubrics, milestones 1–6, coursebook, slides Ch. 00–09), `reference/` (`Clean Architecture`, `Effective Java`, `Fowler PEAA`), `backup/` (read-only snapshots), and `<branch-dir>/` (`docs/`, `main/src/main/java/com/pfms/`, `main/src/test/java/com/pfms/`).
- **Architectural Lesson Learned:** Generalizing single pieces out of context erased the two-agent handoff and numbered `00`–`09` cross-references; archiving the coupled `agents/` + `rules/` + project-only `skills/` together preserves full system design rationale.

## Retained Project-Specific Skill

- [`skills/srs-audit/SKILL.md`](skills/srs-audit/SKILL.md): Audits Vietnamese SRS Markdown files (`00` to `11`) against wording tells, technical standards, and cross-file consistency rules tied directly to `<branch>/docs/software-requirement-specification/` and Rule `06`.

## Used Skills

Rather than duplicating `42` reusable skill directories inside this archive, shared skills are referenced from `directive` (`40` catalog matches + `1` promoted skill + `1` third-party note):

| Source Group | Count | Skills Used |
| --- | --- | --- |
| `instructions/skills/active/` | 6 | `commit-slicer` (promoted from this project), `conversation-export`, `grounding-source-finder`, `skill-forge`, `tech-mentor`, `technical-doc-author` |
| `instructions/skills/archive/` | 1 | `code-architect-auditor` |
| `external/superpowers/` | 14 | `brainstorming`, `dispatching-parallel-agents`, `executing-plans`, `finishing-a-development-branch`, `receiving-code-review`, `requesting-code-review`, `subagent-driven-development`, `systematic-debugging`, `test-driven-development`, `using-git-worktrees`, `using-superpowers`, `verification-before-completion`, `writing-plans`, `writing-skills` |
| `external/ui-ux-pro-max-skill/` | 7 | `banner-design`, `brand`, `design`, `design-system`, `slides`, `ui-styling`, `ui-ux-pro-max` |
| `external/Auto-Empirical-Research-Skills/` | 7 | `auto-deep-research-guide`, `csv-data-analyzer`, `exa-search`, `gpt-researcher-guide`, `latex-tables`, `mermaid-diagram-guide`, `plantuml-guide` |
| `external/anthropics/` | 2 | `doc-coauthoring`, `xlsx` |
| `external/deeptutor-eduhub/` | 2 | `grill-me`, `socratic-tutor` |
| `external/humanizer/` | 1 | `humanizer` |
| `external/andrej-karpathy/` | 1 | `karpathy-guidelines` |
| Third-party (unpinned MIT) | 1 | `plantuml-diagram-generator` (Jeremy Longshore; omitted from archive copy) |
