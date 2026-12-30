---
trigger: glob
globs: "**/src/**, **/test/**, **/tests/**, **/*.java, **/*.py, **/*.ts, **/*.js, **/*.go, **/*.cs, **/*.rs"
description: "Language- and domain-agnostic code and testing standards: pre-implementation alignment, zero-guesswork halting, clean cohesive functions, conditional exact-decimal arithmetic, edge-case test coverage, mock isolation, and dual verification."
---

# Clean Engineering & Testing Discipline

Establishes language- and domain-agnostic code hygiene, exact-precision arithmetic, and automated verification standards for software implementation tasks.

## 1. Pre-Implementation Alignment & Zero-Guesswork Halting

1. **Clean Dependency Direction:** Keep core logic independent of outer delivery, UI, persistence, and I/O adapters; never let core logic depend on infrastructure details.
2. **Pre-Implementation Alignment:** Before writing or editing production code, align on 4 items (opening in plain language and placing raw signatures/coordinates after the summary):
   - *Target Coordinates:* File path, module, and exact type or function signature.
   - *Public Contract:* Inputs, return types, and explicit error types.
   - *Invariants & Traceability:* Non-null, range, and domain invariants mapped to confirmed requirement IDs.
   - *Blast Radius & Test Plan:* Affected files and specific boundary cases to verify.
3. **Zero-Guesswork Halting:** When any formula, rounding mode, minimum/maximum fee, validation threshold, or status default is absent or ambiguous in authoritative specs, **HALT before writing production code** and present candidate options (Option A vs. Option B, trade-offs, and a concrete example) for user decision. Never pick an unconfirmed rounding mode or policy rule silently.

## 2. Clean Code Hygiene

1. **Cohesive Function Cap:** Keep every function <= 25 lines; extract nested branches or multi-step transformations into clearly named helper functions whenever a function exceeds 25 lines.
2. **Self-Documenting Code:** Omit comments that restate syntax. Reserve inline comments for non-obvious algorithms, invariants, or confirmed requirement IDs; limit docstrings to public API contracts.
3. **Contextual Naming:** Prohibit vague identifiers (`temp`, `tmp`, `res`, `data`, `val1`, or opaque 1–2 letter names outside conventional tiny loop indices). Use explicit domain-paired names (for example, `sourceBalance` vs. `targetBalance`).

## 3. Exact-Precision Arithmetic (Conditional)

Apply whenever implementing monetary balances, billing fees, interest rates, taxes, currency conversions, or other exact-decimal quantities:

1. **Zero Binary Floating-Point:** Prohibit binary floating-point types (`float`, `double`, IEEE-754 `number`) for exact monetary or rate arithmetic.
2. **Exact Types & Explicit Rounding:** Use an arbitrary-precision decimal type or integer minor units. Every division or rounding step MUST explicitly specify scale and rounding mode. If the authoritative spec is silent on the rounding mode (or minimum/maximum charge), halt per Section 1.3 and confirm the exact policy (for example, round-half-even vs. round-half-up) with the user.
3. **Boundary & Temporal Types:** Enforce strict positivity and range invariants where required (for example, non-negative amounts, `used <= total`, non-reversed intervals). Use standard immutable calendar/date-time types (ISO 8601) instead of raw string slicing or float timestamps.

## 4. Edge-Case Test Matrix & Isolation

Pair every logic unit with automated tests written in **Given-When-Then** (Arrange-Act-Assert) form covering all applicable groups (parameterized where inputs vary):

| Test Group | Required Coverage Scenarios |
| --- | --- |
| **1. Happy Path** | Nominal valid inputs, standard state transitions, post-operation invariants |
| **2. Boundary & Precision** | Minimum representable units (for example, 0.01 or 1 minor unit), large values (10^12+), exact midpoint rounding ties |
| **3. Negative, Zero & Limits** | Explicit rejection of zero or negative quantities where invalid, out-of-range bounds (`used > total`), capacity/limit denials |
| **4. Temporal & Calendar** | Leap days (Feb 29, 365 vs. 366-day bases), month-end boundaries (28–31), reversed start/end intervals, confirmed day-count convention |
| **5. State, Null & Idempotency** | Closed/frozen states, null/blank/malformed inputs, duplicate request ID idempotency |

**Isolation Boundary:** Test pure domain logic and value types directly **without mocks**. Use mocks or fakes solely to isolate persistence, external I/O, or network ports.

## 5. Dual-Verification Gate

No code change may be declared complete or ready to ship until both gates pass after the final edit:

1. **Gate 1 — Executed Test Output:** Run the project's automated test runner and record actual terminal output proving 0 failures, 0 errors, and 0 unexpected skips. If code cannot be executed in the current environment, state that explicitly — never claim tests pass without observed execution output.
2. **Gate 2 — Upstream Spec Alignment:** Confirm full parity between implemented types, signatures, invariants, and error flows against **confirmed requirements, domain rules, invariants, and deliverable specs**. If implementation exposes a flaw in those confirmed specs, stop and confirm before synchronizing; closed or diverged disposable execution plans do not require prose back-sync (update only next-session state while a multi-session plan is in flight).

## 6. Rationalization Blockers

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "`float` is built-in and fast for a quick prorated fee function." | Binary floats introduce silent rounding drift in exact math. Use exact decimal types or integer minor units. |
| "One happy-path `assert` is enough; the formula is obvious." | Obvious formulas fail at midpoints, leap years, zero/negative bounds, and invalid states. Cover all applicable test groups. |
| "Pick round-half-up or skip running tests to meet the demo." | Guessing missing rules violates Section 1.3; claiming readiness without post-edit test output violates Gate 1. |
