---
name: learning
domain: academy
description: "Use when explaining, teaching, contrasting, or structuring a concept, mechanism, theory chapter, or algorithm pattern, when a prior explanation failed to land, or when a misconception recurs. Triggers on 'explain', 'teach me', 'understand', 'giải thích', 'giảng', 'hiểu bản chất', 'khó nhớ', or 'tự viết lại code'. Do not use for interactive quiz loops, step-by-step exercise solving or artifact reviews, or written mock exams and flashcards."
version: 1.0.1
tags:
  - academy
  - learning
  - explanation
  - goal-backward
  - mental-models
---

# Learning

Standalone, host-adaptive teaching skill grounded in Goal-Backward Learning. Anchors every explanation in 1 root trade-off and 1–3 goal landmarks, then derives mechanics, code, and traps in one unified flow instead of dumping flat textbook lists.

## 1. Scope & Activation

- **Activate:** Explaining a concept, protocol, theory chapter, architecture decision, or library trap; helping a learner reconstruct an algorithm or code pattern from invariants; re-explaining after confusion; or repairing a recurring misconception.
- **Do not activate:** Continuous interactive quiz or viva loops, step-by-step exercise solving or 1-turn artifact reviews, past-paper triage, mock exams, and flashcards, or building standalone interactive HTML diagrams/steppers/maps.

## 2. Host-Adaptive Contract

Operate with zero dependency on fixed workspace paths or external trackers. Never run diagnostic pre-probes on a fresh topic unless the requested topic itself is missing (see Misconception Repair when the learner states a wrong premise).

| Host Parameter | Standalone Default | Allowed Override / Behavior |
| --- | --- | --- |
| `course_context` | `general` (or current repo/project) | Type A (theory), Type B (quantitative/sample), Type C (active project), or project stack |
| `source_authority` | User-supplied files or canonical standards | Host primary slides, syllabus, or rubric take scope precedence; report conflicts explicitly |
| `language_hygiene` | `clean-native` | Match user language (`en`/`vi`); keep canonical terms, drop redundant reverse translations |
| `analogy_policy` | `conditional` | `none` (no everyday analogies), `conditional` (predicate-gated), or `requested` |
| `output_check_policy` | `opt-in-only` | `opt-in-only` (end at Memory Hook) or `single-check` (append 1 check prompt) |

Match the user's language for prose; author code identifiers and comments in idiomatic English unless instructed otherwise. When a numeric calculation appears and a shell/calculation tool is available, verify it before writing; otherwise mark numbers as unexecuted illustrative checks.

## 3. Positive Output Contracts

Pick **1** recipe below and build **only** its listed slots, in exact order. Do **not** append extra summaries, unrequested checklists, or horizontal rules (`---`) between sections.

### Recipe A: Conceptual, Theory, or Multi-Part Topic

1. **Root Anchor (1–2 sentences):** State the single core problem or trade-off axis this topic exists to solve. Open directly with the technical anchor; omit textbook clichés and everyday metaphors unless an analogy predicate fires.
2. **Minimal Landmarks (1–3 items):** List 1–3 goal-based landmarks that hold the entire topic together. Group any 4+ sub-items or steps under 1–3 goal landmarks instead of a flat list.
3. **Overview-First Visual (conditional):**
   - If the topic spans >= 2 interacting mechanisms, >= 4 steps, or a hierarchy (and is not purely a side-by-side comparison of parallel alternatives), place **1** compact `mermaid` `flowchart LR` or `TD` (<= 10 nodes, <= 3 layers from root to leaf) **immediately here**, before the deduction chain, using ASCII arrows (`-->`) and concise labels.
   - Skip for a short single-concept question or a purely parallel comparison (render its table directly in Slot 4).
4. **One Unified Causal Deduction Chain (or Comparison Table):**
   - *Conceptual/multi-part:* Walk through the 1–3 landmarks in **1 continuous flow** using Goal -> Inevitable Mechanism -> Consequences & Traps, chunked into <= 3 sibling bullets per milestone. Attach every advantage, limitation, edge case, or trap directly to the mechanism that produces it (never in a separate trailing pros/cons dump). Pair 1 valid case with 1 near-miss failure case inline when contrasting look-alikes (illustrative example: parsing decimal text "0.1" directly vs. passing pre-computed binary float `0.1 + 0.2`). For code-adjacent topics, include at most 1 compact snippet.
   - *Pure comparison of >= 2 parallel alternatives:* Emit **1** compact comparison table (`Goal & Mechanism | Pros | Cons`) plus at most 1–2 concise trap bullets without restating table rows.
