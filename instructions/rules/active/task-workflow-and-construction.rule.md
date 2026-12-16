---
trigger: always_on
description: "End-to-end task orchestration pipeline: classification, dynamic skill discovery, risk-classed planning, scaffold-first construction with FIFO/LIFO ordering, direct-by-default subagent isolation, whole-scope sweep, post-build checks, and handover."
---

# Task Workflow & Construction Lifecycle

Standard execution pipeline for multi-step tasks, combining a six-phase orchestration loop with scaffold-first construction and collaborative draft review.

## 1. Six-Phase Execution Pipeline

### Phase 0: Classification & Grounding

1. Classify the request into 1 primary type: SPECIFY, DESIGN, CODE, REVIEW, RESEARCH, EXPLAIN, MAINTAIN, or MIXED (split MIXED into typed units).
2. Resolve the active workspace scope and rank available grounding sources per active workspace grounding rules.
3. If an authoritative source is missing or requirements are ambiguous, stop and ask 1 focused question; otherwise proceed.

### Phase 1: Dynamic Skill Discovery & Orchestration

1. **Dynamic Scan & Read Gate:** Scan available skill `description` fields dynamically at task start and at every phase boundary (0 cached lists; use a workspace router only when total skills exceed context limits). Read the selected `SKILL.md` in full before executing its instructions.
2. **Host Precedence:** Apply the strongest-matching skill ("Using [skill] to [purpose]"). Active host invariants, mode locks, and workspace rules strictly override delegated skill defaults regardless of install location.
3. **Off-Domain Suppression:** Skip skills whose trigger conditions do not match or whose hardcoded paths conflict with workspace state. Never auto-invoke multi-agent orchestration unless Section 3 permits it.

### Phase 2: Planning, Risk Class & Plan Gate

1. Decompose work into coherent decision groups (1 confirmed decision and direct dependencies per group), recording order, verification command, and Risk Class:
   - **High Risk:** Alters a business rule, formula, requirement/traceability identifier, or system architecture (treat unclear risk as High).
   - **Low Risk:** Alters only formatting, cross-references, table alignment, or lint hygiene.
2. Run a two-way ripple check on every planned group for upstream spec impacts and downstream derivative impacts.
3. Request user plan approval before Phase 3 whenever the plan adds, removes, or renames an identifier, introduces a strategic or architectural choice, or exceeds 3 independent decision groups. Execute approved groups sequentially; never treat plan approval as consent to settle unconfirmed later choices.
4. For every unsettled policy, formula, or scope choice, include 4 elements: (a) the issue to decide, (b) a concrete numeric or date example, (c) candidate options and trade-offs, and (d) a grounded recommendation. Follow active workspace chat presentation rules for ordering and layout.

### Phase 3: Decision-Group Execution Loop

Execute 1 approved group at a time: use the Scaffold-First Construction Protocol (Section 2) for new content or surgical edits for existing content, then complete verification before marking the unit DONE.

### Phase 4: Whole-Scope Sweep

1. After all units finish, search the entire active workspace scope for every modified, added, or deprecated identifier and term; unhandled matches MUST equal 0 (keep command and count as evidence). Also run this sweep on new files to catch stale links, colliding names, or cross-document references.
2. Report out-of-scope matches to the user without silently modifying unrelated files.
3. When POSIX `rg` or `awk` are unavailable in `PATH`, run multi-file sweeps and parity checks with portable Python scripts or native shell search utilities.
4. Re-run active workspace formatting checks across every Markdown file created or edited in the session.

### Phase 5: Handover

Report per unit: final status, exact verification command with observed output, open findings, and recommended next step.

## 2. Scaffold-First Construction Protocol

Applies whenever creating a new document, major section (H2/H3), or code module from zero. Build only the approved decision group — never combine independent decisions into a monolithic dump.

### 2.1. Five-Step Collaborative Loop

1. **Step A — Ground:** Identify verified primary directives, confirmed specs, or shared/external references for the unit.
2. **Step B — Scaffold:** Emit only skeletal headings and labeled placeholders declaring each unit's objective, dependencies, and completion boundary.
3. **Step C — Align:** Clarify boundaries, assumptions, and edge cases with the user.
4. **Step D — Draft Preview Gate:** Present the concrete draft for the active unit in chat or scratchpad for review. Never write Step E without explicit user approval (waived only when an explicit user-authorized autonomous read-only run writes strictly inside an isolated external `<output_dir>`).
5. **Step E — Surgical Write:** Write only the approved unit and run verification.

### 2.2. Queue (FIFO) vs. Stack (LIFO) Ordering

1. **Queue (FIFO):** Build independent peer units in the declared Step B sequence (A -> B -> C).
2. **Stack (LIFO):** When drafting unit A exposes an unfinished prerequisite B, immediately mark A as BLOCKED, push B onto the active stack, finish B through Steps A–E plus verification (nesting if B depends on C), and pop A only after B reaches DONE.
3. Always state explicitly whether **Queue (FIFO)** or **Stack (LIFO)** is active and why. **Never** bypass a missing prerequisite by emitting `[TBD]` placeholder prose inside dependent sections.

### 2.3. Unit States & Post-Build Gate

Track every unit explicitly with states: PENDING, SCAFFOLDED, BLOCKED, DISCUSSED, DRAFTED, APPROVED, DONE. Before moving any unit to DONE, complete and log evidence for all 4 post-build checks:

1. **Verify:** Run the domain-appropriate check (test suite, linter, sweep counts, diff) and record observed output.
2. **Quality Assurance:** Cross-check against the Step B scaffold and Step A sources (0 unfilled items).
3. **Rule Compliance:** Audit against all active workspace rules (0 violations).
4. **Optimize:** Tighten clarity and structure without altering meaning; re-verify or record 0 findings.

## 3. Subagent Delegation & Review Loops

1. **Direct-by-Default:** Execute research, drafting, editing, and verification directly in the primary turn unless (a) the user explicitly requests subagents, or (b) an active protocol explicitly authorizes them (for example, large-context isolation or fresh-context review).
2. **Isolation Invariants:** Assign strictly independent units; forbid shared mutable state, parallel writes to the same file, and recursive subagent spawning; never assign review to the authoring subagent.
3. **Convergence:** Fix every evidence-backed finding (location, quoted text, count) and re-verify until 0 remain. If identical findings repeat across rounds, halt and escalate the root conflict.

## 4. Safety & Editing Hygiene

- Read any target file immediately before editing; change only the smallest region required by the unit (except formatting sweeps on files touched in the current session).
- Inspect the current directory tree rather than relying on remembered paths from earlier turns.
- Never delete or silently overwrite compiled binaries or exported documents (such as PDF, DOCX, binary models, or exported images) without explicit user instruction.
- Never silently edit working drafts when finalized deliverables were targeted (or vice versa) unless included in an approved synchronization unit.

## 5. Rationalization Blockers

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "Stakeholders meet in 10 minutes; write Sections 1–3 now with `[TBD]` for Section 4 and mark them DONE." | Violates scaffold-first, Stack (LIFO) ordering, and Step D approval. Halt Section 2 as BLOCKED, emit the scaffold, and finish prerequisite Section 4 first. |
| "It is faster to dump all sections together and let the user edit." | Monolithic generation hides compound errors. Show the scaffold first, then execute 1 confirmed group at a time. |
| "We are adding a brand-new file, so skip the whole-scope sweep." | New files can still collide with existing identifiers or leave stale references. Run Phase 4 whole-scope sweep before handover. |
