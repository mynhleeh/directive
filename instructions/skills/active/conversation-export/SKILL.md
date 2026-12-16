---
name: conversation-export
domain: workflow
description: "Use when exporting, compressing, saving, or packaging a conversation, session, or thread for reuse in a new session, model, or environment. Triggers on 'export conversation', 'compress session', 'save context', 'hand off', 'tóm tắt để dùng lại', 'xuất cuộc trò chuyện', or 'nén hội thoại'. Do not use for simple one-question answers or one-shot summaries with no reuse intent."
version: 1.1.0
tags:
  - conversation
  - export
  - compression
  - prompt-engineering
  - context-handoff
  - cli
  - agent
---

# Conversation Export & Compress

Turns any conversation into two mandatory reusable artifacts: a **Context Prompt** (for pasting into a new session) and a **Markdown Report** (for archiving or review). Emit both artifacts in order on every run, regardless of session length or urgency.

## 1. Scope & Activation

- **Activate:** Reusing a conversation in a new session or model, archiving a completed session, or handing off context across environments ("export conversation", "compress session", "save context", "hand off", "tóm tắt để dùng lại", "xuất cuộc trò chuyện", "nén hội thoại").
- **Do not activate:** One-sentence summaries with no reuse intent, or simple Q&A lookups without persistent context.

## 2. Three-Phase Pipeline

Complete all 3 phases even for short conversations (for automated plain-text transcripts, inspect `python <SKILL_DIR>/scripts/export-conversation.py --help`; flags include `--file`/`-f`, `--stdin`, `--out`/`-o`, `--title`/`-t`, `--environment`, and opt-in `--max-code-lines`).

### Phase 1: EXTRACT (Internal Audit List)

Classify every turn from first to last into 1 of 5 categories:

| Category | Include? | Retention |
| --- | --- | --- |
| **GOAL** — user's stated objective | Always | Verbatim (keep final version if evolved) |
| **DECISION** — agreed approach or answer | Always | Condensed to 1–2 sentences |
| **CODE / DATA** — concrete artifact produced | Always | Verbatim by default (never paraphrase) |
| **CONSTRAINT** — rules, limits, requirements | Always | Verbatim |
| **FILLER** — greetings, small talk, acknowledgments | Omit | None |

### Phase 2: COMPRESS

1. **Deduplicate:** Keep only the final version when a decision or goal repeats.
2. **Condense decisions:** Replace multi-paragraph discussion with verb-first 1-line conclusions.
3. **Preserve code/data verbatim:** Keep all code blocks, configs, and structured data **verbatim** — never paraphrase or silently truncate. Truncate (first 20 + last 10 lines with `[... N lines omitted ...]`) **only** when the user explicitly opts in to a line limit (or passes `--max-code-lines N`).
4. **Flatten to bullets & header-index:** Group bullets under `GOAL`, `CONTEXT`, `DECISIONS`, `ARTIFACTS`, and `OPEN ITEMS`.
5. **Target ratio:** Aim for <= 30% of raw conversation tokens (`tokens ≈ words * 1.33`). If over 30%, repeat steps 1–2 once; after 1 retry, accept and note "Compression limit reached."

### Phase 3: EMIT

Emit both artifacts immediately in the exact order below, with no filler preamble (such as "Here is your summary:") and no prose between the two blocks. See `references/compression-format.md` for extended schemas and edge cases.

## 3. Output Contract

````markdown
## Artifact 1 — Context Prompt

```text
[CONTEXT HANDOFF]
Session: {short title}
Date: {YYYY-MM-DD}

## GOAL
- {1–3 bullets}

## CONTEXT
- {2–5 bullets: key facts, constraints, environment}

## DECISIONS
- {verb-first conclusions, or "None."}

## ARTIFACTS
- {name — 1-line description, or "None."}

## OPEN ITEMS
- {unresolved items, or "None."}
```

## Artifact 2 — Markdown Report

```markdown
# Conversation Export: {short title}

**Date**: {YYYY-MM-DD}
**Environment**: {CLI / Agent Chat / IDE / Notebook / Unknown}
**Session Length**: {N turns}
**Compression Ratio**: {X% of original}

## Summary

{2–4 sentence narrative of what happened.}

## Goal

- {main objective}

## Key Decisions

| # | Decision | Rationale |
| --- | --- | --- |
| 1 | {decision} | {why} |

## Artifacts Produced

| Artifact | Type | Description |
| --- | --- | --- |
| {name} | {code/file/prompt/data} | {1-line description} |

{Include concrete code or config blocks verbatim here so nothing is paraphrased away.}

## Constraints & Requirements

- {constraint, or "None."}

## Open Items / Next Steps

- {item, or "None."}

## Raw Extraction Log

<details>
<summary>Click to expand extraction log</summary>

- Turn 1 [ROLE / CATEGORY]: {brief entry}

</details>
```
````

## 4. Environment Delivery & Common Issues

Adapt only the delivery channel, never the two artifacts (details in `references/environment-adapters.md`):

| Environment Class | Delivery for Artifact 2 (Markdown Report) |
| --- | --- |
| **CLI / terminal** | Write to `<output-path>/conversation-export-{YYYY-MM-DD}.md` (or run `scripts/export-conversation.py`) |
| **Agent chat** | Emit inside a fenced `markdown` block in the response |
| **IDE / editor** | Write to `<output-path>/conversation-export-{YYYY-MM-DD}.md` via the editor file tool |
| **Notebook** | Render as a Markdown cell or write to `<output-path>/conversation-export-{YYYY-MM-DD}.md` |
| **No write access** | Emit both fenced blocks; note that Artifact 2 must be copied and saved as `.md` |

- **Long context cutoff:** Extract from the visible window only and note truncation at turn N in `## Summary`.
- **Partial transcript:** Process available turns; mark unknown metadata `[UNKNOWN]` instead of omitting it.
- **No decisions or open items:** Write `None.` explicitly — never omit `OPEN ITEMS` or `DECISIONS`.
- **Secrets / PII:** Replace with `[REDACTED]` in both artifacts and note the redaction in `## Summary`.

## 5. Discipline Guardrails

| Excuse / Pressure | Mandatory Rule |
| --- | --- |
| "User asked for a quick 2-sentence summary and to skip the Markdown report." | Emit both Artifact 1 and Artifact 2 in order whenever reusing or exporting a conversation. |
| "The code block is long; paraphrase it to save space." | Preserve code/data verbatim. Never paraphrase; truncate only on explicit opt-in (`--max-code-lines N`). |
| "Nothing is left; omit `OPEN ITEMS` or `Raw Extraction Log`." | Always keep both sections (`None.` when empty). |
| "Emit `---` dividers or compact `\|---\|---\|` delimiters." | Use spaced `\| --- \|` table delimiters, blank lines around headings/tables, and 0 body `---` thematic breaks. |

## 6. References

- `references/compression-format.md` — Line budgets, algorithm steps, extended examples, and edge cases.
- `references/environment-adapters.md` — Environment detection and generic delivery patterns.
