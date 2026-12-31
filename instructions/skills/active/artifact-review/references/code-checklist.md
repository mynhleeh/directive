# Code and Test Checklist

Use when reviewing production code, scripts, schemas, migrations, or automated test suites.

## 1. Requirements and Plan Alignment

- Every required behavior from the task brief, requirements, or spec is implemented cleanly with no silent omissions.
- Deviations from the plan or interfaces are surfaced explicitly with technical justification rather than hidden.
- Public signatures, return types, exit codes, and error contracts match downstream callers and tests.

## 2. Correctness and Edge Cases

- Empty, null, whitespace-only, boundary, malformed, and unexpected inputs are handled accurately rather than silently misclassified or crashing.
- State transitions, error propagation, encoding/EOL handling, and cross-platform path behavior (including Windows vs. POSIX differences) work as intended.
- Resource cleanup, partial-failure safety, and idempotency hold where files, networks, or databases are mutated.

## 3. Security, Error Handling, and Reliability

- Untrusted input is validated cleanly; no silent broad exception swallowing hides real failures.
- No secrets, tokens, unsafe command construction, or unintended destructive operations appear in the diff.
- External side effects stay gated behind explicit flags, checks, or confirmations as required.

## 4. Scope Discipline and Maintainability

- Changes stay surgical to the requested unit: no unrelated adjacent rewrites, premature abstractions, or speculative configurability.
- Dead imports, unused variables, and orphaned helpers introduced by this change are removed (pre-existing unrelated dead code is noted as Bucket 4, not deleted).
- Responsibilities stay cohesive and readable without duplicating core logic across branches.

## 5. Testing Evidence and Compatibility

- New or changed behavior is covered by focused tests asserting real behavior (not mock echoes or tautologies), with failing-first evidence where applicable.
- Boundary and failure cases named in the spec or review focus have explicit tests.
- Full relevant project test suites ran after the final edit with observed exit status and failure names reported honestly.
- Backward compatibility, schema migrations, and configuration upgrades are addressed whenever existing contracts change.
