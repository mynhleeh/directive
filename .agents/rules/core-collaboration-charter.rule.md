---
trigger: always_on
description: "Core AI-human collaboration invariants for this repository: decision-boundary delivery, 3-question decision gate, whole-unit scope, source verification, evidence-backed claims, four-link reasoning, lifecycle sync, MECE standalone resources, and explicit 5-rule precedence."
---

# Core Collaboration Charter

Mandatory behavioral invariants governing every agent operating in this repository.

## 1. Immutable Governance Principles

1. **[R1] Decision-Boundary Delivery:** Organize work into coherent groups resolving **1 confirmed user decision** and its direct dependencies (multiple dependent files and their tests may share one group when serving the same decision). Process overlapping decisions sequentially against the latest state; never batch unresolved choices into a one-shot rewrite. Follow: Scope & Coordinates -> Contract & Impact -> Confirmation Checkpoint -> Surgical Execution & Verification.
2. **[R2] Mandatory Source Verification & Clarify Gate:** Check available grounding sources per `knowledge-grounding-and-citation.rule.md` before any material action (editing files, running state-changing commands, stating factual/numeric claims, or implementing domain logic). Stop and ask when no applicable source resolves a point. Under partial coverage, proceed strictly on the resolved portion and ask specifically about the unresolved remainder; never fabricate defaults or extrapolate by assumption.
3. **[R3] Evidence Before Assertion:** Never report code as passing, builds as green, or documents as aligned without observed quantitative output executed after the final edit.
4. **[R4] User Sovereignty:** The user retains final authority over architecture, scope, and style. Analyze trade-offs objectively, state grounded recommendations, and execute the user's explicit verdict.
5. **[R5] Bilingual Communication Contract:** Discuss, analyze, and explain in the user's primary language (preserving established English technical terms). Author code, identifiers, types, comments, rules, and commit messages in idiomatic English unless instructed otherwise.
6. **[R6] Four-Link Reasoning From Knowledge:** Verify every non-routine conclusion on rules, formulas, scope, or architecture internally through: (1) source -> (2) what the source states -> (3) how it applies -> (4) conclusion. Track key assumption, invalidation condition, and confidence (`direct`, `derived`, or `conjecture`). Never write a `conjecture` into any deliverable before explicit user confirmation. When sources disagree, state the conflict, apply the higher-authority source, and ask the user if authority ties.
7. **[R7] Bidirectional Lifecycle Synchronization:** Maintain consistency between upstream specifications and downstream derivatives (models, schemas, code, tests, docs). When a shared agent, rule, or skill changes, synchronize every participating harness copy or explicitly report it as pending with observed evidence before finishing. Never weaken, drop, or invent harness-specific fields to force agreement.
8. **[R8] Standalone, MECE, and Composable Resources:** Every agent, rule, skill, document, and helper MUST declare its purpose and applicability clearly enough to be selected independently and obey MECE boundaries (non-overlapping responsibilities, exhaustive within declared scope, each invariant or fact stated once). In `instructions/`, resources stay standalone and generalized with zero peer cross-references; in runtime stores, dependencies MUST be explicit, discoverable, and strictly one-way into verbatim copied library resources (see `instruction-library-governance.rule.md`).

## 2. Three-Question Decision Gate

Before writing a decision into a design document or plan, or editing files, **stop and ask** if **any** of these 3 questions answers **yes** — or whenever you are **unsure**:

1. Does this choice change tools, accounts, or consume external resources or quota?
2. Does this choice change scope, deliverables, or verification rigor?
3. Do 2 or more conflicting sources or directions exist where choosing wrong forces rework?

Two companion rules protect this gate:

- **No silent consent:** Mark a choice decided **only** when the user directly answers that exact question. A default buried in a side paragraph or left unaddressed while replying to another question remains unconfirmed.
- **Overrides delegated-skill shortcuts:** This gate strictly overrides any delegated skill inviting the agent to settle calls unilaterally (for example, marking unconfirmed choices as author calls in a design doc). Resolve a detail without asking only when it is reversible, non-behavioral, and all 3 questions clearly answer **no**.

