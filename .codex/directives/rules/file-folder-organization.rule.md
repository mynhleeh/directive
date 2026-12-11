---
trigger: glob
globs: "**/*"
description: "Mechanical, context-neutral standards for naming, delimiter hierarchy, depth capping, and directory hygiene across workspace storage."
---

# File and Folder Organization Rules

Defines mechanical, context-neutral conventions for organizing, naming, moving, and standardizing files and folders across any digital workspace for both human contributors and automated agents.

## 1. Core Axioms

1. **Delimiter Hierarchy:** Hyphens (`-`) separate major semantic parts; underscores (`_`) join constituent words within a single semantic part.
2. **Context-Aware Language:** Default to standard English for international portability; allow ASCII-transliterated native names only when translation causes recognition loss against official institutional records.
3. **Strict Encapsulation:** Never leave raw asset files floating at a scope unit's root directory alongside functional subfolders when they belong to a specific category pool.
4. **Deterministic Predictability:** Express every character, delimiter, depth, and date rule as a binary Pass/Fail check with zero subjective judgment.

## 2. Mechanical Naming Standards and Delimiter Hierarchy

### 2.1. Two-Tier Delimiter Hierarchy

To maximize human readability and automated string parsing, filenames and directories follow two delimiter levels:

- **Macro Delimiter (`-`):** Separates **independent semantic parts** (for example, `[Prefix/Date]-[Entity]-[Category]-[Suffix]`).
- **Micro Delimiter (`_`):** Joins **words inside a single part** whenever a name contains 2 or more semantic parts.

```text
General multi-part structure (>= 2 parts):
[part_one]-[part_two]-[part_three]
  ^          ^          ^
  |          |          +-- Internal words joined with snake_case (_)
  +----------+------------- Parts separated with kebab-case (-)
```

#### Branching Rules by Part Count

| Semantic Parts | Syntax | Delimiter Rule | Neutral Examples |
| --- | --- | --- | --- |
| **Single-part (1 part)** (entity, domain, or category name) | Pure `kebab-case` | Use `-` only to join words | `annual-report`, `risk-controls`, `vendor-contracts`, `luat-doanh-nghiep` |
| **Multi-part (>= 2 parts)** (ordered prefix, date, scope, or suffix) | Hybrid (`kebab-case` outer, `snake_case` inner) | Use `-` between parts and `_` inside each part | `01-system_overview`, `2026_03_31-quarterly_review`, `unit_alpha-test_suite`, `client_portal-release_notes` |

### 2.2. Sequence Numbering

- Zero-pad all sequence numbers to preserve natural lexicographical sorting across filesystems:
  - Sequences under 100 items: minimum 2 digits (`01`, `02`, `03`, ..., `99`).
  - Sequences of 100 or more items: minimum 3 digits (`001`, `002`, ..., `999`).
- Apply the delimiter hierarchy when pairing numbers with descriptive content: `nn-<part_two_content>` (for example, `01-executive_summary.md`, `02-baseline_metrics.pdf`).

### 2.3. Temporal Tokens

- Treat any date or month token as an **independent semantic part**:
  - Standalone date directory or file: ISO 8601 (`YYYY-MM-DD`).
  - Multi-part filename containing a date: join date components with `_` and separate from the content part with `-`: `YYYY_MM_DD-<content_name>` (for example, `2026_03_31-annual_summary_report.pdf`) or month-level `YYYY_MM-<content_name>` (for example, `2026_03-quarterly_review`).

### 2.4. Allowed Character Set

- **Allowed:** Lowercase ASCII letters `a-z`, digits `0-9`, hyphen `-`, underscore `_`, and period `.` (for file extensions only).
- **Strictly Forbidden:**
  - Spaces.
  - Uppercase letters (`A-Z`).
  - Special characters (`@`, `#`, `$`, `%`, `&`, `*`, `(`, `)`, `+`, `=`, `[`, `]`, `{`, `}`).
  - Unicode accented characters (transliterate all non-ASCII letters to plain unaccented ASCII).

## 3. Context-Aware Language Policy

Apply a two-tier priority rule to balance standardization with accurate official record lookup:

```text
[Tier 1: Default]     Standard English (English-first)
        |
        v (Recognition-loss exception)
[Tier 2: Exception]   ASCII-transliterated native name when English translation
                      degrades official record identification
```

### 3.1. Tier 1: English-First Default

Apply English names mandatorily to:

- `100%` of functional category directories (`docs/`, `references/`, `templates/`, `reports/`, `media/`, `data/`, `archive/`).
- Universal technical, operational, or organizational subjects (`finance`, `risk-controls`, `customer-onboarding`, `release-process`).
- Status markers and data categories.

### 3.2. Tier 2: Identity Preservation Exception

Apply ASCII-transliterated native naming only when:

- A statutory title, institutional record, contract entity, or localized module carries a native proper name whose translation causes recognition loss against official records.
- Convert `100%` to **lowercase unaccented ASCII** obeying Section 2 delimiter rules (for example, preserve `luat-doanh-nghiep`, `quy-che-noi-bo`; standardize universal domains in English such as `finance`, `operations`, `analytics`).

