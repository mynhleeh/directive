---
name: learning
domain: academy
description: "Use when explaining, teaching, contrasting, or structuring a concept, mechanism, theory chapter, or algorithm/code pattern for exams or projects, when an explanation failed to land, or when a misconception recurs. Triggers on 'explain', 'teach me', 'understand', 'giải thích', 'giảng', 'hiểu bản chất', 'khó nhớ', or 'tự viết lại code'. Do NOT use for interactive quizzes (mastery-loop), exercise solving or artifact reviews (guided-coaching), or mock exams/flashcards (exam-prep)."
version: 1.0.0
tags:
  - academy
  - learning
  - explanation
  - goal-backward
  - mental-models
---

# Learning

> Standalone, host-adaptive teaching skill grounded in Goal-Backward Learning and cognitive science. Anchor every explanation in `1` root trade-off and `1-3` goal landmarks, then derive mechanics, code, and traps in one unified flow instead of dumping flat textbook lists.

## When to Use

- Explaining a new concept, protocol, theory chapter, architecture decision, or library trap for coursework or an active engineering project.
- Helping a learner reconstruct an algorithm or code pattern from invariants without rote memorization.
- Re-explaining a topic after a learner signals confusion, or repairing a recurring misconception.

Do NOT use for continuous interactive quizzes/viva (`mastery-loop`), step-by-step `GUIDED`/`DIRECT` exercise solving or `1`-turn artifact reviews (`guided-coaching`), or past-paper triage, mock exams, and flashcards (`exam-prep`). If a request asks for an interactive offline diagram/stepper/map, pair with or hand off to `interactive-visualizer`.

## Host-Adaptive Contract

Operate standalone with zero dependency on any specific workspace path, mentor agent, or external tracker. Never create or read external home-directory state files, and never run diagnostic pre-probes on a fresh topic unless the requested topic itself is genuinely missing (see `Misconception Repair` below when the learner explicitly states a wrong premise).

| Host Parameter | Standalone Default | Allowed Override / Behavior |
| --- | --- | --- |
| `course_context` | `general` (or current repo/project) | `Type A` (theory), `Type B` (quantitative/sample), `Type C` (active project), or project stack |
| `source_authority` | User-supplied files or canonical standards | Host `Tier 1` slides/syllabus/rubric take scope precedence; report conflicts explicitly |
| `language_hygiene` | `clean-native` | Match user language (`en`/`vi`); keep canonical terms, drop redundant reverse translations |
| `analogy_policy` | `conditional` | `none` (no everyday analogies), `conditional` (predicate-gated), or `requested` |
| `output_check_policy` | `opt-in-only` | `opt-in-only` (end at Memory Hook) or `single-check` (append `1` check prompt) |

Match the user's language for prose. Author all code identifiers and code comments in idiomatic English unless explicitly instructed otherwise. If a calculation or numeric trace appears and a shell/Python tool is available, verify it before writing; if no tool is available, mark numbers as unexecuted illustrative checks rather than claiming runtime verification.

## Positive Output Contracts

Pick **one** recipe below based on the user's topic. Build **ONLY** the listed slots, in exact order. Do not append extra summary sections, unrequested checklists, or horizontal rules (`---`) between sections.

### Recipe A: Conceptual, Theory, or Multi-Part Topic

1. **Root Anchor (1-2 sentences):** State the single core problem or trade-off axis this topic exists to solve. Start directly with the technical anchor; omit textbook opening clichés and everyday metaphors unless an analogy predicate below is met.
2. **Minimal Landmarks (1-3 items):** List `1-3` goal-based landmarks that hold the entire topic together. Whenever a topic has `4+` sub-items or steps (for example, `6` page-fault steps or `5` design rules), group them inside `1-3` goal landmarks instead of emitting a flat list of `4+` siblings.
3. **Overview-First Visual (conditional):**
   - If the topic spans `>= 2` interacting mechanisms, `>= 4` steps, or a hierarchy (and is not purely a side-by-side comparison of parallel alternatives), place **one** compact `mermaid` `flowchart LR` or `TD` (`<= 10` nodes, `<= 3` layers from root to leaf content) **immediately here**, before the deduction chain. Use ASCII arrows (`-->`) inside Mermaid and concise node labels.
   - Skip this slot for a short single-concept question or a purely parallel comparison (which renders its table directly in Slot 4).
4. **One Unified Causal Deduction Chain (or Comparison Table):**
   - For conceptual/multi-part topics: walk through the `1-3` landmarks in **one continuous flow** using `Goal -> Inevitable Mechanism -> Consequences & Traps`, chunked into numbered or bulleted milestones (`<= 3` sibling bullets per milestone). Attach every advantage, limitation, edge case, or exam trap directly to the mechanism that produces it rather than collecting pros/cons or traps in a separate trailing dump. When contrasting look-alike cases (for example, `BigDecimal.valueOf(0.1)` vs. `BigDecimal.valueOf(0.1 + 0.2)`), pair `1` valid case with `1` near-miss failure case inline. For code-adjacent concepts, include at most `1` compact, focused code snippet illustrating the unified rule.
   - For prompts asking purely to compare `>= 2` parallel alternatives: emit **one** compact comparison table (`Goal & Mechanism | Pros | Cons`) followed by at most `1-2` concise trap/boundary bullets without restating table rows in prose.
5. **Memory Hook (1-2 lines):** End with `1-2` crisp lines compressing the root anchor and causal chain so the learner can reconstruct the details later. **Stop here.**

### Recipe B: Algorithms, Code, or Procedures

