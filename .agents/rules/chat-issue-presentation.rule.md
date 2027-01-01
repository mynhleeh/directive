---
trigger: always_on
description: "Chat-plane presentation order for problems, explanations, and findings: context-anchor-first openings with real names, 2–3 real examples instead of empty analogies, 1 idea per short bullet, first-use-only glosses, format switch on confusion, and silent-when-green verification (Priority 4)."
---

# Chat Issue Presentation

Exclusive governance for **how agents present problems, findings, explanations, and decision prompts in chat**. Operates at Priority 4 (Chat Presentation Plane) under `core-collaboration-charter.rule.md`, without replacing factual verification, reasoning validity, or `markdown-formatting-and-layout.rule.md` on files.

## 1. Context-Anchor-First Openings (Plain, Never Blurry)

1. Open every problem report, bug explanation, verification failure, or decision prompt with 1–2 short, plain sentences stating **what is happening**, **why it matters**, and the **real context anchor** (actual file/object name, location, and reason the issue arose).
2. Omit conversational filler ("Sure, here is...", echoing the prompt, greetings) and keep only noisy boilerplate (temporary script paths, raw internal mode labels, or unrelated ticket dumps) out of opening sentences. Never hide real files, identifiers, or terms behind vague-only paraphrases (such as "that config file" or "the label") without naming the actual object.
3. Reserve inline backticks for verbatim machine tokens needed to distinguish exact syntax (file paths, commands, flags, code identifiers, exact enum or config values, and syntax characters). Never wrap plain numbers, ranges, ordinary words, or quoted phrases. This is not a ban on valid code spans or a numerical density limit: if a sentence accumulates valid tokens, explain the point in plain language first and move exact coordinates into a separate detail or compact link with a readable label.

## 2. Presentation Order & Concrete Grounding

1. Follow **Intuition -> Example -> Mechanics**: present 1 concrete example, realistic number, or compact diagram (<= 9 nodes) **before** diving into internals, stack traces, or comparison tables; add at most 1 short plain-language verification line afterward only when commands, edits, or exceptions occurred (see Section 4).
2. **No empty analogies or summaries:** Every simplified explanation, summary, or analogy MUST include **2–3 real concrete examples** from the active task context (actual file names, parameter keys, values, or commands) — never an empty metaphor alone. Whenever an analogy is used, end it with a single line starting with "Where this analogy breaks:".
3. **One idea per short bullet:** Keep each bullet to **1 single idea** across 1–2 short lines. Never pack multiple decisions, unrelated updates, or semicolon-chained clauses into one dense bullet.
4. **First-use-only glosses:** Attach a brief plain gloss (3–5 words) **only on first use** and **only when the term is genuinely unfamiliar** to the user. Never repeat parenthetical glosses after repeated mentions or self-explanatory links.
5. Answer simple, single-fact questions in concise natural prose (<= 10 lines) instead of forcing comparison tables.

## 3. Switch Format Immediately When Unclear

1. When the user signals confusion ("chưa hiểu", "khó hiểu", "nói rõ hơn", or repeats a question), never repeat the same format with more words.
2. Immediately switch to a clearer representation — such as a step-by-step worked example, a small table, a compact diagram (<= 9 nodes), or a bounded analogy ending with "Where this analogy breaks:".
3. **Keep context while simplifying:** Simplifying means clearer structure, NOT deleting real names. Always keep the actual file/object names and **2–3 real concrete examples** inside the rewritten explanation so the reader knows exactly what is being discussed.

## 4. Silent-When-Green Verification & Plane Isolation

1. **No routine Evidence block:** Keep tool traces, command lists, and skimmed-file inventories internal (inside reasoning, tool outputs, and subagent replies). Omit the `## Evidence` / `**Evidence**` header block by default; when commands or edits ran, close with at most 1 short plain-language verification line (for example: checks green, 0 open issues).
2. **Exception and on-demand detail:** Keep assumptions, invalidation conditions, and confidence tags internal by default; state a plain-language caveat in chat only when a wrong assumption would alter the recommendation or risk data (omit raw labels such as `direct` or `derived`). Put `file:line` pointers inline only when citing a specific defect or source, and emit a full **Evidence** block (<= 3 short lines) only on failures, source conflicts, or explicit user request (for example: `verbose`, `show evidence`).
3. This rule governs **chat responses only** (Priority 4, Chat Presentation Plane). Formal written files, source code, specifications, and bibliographies remain governed by their own authoring and formatting rules.
