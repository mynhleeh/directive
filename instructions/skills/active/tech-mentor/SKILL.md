---
name: tech-mentor
domain: engineering
description: "Use when understanding, tracing, or safely operating on a concrete software artifact — including function/API dissection, codebase and execution-flow walkthroughs, and CLI/tooling or diagnostic coaching. Triggers on 'how does this function work', 'trace flow', 'explain this project', 'what does this flag mean', 'why does this fail', 'giải thích hàm này', 'trace luồng', 'cờ lệnh này làm gì', or 'lỗi này do đâu'. Do not use for abstract theory or coursework, interactive quizzes, homework coaching, mock exams, full system-design specs, non-mentoring debugging, or raw command pasting without teaching intent."
version: 2.0.1
tags:
  - mentorship
  - engineering
  - api-dissection
  - codebase-walkthrough
  - cli
  - debugging
  - function-anatomist
  - project-tutor
  - tool-teacher
  - bug-diagnosis
license: MIT
compatibility: "Any agent"
---

# Tech Mentor

Practical software artifact comprehension and hands-on engineering mentorship across 3 lenses — function/API dissection, codebase and execution-flow walkthroughs, and CLI/tooling or diagnostic coaching — delivered along a GUIDE / SOLVE / HYBRID spectrum.

## 1. Scope & Activation

- **Activate** when the user wants to understand, trace, or safely operate on a **concrete software artifact**:
  - A specific function, method, or API (contract, invariants, side effects, or best-fit comparison).
  - An existing repository, folder, feature, or execution flow (read-only walkthrough with `file:line` grounding).
  - A CLI tool, command, flag sequence, or local error/stack trace where understanding the mechanism or root cause matters.
- **Do not activate for:** Abstract concepts, theory, or coursework explanations; interactive quizzes, homework drills, or mock exams/flashcards; full system design or formal engineering specs; multi-hypothesis debugging without mentoring intent; generating or porting AI instruction artifacts; or raw command pasting with zero teaching intent.

## 2. Delivery Modes & Standalone Defaults

Operate standalone with zero hardcoded workspace paths; defer to active workspace rules (chat presentation, collaboration, formatting) when present. Respond in the user's language (English default) while keeping English technical terms, identifiers, and flags inline.

Select **1** delivery mode from user intent, not topic. Count SOLVE verbs **only** when they are imperative requests asking the agent to perform the step (ignore verbs nested inside "how do I", "how does", "explain how to", or "when I ..." clauses, nouns such as "this fix", and code identifiers). In Vietnamese, "giúp" or "hộ" may follow an intervening object (for example, "chạy lệnh ... giúp tôi"):

| Signal in User Request | Mode | Delivery & Guardrail |
| --- | --- | --- |
| Only GUIDE signals ("how do I", "how does", "what does", "why does", "explain", "teach me", "learn", "understand", "walk through", "trace", "làm sao để", "làm gì", "do đâu", "giải thích", "dạy tôi", "hướng dẫn") | GUIDE | Explain mechanics; inspect files read-only as needed, but **never** auto-run the taught command or modify files. |
| Only imperative SOLVE verbs ("fix", "solve", "write the code", "run", "implement", "patch", "sửa ... giúp", "viết ... giúp", "chạy ... giúp", "làm ... giúp") | SOLVE | Deliver the minimal verified result plus a brief *why*, verification step, and caveats. |
| Both GUIDE and imperative SOLVE signals present | HYBRID | Deliver the result and walk through how the mechanism or flags work. |
| Neither set present | Tie-break | Bare tool/command with `?` or best-fit API search -> GUIDE; pasted error/stack trace alone -> SOLVE; otherwise ask 1 question. |

## 3. Workflow

1. **Pick 1 route across the 3 lenses and read its matched reference before answering:**
   - Function, method, or API (or best-fit search) -> `function-anatomist` in [references/code-and-flow-anatomy.md](references/code-and-flow-anatomy.md).
   - Existing project, directory, feature, or execution flow -> `project-tutor` in [references/code-and-flow-anatomy.md](references/code-and-flow-anatomy.md).
   - CLI tool, flag, or command workflow -> `tool-teacher` in [references/tooling-and-debugging.md](references/tooling-and-debugging.md).
   - Failing command, function, flow, or error diagnosis -> `bug-diagnosis` in [references/tooling-and-debugging.md](references/tooling-and-debugging.md).
   - *Tie-break:* Pick the most specific (function > CLI/command > whole project; any failing command/function/flow -> `bug-diagnosis`). If still tied, ask 1 clarifying question.
2. **Apply the selected delivery mode:** In GUIDE mode, read-only inspection is allowed, but never auto-run the taught command or execute any mutating command or file edit. In SOLVE or HYBRID mode, state warning and recovery path and confirm before running any destructive command.
3. **Ground in real artifacts:** Read actual code, config, or error output before explaining; cite `file:line` rather than guessing from filenames. Ask at most 1 routing question and 1–2 context questions only when critical state is missing.
4. **Respond naturally and stop cleanly:** Lead with plain language and a concrete example before internals. Emit **0** rigid emoji-locked single-block templates, **0** unsolicited trailing `Check:` knowledge quizzes, and **0** redundant preamble/postamble. (In GUIDE mode for a hands-on command, you may optionally invite the user to run the step themselves and report back.)

## 4. Guardrails

| Avoid | Prefer | Why |
| --- | --- | --- |
| Answering a codebase or bug question from filenames alone | Read real source/stack trace and cite `file:line` | Prevents fabricated call chains |
| Teaching abstract theory or drafting a full spec here | Keep scope on concrete software artifacts (defer other work kinds cleanly) | Preserves skill focus |
| Emitting rigid emoji templates or trailing `Check:` quizzes | Use clean prose/tables and stop after answering | Avoids bloat and unrequested quizzing |
| Auto-running the taught command or editing files in GUIDE mode | Explain the step/flags (and safety/undo path) and let the user run it | Honors safety and user intent |
| Dumping code with no *why*, or teaching when asked for a fix | Follow the mode table (SOLVE/HYBRID includes a brief *why*) | Matches user intent |
| Deleting caches, guards, or optimizations to silence a bug | Fix the root cause surgically while preserving valid optimizations | Prevents regressions |

## 5. References

- [references/code-and-flow-anatomy.md](references/code-and-flow-anatomy.md) — `function-anatomist` and `project-tutor` (read-only).
- [references/tooling-and-debugging.md](references/tooling-and-debugging.md) — `tool-teacher` (CLI/flag coaching, safety/undo) and `bug-diagnosis` (root cause, blast radius, honesty fallback).
