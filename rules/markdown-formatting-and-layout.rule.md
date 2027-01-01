---
trigger: glob
globs: "**/*.md, **/*.qmd, **/*.markdown"
description: "Markdown layout, content density, presentation form selection, inline-code boundaries, physical formatting hygiene (whitespace, compact tables, zero thematic breaks, zero HTML entities), and portable deterministic defect checklist."
---

# Markdown Formatting & Layout Standards

Governs presentation form, structural density, physical Markdown hygiene, and deterministic verification for every Markdown file created or edited without overriding semantic prose rules.

## 1. Scope, Precedence & Formatting Invariance

1. Applies to every `.md`, `.qmd`, and `.markdown` file created or edited in the workspace, including rules and skills.
2. **Untouched Legacy & Generated Files:** Never rewrite untouched files solely for formatting. Verify deterministically generated catalog files through their generator check instead of hand-editing. Every other file modified by the current unit MUST pass Section 5 before completion.
3. **Formatting-Only Edit Invariance:** During formatting-only cleanup, frontmatter and fenced code block bodies stay unchanged, and non-fence prose retains identical meaning and wording. Allowed edits are restricted to:
   - Whitespace normalization, deleting body thematic breaks, and converting setext headings to ATX `#` headings.
   - Removing redundant inline backticks, simplifying double-wrapped quoted strings, and paired wrapper substitution (a single-backtick span `X` becomes plain X, quoted "X" or 'X', italic *X*, or bold **X** with `X` unchanged).
   - Converting HTML entities or Unicode arrows, normalizing table delimiter rows and pipe spacing, clearing `—`, `–`, or `-` in empty table cells to two spaces, and escaping bare `|` in table cells as `\|`.
   - Converting `*` or `+` bullets to `-`, stripping closing `#` hashes, renumbering ordered lists sequentially, and converting `~~~` fences to 3 backticks or adding a missing single-identifier opening-fence language tag.
4. On physical Markdown syntax conflicts (such as `&#124;` entity guidance vs. `\|`), this rule governs Markdown files.

## 2. Presentation Form & Content Density

1. **Select Form by Content Shape:**

| Content Shape | Required Presentation Form |
| --- | --- |
| 2 or more repeating attributes shared across items | Table |
| Mandatory chronological or execution sequence | Numbered list (`1.`, `2.`, `3.`) |
| Unordered peer items, each 1 line or shorter | Bullet list (`-`) |
| Independent idea without repeating sibling structure | Short paragraph on its own line |
| Uniform attributes plus 1 extended explanation per item | Compact table followed by a short paragraph below |

   Never use tables for sequential narratives or single-data-column lists.
2. **Table Density Limit:** Place at most 2 consecutive tables inside a single H2 or H3 section without an intervening paragraph, list, or sub-heading (except repeating specification units that each declare their own sub-heading).
3. **Zero Prose-Table Redundancy:** Paragraphs directly before or after a complete table or diagram add only new information or brief cross-references, never restating rows already listed in full.
4. **Paragraph Line Cap:** Split, tabulate, or list any prose paragraph exceeding 8 consecutive lines.
5. **Identifier Preservation:** Never truncate, abbreviate, or paraphrase strings carrying requirement, use-case, rule, or error IDs.

## 3. Whitespace, Dashes & Table Syntax

### 3.1. Whitespace

1. Zero trailing spaces or tabs on any line.
2. Zero runs of 2 or more consecutive blank lines; separate adjacent blocks with 1 blank line.
3. Start content on line 1 and end with 1 newline character (no blank trailing line).
4. Zero tab characters outside code fences; indent nested items to the parent marker's text column (2 spaces under `-`, 3 spaces under `1.`).
5. Maximum 1 space between words and after punctuation outside code fences and table syntax.
6. Keep line endings uniform within each file (never mix CRLF and LF).

### 3.2. Dashes & Thematic Breaks

1. Zero thematic breaks (`---`, `***`, `___`, or spaced variants) in document body text; separate sections with headings alone.
2. Use `---` lines exclusively for the 2 YAML frontmatter delimiters and table header delimiter rows.
3. Zero decorative lines of `=`, `-`, `*`, or `_`, and zero setext underlines (`===`); always use ATX `#` headings. Never end a document with a dash line.

### 3.3. Compact Table Integrity

1. Format cells with 1 space around pipes (`| value | value |`); never pad columns to visually align pipes.
2. Use 3 hyphens per column in delimiter rows (`| --- | --- |`), adding colons only when alignment is required (`| :--- | ---: |`).
3. Represent empty cells with two spaces between pipes (`|  |`), never em-dashes or hyphens.
4. Surround every table with 1 blank line before and after, 0 blank lines inside, and start/end every row with `|`.
5. Keep column counts identical across header, delimiter, and data rows. Escape literal pipes inside table cells as `\|` (never `&#124;`).