## 4. Four-Level Directory Hierarchy

Keep organized workspace storage within a maximum depth of **4 levels** from the organized storage root (unless an existing host framework dictates otherwise):

```text
Level 0: [Workspace Root]
  +-- Level 1: [Domain Namespace]          (e.g., operations/ or archives/)
        +-- Level 2: [Scope / Entity]      (e.g., vendor_alpha-phase_01/ or customer-portal/)
              +-- Level 3: [Category Pool] (e.g., docs/ or references/ - plural nouns)
                    +-- Level 4: [Target]  (e.g., 01-system_overview.md)
```

- **Level 1 (Domain Namespace):** Top-level functional domain (such as `operations`, `research`, `projects`).
- **Level 2 (Scope Unit):** Independent project, module, domain unit, or event container.
- **Level 3 (Functional Category):** Resource purpose pool, named using **plural English nouns** (Section 5).
- **Level 4 (Target Artifact):** Actual content file.

## 5. Pluralization and Functional Category Matrix

Standardize functional category directories as plural English nouns (with `archive/` as the sole lifecycle singular exception), adapting or preserving existing host repository folders when deploying into an established workspace:

| Illustrative Category | Number Form | Intended Role |
| --- | --- | --- |
| `docs/` | Plural | Specifications, guides, meeting notes, synthesized documentation |
| `references/` | Plural | External manuals, canonical literature, third-party source collections |
| `assets/` or `media/` | Plural | Diagrams, screenshots, figures, audio, and video assets |
| `templates/` | Plural | Reusable document scaffolds and boilerplate forms |
| `reports/` | Plural | Periodic reports, acceptance deliverables, progress summaries |
| `data/` or `datasets/` | Collective | Raw structured records, spreadsheets, empirical measurements |
| `scripts/` or `tools/` | Plural | Deterministic helper utilities and automation scripts |
| `archive/` | Singular | Historical records whose active lifecycle has completely ended |

## 6. Root Hygiene Principles

1. **Max-1 Index Rule:** Allow at most **1** overview/index file (such as `overview.md` or `index.md`) at the root of each Level 2 Scope Unit.
2. **No Floating Assets:** Place standalone documents, images, and media files inside their matching Level 3 category folders (`docs/`, `references/`, `assets/`, etc.), never loose alongside subdirectories at a Level 2 scope root (preserving intentional top-level workspace manifests).
3. **Eliminate System Junk and Shortcuts:** Never store OS shortcut files (`.lnk`), and remove or ignore environment display/cache metadata (`desktop.ini`, `.DS_Store`, `Thumbs.db`).

## 7. Violation Comparison and Normalization Table

| Legacy / Violation | Standardized Form | Engineering Rationale |
| --- | --- | --- |
| `quarterly_review` (uses `_` in 1 part) | `quarterly-review` | Single-part name uses pure `kebab-case`. |
| `2022_10_30-modern-operational-plan` | `2022_10_30-modern_operational_plan` | Multi-part name: date (`2022_10_30`) separated by `-` from `_`-joined content (`modern_operational_plan`). |
| `day_29-test-voice_01.mp3` | `day_29-voice_test_01.mp3` | Multi-part name: `day_29` (part 1) separated by `-` from `voice_test_01` (part 2). |
| `quy-chế-nội-bộ/` (accented Unicode) | `quy-che-noi-bo/` | Preserves local identity in unaccented lowercase ASCII with single-part `kebab-case`. |
| `Internal-Charter/` (forced translation) | `quy-che-noi-bo/` | Identity preservation exception avoids official-record lookup loss. |
| `reference/` alongside `references/` | `references/` | Enforces plural noun convention for functional category pools. |
| `report/` alongside `reports/` | `reports/` | Consolidates loose single-type deliverables into plural category folders. |
| `desktop.ini`, `file.lnk` | *(Deleted)* | Purges OS metadata and shortcut clutter carrying zero domain value. |

## 8. Verification Checklist

Every newly created or reorganized file and folder must pass all 6 mechanical gates:

- [ ] **Gate 1 (Delimiter Rule):** Single-part names use `-` (`kebab-case`) only; multi-part names (`>= 2` parts) use `-` between parts and `_` inside each part.
- [ ] **Gate 2 (Language and ASCII Check):** Zero accented characters, uppercase letters, or spaces; English used by default, with lowercase ASCII transliteration reserved strictly for local identity-preservation exceptions.
- [ ] **Gate 3 (Depth Check):** Zero data files placed deeper than Level 4 under organized storage roots.
- [ ] **Gate 4 (Root Hygiene Check):** Level 2 scope directories hold zero loose asset files alongside subdirectories and at most 1 index/overview file.
- [ ] **Gate 5 (Plurality Check):** `100%` of Level 3 functional category folders use plural English nouns (with `archive/` as the sole lifecycle singular exception).
- [ ] **Gate 6 (Date Format Check):** Multi-part dated artifacts follow `YYYY_MM_DD-<content>` or `YYYY_MM-<content>`.
