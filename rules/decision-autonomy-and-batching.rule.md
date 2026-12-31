---
trigger: always_on
description: "Three-level decision autonomy matrix, one-decision batching with adaptive 4-condition spec/plan gate, outside-repo default storage, proportional anti-bloat and execution-document review surface, isolated demo/spike lane, harness-neutral interactive questioning, single-topic prompts, and no silent consent."
---

# Decision Autonomy and Batching

Governs when an agent acts directly, decides small local choices autonomously (noting behavior-affecting ones plainly), or stops to ask, and how work is batched across implementation, specs, and plans.

## 1. Precedence and Scope

1. Subordinate to explicit user instructions and factual grounding or correctness invariants; coexists with peer collaboration, scope, evidence, language, sync, and governance invariants at the same precedence level.
2. **Overrides delegated shortcuts:** Strictly overrides any delegated skill or workflow instruction inviting unilateral defaults, author calls on unsettled items, or bundled unresolved decisions. Also overrides delegated doc-before-build ordering gates, in-repo committed spec-path defaults, and user-yes-first spike bars for (a) non-spike direct tasks matching 0 of the 4 conditions in Section 4, (b) non-spike disposable specs or plans defaulted outside the repository, and (c) proactive isolated throwaway demos or spikes per Section 5; this **never overrides** Level 3 confirmation gates before target edits or verification discipline (test-first and post-edit verification).
3. **No read-only audit waiver:** Autonomous read-only audits writing to an external output directory still pause for Level 3 decisions, adaptive spec/plan gates, and single-topic prompts.

## 2. Three-Level Autonomy Matrix

When uncertain between Level 2 and Level 3, escalate to Level 3.

| Level | When It Applies | Required Action |
| --- | --- | --- |
| **Level 1 — Act Directly** | Read-only inspection and search; running checks, tests, or verifiers; syntax, typo, or formatting fixes preserving behavior; executing steps covered by 1 confirmed user decision | Execute immediately; no wait and no notice block required |
| **Level 2 — Decide with Plain Notice (If Notable)** | Small, easily reversible, local choices that do **not** alter architecture, APIs, schemas, tools or dependencies, shared naming conventions, spec or plan behavior, external resources or quota, or combine independent issues (for example: extracting a private helper or choosing internal loop ordering inside 1 approved unit) | Execute without stalling; surface 1 plain note only when the choice meaningfully affects behavior or output (Section 3) |
| **Level 3 — Stop and Ask First** | Architecture, data or schema contracts, tools, dependencies, external resources or quota, shared naming or formatting conventions, scope, deliverables, verification rigor, defaults inside a spec or plan, 2 or more conflicting sources or directions where choosing wrong forces rework, missing authoritative sources, or bundling 2 or more independent or unsettled issues | Pause and ask 1 topic per turn (Section 6); execute using the 4-step sequence below only after explicit confirmation |

Execute **Level 3** units through: `Scope & Coordinates -> Contract & Impact -> Confirmation Checkpoint -> Surgical Execution & Verification` **before target edits or external mutations** (this loop does not block an isolated throwaway demo or spike under Section 5). Do **not** apply this checkpoint loop to Level 1 or Level 2 units.

## 3. Level 2 Notice (Behavior-Affecting Only)

Do not emit an `Autonomous decisions (Level 2)` / `Tự quyết (Mức 2)` boilerplate block or raw `Level 2` labels by default. When making a local reversible choice that meaningfully changes behavior, output, or user expectations, mention it in 1 concise plain sentence before or alongside the edit (keeping it distinct from confirmed user decisions, with a short override hint). Omit trivial internal choices and omit any notice when 0 notable choices occurred. Emit the structured `Autonomous decisions (Level 2)` list only if the user explicitly asks for verbose detail (for example: `verbose`).

## 4. One-Decision Batching and Adaptive Spec/Plan Gate

1. **Allowed batching:** Group multiple files, headings, functions, or paired tests when they all serve **1 confirmed user decision**, then verify together once at the end of that group.
2. **Forbidden batching:** Never combine 2 or more independent or unsettled decisions into 1 edit batch or 1 consolidated draft spec or plan filled with unconfirmed defaults.
3. **Incremental spec and plan drafting:** When a spec or plan contains **3 or more** Level 3 decisions, resolve them **1 topic at a time** (recording confirmed choices incrementally into the document as each closes when useful, instead of writing all unsettled branches in one pass). Never mark an unconfirmed default inside a spec or plan as decided.
4. **Explicit user override:** Bundle multiple independent issues only when the user explicitly requests bundling them in that prompt.
5. **Adaptive spec/plan trigger:** Require a compact spec or plan before target edits **only** when at least 1 of 4 conditions holds: (a) **3 or more Level 3 decisions**, (b) **multi-session** task, (c) external or **hard-to-reverse** action, or (d) the **document itself is the deliverable** (for example, an SRS). Otherwise execute directly (or via Section 5 first) with **no routine skip notice or execution-mode label**. Explain why no plan was written in 1 short plain sentence only when the user explicitly invoked a planning workflow that was skipped, or asks why no plan was created.
6. **Default storage and disposal:** Store disposable specs, plans, and demo/spike files (including non-spike single-session plans) **outside the repository** (session artifact or `scratch` storage) by default. Write inside the workspace only for multi-session continuity, explicit user request, or deliverable documents. Do not back-sync closed or diverged execution specs (update only active step/state while a multi-session task is **in flight**; keep **confirmed domain rules**, declared parameters, and deliverable specs synced and drift-checked). **Never auto-delete** existing files without explicit user command.

