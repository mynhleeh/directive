---
name: md-audit-rewrite
domain: documentation
description: "Use when auditing, linting, cleaning backticks, fixing Markdown structure, or concisely rewriting existing Markdown files (single file or repository-wide sweep) in English or Vietnamese. Separates mechanical format-only cleanup from editorial rewrites and protects generated or third-party files. Do not use for drafting brand-new docs from scratch or aligning multi-file peer index schemas."
version: 1.0.0
tags:
  - markdown
  - audit
  - rewrite
  - linting
  - backticks
  - invariance
---

# Markdown Audit & Rewrite (`md-audit-rewrite`)

Audits and fixes existing `.md`, `.qmd`, and `.markdown` files individually or across a repository while separating invariant formatting cleanup from concise editorial rewriting.

## 1. Host Parameters

| Parameter | Standalone Default | Allowed Override |
| --- | --- | --- |
| `edit_mode` | Confirm if ambiguous (`format-only` vs `editorial-rewrite`) | `format-only` or `editorial-rewrite` |
| `protect_generated` | `true` (never hand-edit generated files) | Explicit user override only |
| `protect_external` | `true` (keep third-party/vendor docs read-only) | Explicit user override only |
| `check_links` | `true` (verify local relative links resolve) | `false` for detached snippets |

## 2. Two Mutually Exclusive Modes

- **`format-only`:** Fixes physical Markdown structure, whitespace, tables, headings, lists, fences, clean characters, and redundant backticks ONLY. Frontmatter, fenced code bodies, and prose wording/meaning stay unchanged, verified via `check_md.py --check-invariant`.
- **`editorial-rewrite`:** Includes all `format-only` fixes PLUS prose tightening (cutting filler, splitting long paragraphs, removing prose-table redundancy, aligning language tone, and converting repeating prose to tables) while preserving every verified fact, identifier, requirement, and caveat.

Never silently upgrade `format-only` into `editorial-rewrite`.

## 3. Workflow

### Step 1: Inventory & Classify Files

1. Discover Markdown files in the approved target scope dynamically (do not hardcode folder names).
2. Classify each file into exactly 1 bucket before editing:

| Class | Handling |
| --- | --- |
| `editable-owned` | In-scope for audit and approved edit mode (on `.agents/`, `.opencode/`, `rules/`, `skills/owned/`, `bundles/`, limit to explicitly requested `format-only` cleanup or presentational schema sync; semantic edits belong to `directive-architect`) |
| `generated` | Never hand-edit (for example, `skills/INDEX.md`); check via `skills/scripts/generate_skill_index.py --check` or report drift |
| `external-readonly` | Third-party/vendor docs (`skills/diagram-skills-package/`, `skills/external/` if present), archives, backups; report issues only |
| `test-fixture` | Intentional fixture files (including negative lint tests under `skills/owned/md2latex-ptit/tests/fixtures/`); skip |

3. Before any multi-file edit or any `editorial-rewrite`, present the exact file list, protected exclusions, and chosen `edit_mode`, and wait for confirmation.

### Step 2: Baseline Deterministic Audit

Run the bundled validator (`scripts/check_md.py`, stdlib Python 3 only) on every `editable-owned` file:

```bash
python -B <skill_dir>/scripts/check_md.py <files...>
python -B <skill_dir>/scripts/check_md.py --report-spans <files...>
python -B <skill_dir>/scripts/check_md.py --check-links <files...>
```

Run `--check-links` only when `check_links` is `true`. Keep raw tool output internal during summaries; group findings concisely by file and defect class (structure, backticks, links, conciseness/consistency). In `editorial-rewrite` mode, also note paragraphs > 8 lines, prose repeating table rows, filler phrasing, heading/terminology drift, and mixed-language clutter.

### Step 3: Execute Approved Edits

- **For `format-only`:** Snapshot original content into temporary scratch storage (never inside the target repo unless requested), apply mechanical fixes only, and verify invariance on each edited file:

```bash
python -B <skill_dir>/scripts/check_md.py --check-invariant <original> <updated>
```

- **For `editorial-rewrite`:** Rewrite concisely in the file's primary language (`en` or `vi`), keeping exact IDs, commands, thresholds, caveats, and facts intact. Never invent missing details to make prose sound tighter or more concrete. Flag broken pre-existing links or source conflicts instead of guessing replacements.

### Step 4: Post-Edit Verification & Report

1. Re-run `check_md.py` default lint (and `--check-links` as a separate command when enabled; modes are mutually exclusive) on every edited file until 0 hard defects remain; inspect remaining `--report-spans` hits to confirm kept backticks are literal machine tokens.
2. Check uniform line endings and zero accidental edits to `generated`, `external-readonly`, or `test-fixture` files.
3. Report: files changed, edit mode used, protected files skipped, any unresolved gaps/broken links/source conflicts, and exact check output summary.

## 4. Bundled Helpers & Tests

- `scripts/check_md.py` — Standalone validator supporting default lint, `--report-spans`, `--check-links`, `--check-invariant OLD NEW`, and `--check-parity [--body-only] [--ignore-eol] A B` (modes are mutually exclusive).
- `scripts/check_changed_markdown.py` — Git-diff helper invoked as `[--check-links] <base-sha> <head-sha-or-HEAD>` selecting owned Markdown files changed in the diff (excluding `skills/INDEX.md`, `skills/diagram-skills-package/`, `skills/external/`, and `skills/owned/md2latex-ptit/tests/fixtures/`) with case-insensitive extensions and safe path checks before delegating to sibling `check_md.py`.
- `tests/test_runtime_check_md.py` — Automated pytest suite covering structural checks, backtick rules, link verification, invariance checks, and edge cases.
- `tests/test_check_changed_markdown.py` — Automated pytest suite covering Git-diff selection, subdirectory invocation, exclusions, `--check-links` placement/exclusivity, uppercase extensions, leading-hyphen filenames, symlink/unsafe-path rejection, and symlink-to-regular type changes.
