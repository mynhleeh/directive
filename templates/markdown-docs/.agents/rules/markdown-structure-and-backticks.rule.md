---
trigger: glob
globs: "**/*.md, **/*.qmd, **/*.markdown"
description: "Physical Markdown syntax hygiene, whitespace/EOL/EOF rules, compact tables, headings, lists, code fences, clean characters, strict single-backtick boundaries, and formatting-only edit invariance."
---

# Markdown Structure & Backticks

Governs physical Markdown syntax, inline-code boundaries, and deterministic verification for every `.md`, `.qmd`, and `.markdown` file created or edited.

## 1. Scope & Formatting-Only Invariance

1. Apply every check below to every Markdown file created or edited inside approved scope. Never rewrite untouched legacy files solely for formatting, and verify generated files through their generator instead of hand-editing.
2. When performing `format-only` edits, frontmatter and fenced code block bodies stay byte-identical (except optionally adding a missing single-identifier opening-fence language tag), and prose retains identical wording and meaning. Allowed mechanical changes are strictly:
   - Whitespace, EOL, and EOF normalization, deleting body thematic breaks, and converting setext headings to ATX `#` headings.
   - Stripping redundant single backticks, unwrapping double-wrapped quoted strings inside backticks, and swapping a single-backtick wrapper for plain text, quotes, *italics*, or **bold** without changing the inner text.
   - Converting HTML entities and Unicode arrows outside code to raw ASCII, normalizing table delimiter rows and pipe spacing, clearing dash placeholders (`—`, `–`, `-`) in empty table cells to two spaces, and escaping literal `|` inside table cells as `\|`.
   - Converting `*` or `+` bullets to `-`, stripping closing `#` hashes, renumbering ordered lists sequentially, and converting `~~~` fences to 3 backticks.

## 2. Whitespace, Breaks & Headings

1. **Whitespace:** Zero trailing spaces or tabs; zero runs of 2 or more consecutive blank lines; start on line 1; end with exactly 1 newline (no extra blank trailing line); zero tabs outside code fences; at most 1 space between words outside code fences and table syntax; uniform line endings within each file (never mix CRLF and LF).
2. **Dashes & Breaks:** Zero thematic breaks (`---`, `***`, `___`, or spaced variants) in document body text; zero setext heading underlines (`===`, `---`); zero decorative divider lines. Reserve `---` lines exclusively for YAML frontmatter delimiters and table delimiter rows.
3. **Headings:** Use ATX `#` + 1 space + title with no closing `#`, surrounded by 1 blank line before and after (a blank line immediately after YAML frontmatter is optional). Descend by 1 level at a time (H1 -> H2 -> H3, never H2 -> H4). Keep 1 H1 title per full document (standalone snippets may omit H1; never use 2+ H1 headings).

## 3. Compact Tables, Lists, Emphasis, Fences & Characters

1. **Compact Tables:** Surround each table with 1 blank line before and after, 0 blank lines inside, and outer pipes `|` on every row. Use 1 space around pipes (`| value | value |`) with no column padding. Use exactly 3 hyphens per column in delimiter rows (`| --- | --- |`, adding colons only for alignment). Use two spaces (`|  |`) for empty cells, never dashes. Keep column counts identical across all rows, and escape literal pipes inside cells (including inside inline code) as `\|`.
2. **Lists:** Use `-` for unordered lists and sequential `1.`, `2.`, `3.` for ordered lists, with 1 space after the marker and 0 blank lines between items of the same list. Indent nested items to the parent marker's text column (2 spaces under `-`, 3 spaces under `1.`).
3. **Emphasis:** Write `**bold**` and `*italic*` with 0 interior spaces; prohibit empty `****`.
4. **Code Fences:** Use 3 backticks (or 4+ when nesting inner fences; never `~~~`) with an explicit language tag (`text` if generic) and 1 blank line before and after.
5. **Clean Characters:** Use raw `&`, `<`, `>`, and ASCII arrows `->` in prose and tables. Prohibit HTML entities (`&amp;`, `&lt;`, `&gt;`, numeric entities), Unicode arrows (`→`, `⇒`) outside code spans/fences, non-breaking spaces (`U+00A0`), zero-width spaces (`U+200B`), and UTF-8 BOM.

## 4. Inline Code (Backtick) Discipline

Reserve single backticks strictly for verbatim machine tokens or Markdown-breaking syntax.

- **Wrap exact tokens:** File names, extensions, globs, directory paths, CLI commands and flags, code identifiers (variables, functions, classes, keys, types), unquoted schema/config/frontmatter enum values, regexes, placeholders, operators, escape literals, and raw syntax characters (`|`, `---`, `#`). Put quoted machine literals inside fenced code blocks.
- **Never wrap:** Plain numbers, counts, ranges, percentages, or comparators (write 0, 2–5, <= 12, 95%); ordinary words or prose phrases; strings already inside quotes or double-wrapped quoted strings inside backticks; document titles (use *italics*); short human-facing labels, IDs, or UI buttons in prose (write Phase 1, Tier 2, **Publish**); or the entire label of a Markdown link (write `[setup.md](setup.md)`, never `` [`setup.md`](setup.md) ``).
- **Exception:** Keep backticks on an uppercase label or short token only when cited as a literal machine value inside a schema, payload, or command contract.
- **Readability:** Never impose a hard count cap that strips legitimate tokens from commands or schemas. When a sentence crowds with valid tokens, state the point in plain prose first and move exact coordinates into a detail line or table.
- **Good:** Check `config.yaml` and read [README.md](../../README.md); cap batch runs at 4 workers in quiet mode per *Operations Handbook*.
- **Bad:** Wrap `` `4` ``, `` `"quiet"` ``, `` `quiet mode` ``, or `` `Operations Handbook` `` in single backticks inside prose.

## 5. Zero-Defect Verification Checklist

Run a deterministic checker (stripping frontmatter, fenced code bodies, and inline-code spans before structural scans) or verify every row below directly on each created or edited file.

| Category | Required Zero-Defect Checks |
| --- | --- |
| Whitespace & EOF | Trailing spaces/tabs; 2+ blank lines; leading blank line; missing/extra EOF newline; tabs outside fences; double interior spaces; mixed CRLF/LF |
| Breaks & Headings | Body thematic breaks; setext underlines; missing space after `#`; closing `#`; missing blank lines around headings; heading-level jumps > 1; multiple H1 headings |
| Compact Tables | Padded pipes; missing space around `\|`; delimiter dashes != 3; dash or unpadded empty cells; missing outer `\|`; column mismatch; blank lines inside or missing around tables; unescaped `\|` |
| Lists & Emphasis | `*`/`+` bullets; 2+ spaces after marker; blank lines between items of 1 list; out-of-order numbered items; spaced emphasis or `****` |
| Fences | `~~~` fences; unclosed fences; missing language tag; missing blank lines around fences |
| Characters | HTML entities outside code; Unicode arrows outside code; NBSP, ZWSP, or UTF-8 BOM |
| Backticks | Plain numbers/comparators in backticks; double-wrapped quoted strings; empty backtick spans; backtick-wrapped full link labels; advisory review of plain words/ALL-CAPS |
| Invariance | For `format-only` edits: frontmatter, fenced code bodies, and prose wording/meaning remain unchanged |
