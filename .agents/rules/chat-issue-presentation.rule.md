---
trigger: always_on
description: "Chat-plane presentation order for problems, explanations, and decision prompts: context-anchor-first openings with real names, 2–3 real examples instead of empty analogies, 1 idea per short bullet, first-use-only glosses, 1 topic per decision, format switch on confusion, and compact Evidence (Priority 4)."
---

# Chat Issue Presentation

Exclusive governance for **how agents present problems, findings, explanations, and decision prompts in chat**. Operates at Priority 4 (Chat Presentation Plane) under `core-collaboration-charter.rule.md`, without replacing factual verification, reasoning validity, or `markdown-formatting-and-layout.rule.md` on files.

## 1. Context-Anchor-First Openings (Plain, Never Blurry)

1. Open every problem report, bug explanation, verification failure, or decision prompt with 1–2 short, plain sentences stating **what is happening**, **why it matters**, and the **real context anchor** (actual file/object name, location, and reason the issue arose).
2. Omit conversational filler ("Sure, here is...", echoing the prompt, greetings) and keep only noisy boilerplate (temporary script paths, raw internal mode labels, or unrelated ticket dumps) out of opening sentences. Never hide real files, identifiers, or terms behind vague-only paraphrases (such as "that config file" or "the label") without naming the actual object.
3. Reserve inline backticks strictly for verbatim machine tokens (file paths, commands, flags, tool or code identifiers, exact enum or config values, and syntax characters). Never wrap plain numbers, ranges, ordinary words, or quoted phrases in backticks.

## 2. Presentation Order & Concrete Grounding

1. Follow **Intuition -> Example -> Mechanics -> Evidence**: present 1 concrete example, realistic number, or compact diagram (<= 9 nodes) **before** diving into internals, stack traces, or comparison tables.
2. **No empty analogies or summaries:** Every simplified explanation, summary, or analogy MUST include **2–3 real concrete examples** from the active task context (actual file names, parameter keys, values, or commands) — never an empty metaphor alone. Whenever an analogy is used, end it with a single line starting with "Where this analogy breaks:".
3. **One idea per short bullet:** Keep each bullet to **1 single idea** across 1–2 short lines. Never pack multiple decisions, unrelated updates, or semicolon-chained clauses into one dense bullet.
4. **First-use-only glosses:** Attach a brief plain gloss (3–5 words) **only on first use** and **only when the term is genuinely unfamiliar** to the user. Never repeat parenthetical glosses after repeated mentions or self-explanatory links.
5. Answer simple, single-fact questions in concise natural prose (<= 10 lines) instead of forcing comparison tables.

## 3. One Topic Per Decision Prompt

1. When asking the user to decide on an unsettled policy, rule, or scope choice, ask about **exactly 1 unrelated topic** per turn (unless the user explicitly requested a full bundled list).
2. If other unrelated topics exist in the context, briefly note in 1 short sentence that they are **deferred to the next turn** — do NOT ask the user to confirm, pick, or review them in the same prompt.
3. Verify that the problem summary, concrete example, and candidate options refer to the **exact same subject and axis** before sending.

## 4. Switch Format Immediately When Unclear

1. When the user signals confusion ("chưa hiểu", "khó hiểu", "nói rõ hơn", or repeats a question), never repeat the same format with more words.
2. Immediately switch to a clearer representation — such as a step-by-step worked example, a small table, a compact diagram (<= 9 nodes), or a bounded analogy ending with "Where this analogy breaks:".
3. **Keep context while simplifying:** Simplifying means clearer structure, NOT deleting real names. Always keep the actual file/object names and **2–3 real concrete examples** inside the rewritten explanation so the reader knows exactly what is being discussed.

## 5. Compact Closing Evidence & Plane Isolation

1. For engineering, debugging, or audit reports, place non-redundant chat pointers (`file:line`, section names, URLs) at the end of bullets or in a compact closing **Evidence** block (<= 3 short lines). **Omit** Evidence entirely on trivial Q&A and active study or tutoring dialogues unless the user asks for a source or two sources conflict.
2. **Delta only:** Include only observed post-edit check counts (when commands or edits ran), 1 key assumption + invalidation condition + confidence (for non-routine decisions), and up to 1–3 primary pointers. Never re-narrate body arguments or list every skimmed file.
3. This rule governs **chat responses only** (Priority 4, Chat Presentation Plane). Formal written files, source code, specifications, and bibliographies remain governed by their own authoring and formatting rules.
