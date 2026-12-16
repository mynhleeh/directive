---
trigger: glob
globs: "**/*"
description: "Mechanical, context-neutral standards for file and folder naming, delimiter hierarchy, language policy, depth limits, plural categories, and root hygiene across workspace storage."
---

# File and Folder Organization Rules

Mechanical, deterministic conventions for naming, organizing, and cleaning files and folders across any digital workspace. Every rule yields a binary Pass/Fail check. All path and filename examples below are illustrative; preserve existing host framework conventions when working inside an established repository.

## 1. Naming Standards

### 1.1. Delimiter Hierarchy (Single Source of Truth)

| Semantic Parts | Syntax | Rule | Illustrative Examples |
| --- | --- | --- | --- |
| Single-part (1 entity, domain, or category) | Pure `kebab-case` | Join words with `-` only | `quarterly-review`, `risk-controls`, `quy-che-noi-bo` |
| Multi-part (2 or more independent parts: sequence, date, scope, or suffix) | Hybrid outer `kebab-case`, inner `snake_case` | Separate independent parts with `-`; join words inside each part with `_` | `01-executive_summary.md`, `2026_03_31-quarterly_review.pdf`, `unit_alpha-test_suite` |

### 1.2. Sequence Numbers, Dates & Character Set

1. **Sequence numbers:** Zero-pad for lexicographical sorting — at least 2 digits under 100 items (01..99), at least 3 digits for 100 or more (001..999). Format as `nn-<content_name>` (illustrative: `01-executive_summary.md`).
2. **Temporal tokens:** Treat each date or month as 1 independent part:
   - Standalone dated file or folder: ISO 8601 (`YYYY-MM-DD`).
   - Multi-part name: `YYYY_MM_DD-<content_name>` or `YYYY_MM-<content_name>` (illustrative: `2026_03-quarterly_review`).
3. **Allowed character set:** Lowercase ASCII letters a–z, digits 0–9, `-`, `_`, and `.` (for file extensions only). Prohibit spaces, uppercase A–Z, special characters (`@`, `#`, `$`, `%`, `&`, `*`, `(`, `)`, `+`, `=`, `[`, `]`, `{`, `}`), and accented Unicode characters (transliterate to plain lowercase ASCII).

## 2. Language Policy (Language Tiers)

Applies two local naming-language priority tiers (unrelated to document-source rankings):

1. **Language Tier 1 — English-First Default:** Use English for all functional category folders (illustrative: `docs/`, `references/`, `archive/`), universal technical or operational domains (illustrative: `finance`, `risk-controls`, `release-process`), and status markers.
2. **Language Tier 2 — Identity-Preservation Exception:** Use lowercase, unaccented ASCII-transliterated native names **only** when English translation would lose recognition against an official statutory, institutional, or contract record (illustrative: `quy-che-noi-bo`).

## 3. Directory Depth, Categories & Root Hygiene

1. **Maximum depth (4 levels):** Keep organized storage within 4 levels below its root: Level 1 domain namespace (illustrative: `operations/`) -> Level 2 scope unit (illustrative: `vendor_alpha-phase_01/`) -> Level 3 functional category pool (illustrative: `docs/`) -> Level 4 target file (illustrative: `01-executive_summary.md`).
2. **Plural English category pools:** Name Level 3 functional category folders as plural English nouns, with `archive/` as the sole singular lifecycle exception.

| Illustrative Category | Form | Intended Role |
| --- | --- | --- |
| `docs/` | Plural | Specifications, guides, meeting notes, synthesized documentation |
| `references/` | Plural | External manuals, canonical literature, third-party sources |
| `assets/` or `media/` | Plural | Diagrams, screenshots, figures, audio, and video |
| `templates/` | Plural | Reusable document scaffolds and forms |
| `reports/` | Plural | Periodic reports, acceptance deliverables, summaries |
| `data/` or `datasets/` | Collective | Raw structured records, spreadsheets, measurements |
| `scripts/` or `tools/` | Plural | Deterministic helpers and automation scripts |
| `archive/` | Singular | Historical records whose active lifecycle has ended |

3. **Root hygiene (Level 2 scope units):**
   - Allow at most 1 overview or index file (illustrative: `index.md` or `overview.md`) at a scope unit root.
   - Store all standalone content files inside their matching Level 3 category folder — never floating alongside subdirectories (preserve intentional top-level repository manifests).
   - Remove OS shortcuts (`.lnk`) and ignore or delete display/cache metadata (`desktop.ini`, `.DS_Store`, `Thumbs.db`).

## 4. Verification Table

Every newly created or reorganized path must pass all 6 gates:

| Gate | Requirement | Valid Example | Violating Example |
| --- | --- | --- | --- |
| 1. Delimiter | Satisfies Section 1.1 part-count syntax | `quarterly-review`, `day_29-voice_test_01.mp3` | `quarterly_review`, `day_29-test-voice_01.mp3` |
| 2. Charset & Language | Lowercase ASCII only; Language Tier 1/2 (Section 2) | `quy-che-noi-bo/` | `Quy-Chế-Nội-Bộ/` |
| 3. Date & Sequence | Zero-padded; ISO standalone or `_` inside multi-part date | `2026_03_31-annual_plan.pdf` | `2026_03_31-annual-plan.pdf` |
| 4. Depth | Target file at depth <= 4 under organized storage root | `ops/unit-a/docs/01-overview.md` | `ops/unit-a/docs/sub/extra/file.md` |
| 5. Plurality | Level 3 category uses plural English (except `archive/`) | `references/`, `reports/` | `reference/`, `report/` |
| 6. Root Hygiene | <= 1 index file, 0 floating assets, 0 OS junk | `unit-a/index.md` + `unit-a/docs/a.md` | `unit-a/loose.pdf`, `desktop.ini`, `a.lnk` |
