---
trigger: glob
globs: "**/*.md, **/*.qmd, **/*.markdown"
description: "Prose conciseness, content density, presentation-form selection, cross-document consistency, and peer-family schema alignment across Markdown documentation."
---

# Concise Style & Consistency

Governs how Markdown documentation is written for clarity, brevity, presentation form, and uniformity across related files.

## 1. Concise, Direct Prose

1. **Purpose First:** Open each document and major section with 1–2 short sentences stating what it covers and when to use it. Omit greetings, hype, throat-clearing, and vague filler (such as "it is important to note that", "giúp người dùng dễ dàng hơn", or "trong bối cảnh hiện nay").
2. **One Idea Per Bullet:** Limit each bullet to 1 single idea across 1–2 short lines. Do not chain unrelated clauses with semicolons or pack multiple rules into 1 bullet.
3. **Concrete Over Vague:** Replace qualitative filler ("nhanh", "gọn gàng", "flexible", "robust") with verified facts, criteria, or examples. Do not fabricate metrics to sound concrete.
4. **Preserve Exact Identifiers:** Never shorten, paraphrase, or silently rename requirement IDs, rule IDs, config keys, CLI flags, or error codes.
5. **Active, Natural Phrasing:** Prefer direct verbs and short clauses in both English and Vietnamese. Keep tone neutral and factual.

## 2. Presentation Form & Density

1. **Choose Form by Content Shape:**

| Content Shape | Required Form |
| --- | --- |
| Items sharing 2 or more comparable fields | Table |
| Sequential steps or timeline | Numbered list (`1.`, `2.`, `3.`) |
| Short unordered peer items (<= 1 line each) | Bullet list (`-`) |
| Standalone point without sibling items | Short paragraph |
| Uniform fields plus 1 longer explanation | Compact table followed by short note below |

   Never use tables for sequential narratives or single-column lists.
2. **Paragraph Cap:** Split, list, or tabulate any prose paragraph exceeding 8 consecutive lines.
3. **Table Density Cap:** Place at most 2 consecutive tables in 1 H2 or H3 section without an intervening paragraph, list, or sub-heading (except repeating specification units that each carry their own sub-heading).
4. **Zero Prose-Table Redundancy:** Text immediately before or after a complete table adds only new scope, caveats, or cross-references; never restate rows already present in the table.

## 3. Cross-Document Consistency

1. **Shared Terminology:** Pick 1 canonical term per concept across a document set (for example, do not mix "catalog", "registry", and "directory list" for the same file type without stating a distinction).
2. **Uniform Metadata & Headings:** Documents serving the same role share identical frontmatter key sets (when frontmatter is used), consistent H1/H2 order, consistent heading casing, and ISO `YYYY-MM-DD` dates.
3. **Link Hygiene:** Use short, readable link labels describing the destination document rather than raw paths or full URLs (unless the URL itself is the data). Never wrap the full link label in backticks.
4. **Single Source of Truth:** Store shared facts (such as tier definitions, global policies, or status criteria) in 1 owning document and link to it instead of copying paragraphs across sibling docs.

## 4. Peer-Family Alignment

1. When 2 or more files play the same role in a repository (such as peer index files, catalog tables, module READMEs, or paired language guides), align their intro pattern, table column names/order, status/date format, and maintenance section around 1 agreed schema.
2. **Respect Intentional Deltas:** Standardize shared axes while preserving legitimate role-specific columns or notes. Never force unrelated docs into identical tables or invent missing metadata just to fill a column; mark genuine gaps or exclude the mismatched file from the family after confirmation.
3. **Generated Files Stay Generated:** Record generator ownership in the owning doc or index; never hand-edit generated siblings to match prose edits elsewhere.
