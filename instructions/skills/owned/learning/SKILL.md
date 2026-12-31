---
name: learning
domain: academy
description: "Use when explaining, teaching, contrasting, or structuring a concept, mechanism, theory chapter, or algorithm pattern, when a prior explanation failed to land, or when a misconception recurs. Triggers on 'explain', 'teach me', 'understand', 'giải thích', 'giảng', 'hiểu bản chất', 'khó nhớ', or 'tự viết lại code'. Do not use for interactive quiz loops, step-by-step exercise solving or artifact reviews, or written mock exams and flashcards."
version: 1.1.0
tags:
  - academy
  - learning
  - explanation
  - goal-backward
  - mental-models
---

# Learning

Standalone, host-adaptive teaching skill grounded in Goal-Backward Learning. Anchors every explanation in plain "what it is" grounding, implicit 5W1H completeness, concrete examples before mechanics, and clean causal deduction—delivering either a compact single-turn explanation or progressive part-by-part chunks instead of flat textbook walls.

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
| `pacing_mode` | `single-turn` | `single-turn` (complete compact recipe in 1 reply) or `chunked-progressive` (teach multi-part topics 1 focused part per turn with a 1-line plain-text pause; answer narrow single-concept questions or explicit one-turn summary requests in 1 turn) |

Match the user's language for prose; author code identifiers and comments in idiomatic English unless instructed otherwise. When a numeric calculation appears and a shell/calculation tool is available, verify it before writing; otherwise mark numbers as unexecuted illustrative checks.

## 3. Positive Output Contracts

Apply the universal grounding and anti-stuffing rules below under every `pacing_mode`, then follow either the **Chunked-Progressive Flow** (when `pacing_mode: chunked-progressive` on multi-part topics) or **1** single-turn recipe below. Do **not** append extra summaries, unrequested checklists, or horizontal rules (`---`) between sections.

### Universal Grounding & Anti-Stuffing Rules

