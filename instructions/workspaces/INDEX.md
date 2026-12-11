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
| [`active/`](active/) | Git-tracked 1:1 mirrors of live external module/project harness trees (`.agents/`, plus `.github/` where the workspace deploys it) | `Tier 5` | 2 workspaces | Operational Role: Workspace Governance for their matching live modules (one synchronized pair per deployed harness tree) |
| [`archive/`](archive/) | Self-contained historical snapshots of completed project `.agents/` systems | `Tier 6` | 2 workspaces | Historical architecture reference only; excluded from active scaffolding defaults |

## Workspace Catalog by State

### Active Workspaces

| Workspace / Project | Description |
| --- | --- |
| [`operating-system`](active/operating-system/README.md) | PTIT Operating Systems lecturer (`v2.4.0`), kernel algorithm simulator, complete `LEARN` mode, and `Deep Mastery` `BFS+DFS` practice system |
| [`kinh-te-chinh-tri-mac-lenin`](active/kinh-te-chinh-tri-mac-lenin/README.md) | PTIT Political Economy lecturer (`v2.9.0`), source-preserving `.agents/` bundle with synchronized root `AGENTS.md` (Antigravity) and `AGENTS.override.md` (Codex) entry points plus independent `.codex/` native registration, one continuous session with an explicit User Scope — teach then drill the same scope (`mastery-loop v1.4.0` Timing × Progression routing), continuous-weight `hotspots` drill ordering, 6-chapter local `P<part>-K<n>` map (Ch. `6` = `14` units), `mcq-bank` (`nqc`/`465`/`689`/`1-6`, `--unit`/`--balanced`), `error-bank` & opt-in Leitner `review-queue`, `side-summary` CLI, and `econ-calc` |

### Archived Workspaces

| Workspace / Project | Description |
| --- | --- |
| [`database-prj`](archive/database-prj/README.md) | MySQL 8.0+ construction enterprise DB (`A34Build_DB`, 29 tables in 3NF, 14 triggers) with dual-agent modeling and defense coaching |
| [`pfms-oop`](archive/pfms-oop/README.md) | Java/JavaFX OOP personal finance project with dual-agent mentoring, 10 lifecycle rules, and SRS audit |

## Maintenance Rules

1. Keep `instructions/workspaces/` strictly for multi-component, domain-coupled bundles: a `README.md` plus one directory per deployed harness tree, which may take the dual-harness shape (`.agents/` with `agents/` + `rules/` + optional `scripts/`, and `.github/` with `agents/` + `instructions/` + payload when the live workspace deploys it) or the flat single-tree shape (`agents/` + `rules/` + optional `scripts/` directly at the bundle root). Store standalone reusable components in `instructions/agents/`, `instructions/rules/`, and `instructions/skills/`.
2. Never duplicate shared skills from `instructions/skills/` inside a workspace bundle; list shared and third-party skills in the bundle's `README.md` (`## Used Skills`) and retain files under `skills/` only for project-specific skills absent from the shared catalog.
3. Maintain exactly one synchronized pair per deployed harness tree for `active/` bundles, in whichever shape the live workspace deploys: the flat form maps `instructions/workspaces/active/<name>/` to the live `.agents/`, and the dual-harness form maps `instructions/workspaces/active/<name>/.agents/` to the live `.agents/` and `instructions/workspaces/active/<name>/.github/` to the live `.github/`. Never keep a third copy of the same tree. When a project or course finishes, harvest/move it into `archive/` (`Tier 6`) and update this index.
4. Manage source tiers exclusively within this `INDEX.md` document (`Tier 5` for `active/`, `Tier 6` for `archive/`). Never record tier metadata inside individual agent or rule files.
