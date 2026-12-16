---
trigger: glob
globs: "**/*"
description: "Vault-calibrated mechanical standards for naming, delimiter hierarchy, version/compound dots, and system hygiene across the Second Brain vault, with zero depth caps and zero forced subfolders."
---

# File and Folder Organization Rules

Defines deterministic naming and directory hygiene standards for creating, renaming, moving, or auditing files and folders in the Second Brain vault. Full definitions and examples live in `vault-docs/naming-rules.md`.

## 1. Vault Scope Overrides (Mandatory Precedence)

Apply the mechanical standards in Sections 2 through 5 subject to these 4 non-negotiable vault overrides:

1. **New, Renamed, or Moved Items Only (ADR 18):** Enforce the 4 verification gates strictly on names being **newly created**, **renamed**, or **moved**. Existing files and folders with uppercase letters, spaces, or diacritics (such as legacy records in `04-resources/vault/`) are tolerated and valid; never rename, delete, or report them as errors unless the user asks for an informational read-only report.
2. **PARA Scope Rules (ADR 17, Option A):**
   - `01-actions-cloud/`: Enforce allowed character set (Section 2.3) and no new `.lnk`/OS junk (Override #4) only; delimiter hierarchy, language policy, subfolder structure, depth, and `README.md` are unconstrained/optional.
   - `02-modules/`: Enforce allowed characters, delimiter hierarchy, language policy, singular module folder naming (`name` equal to Notion `modules.db` title), max-1 `README.md` rule when present, and no new `.lnk`/OS junk (Override #4); depth, internal subfolder layout, and loose files at `02-modules/<name>/` are unconstrained, and creating `README.md` is optional.
   - `04-resources/`: Enforce allowed characters, delimiter hierarchy, language policy, folder-note limits (Section 4), and no new `.lnk`/OS junk (Override #4); **no depth limit** and **no mandatory subfolder or pool hierarchy** (files may sit directly under `04-resources/<item>/` without creating `docs/`/`references/`, and topical subfolders such as `avatar/` or `latex/` are permitted).
   - **System & Area Locations:** `03-areas/<area>.md` holds flat area dashboards; `vault-docs/` holds schema/naming/template/ADR references (including `NN-snake_case.md` ADRs); `04-resources/repos.csv` and `<bucket>/README.md` sit directly at their bucket roots.
3. **Archive & `README.md` Exception (ADR 16, 2A, `vault-schema.md`):**
   - `99-archive/` is flat at Level 1 (`99-archive/<item>/`) so `dataviewjs` scans top-level `<item>/README.md` notes and single-move archiving needs no wrapper folders; never create semester, year, or type subfolders under `99-archive/`.
   - When moving an item into `99-archive/<item>/`, validate only the top-level `<item>/` folder name and `README.md` frontmatter. Leave internal files, depth, and subfolders inside `99-archive/<item>/` unchanged by default; reorganize or rename inside `99-archive/<item>/` only upon explicit user instruction.
   - Folder notes MUST be named `README.md` (uppercase exception required by Obsidian `folder-notes` and `dataviewjs`; never rename `README.md` to lowercase or `overview.md`).
4. **No New Shortcuts or OS Junk (ADR 10):** Never create new `.lnk`, `desktop.ini`, `.DS_Store`, or `Thumbs.db` files anywhere across 01–99. Leave all owner-existing `.lnk` (such as `origin-source.lnk`) and `desktop.ini` files untouched (0 deletions).

## 2. Mechanical Naming & Delimiter Hierarchy

### 2.1. Delimiter Hierarchy (Single Source of Truth)

| Semantic Parts | Syntax | Rule | Vault Examples |
| --- | --- | --- | --- |
| Single-part (1 part) | Pure `kebab-case` | Join words with `-` only | `discrete-math`, `computer-network`, `phap-luat-dai-cuong` |
| Multi-part (>= 2 independent parts: `[prefix/date]-[entity]-[category]-[suffix]`) | Hybrid outer `kebab-case`, inner `snake_case` | Separate independent parts with `-`; join words inside each part with `_` | `01-system_architecture`, `2026_03_31-annual_summary.pdf` |

### 2.2. Sequences & Dates

- Zero-pad sequences: 01..99 for < 100 items; 001..999 for >= 100 items (`nn-<content_part>`).
- Standalone dates use ISO 8601 (`YYYY-MM-DD`). Multi-part names use `YYYY_MM_DD-<content_name>` or `YYYY_MM-<content_name>`.

### 2.3. Allowed Character Set

- **Allowed:** Lowercase ASCII a-z, digits 0-9, `-`, `_`, and `.` (for extension separator, compound extensions such as `.tar.gz`, and version numbers such as `v7.8.1.xlsm` or `firmware-v2.1.tar.gz`; avoid trailing dots or `..`).
- **Forbidden (on new/renamed/moved names):** Spaces, uppercase A-Z (except `README.md`), special symbols (`@`, `#`, `$`, `%`, `&`, `*`, `(`, `)`, `+`, `=`, `[`, `]`, `{`, `}`), and accented Unicode characters.

### 2.4. Language Policy (Language Tiers)

Applies two local naming-language priority tiers (unrelated to document-source rankings):

- **Language Tier 1 — English-First Default:** Technical English (`computer-architecture`, `discrete-math`, and optional generic category folders).
- **Language Tier 2 — Identity Preservation:** Unaccented lowercase ASCII native names only when English translation breaks official record matching (`phap-luat-dai-cuong`, `kinh-te-chinh-tri-mac-lenin`).

## 3. Optional Functional Folder Vocabulary (No Depth Cap)

Depth is unconstrained across `01-actions-cloud/`, `02-modules/`, `04-resources/`, and inside `99-archive/<item>/`. Never create empty subfolders or force small/single-file `<item>/` directories into subfolders. When you choose to group generic materials inside `<item>/`, prefer these plural English nouns (topical names such as `avatar/`, `latex/`, `music/` are also valid under Section 2):

| Suggested Pool | Form | Scope |
| --- | --- | --- |
| `docs/` | Plural | Guides, notes, summaries, minutes |
| `references/` | Plural | Textbooks, external manuals, standards |
| `slides/` or `presentations/` | Plural | Lecture or presentation decks |
| `assessments/` or `exams/` | Plural | Exams, tests, rubrics, answer keys |
| `exercises/` or `assignments/` | Plural | Practice sets, labs, essays |
| `images/` or `media/` | Plural | Figures, photos, audio, video |
| `templates/` | Plural | Document scaffolds and templates |
| `reports/` | Plural | Progress and acceptance reports |
| `data/` or `datasets/` | Collective | Spreadsheets, raw experimental data |
| `archive/` | Singular | Historical retired files |

## 4. Folder Notes & System Hygiene

1. Allow at most 1 optional folder note (`README.md`) at each `<item>/` root (plus bucket dashboards at `02-modules/`, `04-resources/`, and `99-archive/`).
2. Direct files at `<item>/` root and deeply nested subfolders are both permitted; never add new `.lnk` shortcuts or OS junk (ADR 10).

## 5. Four Verification Gates (On New, Renamed, or Moved Targets)

| Gate | Requirement & Vault Scope | Valid Example | Violating Example |
| --- | --- | --- | --- |
| 1. Delimiter | 1-part uses `-` only (`kebab-case`); >= 2-part uses `-` between parts and `_` inside parts (exempt in `01-actions-cloud/`). | `discrete-math`, `01-system_architecture` | `discrete_math`, `01-system-architecture` |
| 2. ASCII, Dots & Language | Lowercase unaccented ASCII only; `.` allowed for extensions, compound extensions (`.tar.gz`), and version tokens (`v7.8.1.xlsm`); `README.md` folder-note exception; ADR 18 legacy tolerance; Language Tier 1/2 (`01-actions-cloud/` enforces ASCII/dots only, language optional). | `firmware-v2.1.tar.gz`, `phap-luat-dai-cuong/` | `Pháp-Luật/`, `report..md` |
| 3. Folder Note, Scope & ADR 10 Hygiene | At most 1 `README.md` at `<item>/` root; no new `.lnk` or OS junk anywhere (ADR 10); `99-archive/` stays flat at Level 1 (`99-archive/<item>/`) with internal tree unchanged on move (2A); `02-modules/` folder name singular matching `modules.db`. Depth is unconstrained and loose files at `<item>/` are allowed. | `99-archive/old-course/README.md` | `99-archive/2025/old-course/`, new `desktop.ini` |
| 4. Date Format | Multi-part dates follow `YYYY_MM_DD-<content>` or `YYYY_MM-<content>` (exempt in `01-actions-cloud/` and `02-modules/`). | `2026_03_31-annual_summary.pdf` | `2026_03_31-annual-summary.pdf` |
