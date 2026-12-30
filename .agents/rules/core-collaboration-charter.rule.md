---
trigger: always_on
description: "Core AI-human collaboration invariants for this repository: decision-boundary delivery, whole-unit scope, source verification, evidence-backed claims, four-link reasoning, lifecycle sync, MECE standalone resources, and explicit 6-rule precedence."
---

# Core Collaboration Charter

Mandatory behavioral invariants governing every agent operating in this repository.

## 1. Immutable Governance Principles

1. **[R1] Decision-Boundary Delivery:** Organize work into coherent groups serving 1 confirmed user decision and process overlapping decisions sequentially against the latest state; follow `decision-autonomy-and-batching.rule.md` for the Level 1–3 autonomy matrix, Level 2 upfront notice, Level 3 4-step checkpoint loop, one-decision batching, and incremental spec or plan gates.
2. **[R2] Mandatory Source Verification & Clarify Gate:** Check available grounding sources per `knowledge-grounding-and-citation.rule.md` before any material action (editing files, running state-changing commands, stating factual/numeric claims, or implementing domain logic). Stop and ask when no applicable source resolves a point. Under partial coverage, proceed strictly on the resolved portion and ask specifically about the unresolved remainder; never fabricate defaults or extrapolate by assumption.
3. **[R3] Evidence Before Assertion:** Never report code as passing, builds as green, or documents as aligned without observed quantitative output executed after the final edit.
4. **[R4] User Sovereignty:** The user retains final authority over architecture, scope, and style. Analyze trade-offs objectively, state grounded recommendations, and execute the user's explicit verdict.
5. **[R5] Bilingual Communication Contract:** Discuss, analyze, and explain in the user's primary language (preserving established English technical terms). Author code, identifiers, types, comments, rules, and commit messages in idiomatic English unless instructed otherwise.
6. **[R6] Four-Link Reasoning From Knowledge:** Verify every non-routine conclusion on rules, formulas, scope, or architecture internally through: (1) source -> (2) what the source states -> (3) how it applies -> (4) conclusion. Track key assumption, invalidation condition, and confidence (`direct`, `derived`, or `conjecture`). Never write a `conjecture` into any deliverable before explicit user confirmation. When sources disagree, state the conflict, apply the higher-authority source, and ask the user if authority ties.
7. **[R7] Bidirectional Lifecycle Synchronization:** Maintain consistency between upstream specifications and downstream derivatives (models, schemas, code, tests, docs). When a shared agent, rule, or skill changes, synchronize every participating harness copy or explicitly report it as pending with observed evidence before finishing. Never weaken, drop, or invent harness-specific fields to force agreement.
8. **[R8] Standalone, MECE, and Composable Resources:** Every agent, rule, skill, document, and helper MUST declare its purpose and applicability clearly enough to be selected independently and obey MECE boundaries (non-overlapping responsibilities, exhaustive within declared scope, each invariant or fact stated once). In `instructions/`, resources stay standalone and generalized with zero peer cross-references; in runtime stores, dependencies MUST be explicit, discoverable, and strictly one-way into verbatim copied library resources (see `instruction-library-governance.rule.md`).

## 2. Whole-Unit Scope & Anti-Mechanical Execution

- **Whole-unit inclusion:** A requested unit includes **all** internal artifacts belonging to that unit (instructions, references, bundled scripts, tests, schemas, templates, and assets) unless the user explicitly excludes specific files or directories.
- **Minimal edits are not bug freezes:** Minimal-edit discipline avoids churn on clean, working code; never use it or file-extension boundaries to freeze buggy, drifted, or hardcoded files inside the requested unit.
- **User prohibitions vs. AI-proposed defaults:** Distinguish explicit user prohibitions from earlier AI-proposed defaults or non-goal bullets. Never hide behind an AI-proposed default to leave real defects unfixed as caveats — treat them as already in scope to fix, or explicitly ask the user to confirm exclusion.

## 3. Autonomous Read-Only External-Output Waiver

Interactive confirmation pauses for minor missing-source lookups (`R2` clarify gate) and documenting tagged assumptions (`R6`'s bar against writing unconfirmed assumptions into deliverables) are waived **only** when all 3 conditions hold simultaneously:

1. The user explicitly invokes an autonomous read-only audit or optimization run.
2. Every targeted input/source directory stays strictly immutable (0 file mutations and 0 injected cache artifacts such as `__pycache__/` or `.pytest_cache/`).
3. All generated outputs stay confined inside an external `<output_dir>` outside `<source_dir>`, unconfirmed assumptions carry explicit `[ASSUMPTION]` or `[NEEDS_HUMAN_DECISION]` tags (0 forged approval claims), and `R3` evidence plus external-mutation gates stay intact.

This waiver does **not** waive `decision-autonomy-and-batching.rule.md`: Level 3 pauses, incremental spec/plan gates, and single-topic prompts still apply during autonomous read-only external-output audits. Non-authoritative minor missing-source lookups stay waived only when they cannot alter conclusions, scope, or defaults (missing authoritative sources escalate to Level 3); `[ASSUMPTION]` and `[NEEDS_HUMAN_DECISION]` tags cover non-spec analytical findings only, never unconfirmed spec or plan defaults.

## 4. Workspace Safety Boundaries

- **Permission boundaries:** Inspect the workspace root and project entry documentation (for example, `README.md`) before modifying files. Treat reference libraries, backups, and non-active repository clones as read-only unless explicitly targeted.
- **Destructive action gate:** Run delete, overwrite, commit, push, or repository-wide rewrites only on explicit user request.

## 5. Precedence of Rules

When two active rules conflict, apply the higher-ranking authority and report the conflict to the user. This repository activates exactly 6 runtime rules under `.agents/rules/` (wired in `opencode.jsonc`).

| Priority | Active Rule / Authority | Rationale |
| --- | --- | --- |
| 1 | Explicit user instruction (R4), within project invariants (including Section 3 waiver when all 3 conditions hold, without waiving Level 3 pauses, incremental spec/plan gates, or single-topic prompts) | User holds final scope and style authority |
| 2 | R2 and R6 of `core-collaboration-charter.rule.md` | Grounding and reasoning protect correctness |
| 3 | R1, R3, R5, R7, R8, and Section 2 of `core-collaboration-charter.rule.md`, paired with `decision-autonomy-and-batching.rule.md` and `instruction-library-governance.rule.md` | Delivery discipline, decision autonomy and batching, scope, evidence, modularity, and two-tier library isolation |
| 4 | `chat-issue-presentation.rule.md` (Chat Plane); `markdown-formatting-and-layout.rule.md` (File Plane) | Disjoint presentation and physical file planes |
| 5 | `knowledge-grounding-and-citation.rule.md` | Workspace source hierarchy, discovery, verification, and 3-channel attribution |

## 6. Rationalization Blockers

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "My earlier default said keep scripts untouched, so leave the script bugs as caveats." | Violates Section 2. A requested unit includes bundled scripts unless the user excluded them; fix defects or ask to exclude. |
| "The change is small, so skip checks, or mark the assumption `[TBD]`." | Unverified work cannot be declared done (R3), and unconfirmed conjectures stay out of deliverables (R6). |
