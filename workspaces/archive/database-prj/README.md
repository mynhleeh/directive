---
name: database-prj-workspace-archive
description: "Archived agent setup for the A34Build_DB construction database project."
version: 1.0.0
tags: [workspace, archive, database, mysql, erd, 3nf, snapshot]
---

# A34Build Construction Database Workspace (`database-prj`)

Archived snapshot of the `.agents/` setup for the PTIT Database Systems project. It is a historical reference only (`Tier 6`). The project built a MySQL 8.0+ database with 29 tables, 15 indexes, 14 business-rule triggers, 10 queries, and negative tests.

## Purpose and scope

This archive preserves the project’s agent and rule setup. It records how the team organized database design work across project phases.

## Configuration

| Resource | Purpose |
| --- | --- |
| `.agents/agents/db-architect/` | Designs and checks the database from ER/EER models through MySQL |
| `.agents/agents/db-academic-mentor/` | Provides read-only tutoring and oral-defense practice when explicitly requested |
| `.agents/rules/00-core-charter.rule.md` through `.agents/rules/05-general-workflow.rule.md` | Set the project’s academic, modeling, MySQL, citation, and work-step rules |

## Shared skills

The workspace used 26 skills from the shared catalog. No project-only skill folders were kept in this archive.

| Source group | Count | Skills |
| --- | --- | --- |
| `instructions/skills/active/` | 3 | `grounding-source-finder`, `tech-mentor`, `technical-doc-author` |
| `instructions/skills/archive/` | 1 | `code-architect-auditor` |
| `external/superpowers/` | 5 | `brainstorming`, `systematic-debugging`, `test-driven-development`, `using-superpowers`, `verification-before-completion` |
| `external/Auto-Empirical-Research-Skills/` | 5 | `anti-hallucination` (folder `dont-lie`), `deep-audit`, `large-document-reader`, `submission-prep`, `verification-loop` |
| `external/deeptutor-eduhub/` | 4 | `doc-drill`, `grill-me`, `public-speaking-rehearsal`, `socratic-tutor` |
| `external/anthropics/` | 3 | `doc-coauthoring`, `docx`, `pdf` |
| `external/diagram-skills-package/` | 3 | `d2-erd`, `dbdiagram`, `erd` |
| `external/humanizer/` | 1 | `humanizer` |
| `external/andrej-karpathy/` | 1 | `karpathy-guidelines` |

## Workspace-specific details

The project was for Database [E24-Class 5], Team 5. Its database used 3NF, InnoDB, and `utf8mb4_unicode_ci`.

The `db-architect` handled Chen ER/EER models, normalization from 1NF to 3NF, MySQL DDL, triggers, queries, and checks across project outputs. The `db-academic-mentor` was a read-only tutor and Phase 4 oral-defense examiner. The defense was worth 20% of each student’s grade.

The six rules, `00-core-charter` through `05-general-workflow`, covered academic sources, requirements, Chen ER/EER modeling, MySQL `DECIMAL` values, naming prefixes (`PK_`, `FK_`, `UQ_`, `CK_`, `IDX_`, `TRG_`), SQLSTATE `45000` triggers, citations, and small work units.

At runtime, the workspace referenced `academic/` for the project brief, topic list, three textbooks, and six lecture slide decks; `docs/phase2/` and `docs/phase3/` for ER diagrams, schemas, screenshots, and reports; and `sql/` for the numbered SQL files and `SQL_workbench.mwb`.

Keeping both agents and all six linked rules together preserved the project flow from conceptual design to 3NF, MySQL, and oral defense. A standalone database architect had lost the tutor handoff and rule links.
