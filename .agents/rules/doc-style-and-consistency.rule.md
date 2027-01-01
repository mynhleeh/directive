---
trigger: glob
globs: "**/*.md, **/*.qmd, **/*.markdown"
description: "Prose conciseness, monolingual en/vi document hygiene, cross-document consistency, and peer-family schema alignment across repository Markdown files (Priority 4)."
---

# Documentation Style & Consistency

Governs prose clarity, per-document language uniformity, cross-document consistency, and peer-family schema alignment for every `.md`, `.qmd`, and `.markdown` file created or edited in this repository. Operates at Priority 4 (File Plane) under `core-collaboration-charter.rule.md`, complementing physical syntax and density caps in `markdown-formatting-and-layout.rule.md` without duplicating them.

## 1. Concise, Direct Prose

1. **Purpose First:** Open each document and major section with 1–2 short sentences stating what it covers and when to use it. Omit greetings, hype, throat-clearing, and vague filler (such as "it is important to note that" or "giúp người dùng dễ dàng hơn").
2. **One Idea Per Bullet:** Limit each bullet to 1 single idea across 1–2 short lines. Avoid semicolon-chained unrelated clauses or packed multi-rule bullets.
3. **Concrete Over Vague:** Replace qualitative filler ("nhanh", "gọn gàng", "flexible", "robust") with verified facts, criteria, or examples. Never fabricate metrics to sound concrete.
4. **Active, Natural Phrasing:** Prefer direct verbs and short clauses in both English and Vietnamese while keeping tone neutral and factual.

## 2. Monolingual Per Document (`en` / `vi`)

1. Emit each document in its requested or established primary language (`en` or `vi`).
2. Keep prose monolingual per document by default; avoid redundant reverse translations in parentheses (such as "Tổng quan (Overview)").
3. Retain untranslatable proper nouns, product/protocol names, code identifiers, and CLI tokens verbatim.

## 3. Cross-Document Consistency

1. **Shared Terminology:** Pick 1 canonical term per concept across a document set instead of mixing synonyms without stating a distinction.
2. **Uniform Metadata & Headings:** Documents serving the same role share identical frontmatter key sets (when frontmatter is used), consistent H1/H2 order, consistent heading casing, and ISO `YYYY-MM-DD` dates.
3. **Link Hygiene:** Use short, readable link labels describing the destination rather than raw paths or full URLs (unless the URL itself is the data); follow `markdown-formatting-and-layout.rule.md` for inline-backtick boundaries inside labels.
4. **Single Source of Truth:** Store shared facts (such as tier definitions, global policies, or status criteria) in 1 owning document and link to it instead of copying paragraphs across sibling docs.

## 4. Peer-Family Alignment

1. When 2 or more files share a role (such as peer index files, catalog tables, module READMEs, or paired language guides), align their intro pattern, table column names and order, status/date format, and maintenance section around 1 agreed schema.
2. **Respect Intentional Deltas:** Standardize shared axes while preserving legitimate role-specific columns or notes. Never force unrelated docs into identical tables or invent missing metadata to fill cells; flag genuine gaps or exclude mismatched files after confirmation.
3. **Generated Files Stay Generated:** Record generator ownership in the owning doc or index; never hand-edit generated siblings (such as `skills/INDEX.md`) to match prose edits elsewhere.
