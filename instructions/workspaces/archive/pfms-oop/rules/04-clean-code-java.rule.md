---
trigger: glob
globs: "**/*.java, **/src/**, **/test/**"
description: "Java clean code principles, financial data types (BigDecimal), self-documenting code, and JUnit 5 testing."
---

# 04. Clean Code Java & Testing Discipline

This rule establishes development, code hygiene, and automated testing standards for all Java source code and test suites within the PFMS project.

## 1. Financial Arithmetic & Type Safety

1. **Mandatory `BigDecimal` Usage:**
   - Strictly forbid the use of `float` or `double` for account balances, transaction sums, currency conversions, or interest rates to prevent IEEE-754 binary floating-point rounding errors.
   - Every division and arithmetic operation involving fractions must explicitly define scale and rounding mode: `RoundingMode.HALF_EVEN` (banker's rounding) as the default, unless the branch's requirements deliverable defines another rounding policy. Any other mode (for example `RoundingMode.HALF_UP`) is permitted only where the requirements deliverable documents the exception, and the code cites that business rule.
2. **Invariants & Boundary Validation:**
   - Validate that all transaction amounts are strictly positive: `amount.compareTo(BigDecimal.ZERO) > 0`.
   - Enforce wallet non-negativity unless an explicit overdraft credit facility is enabled for the account type.
   - Mandate the standard `java.time` API (`LocalDate`, `LocalDateTime`) for all temporal calculations.

## 2. Clean Code Hygiene & Self-Documenting Design

1. **Single-Responsibility Functions:**
   - Methods must perform a single coherent action and generally not exceed **25 lines of code**.
   - Decompose nested conditionals or multi-step algorithms into descriptive `private` helper methods.
2. **Self-Documenting Code (Zero Redundant Comments):**
   - Eliminate trivial comments that merely parrot language syntax (e.g., `// get balance`, `// calculate total`, `// return list`).
   - Reserve comments strictly for non-obvious mathematical algorithms or explicit references to business rules and requirement tracking identifiers in the branch's requirements deliverable.
   - Limit JavaDoc strictly to public API contracts and major interface definitions.
3. **Contextual Naming Standards:**
   - Strictly forbid single- or double-letter variables (`a, b, x, temp, res, data`).
   - Use contextually distinct domain names: `sourceWallet` vs. `targetWallet` (never `wallet1, wallet2`), `calculateAccruedInterest()` vs. `calculatePenaltyFee()`.

## 3. Automated Testing Standards (JUnit 5 & Mockito)

1. **Mandatory 5-Group Financial Edge-Case Matrix Compliance:**
   - Mọi suite kiểm thử tự động của Java bắt buộc phải thỏa mãn Ma trận 5 nhóm Edge-Case tài chính được quy định chi tiết tại `09-pedagogical-code-implementation.rule.md` (Section 4). Every test suite across domain models and business services must enforce:
     - **Group 1 - Happy Path:** Nominal valid transactions, normal deposits/withdrawals, standard interest calculations.
     - **Group 2 - Boundary & Precision:** Minimum currency units (`0.01` or `1 VND`), large sums (`10^12+`), banker's rounding (`RoundingMode.HALF_EVEN`), and scale precision.
     - **Group 3 - Negative & Zero Values:** Rejection of zero/negative transaction amounts, overdraft denial without credit facility (`InsufficientFundsException`).
     - **Group 4 - Temporal Invariants:** Leap year calculations (Feb 29), month-end boundaries (28-31), chronological sanity, and SBV Circular 14/2017/TT-NHNN actual-day interest rules.
     - **Group 5 - State & Robustness:** Frozen/closed account rejections, null/blank inputs, idempotency across duplicate transaction IDs.
2. **Test Structure, Parameterization & Self-Documentation:**
   - Every domain entity, value object, and business service must be covered by a corresponding `*Test.java` suite.
   - Structure all test methods following the **Given - When - Then** (or Arrange - Act - Assert) pattern.
   - Utilize JUnit 5 `@ParameterizedTest` (with `@ValueSource`, `@CsvSource`, or `@MethodSource`) and meaningful, human-readable `@DisplayName` annotations for all financial edge-case and boundary matrices.
3. **Isolation via Mockito:**
   - Decouple service tests from filesystem, database, or external persistence layers using Mockito (`@Mock`, `@InjectMocks`, `verify()`). Pure domain entities and value objects must be tested without mocks.
4. **Dual-Verification Gate Enforcement:**
   - Every testable unit must pass the Dual-Verification Gate defined in `09-pedagogical-code-implementation.rule.md` (Section 5) prior to declaration of `DONE`:
     - **Gate 1 (Automated Test Execution Log):** Actual terminal execution log via `mvn test -Dtest=<TargetUnitTestClass>` showing `BUILD SUCCESS` with `Failures: 0, Errors: 0, Skipped: 0` (Rule 00 [R3] Evidence Before Assertion).
     - **Gate 2 (Bidirectional Traceability & Design Alignment):** 100% verification against upstream UML class diagrams and SRS use case specifications.