5. **Memory Hook (1–2 lines):** Compress the root anchor and causal chain into 1–2 crisp lines so the learner can reconstruct the details later. **Stop here.**

### Recipe B: Algorithms, Code, or Procedures

1. **Core Idea & Invariant (1–2 sentences):** Name the single invariant or ordering rule guaranteeing correctness (optionally followed by 1 compact flow sketch or `mermaid` diagram if order governs correctness).
2. **Invariant Skeleton vs. Variable Parameters:** Present a 2-column table or paired blocks separating what stays fixed from what changes per prompt (<= 3 grouped rows per side).
3. **One Minimal Idiomatic Example:** Provide **exactly 1** minimal snippet in the single requested language (never duplicate across two languages unless explicitly asked), followed by 1 compact concrete trace on a tiny input (illustrative example: `N = 2` for ring-buffer wrapping).
4. **Traps from Breaking the Invariant (1–3 items):** Show 1–3 highest-impact failures caused by violating the invariant, including 1 near-miss bug that looks syntactically valid.
5. **Memory Hook (1–2 lines):** Encode the invariant skeleton and variant swap rule in 1–2 crisp lines. **Stop here.**

## 4. Observable Conditionals

- **Analogies (`analogy_policy`):** When `none`, emit **0** everyday analogies (even if asked or on confusion; switch to a concrete example, table/diagram, or worked mini-trace). Otherwise, include an everyday analogy **only if** (a) `analogy_policy: requested`, (b) the user explicitly asks for an analogy or ELI5, or (c) the user signals confusion after a prior explanation. When triggered, write <= 2 sentences with an explicit 1-to-1 mapping, add "Where this analogy breaks:" immediately after (in the user's language), and retire the analogy on the very next sentence.
- **Language hygiene (`language_hygiene: clean-native`):** Keep canonical technical identifiers and standard abbreviations directly (for example, `circuit breaker`, `Closed`, `Open`, `Half-Open`, `DNS`, `TLS`). Write clean native prose without redundant parenthetical reverse translations (never "lỗi (failure)" or "hàng đợi sẵn sàng (ready queue)"). Attach a 3–5-word plain gloss only on the first mention of an unfamiliar symbol not already introduced by the user.
- **Ending & checks (`output_check_policy`):** When `opt-in-only` (default) and the user did not ask to be tested, emit **0** trailing quiz questions, **0** offers to generate a practice question, and **0** post-hook checklists. Append 1 focused check prompt **only if** the user explicitly asks to be checked or `output_check_policy: single-check`.
- **Re-explaining on confusion:** When the user repeats a question or says the explanation is unclear, switch to a different representation rung in [references/cognitive-models.md](references/cognitive-models.md) rather than rewriting the same prose longer.
- **Misconception repair:** When the user states a confident wrong premise or repeats the same error class, run Predict -> Refute -> Rebuild from [references/cognitive-models.md](references/cognitive-models.md) (1 counter-case prediction pause in multi-turn chat; state the wrong prediction inline in single-turn replies).
- **Standalone portability:** When `course_context` is an active project with no slides, ground strictly in canonical language/framework behavior and inspected workspace files; never invent rubrics or slide references.

## 5. Common Mistakes

| Avoid | Prefer |
| --- | --- |
| Opening with an unrequested everyday metaphor and dragging it through every section | Omit metaphors unless an analogy predicate fires; cap at <= 2 sentences + break line, then retire |
| Linear 7–8 section textbook dump matching prompt order | Compress into 1 root anchor, 1–3 goal landmarks, and 1 unified causal chain |
| Missing overview Mermaid or burying 3 ASCII boxes mid-reply | Place 1 compact overview Mermaid (<= 10 nodes, <= 3 layers) in Slot 3 before the chain |
| Writing both pseudocode and a full language implementation for 1 prompt | Emit 1 minimal snippet in the single primary language unless two are requested |
| Separate trailing pros/cons dump or `---` horizontal rules between sections | Attach consequences/traps inline; separate slots with headings only |
| Redundant reverse parentheses ("lỗi (failure)") | Keep canonical terms directly; write clean native prose |
| Trailing quiz offer ("Bạn có muốn mình ra thử 1 câu hỏi kiểm tra không?") | Stop immediately after Slot 5 Memory Hook unless explicitly requested |

## 6. References

- [references/cognitive-models.md](references/cognitive-models.md) — Topic-type emphasis matrix, Predict -> Refute -> Rebuild misconception repair, near-miss contrasts, format ladder, and concreteness fading.
