---
name: pfms-oop-workspace-archive
description: "Archived setup for the PFMS OOP course project."
version: 1.0.0
tags: [workspace, archive, pfms-oop, java, ooad, snapshot]
---

# PFMS OOP Project Management Workspace (`pfms-oop`)

This archive preserves the `.agents/` setup from `pfms_oop-prj_mng`. It is a historical reference (Tier 6). The project kept course resources and AI instructions in `pfms_oop-prj_mng`, separate from the Java/JavaFX application repository `pfms-oop`.

## Purpose and scope

This bundle preserves the project agents, rules, and project-specific SRS audit skill. It references shared skills instead of copying them.

## Configuration

| Resource | Purpose |
| --- | --- |
| `.agents/agents/finance-expert/` | Leads system design and software development |
| `.agents/agents/academic-mentor/` | Supports OOP study and defense preparation |
| `.agents/rules/` | Contains ten project rules, from `00-core-charter` to `09-pedagogical-code-implementation` |
| [`.agents/skills/srs-audit/SKILL.md`](.agents/skills/srs-audit/SKILL.md) | Checks project SRS documents against project rules |

## Shared skills

The archive references 42 reusable skill entries instead of copying their folders.

| Source group | Count | Skills |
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
| Third-party, unpinned MIT | 1 | `plantuml-diagram-generator` (not copied into the archive) |

The 42 entries include 40 catalog matches, one skill promoted from this project, and one third-party skill note.

## Workspace-specific details

The `finance-expert` has four modes: `ANALYZE & SPECIFY`, `DESIGN`, `CODE & MENTOR`, and `ARCHITECTURE REVIEW`. It works directly by default and asks for the `academic-mentor` only when requested. The mentor supports OOP learning and a 100-point project defense.

The ten rules cover academic sources, requirements and design layers (`WHAT`, `OOA`, and `OOD`), Java implementation, small work units, and scaffold-first writing. They also require `BigDecimal`, `RoundingMode.HALF_EVEN`, and a JUnit 5 test matrix with five groups.

The `srs-audit` skill checks Vietnamese SRS Markdown files `00`–`11` for wording, technical standards, and consistency. It is tied to `<branch>/docs/software-requirement-specification/` and Rule `06`.

At runtime, the workspace refers to:

- `academic/`: rubrics, milestones 1–6, coursebook, and slides for Chapters 00–09.
- `reference/`: *Clean Architecture*, *Effective Java*, and Fowler’s *Patterns of Enterprise Application Architecture*.
- `backup/`: read-only snapshots.
- `<branch-dir>/`: project documents and Java source and test files.

Keeping both agents, all ten rules, and the project skill together preserves their handoffs and cross-references. Separating the resource workspace from the application repository also keeps course materials and AI instructions out of the application’s Git history.

### Archive limits

The third-party `plantuml-diagram-generator` is listed for reference but was not copied into the archive.