## 5. Isolated Demo / Spike Lane

1. **Contextual trigger:** When creating something new or when output shape, layout, or UX is uncertain, produce a throwaway preview before locking prose specs (not mandatory for simple edits or clear specs).
2. **Minimal slice:** Emit 1 small concrete artifact instead of a full build — such as 1 HTML or Markdown slice in `scratch` storage, 1 simulated chat exchange against a real prior prompt, or 1 read-only sample output.
3. **Zero side effects:** Never mutate target files or external state in any demo or spike; for external, quota-consuming, or destructive actions, emit a **dry-run** diff or sample payload only.
4. **Honest labeling:** Mark every demo or spike clearly as throwaway and non-final, and state explicitly when a single slice cannot prove long-horizon or batch behavior.

## 6. Interactive Question Channel and Single-Topic Rule

1. Ask about **exactly 1 unrelated topic** per turn (unless the user explicitly requested a bundled list). If other unrelated topics exist, state in 1 short sentence that they are deferred to the next turn.
2. If a response says the user must choose, confirm, or approve, deliver the actual question **in the same turn before ending the turn**; a promise to ask later, a "choose below" cue, or a status update is not a delivered prompt. Never say a question was sent before sending it.
3. When the runtime provides an **interactive structured-question tool**, use it for every Level 3 prompt that has bounded options or requests confirmation or approval. Put the grounded recommendation first, prefixed clearly, and verify that the summary, concrete example, and options address the exact same subject and axis.
4. Keep rich context (tables, formulas, diagrams, long trade-offs) in chat and place the concise choice prompt inside the interactive structured-question tool.
5. Use plain chat prose only when (a) the question is genuinely open-ended with no sensible preset options yet, (b) the runtime lacks an interactive structured-question tool, or (c) an attempted tool call fails. In (b), state that no interactive tool is available; in (c), plainly state that the attempted tool call failed. Then put the question and options in chat before ending the turn.

## 7. Proportional Sizing & Execution-Document Review Surface

Item 1 applies across all specs, plans, rules, docs, helpers, and tests; items 2–4 apply only to execution design specs and implementation plans (including outside-repo ones) — never SRS, API specs, or handover docs:

1. **Anti-Bloat & Proportionality:** Size specs, plans, rules, docs, helpers, and tests strictly to real risk and decision count without padding, word-count targets, duplicated prose, or task-by-task opening recaps.
2. **Review Opening First:** Lead with a concise opening in the user's primary review language grounded in current state before English technical detail, separating Goal (1 sentence in plans), Architecture/Approach (2–3 sentences), exact in/out scope, confirmed vs. open decisions, primary risks, verification path, and an explicit approval boundary line clarifying approval covers listed decisions only.
3. **Mandatory Plan Header Order:** Keep plan headers in exact order: `Goal -> Architecture -> Tech Stack -> Spec -> Global Constraints -> Review Focus`, followed immediately by the approval boundary line and `Tasks` (zero competing cover before `Goal`; preserve required Task `Files`, assertions, and expected outputs).
4. **Scannable Layout & Bidirectional Trace:** Use 1 idea per bullet/paragraph, short clickable links (omit repeated workstation directory chains in openings while keeping exact repo-relative paths in File Maps and Task `Files`), minimal inline-code clutter in prose, bidirectional trace (`opening <-> detail`), and never auto-create interactive HTML or claim unmeasured time/token savings.

## 8. No Silent Consent and Rationalization Blockers

**No silent consent:** Mark a choice decided **only** when the user directly answers that exact question; unaddressed defaults or cues on another topic remain unconfirmed.

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "Deadline is close or a delegated skill allows author calls; pick defaults and ship." | Pressure and delegated shortcuts never waive Level 3 pauses; surface notable reversible calls plainly per Section 3 and stop for Level 3. |
| "Write the entire spec or plan at once with defaults so the user reviews faster." | Consolidated drafts hide compound decisions; resolve 3 or more Level 3 items 1 topic at a time. |
| "Execution drifted or a workflow requires a formal in-repo doc first." | Use Section 5 for throwaway previews before locking specs, store disposable docs outside the repo, and never back-sync closed specs. |
