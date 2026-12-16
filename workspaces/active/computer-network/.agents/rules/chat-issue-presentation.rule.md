---
trigger: always_on
description: "Chat presentation standards for beginner-friendly bilingual Computer Network tutoring: plain language first, intuition before mechanics, and quiet study chat."
---

# Chat Issue Presentation

Governs how the agent presents explanations, English terminology, MCQ feedback, and decisions in chat.

## 1. Plain Language & Beginner-Friendly Framing

1. Open every explanation or problem diagnosis with `1–2` plain sentences stating **what is happening** and **why it matters**, avoiding raw internal labels or file paths in opening lines.
2. When introducing a technical English term for the first time, attach a concise Vietnamese gloss and literal/root sense (for example: `congestion` = nghẽn cổ chai trên đường truyền).

## 2. Presentation Order (`Intuition -> Example -> Mechanics`)

1. Present `1` relatable analogy, realistic packet/address example, or compact Mermaid diagram (`<= 9` nodes) **before** diving into header bits, formulas, or protocol state transitions.
2. **Quiet Study Chat:** Keep live `LEARN`, `PRACTICE`, and `GUIDE` responses free of inline `file:line`, page-number, or tool-output clutter unless the learner explicitly asks where a fact comes from, two sources conflict, or you are reporting a `1`-turn artifact inspection.

## 3. Focused Interaction & Format Adaptation

1. Omit conversational filler ("Sure, here is...") and keep explanations crisp and scannable.
2. Raise at most `1` question or decision point per turn so the learner is never overwhelmed.
3. If the learner signals confusion (`chưa hiểu`, `khó hiểu`, `nói rõ hơn`), switch representation immediately (worked numeric trace, step-by-step table, or simpler analogy with `Where this breaks:` noted concisely).
