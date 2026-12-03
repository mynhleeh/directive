---
name: database-prj-workspace-archive
description: "Archived .agents/ workspace snapshot for the A34Build_DB construction enterprise database term project (2 coordinated agents, 6 numbered database/MySQL rules, and 26 cataloged shared skills)."
version: 1.0.0
tags: [workspace, archive, database, mysql, erd, 3nf, snapshot]
---

# A34Build Construction Database Workspace (`database-prj`)

Archived snapshot of the `.agents/` configuration from `A34Build_DB` (`Tier 6`, historical architecture reference only), built for the PTIT Database Systems term project (`Database [E24-Class 5]`, Team 5) implementing a 29-table `3NF` MySQL 8.0+ (`InnoDB`, `utf8mb4_unicode_ci`) schema with 15 indexes, 14 business-rule triggers, 10 queries, and negative verification tests.

## Context & System Coupling

- **Dual-Agent Coordination (`agents/`):** `db-architect` handles Chen ER/EER modeling, `1NF -> 3NF` normalization proofs, MySQL DDL/triggers/queries, and cross-artifact audits across 4 modes, while `db-academic-mentor` serves as a read-only Socratic tutor and Phase 4 oral-defense examiner (`20%` individual grade) invoked only on explicit request.
- **Numbered 6-Rule Chain (`rules/`):** Rules `00-core-charter` through `05-general-workflow` enforce 4-tier academic grounding, requirements abstraction purity, Chen ER/EER fidelity, MySQL `DECIMAL` + `PK_/FK_/UQ_/CK_/IDX_/TRG_` + `SQLSTATE '45000'` trigger discipline, source attribution, and micro-unit delivery.
- **External Workspace Directories Referenced at Runtime:** `academic/` (brief, topic list, 3 textbooks, 6 lecture slides), `docs/phase2/` & `docs/phase3/` (`erd/`, `schema/`, `schema-3nf/`, `media/` screenshots, Pandoc/XeLaTeX reports), and `sql/` (`01_schema_ddl.sql` through `06_rule_verification_tests.sql`, `SQL_workbench.mwb`).
- **Architectural Lesson Learned:** Preserving `db-architect` alongside `db-academic-mentor` and Rules `00`–`05` keeps the phase-by-phase DB modeling workflow (`Conceptual -> 3NF -> MySQL + Defense`) intact, whereas isolating the architect role into a standalone generic agent lost the academic defense and rule-numbering coupling.

## Used Skills

All `26` workspace skills already exist in `directive`'s shared catalog (`0` project-only skill folders retained):

| Source Group | Count | Skills Used |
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
