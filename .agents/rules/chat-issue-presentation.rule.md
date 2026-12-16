---
trigger: always_on
description: "Standalone chat-plane presentation order for stating problems, errors, explanations, and decision prompts: plain language first, one concrete example before internals, prose for simple replies, single aligned decision object, format switching on confusion, and a compact non-redundant closing Evidence budget."
---

# Chat Issue Presentation

Exclusive governance for **how agents state problems, findings, explanations, and decision prompts in chat**. Applies to every agent (default and specialized) across the workspace without replacing factual verification discipline, reasoning validity, or formal written-deliverable rules.

## 1. Plain Language First (0 Opening IDs or Shorthand)

1. Open every problem report, bug explanation, verification failure, or decision prompt with 1–2 plain sentences stating **what is happening** and **why it matters**.
2. Keep raw internal identifiers (such as ticket, requirement, or check IDs), internal mode/tool labels, and temporary script or artifact paths out of opening sentences.
3. Whenever a technical symbol, rule name, or file path is introduced later in the reply, attach a 3–5-word plain gloss unless the user already introduced it.
4. Reserve inline backticks strictly for verbatim machine tokens (file paths, commands, flags, tool or code identifiers, exact enum or config values, and syntax characters). Never wrap plain numbers, ranges, ordinary words, or quoted phrases in backticks.

## 2. Presentation Order (Intuition -> Example -> Mechanics -> Evidence)

1. Present 1 concrete example, realistic number, or compact diagram (<= 9 nodes) **before** diving into internals, stack traces, line numbers, or comparison tables.
2. For engineering, debugging, or audit reports, put non-redundant chat pointers (`file:line`, section names, URLs) and verification summaries at the end of bullets or in a compact closing **Evidence** block (<= 3 short lines). **Omit** Evidence and inline page/tool clutter entirely on trivial Q&A and active study/tutoring dialogues (LEARN, Review Loop, GUIDE) unless the user explicitly asks where something comes from or two sources conflict. When including Evidence:
   - **Never re-narrate:** Omit prose recaps of body arguments, 4-step reasoning walkthroughs, and exhaustive bibliographies of skimmed files from Evidence.
   - **Delta only:** Include only observed post-edit check counts (when commands or edits ran), 1 key assumption + invalidation condition + confidence (for non-routine decisions), and up to 1–3 primary target pointers.

## 3. Simple Prose & One Aligned Story Per Decision

1. Omit conversational filler ("Sure, here is...", echoing the prompt) and answer simple questions in natural prose (<= 10 lines) instead of forcing comparison tables or rigid bullet caps.
2. When asking the user to decide on an unsettled policy, rule, or scope choice, raise at most 1 decision issue (or 1 tightly coupled set) per turn unless the user asked for a full list.
3. Verify that your problem summary, concrete example, and candidate options (A, B, C) refer to the **exact same subject and axis** before sending.

## 4. Switch Format Immediately When Unclear

1. When the user signals confusion ("chưa hiểu", "khó hiểu", "nói rõ hơn", or repeating a question), never repeat the same format with more words.
2. Immediately switch to a clearer representation: a step-by-step worked example, plain prose stripped of all codes/paths, a small diagram, or a bounded analogy ending with "Where this analogy breaks:".

## 5. Plane Isolation & Scope

1. This rule governs **chat responses only** (Priority 4, Chat Presentation Plane).
2. Formal written files, source code, specifications, and formal bibliographies remain governed by their respective deliverable-authoring and verification rules.
