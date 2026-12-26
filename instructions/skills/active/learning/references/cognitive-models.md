# Cognitive Models for Learning

Compact reference for classifying mixed material, repairing wrong mental models, and switching representations after confusion while keeping the positive output recipes in `SKILL.md` unchanged.

## 1. Topic-Type Emphasis Matrix

Shift emphasis inside Slot 4 (Causal Chain) or Slot 3 (Example) based on the material type:

| Material Type | Illustrative Examples | What Carries the Load | What Fails |
| --- | --- | --- | --- |
| **Factual / arbitrary** | Flags, port numbers, syntax tables, terminology | Grouping into <= 3 functional buckets; direct recall | Inventing fake derivations for arbitrary mappings |
| **Conceptual** | Cache eviction, exact-decimal scaling, DNS resolution | Root trade-off, causal deduction, near-miss contrasts, misconception repair | Reciting isolated definitions without cause-effect |
| **Procedural** | SQL migrations, binary search, scheduling traces | Invariant Skeleton vs. Variable Parameters, 1 minimal example, trace | Reading prose only without seeing state change |
| **Verbatim** | Exact formulas, notation, quotes, CLI flags | Exact notation stated once + explicit unit conversion note | Loose paraphrase dropping required symbols |
| **Discrimination pairs** | Equality vs. ordering, shallow vs. deep copy, sync vs. async | Side-by-side inline contrast on the exact axis that splits them | Explaining each in a separate distant block |
| **Problem-solving** | Derivations, debugging, algorithm selection | Recognition trigger ("when this invariant breaks, apply X") | Memorizing one surface template blindly |

**Mixed topics:** Keep all strands inside 1 unified causal chain, giving each strand its matching emphasis rather than flattening everything into definitions.

## 2. Misconception Repair (Predict -> Refute -> Rebuild)

**Detection signals:**
- Same error class across different surface examples.
- Wrong claim stated quickly with high confidence, or right conclusion backed by wrong reasoning.
- Prior-domain habit imported blindly (for example, binary-float equality habits applied to exact decimal arithmetic, or spreadsheet habits applied to SQL).
- Analogy properties extended past the mapping.

**Repair sequence:**
1. **Surface / Predict:** In multi-turn chat when a learner explicitly stated a wrong premise, pause once and ask what their rule predicts on 1 concrete counter-case (targeted error repair, not a generic fresh-topic pre-probe). In a single-turn reply, state the wrong prediction in 1 line inline.
2. **Refute explicitly:** Name the flawed premise, pinpoint the exact condition where it fails, and show the actual outcome.
3. **Rebuild from the valid kernel:** Keep the part of the learner's intuition that still holds, then attach the missing boundary condition (illustrative example: parsing decimal text "0.1" avoids binary drift *only* if the input was not already summed in binary float as `0.1 + 0.2`).
4. **Note boundary for later (opt-in):** Mention the 1 boundary case only if the learner asks for practice later. Do not write logs silently.

## 3. Near-Miss Contrasts & Format Ladder

### Near-Miss Contrast

- Pair a valid positive case with a **near-miss non-example** differing on only 1 critical property (the boundary condition).
- Vary surface features while holding the deep invariant constant when illustrating a second case.

### Format Ladder (Switch Rung on Confusion)

When a learner says "chưa hiểu", "khó hiểu", or repeats the same question, **never** repeat the same format with more words. Move strictly to a different rung while keeping concrete real terms/examples intact:

1. **Plain prose** — short causal sentences, minimal jargon.
2. **Concrete numeric or code example** — smallest input exposing the mechanism.
3. **Bounded analogy** — <= 2 sentences, explicit 1-to-1 mapping + 2–3 real examples + "Where this analogy breaks:", retired immediately (skip when `analogy_policy` is `none`).
4. **Compact table or Mermaid diagram** — <= 8 nodes, <= 3 layers, concise labels (do not restate every cell verbatim in prose).
5. **Worked mini-trace** — step-by-step state snapshot on `N = 1` or `N = 2`.

### Micro-Chunking & Implicit 5W1H

- **Chunk split threshold:** Under progressive chunked pacing, if one planned part introduces 4 or more brand-new concepts that each need a plain definition and rationale, split it into an extra part rather than skipping definitions or inflating bullets.
- **Silent 5W1H check:** Before finishing a part, verify that a newcomer can answer from the prose and example alone—without literal Q&A headers—what each new concept is, why it exists, which component acts, where/when it applies, and how it operates.

### Concreteness Fading

When introducing an unfamiliar formal abstraction, progress in order: concrete instance -> stripped representation (skeleton/table) -> formal notation.