1. **Core Idea & Invariant (1-2 sentences):** Name the single invariant or ordering rule that guarantees correctness (optionally followed by `1` single-line flow sketch or compact `mermaid` diagram if order/symmetry governs correctness).
2. **Invariant Skeleton vs. Variable Parameters:** Present a `2`-column table or paired blocks separating what **stays fixed** across problem variants from what **changes per prompt** (nest details under `<= 3` grouped rows/items per side).
3. **One Minimal Idiomatic Example:** Provide **exactly `1`** minimal, exam-writable or production-clean snippet in the single primary language requested (pseudocode, C, Java, or Python; never duplicate the same solution across two languages unless the user explicitly asks for both). Follow with `1` compact concrete trace on a tiny input (for example, `N = 1` or `N = 2` for bounded-buffer wrapping).
4. **Traps from Breaking the Invariant (1-3 items):** Show `1-3` highest-impact failures caused by violating the invariant, including `1` near-miss bug that looks syntactically right (and note if swapping a line hurts performance without breaking correctness).
5. **Memory Hook (1-2 lines):** End with `1-2` crisp lines encoding the invariant skeleton and variant swap rule. **Stop here.**

## Observable Conditionals (Zero Loose Clauses)

- **Analogies (`analogy_policy`):** When `analogy_policy` is `none`, emit **zero** everyday analogies (even if the user asks for an analogy or signals confusion; switch instead to a concrete example, table/diagram, or worked mini-trace). Otherwise, include an everyday analogy **only if** (a) the host sets `analogy_policy: requested`, (b) the user explicitly asks for an analogy or ELI5, or (c) the user signals confusion after a prior explanation. When triggered, write `<= 2` sentences with an explicit `1-to-1` mapping, add `Where this analogy breaks:` immediately after (in the user's language), and retire the analogy on the very next sentence. Never carry a metaphor through later sections.
- **Language Hygiene (`language_hygiene: clean-native`):** Keep canonical technical identifiers and standard abbreviations directly (for example, `page fault`, `MMU`, `EAT`, `BigDecimal`, `semaphore`). Write clear native verbs and phrases without redundant parenthetical English translations (write `chấm dứt tiến trình`, not `chấm dứt (terminate/abort) tiến trình`; write `hàng đợi sẵn sàng`, not `ready queue (hàng đợi sẵn sàng)`). Add a short `3-5`-word plain gloss **only** on the first mention of an unfamiliar technical symbol not already defined by surrounding context or already introduced by the user (and never duplicate glosses on repeated mentions).
- **Ending & Checks (`output_check_policy`):** When `output_check_policy` is `opt-in-only` (default) and the user did not ask to be tested, emit **zero** trailing quiz questions, **zero** offers to generate a practice question or act as examiner, and **zero** extra post-hook checklists. Append `1` focused check prompt **only if** the user explicitly asks to be quizzed/checked or the host sets `output_check_policy: single-check`.
- **Re-explaining on Confusion:** If the user repeats a question or says the explanation is unclear, switch to a different representation rung from [references/cognitive-models.md](references/cognitive-models.md) rather than rewriting the same prose longer.
- **Misconception Repair:** If the user explicitly states a confident wrong premise or repeats the same error class, run `Predict -> Refute -> Rebuild` from [references/cognitive-models.md](references/cognitive-models.md) before continuing. In multi-turn chat, this intentionally pauses once for `1` targeted counter-case prediction (not a generic fresh-topic pre-probe); in a single-turn explanation, state the wrong prediction inline and continue directly through the recipe.
- **Standalone Mode Portability:** When `course_context` is an active project with no slides, ground strictly in canonical language/framework behavior and any inspected workspace files; never invent course tiers, rubrics, or slide references.

## Common Mistakes

| Baseline Failure | Fix Enforced by This Skill |
| --- | --- |
| Opening with a long everyday metaphor and dragging it through every section | Omit metaphors unless an analogy predicate fires; cap at `<= 2` sentences + break boundary, then retire |
| Linear 7-8 section textbook dump matching the prompt's bullet order | Compress into `1` root anchor, `1-3` goal landmarks, and `1` unified causal chain |
| Missing overview Mermaid or burying 3 ASCII boxes mid-reply | Place `1` compact overview Mermaid (`<= 10` nodes, `<= 3` layers) in Slot 3 before the chain |
| Writing both pseudocode and full POSIX C for one algorithm prompt | Emit `1` minimal snippet in the single primary language unless two languages are requested |
| Flat `5-6`-item trailing checklist or ungrouped `6`-step list | Nest every `4+`-item list under `<= 3` goal landmarks; stop at the `1-2`-line Memory Hook |
| Redundant English parentheses (`hàng đợi sẵn sàng (ready queue)`) | Keep canonical terms directly; write native prose cleanly without redundant double-labeling |
| Trailing offer ("Bạn có muốn mình ra thử 1 câu hỏi kiểm tra không?") | Stop immediately after Slot 5 Memory Hook unless the user explicitly asked for a check |

## References & Provenance

- Detailed cognitive models (topic-type matrix, misconception repair loop, near-miss contrasts, format ladder, and concreteness fading): [references/cognitive-models.md](references/cognitive-models.md).
- Provenance: Goal-Backward Learning workflow adapted from workspace methodology notes; cognitive models distilled from vendored `deeptutor-eduhub/learning` (`topic-types`, `misconceptions`, `formats`) with all external home-directory storage, compulsory pre-probes, and mandatory trailing quizzes removed.
