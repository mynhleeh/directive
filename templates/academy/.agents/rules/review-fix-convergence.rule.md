---
trigger: always_on
description: "Mandatory Review-Fix Convergence Loop overriding delegated defer-minor and no-human-wait shortcuts: 4-bucket finding triage, 3-depth reviewer routing, bounded 3-round convergence (plus explicit unbounded override with safety brakes), and a plain-language closing status line (full Loop Receipt only on issues or request)."
---

# Review-Fix Convergence

Governs how agents review, fix, re-verify, and close work across code, docs, specs, plans, rules, and configs without leaving objective defects behind as generic deferred minors.

## 1. Precedence and Delegated-Shortcut Override

1. Coexists with peer collaboration, autonomy, grounding, and governance invariants at the same precedence level; subordinate to explicit user instructions (within project invariants) and factual correctness or grounding invariants.
2. **Overrides delegated shortcuts:** Strictly overrides delegated review or execution skill clauses that excuse leaving defects unfixed or skipping human escalation — specifically patterns such as "note minor issues for later", "minor findings never enter the loop", "rulings, not stalls", "no second fix wave", and invoking minimal-edit discipline to freeze real defects inside the active unit.
3. Applies whenever a delegated workflow attempts to declare acceptance or completion while objective unit defects remain open.
4. Never overrides user confirmation pauses on unresolved choices, factual verification gates, write-scope boundaries (unapproved files follow Section 2), or minimal-change boundaries against editing unrelated pre-existing files.

## 2. Four-Bucket Finding Triage

Assign every finding surfaced during self-review or independent review to exactly 1 bucket:

| Bucket | Label | Qualifying Criteria | Required Action |
| --- | --- | --- | --- |
| 1. Objective unit defect | `critical`, `important`, or `objective_minor` | Verifiably wrong, incomplete, drifted, or missing inside **approved write scope** for the active unit (bugs, broken links, line-ending or format drift in touched files, missing test coverage for newly changed behavior, stale counts, indexes, or mirrors in scope, typos altering clarity or tokens) | **Must fix inside the loop** and re-verify; never defer |
| 2. Unresolved choice or scope expansion | `needs_decision` | Multiple defensible options, conflicting sources of tied authority, schema, API, naming, or contract trade-offs, cross-section design impact lacking confirmation, **or a defect in a direct dependent outside approved write scope** | **Halt and ask the user** (1 unresolved topic per turn); for out-of-scope direct dependents, analyze whether expanding scope improves **output quality**, present the best options, and never edit silently or dismiss as Bucket 4 |
| 3. External blocker | `blocked_external` | Cannot be verified or fixed due to an external dependency outside current control (missing external source or API, pending spike or hardware, unavailable permissions) | Stop retrying that blocked item and record concrete blocker evidence plus unblock step; never fabricate a workaround; halt the entire loop only if it **directly blocks** an active Bucket 1 fix |
| 4. Out-of-scope suggestion | `out_of_scope_suggestion` | Purely aesthetic preference with no correctness impact, speculative future flexibility, or pre-existing unrelated dead code with no coupling to the active unit | Leave untouched; record 1-line rationale; never bundle into unit churn |

Prohibited catch-all: generic `deferred minor`, `follow-up minor`, or `accept with minor caveats` labels are forbidden for Bucket 1 items. Never emit acceptance or completion claims while any Bucket 1 item remains open or any Bucket 2 item blocks the active unit.

## 3. Three-Depth Reviewer Routing

Classify each task before closing verification (when uncertain between two depths, escalate upward):

| Depth | When It Applies | Required Reviewer Mode |
| --- | --- | --- |
| **Trivial** | Pure Q&A, read-only lookups, quiet study, quiz, or tutoring explanations, isolated throwaway demos or spikes (zero target mutations), or a **1-spot typo** or formatting fix preserving behavior and meaning (including inside rule or config files) | Inline check and deterministic tool check at point of change; no convergence loop or closing review line required |
| **Standard** | 1–2 file edits with no new or modified logic, rules, specs, plans, or shared contracts (or 2-spot meaning-preserving typo fixes) | Inline 4-bucket self-review plus domain checks; re-verify after any Bucket 1 fix; plain closing status |
| **Material** | Any production, script, or test logic change, specs, plans, or design docs, behavior-changing rules, agents, skills, or configs, edits spanning 3+ files, or changes to shared contracts, interfaces, or indexes | **Independent fresh-context subagent reviewer** given only requirements or spec, exact diff or file scope, and observed verification output (zero prior session history); must NOT be the authoring subagent; plain closing status |

