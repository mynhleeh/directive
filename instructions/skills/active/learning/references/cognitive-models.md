# Cognitive Models for Learning

Compact reference distilled from `deeptutor-eduhub/learning` (`topic-types`, `misconceptions`, `formats`), stripped of external tracker paths and compulsory quiz loops. Load when classifying mixed material, repairing a wrong mental model, or switching representation after confusion.

## 1. Topic-Type Emphasis Matrix

Keep the positive output recipes in `SKILL.md` unchanged; shift emphasis inside Slot 4 (`Causal Chain`) or Slot 3 (`Example`) based on the material:

| Material Type | Examples | What Carries the Load | What Fails |
| --- | --- | --- | --- |
| **Factual / arbitrary** | Flags, port numbers, syntax tables, terminology | Grouping into `<= 3` functional buckets; direct recall/flashcards (`exam-prep`) | Inventing fake derivations for arbitrary mappings |
| **Conceptual** | Demand paging, `BigDecimal` scaling, DNS resolution | Root trade-off, causal deduction, near-miss contrasts, misconception repair | Reciting isolated definitions without cause-effect |
| **Procedural** | Semaphore code, SQL migrations, scheduling traces | `Invariant Skeleton vs. Variable Parameters`, `1` minimal example, trace | Reading prose only without seeing state change |
| **Verbatim** | Exact formulas (`EAT`), notation, quotes, CLI flags | Exact notation stated once + explicit unit conversion note | Loose paraphrase that drops required symbols |
| **Discrimination pairs** | `equals` vs. `compareTo`, `fork` vs. `vfork`, `swapper` vs. `pager` | Side-by-side inline contrast on the exact axis that splits them | Explaining each in a separate distant block |
| **Problem-solving** | Math derivations, debugging, algorithm selection | Recognition trigger ("when this invariant breaks, apply X") | Memorizing one surface template blindly |

**Mixed topics:** Most real requests blend types (for example, demand paging = verbatim `EAT` formula + conceptual `valid/invalid` & COW + procedural page-fault trace). Keep all strands inside the single unified causal chain, giving each strand its matching emphasis rather than flattening everything into definitions.

## 2. Misconception Repair (`Predict -> Refute -> Rebuild`)

A wrong mental model is not a blank space; lecturing over it lets the old model keep generating errors.

**Detection signals:**
- Same error class across different surface examples.
- Wrong claim stated quickly and with high confidence.
- Right conclusion backed by wrong reasoning.
- Everyday meaning or prior-domain habit imported blindly (for example, `double` equality habits applied to `BigDecimal`, or spreadsheet habits applied to SQL).
- Analogy properties extended past the mapping.

**Repair sequence:**
1. **Surface / Predict:** In multi-turn chat when a learner explicitly stated a wrong premise, pause once and ask what their current rule predicts on `1` concrete counter-case before announcing the error (this is targeted error repair, not a generic fresh-topic pre-probe). For a single-turn explanation of a known mistake, state the wrong prediction explicitly in `1` line inline and proceed directly.
2. **Refute explicitly:** Name the flawed premise, pinpoint the exact condition where it fails, and show the actual outcome.
3. **Rebuild from the valid kernel:** Keep the part of the learner's intuition that is still true, then attach the missing boundary condition (for example, "`BigDecimal.valueOf` does avoid the raw `0.1` binary literal, *only* when the argument has not already been computed in `double`").
4. **Re-check boundary later (opt-in):** Note the `1` boundary case to test if the learner later requests practice or flashcards. Do not write logs silently.

## 3. Near-Miss Contrasts & Format Ladder

### Near-Miss Contrast

- Pair a valid positive case with a **near-miss non-example** that differs on only `1` critical property (the boundary condition).
- Example: `BigDecimal.valueOf(0.1)` (safe string conversion) vs. `BigDecimal.valueOf(0.1 + 0.2)` (already corrupted before entering `valueOf`).
- Vary surface features while holding the deep invariant constant when illustrating a second case.

### Format Ladder (Switch Rung on Confusion)

When a learner says *"chưa hiểu"*, *"khó hiểu"*, or repeats the same question, **never** repeat the same format with more words. Move strictly to a different rung:

1. **Plain prose** (short causal sentences, minimal jargon)
2. **Concrete numeric or code example** (smallest input that exposes the mechanism)
3. **Bounded analogy** (`<= 2` sentences, explicit `1-to-1` mapping + `Where this analogy breaks:`, retired immediately; skip this rung when `analogy_policy` is `none`)
4. **Compact table or Mermaid diagram** (`<= 10` nodes, `<= 3` layers; do not restate every cell verbatim in prose)
5. **Worked mini-trace** (step-by-step state snapshot on `N = 1` or `2`)

### Concreteness Fading (for Abstract Topics)

When introducing an unfamiliar formal abstraction, progress in order:
`concrete instance -> stripped representation (skeleton/table) -> formal notation`.
