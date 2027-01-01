---
name: markdown-docs-template
description: "Self-contained starter template for writing, auditing, rewriting, and synchronizing concise, grounded Markdown documentation in English or Vietnamese."
tags: [template, markdown, documentation, conciseness, consistency, self-contained]
---

# Markdown Docs Template

Self-contained documentation template bundling 1 editing agent, 3 specialized rules, 3 focused skills, and a standard-library Python validator with unit tests. Copy it into any repository or compose it into an existing agent setup without linking back to its source location. These files declare a template configuration; they do not prove that a host tool has loaded or executed them.

## Purpose & Role Split

Use this template for READMEs, guides, indexes, catalogs, references, notes, and internal documentation sets in English or Vietnamese.

- **Agent** (`doc-editor`): classifies requests by intent and mutation risk, routes to the right skill, and sets only non-default host overrides.
- **Rules** (3 files): own cross-cutting invariants for integrity/grounding, physical Markdown and backtick discipline, and concise style/cross-doc consistency.
- **Skills** (3 folders): own repeatable workflows for drafting, auditing/rewriting, and synchronizing peer document families, with the shared Python validator script and tests housed in `md-audit-rewrite`.

## Included Files

### Agent

| Resource | Role |
| --- | --- |
| [Doc Editor](.agents/agents/doc-editor/agent.md) | Classifies draft, format-only, editorial rewrite, and peer-family sync requests; routes skills and guards write boundaries. |

*(Adapt the `tools:` frontmatter list in `agent.md` to the target host's native tool identifiers if deploying outside its default format.)*

### Rules

| Resource | Scope | Role |
| --- | --- | --- |
| [Doc Integrity & Grounding](.agents/rules/doc-integrity-and-grounding.rule.md) | Always on | Zero fabrication, read-before-edit, generated/external protection, edit-mode boundary, approval discipline, and `en`/`vi` language contract. |
| [Markdown Structure & Backticks](.agents/rules/markdown-structure-and-backticks.rule.md) | Markdown files | Physical Markdown hygiene, compact tables, clean characters, formatting-only invariance, and strict inline-code boundaries. |
| [Concise Style & Consistency](.agents/rules/concise-style-and-consistency.rule.md) | Markdown files | Direct prose, density limits, form selection, terminology/link uniformity, and peer-family alignment. |

When composing this template into an existing repository, keep existing higher-authority domain rules intact and check for overlapping Markdown or prose rules before activating all 3 files.

### Skills

| Resource | Role |
| --- | --- |
| [md-author](.agents/skills/md-author/SKILL.md) | Draft new Markdown docs or ground-up rewrites from verified sources in English or Vietnamese. |
| [md-audit-rewrite](.agents/skills/md-audit-rewrite/SKILL.md) | Audit and fix single files or whole repositories under separated `format-only` and `editorial-rewrite` modes, bundled with `scripts/check_md.py` and `tests/test_check_md.py`. |
| [md-family-sync](.agents/skills/md-family-sync/SKILL.md) | Discover, compare, standardize, and synchronize groups of similar docs (such as peer index, catalog, or module README files). |

## Typical Workflows

- **Write a new doc:** Invoke `doc-editor` -> `md-author` to inspect source files, pick `en` or `vi`, outline non-overlapping sections, draft concisely, and run `check_md.py`.
- **Audit and rewrite existing docs:** Invoke `doc-editor` -> `md-audit-rewrite` to classify files (editable, generated, external, fixture), run `check_md.py`, and execute either `format-only` (verified invariant wording) or approved `editorial-rewrite` (concise tightening and layout cleanup).
- **Synchronize sibling docs:** Invoke `doc-editor` -> `md-family-sync` to group similar files (for example, multiple `INDEX.md` catalogs or module READMEs), separate intentional deltas from drift, agree on 1 shared schema, and align them without inventing missing facts.

## Optional Complementary Skills

Listed by bare name and role as host-provided prerequisites only; none are copied into this template. Listing a name does not prove a host installed or loaded it.

| Family | Optional Skills | Used For |
| --- | --- | --- |
| Engineering Specs | technical-doc-author | Formal SRS, PRD, SDD, ADR, RFC, API spec, postmortem, or runbook archetypes |
| Grounding | grounding-source-finder | Locating external standards or canonical references when local sources lack coverage |
| Review | checkpoint-review | Formal read-only artifact checkpoints before publishing |
| Diagrams | drawio | Standalone editable diagrams when Markdown prose or compact inline diagrams fall short |

## Adopting in a Target Repository

1. Copy `.agents/` from this template into the target repository. If the target already contains agent, rule, or skill files, compare overlaps and agree on merges, renames, splits, or drops before writing.
2. Adapt `doc-editor` (including `tools:` frontmatter), activation scopes, and language/style defaults to the target repository's native conventions. Keep standalone defaults where no override is specified.
3. Run the bundled validator tests with `pytest` (from the template's `md-audit-rewrite/tests` folder) if the target adopts `scripts/check_md.py`, and wire any CI or PR check separately.
4. Remove unused skills and their routes from `doc-editor` (if removing `md-audit-rewrite`, relocate `scripts/check_md.py` or rely on manual checks in the remaining skills). Keep the target repository independent with no path, link, URL, symlink/junction, or name pointing back to this template source.