If a **Material** task runs without an independent subagent tool, fall back to inline 4-bucket self-review and state plainly that no independent reviewer was available (never present inline review as independent).

## 4. Convergence Loop, Unbounded Override, and Safety Brakes

1. **Round 1 (Full Unit Pass):** Audit the entire active unit plus directly coupled interfaces, indexes, tests, and participating mirrors. Triage all findings into the 4 buckets. Fix all Bucket 1 items inside approved write scope per confirmed decision and re-run deterministic verification. Escalate any unapproved direct-dependent defect via Bucket 2 with impact analysis and best options (never auto-edit or ignore).
2. **Round 2 and Round 3 (Scoped Fix-Diff and Ripple Pass):** Re-review **only** the fix diff, affected tests or checks, and direct ripple dependencies to catch regressions or contradictions introduced by the fixes. Do not drift into untouched unrelated files (new unrelated observations belong in Bucket 4, not the loop).
3. **Early Stop:** Close the loop immediately once a round verifies 0 open Bucket 1 items and 0 blocking Bucket 2 items after the final edit.
4. **Default Cap (3 Rounds) and Recurrence Brake:** Stop after Round 3 if Bucket 1 items remain open. Stop immediately **after Round 2** (or any **2 consecutive** review rounds) when the same unresolved defect and location reappear unfixed, matched by underlying **root cause** and location rather than exact reviewer wording. Escalate to the user with evidence; unilateral rulings dismissing real Bucket 1 defects are forbidden.
5. **Explicit User Unbounded Override:** When the user explicitly directs an unbounded convergence loop (for example, running until zero defects, contradictions, or conflicts remain), lift the 3-round cap and continue scoped fix-and-verify rounds. Retain 3 safety brakes: (a) halt on Bucket 2 (`needs_decision`), (b) stop retrying a Bucket 3 (`blocked_external`) item while fixing all remaining **unblocked** Bucket 1 items (halting the entire loop only if that Bucket 3 item **directly blocks** an active Bucket 1 fix), and (c) halt on **2 consecutive** identical unresolved **root cause** defects with zero progress.

## 5. Closing Review Status (Full Receipt On Demand)

Keep 4-bucket triage and round tracking internal during execution. On **Standard** and **Material** deliverables that close cleanly (0 open Bucket 1 items, 0 blocking Bucket 2 items, 0 Bucket 3 items, and no cap or brake hit), emit at most 1 short plain-language sentence merged into the closing status line — without `Loop Receipt:`, bucket labels, depth tags, or round fractions (for example: `Reviewed independently over 2 rounds, 0 open issues.` or `Self-reviewed, 0 open issues.`); Bucket 4 rationales stay internal unless the receipt is emitted or requested. Omit on **Trivial** work, including pure Q&A and quiet study chat or quiz turns.

Emit the full structured `Loop Receipt` only when (a) a Bucket 1 defect stays open, a Bucket 2 decision is needed, or any Bucket 3 item is logged, (b) a round cap or recurrence brake halts the loop, or (c) the user explicitly asks for review detail (for example: `verbose`, `show receipt`):

```text
Loop Receipt: <depth> | <reviewer mode> | rounds: <used>/<cap or unbounded> | Bucket 1 open: <N>
Fixed: <count> (<short summary>)
Escalated (Bucket 2): <0 or list>
Non-blocking logged: <0 or blocked_external / out_of_scope_suggestion with 1-line evidence or rationale>
```

The status line or receipt summarizes handover state; it never replaces observed command or test output.

## 6. Rationalization Blockers

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "The reviewer labeled it Minor, so note it as deferred and finish." | Violates Section 2. Objective defects inside approved scope are Bucket 1; fix and re-verify inside the loop. |
| "Minimal-edit rules forbid touching that broken helper or line-ending drift inside my unit." | Minimal edits protect clean unrelated files, not defects inside the active unit. Fix Bucket 1 in-loop. |
| "A direct dependent outside my file list is broken, so silently fix it or dump it as out-of-scope." | Violates Section 2 Bucket 2. Analyze output-quality impact, present best options, and ask the user. |
| "Hit Round 3 or saw the same root cause reappear in Round 2, so issue a ruling and ship anyway." | Violates Section 4. Unilateral rulings dismissing Bucket 1 are forbidden; halt and escalate with evidence. |
| "The user asked for an unbounded loop, so guess through a conflict or spin forever on an oscillation." | Violates Section 4.5. Keep all 3 safety brakes active even in unbounded mode. |
