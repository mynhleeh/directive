---
name: workspaces-index
description: "Index, lifecycle state, and source-trust classification for cohesive domain/project harness bundles (.agents/, .github/) under instructions/workspaces/ (active, archive). Read to locate complete project systems and archived workspace snapshots."
version: 1.2.0
tags: [workspaces, index, tiers, lifecycle, snapshots, bundles]
metadata:
  author: "directive"
  scope: "All cohesive active and archived workspace bundles under instructions/workspaces/"
---

# Workspaces Index

Catalog, lifecycle state, and source-trust classification for complete, domain-coupled workspace bundles that mirror each harness tree their live workspace deploys, under `instructions/workspaces/`. Canonical definitions of the 6-tier trust scale live in [README.md](../../README.md).

## Lifecycle State & Source Trust Overview

| Lifecycle State | Focus & Provenance | Tier | Count | Notes |
| --- | --- | --- | --- | --- |
| [`active/`](active/) | Git-tracked 1:1 mirrors of live external module/project harness trees (`.agents/`, plus `.github/` where the workspace deploys it) | `Tier 5` | 2 workspaces | Operational Role: Workspace Governance for each matching live workspace (one synchronized pair per deployed harness tree) |
| [`archive/`](archive/) | Self-contained historical snapshots of completed project harness systems | `Tier 6` | 4 workspaces | Historical architecture reference only; excluded from active scaffolding defaults |

## Workspace Catalog by State

### Active Workspaces

| Workspace / Project | Description |
| --- | --- |
| [`computer-network`](active/computer-network/README.md) | Active Computer Network (`cn-mentor`) bilingual study and English MCQ exam-prep workspace with `3` adapted rules, syllabus map, and Python protocol-math toolkit |
| [`second-brain`](active/second-brain/README.md) | Active Second Brain steward for PARA vault administration across files and five canonical Notion databases, with mirrored `.agents/` and OpenCode configuration |

### Archived Workspaces

| Workspace / Project | Description |
| --- | --- |
| [`database-prj`](archive/database-prj/README.md) | MySQL 8.0+ construction enterprise DB (`A34Build_DB`, 29 tables in 3NF, 14 triggers) with dual-agent modeling and defense coaching |
| [`kinh-te-chinh-tri-mac-lenin`](archive/kinh-te-chinh-tri-mac-lenin/README.md) | PTIT Political Economy lecturer (`v2.9.0`) with three adapted rules, a six-chapter syllabus map, multi-bank MCQ calibration, deterministic course scripts and tests, Codex registration, and DeepSeek Harness preset |
| [`operating-system`](archive/operating-system/README.md) | PTIT Operating Systems lecturer (`v2.4.0`), kernel algorithm simulator, complete `LEARN` mode, and `Deep Mastery` `BFS+DFS` practice system |
| [`pfms-oop`](archive/pfms-oop/README.md) | Java/JavaFX OOP personal finance project with dual-agent mentoring, 10 lifecycle rules, and SRS audit |

## Maintenance Rules

1. Keep `instructions/workspaces/` strictly for multi-component, domain-coupled bundles: a `README.md` plus one directory per deployed harness tree. Store agent configuration in `.agents/`, with `agents/`, `rules/`, and optional `skills/` and `scripts/` subdirectories. A bundle may also include `.github/` with `agents/`, `instructions/`, and payload when the live workspace deploys it. Store standalone reusable components in `instructions/agents/`, `instructions/rules/`, and `instructions/skills/`.
2. Never duplicate shared skills from `instructions/skills/` inside a workspace bundle; list shared and third-party skills in the bundle's `README.md` (`## Used Skills`) and keep only project-specific skills absent from the shared catalog under `.agents/skills/`.
3. Maintain exactly one synchronized pair per deployed harness tree for `active/` bundles, in whichever shape the live workspace deploys: the flat form maps `instructions/workspaces/active/<name>/` to the live `.agents/`, and the dual-harness form maps `instructions/workspaces/active/<name>/.agents/` to the live `.agents/` and `instructions/workspaces/active/<name>/.github/` to the live `.github/`. Never keep a third copy of the same tree. When a project or course finishes, harvest/move it into `archive/` (`Tier 6`) and update this index.
4. Manage source tiers exclusively within this `INDEX.md` document (`Tier 5` for `active/`, `Tier 6` for `archive/`). Never record tier metadata inside individual agent or rule files.
