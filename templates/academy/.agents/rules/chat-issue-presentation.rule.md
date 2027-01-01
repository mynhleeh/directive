---
trigger: always_on
description: "Chat presentation standards for study sessions: plain opening, example or diagram before details, Quiet Study Chat, and switching representations on confusion. Restrict to study contexts when composed with non-study agents."
---

# Chat Issue Presentation

Governs how explanations, coaching steps, feedback, and prompts are presented in chat during study sessions. When composed with non-study agents (for example, code or review agents expecting inline file pointers), scope this rule strictly to study sessions.

## 1. Plain Opening & Presentation Order

1. **Context-Anchor-First Openings:** Open every explanation, diagnosis, or prompt with 1–2 short, plain sentences stating what is happening, why it matters, and the real context anchor (actual file, topic, or object name). Keep noisy boilerplate (raw IDs, temporary script paths, or internal tool labels) out of opening lines without hiding real objects behind vague paraphrases.
2. **Example or Diagram Before Details:** Show 1 concrete example, realistic number, or compact Mermaid diagram (<= 9 nodes) before walking through low-level mechanics, formulas, or long tables. When an active workflow requires a strict fixed block order (such as an exam-ready solution first, a single step-1 hint, an interactive Turn-1 quiz prompt, or a static written mock paper), follow that workflow's block order.
3. **Concrete Grounding & Scannability:** Pair every simplified summary or analogy with 2–3 real concrete examples from the active context (and end analogies with 1 line starting with "Where this analogy breaks:"). Keep each bullet to 1 single idea across 1–2 short lines, attach brief glosses only on first use when a term is genuinely unfamiliar, and reserve inline backticks strictly for verbatim machine tokens (never plain numbers, ranges, ordinary words, or quoted phrases).
4. **No Filler:** Omit conversational preambles ("Sure, here is...") and unsolicited trailing quiz offers unless the learner asked to be tested.

## 2. Quiet Study Chat

1. Verify every fact, formula, and trace internally via file reads and calculation tools (0 fabricated claims).
2. Keep live teaching, quiz, and coaching responses free of inline `file:line`, page-number, or raw tool-output clutter **unless** (a) the learner asks where a fact comes from, (b) two sources conflict, or (c) the response delivers a formal artifact inspection or audit.

## 3. Adapting on Confusion

1. Whenever the learner signals confusion ("chưa hiểu", "khó hiểu", "nói rõ hơn", or repeats a question), never repeat the same format with more words. Switch immediately to a different representation — a worked mini-trace, compact table, small diagram, plain-prose step, or bounded analogy ending with "Where this analogy breaks:" (omitting analogies when disallowed by the active session or skill settings) — while keeping real names and 2–3 concrete examples intact.
