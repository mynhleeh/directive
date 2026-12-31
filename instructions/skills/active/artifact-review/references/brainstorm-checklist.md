# Brainstorm Checklist

Use when reviewing early-stage problem framing, design direction, or option comparisons before writing a finalized specification or plan.

## 1. Intent and Problem Clarity

- The underlying problem and desired outcome are stated in plain terms, separate from proposed implementation mechanics.
- Trigger context and real user pain points are grounded in observed artifacts or user statements, not invented history.
- Success criteria describe observable outcomes a reader can verify later.

## 2. Scope Boundaries

- Goals, non-goals, and anti-goals (what would count as failure even if technically working) are clearly separated.
- Proposed scope does not silently pull in unrelated refactors, tooling migrations, or external targets.
- Existing reusable assets and redundant layers are checked for subtraction, merging, or reuse before proposing brand-new components.

## 3. Constraints and Evidence

- Real constraints (platform, line endings, isolation boundaries, permissions, existing tests, budget) are cited from verified sources.
- Facts, inferences, and unverified conjectures are visibly separated; missing authoritative evidence is escalated as Bucket 2 (`needs_decision`) or Bucket 3 (`blocked_external`).

## 4. Alternatives and Trade-Offs

- At least two genuinely viable approaches (or an explicit rationale when only one fits) are compared on concrete trade-offs, with no strawman filler.
- Recommendation follows directly from stated constraints and goals rather than unexamined preference.
- Maintenance burden, migration cost, bloat impact, and rollback risk are surfaced plainly, considering subtraction or simplification as a first-class alternative.

## 5. Hidden Defaults and Premature Locking

- No unconfirmed defaults (paths, naming schemes, retention rules, round caps, tool choices) are buried in prose as settled facts.
- Unresolved choices are isolated clearly as open questions rather than bundled into a single take-it-or-leave-it proposal.
- Assumptions that could invalidate the chosen direction are stated with their invalidation condition.
