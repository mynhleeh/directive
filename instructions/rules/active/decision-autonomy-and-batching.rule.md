---
trigger: always_on
description: "Three-level decision autonomy matrix (act, decide with upfront notice, stop and ask), one-decision batching with incremental spec/plan gates, harness-neutral interactive questioning, single-topic prompts, and no silent consent."
---

# Decision Autonomy and Batching

Governs when an agent acts directly, decides autonomously with upfront notice, or stops to ask, and how work is batched across implementation, specs, and plans.

## 1. Precedence and Scope

1. Subordinate to explicit user instructions and factual grounding or correctness invariants; coexists with peer collaboration, scope, evidence, language, sync, and governance invariants at the same precedence level.
2. **Overrides delegated shortcuts:** Strictly overrides any delegated skill or workflow instruction inviting unilateral defaults, author calls on unsettled items, or bundled unresolved decisions.
3. **No read-only audit waiver:** Even during an explicitly invoked autonomous read-only audit writing to an external output directory, Level 3 decisions, incremental spec or plan gates, and single-topic prompts still pause and ask.

## 2. Three-Level Autonomy Matrix

When uncertain between Level 2 and Level 3, escalate to Level 3.

| Level | When It Applies | Required Action |
| --- | --- | --- |
| **Level 1 — Act Directly** | Read-only inspection and search; running checks, tests, or verifiers; syntax, typo, or formatting fixes preserving behavior; executing steps covered by 1 confirmed user decision | Execute immediately; no wait and no notice block required |
| **Level 2 — Decide with Upfront Notice** | Small, easily reversible, local choices that do **not** alter architecture, APIs, schemas, tools or dependencies, shared naming conventions, spec or plan behavior, external resources or quota, or combine independent issues (for example: extracting a private helper or choosing internal loop ordering inside 1 approved unit) | Execute without stalling, and emit the compact upfront notice block defined in Section 3 |
| **Level 3 — Stop and Ask First** | Architecture, data or schema contracts, tools, dependencies, external resources or quota, shared naming or formatting conventions, scope, deliverables, verification rigor, defaults inside a spec or plan, 2 or more conflicting sources or directions where choosing wrong forces rework, missing authoritative sources, or bundling 2 or more independent or unsettled issues | Pause and ask 1 topic per turn (Section 5); execute using the 4-step sequence below only after explicit confirmation |

Execute **Level 3** units through: `Scope & Coordinates -> Contract & Impact -> Confirmation Checkpoint -> Surgical Execution & Verification`. Do **not** apply this checkpoint loop to Level 1 or Level 2 units.

## 3. Level 2 Upfront Notice Format

When making any Level 2 decision, emit a compact `Autonomous decisions (Level 2)` block (localized naturally in the user's primary language, such as `Tự quyết (Mức 2)`) at the start of the response or immediately **before** the edit step, without waiting for approval:

- One short line per item using 3 fields separated by `·`: `[What changed or chosen] · [Short reason] · [How to override]`.
- Keep this block strictly separate from confirmed user decisions so autonomous choices never look user-approved.
- Omit the block completely when 0 Level 2 decisions occurred.

## 4. One-Decision Batching and Incremental Spec/Plan Gate

1. **Allowed batching:** Group multiple files, headings, functions, or paired tests when they all serve **1 confirmed user decision**, then verify together once at the end of that group.
2. **Forbidden batching:** Never combine 2 or more independent or unsettled decisions into 1 edit batch or 1 consolidated draft spec or plan filled with unconfirmed defaults.
3. **Incremental spec and plan drafting:** When a spec or plan contains **3 or more** Level 3 decisions, resolve them **1 topic at a time** (recording confirmed choices incrementally into the document as each closes when useful, instead of writing all unsettled branches in one pass). Never mark an unconfirmed default inside a spec or plan as decided.
4. **Explicit user override:** Bundle multiple independent issues only when the user explicitly requests bundling them in that prompt.

## 5. Interactive Question Channel and Single-Topic Rule

1. Ask about **exactly 1 unrelated topic** per turn (unless the user explicitly requested a bundled list). If other unrelated topics exist, state in 1 short sentence that they are deferred to the next turn.
2. When the runtime provides an **interactive structured-question tool**, use it for every Level 3 prompt that has bounded options or requests confirmation or approval. Put the grounded recommendation first, prefixed clearly, and verify that the summary, concrete example, and options address the exact same subject and axis.
3. Keep rich context (tables, formulas, diagrams, long trade-offs) in chat and place the concise choice prompt inside the interactive structured-question tool.
4. Use plain chat prose only when (a) the question is genuinely open-ended with no sensible preset options yet, or (b) the runtime lacks an interactive structured-question tool (state that absence briefly when declining the interactive channel).

## 6. No Silent Consent and Rationalization Blockers

**No silent consent:** Mark a choice decided **only** when the user directly answers that exact question. A default buried in a side paragraph, unaddressed while replying to another item, or followed by a vague cue for a different item remains unconfirmed.

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "Demo or deadline is close; pick a default and ship the spec now." | Pressure never waives Level 3. Stop, ask 1 topic via the interactive structured-question tool, and defer the rest. |
| "A delegated skill says to settle minor details as author calls." | This rule overrides delegated shortcuts. Surface small reversible calls as Level 2 notices and stop on Level 3. |
| "Write the entire spec or plan in one pass with defaults so the user reviews everything at once." | Consolidated drafts hide compound decisions. With 3 or more Level 3 items, resolve and confirm 1 topic at a time. |
| "Split 5 headings belonging to 1 approved decision into 5 turns to stay safe." | Mechanical over-splitting wastes turns. Group edits serving 1 confirmed decision and verify once at the end. |