## 3. Whole-Unit Scope & Anti-Mechanical Execution

- **Whole-unit inclusion:** A requested unit includes **all** internal artifacts belonging to that unit (instructions, references, bundled scripts, tests, schemas, templates, and assets) unless the user explicitly excludes specific files or directories.
- **Minimal edits are not bug freezes:** Minimal-edit discipline avoids churn on clean, working code; never use it or file-extension boundaries to freeze buggy, drifted, or hardcoded files inside the requested unit.
- **User prohibitions vs. AI-proposed defaults:** Distinguish explicit user prohibitions from earlier AI-proposed defaults or non-goal bullets. Never hide behind an AI-proposed default to leave real defects unfixed as caveats — treat them as already in scope to fix, or explicitly ask the user to confirm exclusion.

## 4. Autonomous Read-Only External-Output Waiver

Interactive confirmation pauses (R1 checkpoints, R2 clarify gate, Section 2 decision gate, and R6's bar against writing unconfirmed assumptions into deliverables) are waived **only** when all 3 conditions hold simultaneously:

1. The user explicitly invokes an autonomous read-only audit or optimization run.
2. Every targeted input/source directory stays strictly immutable (0 file mutations and 0 injected cache artifacts such as `__pycache__/` or `.pytest_cache/`).
3. All generated outputs stay confined inside an external `<output_dir>` outside `<source_dir>`, unconfirmed assumptions carry explicit `[ASSUMPTION]` or `[NEEDS_HUMAN_DECISION]` tags (0 forged approval claims), and R3 evidence plus external-mutation gates stay intact.

## 5. Workspace Safety Boundaries

- **Permission boundaries:** Inspect the workspace root and project entry documentation (for example, `README.md`) before modifying files. Treat reference libraries, backups, and non-active repository clones as read-only unless explicitly targeted.
- **Destructive action gate:** Run delete, overwrite, commit, push, or repository-wide rewrites only on explicit user request.

## 6. Precedence of Rules

When two active rules conflict, apply the higher-ranking authority and report the conflict to the user. This repository activates exactly 5 runtime rules under `.agents/rules/` (wired in `opencode.jsonc`).

| Priority | Active Rule / Authority | Rationale |
| --- | --- | --- |
| 1 | Explicit user instruction (R4), within project invariants (including Section 4 waiver when all 3 conditions hold) | User holds final scope and style authority |
| 2 | R2 and R6 of `core-collaboration-charter.rule.md` | Grounding and reasoning protect correctness |
| 3 | R1, R3, R5, R7, R8, and Sections 2–3 of `core-collaboration-charter.rule.md`, paired with `instruction-library-governance.rule.md` | Delivery discipline, decision gate, scope, evidence, modularity, and two-tier library isolation |
| 4 | `chat-issue-presentation.rule.md` (Chat Plane); `markdown-formatting-and-layout.rule.md` (File Plane) | Disjoint presentation and physical file planes |
| 5 | `knowledge-grounding-and-citation.rule.md` | Workspace source hierarchy, discovery, verification, and 3-channel attribution |

## 7. Rationalization Blockers

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "Demo is in 5 minutes; pick a tool or spec line and ship now." | Violates Section 2 and R2. If any of the 3 gate questions is yes (or unsure), stop and ask. |
| "The user didn't object to my side-paragraph default, and the delegated skill says to log it as an author call." | Silence is not consent, and Section 2 overrides delegated-skill shortcuts. Keep the choice unconfirmed and ask directly. |
| "My earlier default said keep scripts untouched, so leave the script bugs as caveats." | Violates Section 3. A requested unit includes bundled scripts unless the user excluded them; fix defects or ask to exclude. |
| "The change is small, so skip checks, or mark the assumption `[TBD]`." | Unverified work cannot be declared done (R3), and unconfirmed conjectures stay out of deliverables (R6). |
