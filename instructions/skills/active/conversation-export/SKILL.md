---
name: conversation-export
domain: workflow
description: "Use when discovering, reading, auditing, exporting, or compressing local conversation transcripts into full-fidelity Markdown/JSON or a reusable handoff package. Triggers on 'read conversation', 'export conversation', 'audit conversations', 'compress session', 'save context', 'hand off', 'đọc hội thoại', 'xuất cuộc trò chuyện', 'tóm tắt để dùng lại', or 'nén hội thoại'. Do not use for simple one-question answers with no history or reuse intent."
version: 2.0.0
tags:
  - conversation
  - export
  - transcript
  - compression
  - prompt-engineering
  - context-handoff
  - cli
  - agent
---

# Conversation Export & Reader

Self-contained read-only workflow bundled with `scripts/export-conversation.py` (standard library only, automatic secret redaction enabled by default). Supports two separate modes so cross-session inspection never loses verbatim wording while session transfers stay compact.

## 1. Scope & Modes

- **Full-fidelity mode (`list`, `search`, `read`, `export`, `audit`):** Discover, search, audit, filter, redact, and emit verbatim Markdown or JSON from a transcript root directory (`--root <jsonl-dir>`) with optional slicing (`--user-only`, `--min-step`, `--max-step`, `--max-chars`, `--include-thinking`, `--include-tools`).
- **Compressed handoff mode (`handoff` or legacy `--file`/`--stdin`):** Package a visible conversation window, plain-text file, stdin stream, or pulled transcript ID into **Artifact 1 (Context Prompt)** and **Artifact 2 (Markdown Report)**.
- **Do not activate:** Simple one-question answers with no history lookup or reuse intent.

## 2. Standard Commands

```text
# Discover, search, and audit a JSONL transcript directory
python -B <SKILL_DIR>/scripts/export-conversation.py list --root <transcript-dir> --format json
python -B <SKILL_DIR>/scripts/export-conversation.py search "term" --root <transcript-dir> --format json
python -B <SKILL_DIR>/scripts/export-conversation.py audit --root <transcript-dir> --format json

# Read or export verbatim (filtered and redacted by default)
python -B <SKILL_DIR>/scripts/export-conversation.py read <id> --root <transcript-dir> --user-only --max-chars 30000 --format md
python -B <SKILL_DIR>/scripts/export-conversation.py export <id> --root <transcript-dir> --out <output-dir> --format json

# Compress into Context Prompt + Markdown Report (from ID, file, or stdin)
python -B <SKILL_DIR>/scripts/export-conversation.py handoff --conversation-id <id> --root <transcript-dir> --out <output-dir>
python -B <SKILL_DIR>/scripts/export-conversation.py handoff --stdin --out <output-dir> --title "Session Title"
```

Legacy calls without a subcommand verb (`--file`, `--stdin`, `--out`, `--title`, `--environment`, `--max-code-lines`) route directly to `handoff` for backward compatibility.

## 3. Handoff Pipeline & Output Contract

Complete all 3 phases for `handoff` mode (details in `references/compression-format.md`):

1. **Extract:** Classify turns into `GOAL` (verbatim final version), `DECISION` (condensed conclusion), `CODE / DATA` (verbatim by default), `CONSTRAINT` (verbatim), or `FILLER` (omit).
2. **Compress:** Deduplicate repeated goals/decisions, flatten bullets, and aim for <= 30% of raw tokens (`words * 1.33`). Truncate code blocks only on explicit opt-in (`--max-code-lines N`).
3. **Emit:** Produce Artifact 1 (Context Prompt) followed immediately by Artifact 2 (Markdown Report), keeping `DECISIONS` and `OPEN ITEMS` explicit (`None.` when empty).

## 4. Safety & Environment Guardrails

- **Default redaction:** `scripts/redact.py` replaces likely credentials, tokens, and private keys with `[REDACTED]` in both modes; pass `--no-redact` only when the user explicitly requests raw output.
- **Read-only sourcing:** Open source transcript directories and stores strictly read-only; write exports only to the caller-chosen `--out` directory.
- **Report warnings honestly:** Surface malformed JSONL line counts, fallback fidelity labels, and redaction counts rather than claiming lossless completeness.
- **Delivery adaptation:** See `references/environment-adapters.md` for CLI, chat, editor, notebook, and programmatic delivery patterns.
- **Extensible adapters:** Source-specific readers plug into `scripts/adapters/` by returning normalized `ConversationRecord` and `StepRecord` instances.

## 5. Discipline Guardrails

| Excuse / Pressure | Mandatory Rule |
| --- | --- |
| "Skip full-fidelity mode and compress even though another session needs exact quotes." | Use `read` or `export` for verbatim inspection; use `handoff` only for session transfer packages. |
| "The code block is long; paraphrase it to save space." | Preserve code/data verbatim; truncate only on explicit `--max-code-lines N`. |
| "Nothing is left; omit `OPEN ITEMS` or `Raw Extraction Log`." | Always keep both sections (`None.` when empty). |
| "Emit `---` dividers or compact `\|---\|---\|` delimiters." | Use spaced `\| --- \|` table delimiters, blank lines around headings/tables, and zero body `---` breaks. |

## 6. References

- `references/compression-format.md` — Line budgets, algorithm steps, extended examples, and edge cases.
- `references/environment-adapters.md` — Environment detection and generic delivery patterns.
