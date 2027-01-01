# Family Sync Checklist

Use this reference when comparing peer Markdown documents (such as sibling `INDEX.md` catalogs, module `README.md` files, section overviews, or bilingual doc pairs) before proposing 1 unified schema.

## 1. Comparison Matrix Template

Fill 1 row per family member using verified disk observations only (write `missing` when absent; never guess).

| File | Class | Lang | Frontmatter Keys | H2 Order | Table Columns | Disk Parity | Notes / Delta |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `path/to/a.md` | `hand-authored` | `en` | `name, description, tags` | `Catalog, Maintenance` | `Item, Role` | 0 missing / 0 stale | Example row |

## 2. Drift vs Intentional Delta Rubric

| Observed Difference | Likely Tag | Guidance |
| --- | --- | --- |
| `## Maintenance` vs `## Maintenance Rules` vs `## Updating` | `drift` | Pick 1 concise canonical heading |
| `name, description, tags` vs `name, description, version, tags` | Check usage | Align if version is actively maintained; omit fake versions |
| Extra column encoding a real role attribute (for example, priority or trigger) | `intentional-delta` | Keep in that member; keep shared column names and order identical |
| Missing date, author, source URL, or tier on a catalog row | `missing-fact` | Report and ask; never invent dates or classifications |
| Same multi-sentence definition pasted into 3 sibling indexes | `drift` | Keep full definition in 1 owning doc; link from siblings |
| File exists in folder but missing from catalog (or catalog row points to missing file) | `drift` or `missing-fact` | Confirm inclusion/exclusion before adding or removing rows |
| File rebuilt by script (header comment, CI check, or generator manifest) | `generated` | Exclude from hand-edits; verify with generator check |

## 3. Pre-Sync Sign-Off Checklist

- Every file inside the target scope is classified (`hand-authored`, `generated`, `external-readonly`, or `excluded-mismatch`).
- Shared intro pattern, heading hierarchy, shared table column order, date format (`YYYY-MM-DD`), link-label style, and maintenance block are agreed on.
- Intentional deltas are preserved explicitly without forcing artificial uniformity.
- Zero missing values are fabricated to fill table cells.
- Local links resolve and parent/root navigation links stay consistent.
- Post-edit validation passed on every modified member (`check_md.py` default lint and `--check-links` run as separate commands, since modes are mutually exclusive).
