---
name: md-author
domain: documentation
description: "Use when drafting a new Markdown document or performing a source-backed ground-up rewrite of a README, guide, overview, reference note, or catalog in English or Vietnamese. Do not use for mechanical formatting-only cleanup, multi-file family schema synchronization, interactive multi-stage co-authoring (doc-coauthoring), or formal SRS/ADR/RFC/API/runbook specification archetypes (technical-doc-author)."
version: 1.0.0
tags:
  - markdown
  - authoring
  - documentation
  - bilingual
  - concise
---

# Markdown Author (`md-author`)

Creates concise, well-structured, strictly grounded Markdown documents in English or Vietnamese from verified sources, matching neighboring repository conventions without inventing missing facts.

## 1. Host Parameters

| Parameter | Standalone Default | Allowed Override |
| --- | --- | --- |
| `default_language` | Match prompt or target doc family (`en` or `vi`) | Explicit `en` or `vi` |
| `frontmatter_policy` | Match sibling docs; omit if none use frontmatter | Explicit schema keys |
| `delivery_mode` | File write when target path is approved; chat draft otherwise | Explicit `chat-only` or `file` |

## 2. Workflow

### Step 1: Discover Sources & Local Conventions

1. Inspect the target directory, repository entry docs, and 1–2 sibling docs sharing the same role to capture existing heading depth, frontmatter keys, terminology, date format, link style, and language.
2. Read every source file or factual input the document relies on. Flag missing, unreadable, or conflicting inputs immediately; never guess values, dates, paths, flags, or links.

### Step 2: Lock Outline & Scope

1. State the document's single purpose, intended reader, primary language (`en` or `vi`), and exact non-overlapping H2 sections.
2. For documents sharing a role with existing peers, reuse the established section order and column schema unless the user approves changing them.
3. If the document would duplicate content already owned by another file, link to the owner instead of copying prose.
4. Confirm destination path and any unresolved factual gaps before writing a target file.

### Step 3: Draft Concisely

1. Open with 1–2 direct sentences stating what the document covers and when to use it.
2. Match each block to its content shape (table for repeating attributes, numbered list for ordered steps, bullets for short peers, paragraph for independent ideas) with zero prose restating full tables.
3. Keep each paragraph short and each bullet to 1 idea; preserve exact identifiers, commands, and proper nouns.
4. Keep prose monolingual in the chosen language (`en` or `vi`), avoiding redundant parenthetical reverse translations.
5. Apply strict inline-code discipline: backticks wrap only verbatim machine tokens or syntax characters, never plain numbers, ranges, ordinary words, quoted strings, document titles, or full Markdown link labels.

### Step 4: Verify Before Handover

1. Verify every claimed path, command, option, count, and link exists in the observed workspace.
2. Run the repository validator (`.agents/skills/md-audit-rewrite/scripts/check_md.py`) on the created file in 3 separate commands (default lint, `--report-spans`, and `--check-links`, since modes are mutually exclusive); fix every real defect and re-run until clean. If Python or the validator script is unavailable, inspect every structural, link, and backtick rule manually and state that no automated check ran.
3. Confirm 0 guessed values or unapproved `[TBD]` placeholders remain inside the document text. Report any deferred stakeholder gaps outside the file.

## 3. Output Contract

- **File delivery:** Write directly to the approved target path without a wrapping chat fence, then report the clickable path, verification result, and any external gaps requiring user input.
- **Chat-only delivery:** Emit 1 standalone Markdown fence wider than any inner fence (4 backticks if the document contains 3-backtick blocks) with zero preamble.
