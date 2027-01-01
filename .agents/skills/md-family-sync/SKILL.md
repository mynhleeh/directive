---
name: md-family-sync
domain: documentation
description: "Use when discovering, comparing, standardizing, and synchronizing groups of similar Markdown files across a repository (such as peer index files, catalogs, module READMEs, overviews, or bilingual doc pairs). Do not use for single-file drafting or standalone formatting cleanup without cross-file schema alignment."
version: 1.0.0
tags:
  - markdown
  - index
  - catalog
  - consistency
  - synchronization
---

# Markdown Family Sync (`md-family-sync`)

Groups sibling Markdown files sharing a role, compares their structure and conventions side by side, separates accidental drift from intentional role deltas, and aligns approved files to 1 unified schema without fabricating missing metadata.

## 1. Host Parameters

| Parameter | Standalone Default | Allowed Override |
| --- | --- | --- |
| `preserve_intentional_deltas` | `true` (keep legitimate role-specific columns/sections) | Explicit user instruction |
| `protect_generated` | `true` (sync via generator check, never hand-edit) | Explicit user override only |
| `schema_approval` | Required before editing 2+ files | Explicit pre-approved schema |

## 2. Workflow

### Step 1: Discover & Group Doc Families

1. Scan the approved repository scope dynamically without assuming hardcoded folder names.
2. Group candidate sibling docs sharing a role by filename pattern, directory depth, frontmatter shape, or structural similarity (examples: multiple `INDEX.md` catalogs, module `README.md` files, section overviews, runbook folders, or `en`/`vi` counterparts).
3. Classify every member as `hand-authored`, `generated` (record its generator command/script), `external-readonly`, or `excluded-mismatch`.

### Step 2: Build the Family Comparison Matrix

Read [references/family-sync-checklist.md](references/family-sync-checklist.md) and compare all family members across the relevant axes:

- Frontmatter keys and casing/value conventions.
- H1 title pattern, opening purpose statement, and H2 section order.
- Primary table column names, order, status/tier/date formats, and empty-cell convention.
- Maintenance/ownership section and cross-links back to parent/root docs.
- Broken links, missing entries (files on disk absent from catalog), stale entries (catalog rows pointing to deleted/moved files), and duplicated prose belonging in 1 shared owner.
- Language uniformity (`en` vs `vi`).

### Step 3: Classify Drift vs Intentional Delta & Propose 1 Schema

For every difference in the matrix, assign 1 tag:

| Tag | Meaning | Action |
| --- | --- | --- |
| `drift` | Accidental mismatch in phrasing, column order, heading level, link style, or formatting | Propose aligning to canonical schema |
| `intentional-delta` | Role-specific field or section genuinely needed by only 1 member (for example, priority column for rules, update date for guides) | Keep explicitly; note why it differs |
| `missing-fact` | Canonical field lacks verified data in source files | Flag outside edits and ask; never fabricate |
| `generated` | Maintained by a script or build step | Keep untouched; report generator drift if out of sync |

Present the compact matrix, exact proposed unified schema, member edit list, and any `missing-fact` or stale-link findings to the user. Wait for confirmation before editing files.

### Step 4: Apply Surgical Sync & Verify

1. Edit only approved `hand-authored` members; preserve every approved `intentional-delta` and keep generated files intact (run their generator only when explicitly approved).
2. Remove duplicated global policy paragraphs only when replaced with a valid link to the verified single owning document.
3. Run `.agents/skills/md-audit-rewrite/scripts/check_md.py` and `--check-links` as separate commands (modes are mutually exclusive) across every edited family member (and `--check-parity` as a separate command where exact mirror parity is required). If Python or the validator script is unavailable, verify formatting and links manually and state that no automated check ran.
4. Re-read the family side by side to confirm uniform headings, wording, columns, dates, link labels, and 0 fabricated values or orphan entries. Report final alignment plus any skipped generated/external files.