## 4. Headings, Lists, Emphasis, Fences & Characters

1. **Headings:** Use `#` + 1 space + title (no closing `#`), surrounded by 1 blank line before and after. Descend levels by 1 step at a time (H2 -> H3, never H2 -> H4).
2. **Lists:** Use `-` for unordered lists and sequential `1.`, `2.`, `3.` for ordered lists, with 1 space after the marker and 0 blank lines between items of the same list.
3. **Emphasis:** Write `**bold**` and `*italic*` with 0 spaces inside markers; prohibit empty `****`.
4. **Code Fences:** Use 3 backticks (never `~~~`) with an explicit language tag (`text` if generic) and 1 blank line before and after.
5. **Clean Characters:** Write raw `&`, `<`, `>`, and ASCII arrows `->` in prose and tables; prohibit HTML entities (`&amp;`, `&lt;`, `&gt;`, numeric entities) and Unicode arrows outside code spans/fences. Prohibit non-breaking spaces (`U+00A0`), zero-width spaces (`U+200B`), and UTF-8 BOM.
6. **Inline Code (Backticks):** Reserve single backticks strictly for verbatim machine tokens or syntax:
   - **Wrap exact inline tokens:** File names, extensions, globs, directory paths, CLI commands and flags, code identifiers (variables, functions, classes, keys, types), unquoted code/schema/frontmatter enum values, placeholders, regexes, templates, operators, escape literals, and Markdown-breaking characters (`|`, `---`, `#`). Quoted machine literals that require their quotation marks belong in fenced code.
   - **Never wrap:** Plain numbers, counts, ranges, percentages, or thresholds (write 0, 1–2, <= 9, 100%); ordinary words or prose phrases (use quotes for quoted speech or triggers); prose already inside quotation marks or quoted strings double-wrapped by inline backticks (use a code fence for exact quoted machine literals); document titles (use *italics*); short human-facing IDs, mode/type labels, and UI button names in prose (write ADR 14, draft mode, Type A, **Save**); or the entire label of a Markdown link (write `[guide.md](guide.md)`, never `` [`guide.md`](guide.md) ``).
   - **Exception:** Keep backticks on an uppercase label or short token only when referenced as a literal machine value inside a schema, payload, or command contract.
   - **Readability:** Do not impose a count limit or remove valid code spans from schemas, commands, or exact execution details. When prose accumulates valid machine tokens, explain the consequence first and place exact coordinates in a separate detail. Give file links short readable labels while preserving their exact targets.
   - **Good:** Run `pytest --check` and inspect `README.md`; allow up to 3 retries in draft mode per *Style Guide*.
   - **Bad:** Wrap `` `3` ``, `` `"retries"` ``, `` `draft mode` ``, or `` `Style Guide` `` in single backticks inside prose.

## 5. Portable Deterministic Verification Checklist

Run a deterministic workspace Markdown checker (stripping YAML frontmatter, fenced code bodies, and inline-code spans before structural scans) or verify every check below directly on each created or edited file. Every check MUST report 0 defects (plus line-ending uniformity: not both CRLF and LF):

| Category | Zero-Defect Checks |
| --- | --- |
| Whitespace & EOF | Trailing spaces/tabs; 2+ consecutive blank lines; missing/extra EOF newline; leading blank line; tabs outside fences; double interior spaces; mixed CRLF/LF |
| Breaks & Headings | Body thematic breaks (`---`, `***`, `___`); setext underlines; missing space after `#`; closing `#`; missing blank line around headings; heading-level jumps > 1 |
| Compact Tables | Padded cell whitespace; missing space around `\|`; delimiter dashes != 3; empty cells containing `—`/`–`/`-` or missing two-space padding; missing blank lines around tables; blank lines inside tables; missing outer `\|`; column-count mismatch; unescaped `\|` inside table cells |
| Lists & Emphasis | `*` or `+` bullets; 2+ spaces after list marker; blank lines between items of the same list; out-of-sequence ordered lists; spaced emphasis markers or empty `****` |
| Fences | `~~~` fences; missing blank lines around fences; unclosed fences; opening fences lacking a language tag |
| Characters | HTML entities (`&amp;`, numeric); Unicode arrows outside code spans/fences; `U+00A0`, `U+200B`, or UTF-8 BOM |
| Inline Backticks | Plain numbers/comparators wrapped in single backticks; double-wrapped quoted strings inside backticks; empty or whitespace-only backtick spans; backtick-wrapped full Markdown link labels |
| Invariance | For formatting-only edits only: frontmatter, fenced bodies, and non-fence prose meaning remain unchanged |