- **Plain "What Is It?" + Example Before Mechanics:** Open each topic or part by stating plainly what the concept actually is and showing 1 concrete example, realistic input, or tiny scenario BEFORE formulas, abstract rules, or edge cases (in Recipe B, include a 1-line tiny-input illustration inside Slot 1 before Slot 2's invariant table).
- **Implicit 5W1H Completeness:** Naturally answer every applicable 5W1H dimension—what it is, why it exists, who or which component performs it, where it lives or operates, when it triggers, and how it works—woven smoothly into prose and examples without printing mechanical "What? / Why? / How?" headers.
- **New-Concept-On-Arrival (Mid-Chain Grounding):** Whenever a causal deduction chain introduces a new term, variable, field, state, or step not present in prior material, pause briefly (1–2 short lines) to explain what it is and why it appears at that exact step before continuing—never name-drop unexplained concepts.
- **One Idea Per Short Bullet (No Cap Gaming):** Keep every bullet to 1 single idea across 1–2 short lines (~25–30 words max). Prohibit chaining multiple independent ideas with semicolons or packing multi-clause parenthetical asides into one bullet. Never satisfy a bullet-count limit by inflating bullets into mega-paragraphs—split dense material across chunks under `chunked-progressive` or narrow scope instead.
- **Zero 3x Abstract Repetition & Conditional Visuals:** Never repeat the same points across opening, landmarks, crowded diagram labels, and prose. Keep `mermaid` conditional (<= 8 nodes, <= 3 layers, concise labels), omitting it whenever a concrete example or tiny table is clearer. Cap Memory Hook at 1–3 crisp short lines.

### Chunked-Progressive Flow (`pacing_mode: chunked-progressive`)

Use for multi-part topics, chapters, or multi-mechanism units when the host enables `chunked-progressive` (bypass chunking and reply in 1 compact turn for a narrow single-concept question or when the learner explicitly requests a one-turn summary):

1. **Turn 1 (Core Problem + Compact Roadmap + Part 1):**
   - Open with 1–2 plain sentences stating what the unit solves (the core problem or trade-off).
   - List a 2–3 line numbered roadmap (`Part 1/N..N/N`, marking Part 1 active).
   - Teach **Part 1 only** (~250–400 words): plain "what it is" + concrete example -> core mechanism in short 1-idea bullets (pausing 1–2 lines to ground any new mid-chain concept) -> optional 1–2 near-miss traps or source-discrepancy notes on separate short bullets (never stuffed mid-sentence).
   - End with 1 short plain-text transition line inviting questions or a continue cue to move to Part 2 (never emit an interactive button-picker widget or unsolicited quiz offer).
2. **Middle Turns (`Part 2..N-1`):** Teach strictly the active part (~250–400 words; split into an extra chunk if 4+ brand-new concepts cluster together) using the same plain "what it is" + concrete example -> mechanism -> optional trap/nuance order, optionally adding 1 compact `mermaid` (<= 8 nodes) or tiny table only when it genuinely clarifies that part, then close with the 1-line plain-text pause.
3. **Final Turn (`Part N`):** Teach Part N cleanly, close with 1 unit-level **Memory Hook** (1–3 crisp short lines), and stop (honoring `output_check_policy`).

### Recipe A: Conceptual, Theory, or Multi-Part Topic (`single-turn`)

1. **Root Anchor (1–2 sentences):** State plainly what the topic is and the single core problem or trade-off axis it exists to solve. Open directly with the technical anchor; omit textbook clichés and everyday metaphors unless an analogy predicate fires.
2. **Minimal Landmarks (1–3 items):** List 1–3 brief goal-based landmarks (1 short line each, without pre-narrating full mechanics). Group any 4+ sub-items or steps under 1–3 goal landmarks instead of a flat list.
3. **Overview-First Visual (conditional):**
   - Include **1** compact `mermaid` `flowchart LR` or `TD` (<= 8 nodes, <= 3 layers from root to leaf, concise labels) **only** when the topic spans >= 2 interacting mechanisms, >= 4 steps, or a hierarchy where a diagram clarifies structure better than prose or a table, using ASCII arrows (`-->`).
   - Skip for a short single-concept question, a purely parallel comparison (render its table directly in Slot 4), or when a concrete example is clearer.
4. **One Unified Causal Deduction Chain (or Comparison Table):**
   - *Conceptual/multi-part:* Walk through the 1–3 landmarks in **1 continuous flow** leading each milestone with 1 concrete example before mechanics (Goal -> Inevitable Mechanism -> Consequences & Traps), using short 1-idea bullets (1–2 lines, <= 25–30 words; pause 1–2 lines to ground any new mid-chain term). Attach consequences, edge cases, or source-discrepancy notes on separate short bullets rather than chaining semicolons or trailing pros/cons dumps. Pair 1 valid case with 1 near-miss failure case inline when contrasting look-alikes (illustrative example: parsing decimal text "0.1" directly vs. passing pre-computed binary float `0.1 + 0.2`). For code-adjacent topics, include at most 1 compact snippet.
   - *Pure comparison of >= 2 parallel alternatives:* Emit **1** compact comparison table (`Goal & Mechanism | Pros | Cons`) plus at most 1–2 concise trap bullets without restating table rows.
5. **Memory Hook (1–3 short lines):** Compress the root anchor and causal chain into 1–3 crisp short lines so the learner can reconstruct the details later. **Stop here.**

### Recipe B: Algorithms, Code, or Procedures (`single-turn`)

1. **Core Idea, Tiny Input & Invariant (1–2 sentences):** Name plainly what the algorithm or procedure does on a 1-line tiny-input illustration and state the single invariant or ordering rule guaranteeing correctness (optionally followed by 1 compact flow sketch or `mermaid` diagram <= 8 nodes if order governs correctness).
2. **Invariant Skeleton vs. Variable Parameters:** Present a 2-column table or paired blocks separating what stays fixed from what changes per prompt (<= 3 grouped rows per side).
3. **One Minimal Idiomatic Example:** Provide **exactly 1** minimal snippet in the single requested language (never duplicate across two languages unless explicitly asked), followed by 1 compact concrete trace on a tiny input (illustrative example: `N = 2` for ring-buffer wrapping).
4. **Traps from Breaking the Invariant (1–3 items):** Show 1–3 highest-impact failures caused by violating the invariant, including 1 near-miss bug that looks syntactically valid.
5. **Memory Hook (1–3 short lines):** Encode the invariant skeleton and variant swap rule in 1–3 crisp short lines. **Stop here.**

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
| Missing overview Mermaid or burying 3 ASCII boxes mid-reply | Place 1 compact conditional Mermaid (<= 8 nodes, <= 3 layers, concise labels) only when structure truly benefits |
| Writing both pseudocode and a full language implementation for 1 prompt | Emit 1 minimal snippet in the single primary language unless two are requested |
| Gaming a bullet cap by stuffing 3–5 semicolon-chained ideas into 1 mega-bullet | Keep 1 short idea per bullet (1–2 lines, <= 25–30 words); split dense topics across chunks under `chunked-progressive` |
| Rushing slide mechanics while skipping "what is it?" or name-dropping new mid-chain terms | Open with plain "what it is" + concrete example, weave 5W1H naturally (no literal labels), and pause 1–2 lines to ground every new concept |
| Separate trailing pros/cons dump or `---` horizontal rules between sections | Attach consequences/traps on separate short bullets; separate slots with headings only |
| Redundant reverse parentheses ("lỗi (failure)") | Keep canonical terms directly; write clean native prose |
| Trailing quiz offer ("Bạn có muốn mình ra thử 1 câu hỏi kiểm tra không?") | Stop cleanly after Memory Hook (or 1-line plain-text chunk pause under `chunked-progressive`) unless explicitly requested |

## 6. References

- [references/cognitive-models.md](references/cognitive-models.md) — Topic-type emphasis matrix, Predict -> Refute -> Rebuild misconception repair, near-miss contrasts, format ladder, micro-chunking with implicit 5W1H, and concreteness fading.
