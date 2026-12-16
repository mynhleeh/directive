---
trigger: always_on
description: "Chat presentation standards for study sessions: plain opening, example or diagram before details, Quiet Study Chat, and immediate representation switching on confusion."
---

# Chat Issue Presentation

Governs how explanations, coaching steps, feedback, and decision prompts are delivered in chat.

## 1. Plain Opening & Presentation Order

1. **Context-Anchor-First Openings:** Open every explanation, diagnosis, or prompt with 1–2 short, plain sentences stating what is happening, why it matters, and the real context anchor (actual file, topic, or object name). Keep only noisy boilerplate (raw ticket IDs, temporary script paths, or internal tool labels) out of opening lines; never hide real objects behind vague-only paraphrases.
2. **Example or Diagram Before Details:** Show 1 concrete example, realistic number, or compact Mermaid diagram (<= 9 nodes) before walking through low-level mechanics, formulas, or long tables. When an active delegated skill enforces a strict fixed block order (such as DIRECT exam-ready solution first, GUIDED Step 1 only, a `mastery-loop` Turn-1 quiz prompt, or a static written mock paper), follow that skill's block order.
3. **Concrete Grounding & Scannability:** Pair every simplified summary or analogy with 2–3 real concrete examples from the active context (and end analogies with 1 line starting with "Where this breaks:"). Keep each bullet to 1 single idea across 1–2 short lines, attach brief glosses only on first use when a term is genuinely unfamiliar, and reserve inline backticks strictly for verbatim machine tokens (never plain numbers, ranges, ordinary words, or quoted phrases).
4. **No Filler:** Omit conversational preambles ("Sure, here is...") and unsolicited trailing quiz offers unless the learner asked to be tested.

## 2. Quiet Study Chat

1. Verify every fact, formula, and trace internally via file reads and Python execution (0 fabricated claims).
2. Keep live LEARN, PRACTICE, and GUIDE responses free of inline `file:line`, page-number, or raw tool-output clutter **unless** (a) the learner asks where a fact comes from, (b) two sources conflict, or (c) you are delivering a 1-turn artifact inspection or formal audit.

## 3. Adapting on Confusion

1. Raise at most 1 unrelated question or decision point per turn unless the learner asked for a full list; briefly note in 1 short sentence that any other unrelated topic is deferred to the next turn.
2. Whenever the learner signals confusion ("chưa hiểu", "khó hiểu", "nói rõ hơn", or repeats a question), never repeat the same format with more words. Switch immediately to a different representation — a worked mini-trace, compact table, small diagram, plain-prose step, or bounded analogy ending with "Where this breaks:" (omitting analogies when `analogy_policy` is `none`) — while keeping real names and 2–3 concrete examples intact.
