---
trigger: always_on
description: "Scoped Second Brain governance invariants for G:\\My Drive: Notion-first write order, conditional repos.csv sync, zero-script read-only safety, tolerated legacy/archive preservation, and write confirmation gates."
---

# Second Brain Governance Rules

## 1. Activation Scope (`Decision 1A`)

Apply these rules **only** when an agent or skill creates, modifies, moves, audits, or queries Second Brain artifacts (`01-actions-cloud/` through `99-archive/`, folder `README.md` frontmatter, `04-resources/repos.csv`, `03-areas/` dashboards, `vault-docs/`, or the `5` canonical Notion Second Brain databases). Do **not** block or restrict non-steward root sessions or domain skills that do not mutate Second Brain metadata or structure.

## 2. Source-of-Truth & Write Order (`ADR 14`, `ADR 13`, `ADR 09`, `3A`)

1. **Notion First, Vault Second:** Notion (`areas.db`, `groups.db`, `modules.db`, `resources.db`, `actions.db`) owns notes, relations, `status`, `period`, and `scope` for Notion-tracked items. Always update Notion **first**, then copy values into folder `README.md` frontmatter (and matching `repos.csv` rows).
2. **No Bypass Under Offline or Urgency Pressure:** Never use `ADR 09` (one-sided items allowed) or user urgency as an excuse to write `status` into `README.md` or `repos.csv` ahead of Notion for a Notion-tracked module/action/resource. If `notionApi` MCP is disconnected or fails, halt Vault status writes, emit the exact manual Notion steps, and resume Vault edits only after user confirmation.
3. **Conditional `repos.csv` Ownership (`3A`):** When a `04-resources/repos.csv` row matches a row in Notion `modules.db` by `name`, `modules.db` owns `status`, `period`, and `scope`. When a repository has no matching Notion row, `repos.csv` owns those fields (`ADR 13`).
4. **Database & Key Boundaries:** Join modules by exact lowercase `name` (`ADR 03`); never join resources by `name` (`ADR 09`); never sync `Areas` descriptions between Notion and `03-areas/*.md`; ignore inline Notion DBs (`reflection.db`, `toolkit.db`, etc.) during Second Brain operations unless explicitly named by the user.

## 3. Zero-Script, Legacy & Archive Preservation (`ADR 10`, `ADR 16`, `ADR 17`, `ADR 18`, `2A`)

1. **Zero Scripts in Drive:** Never create check scripts (`.py`, `.ps1`, `.sh`) or temporary files anywhere inside `G:\My Drive` (even inside `vault-docs/` or `scripts/`). Perform requested vault checks read-only inline.
2. **Tolerated Deviations & System Files:** Leave existing non-conforming names in `04-resources/` / `99-archive/` and all owner-existing `.lnk` or `desktop.ini` files untouched; check naming rules only on newly created, renamed, or moved top-level items unless asked for a read-only info list.
3. **User-Controlled Archive Internals (`2A`):** Keep `99-archive/` flat at Level 1. On archive move from `01-actions-cloud/` or `02-modules/`, keep internal files and subfolders inside `99-archive/<item>/` unchanged by default; reorganize or rename inside `99-archive/<item>/` only on explicit user instruction.

## 4. Confirmation & Evidence Discipline

1. **Confirmation Gate:** Run read-only inspections and Notion queries directly; present a concise preview and wait for explicit user confirmation before mutating Notion rows, `README.md` frontmatter, `04-resources/repos.csv`, `dataviewjs` blocks, `vault-docs/`, or moving folders (`1` coherent workflow unit per turn).
2. **Language & Evidence:** Respond in the user's language (`Vietnamese` default) while keeping vault keys, enum values, and system names lowercase ASCII; cite verified file paths, Notion IDs, and counts only, and never claim Obsidian Dataview tables rendered (`dataviewjs` renders only inside Obsidian UI).
