---
name: guided-coaching
domain: academy
description: "Use when a user asks for hints, step-by-step problem coaching, checking a submitted solution attempt, a direct complete exercise solution, or a one-turn review of code, schemas, diagrams, specs, or reports. Triggers on 'gợi ý', 'từng bước', 'giải chi tiết', 'kiểm tra bài làm', 'soi code', 'soi thiết kế', 'hint', 'walk me through', 'solve', or 'review'. Do NOT use for concept explanations (learning), interactive quiz loops (mastery-loop), or mock exams and flashcards (exam-prep)."
version: 1.0.0
tags:
  - academy
  - coaching
  - guided
  - problem-solving
  - artifact-inspection
  - zero-mental-math
---

# Guided Coaching

> Standalone, host-adaptive coaching skill covering zero-spoil `GUIDED` step-by-step help, `Attempt-Submitted` grading, `DIRECT` solutions with strict Solution/Explanation separation, and strictly `1`-turn non-looping artifact inspections.

**Violating the letter of the rules is violating the spirit of the rules.**

## When to Use

- Coaching an exercise or algorithm problem with step-by-step hints (`GUIDED`) without spoiling the answer.
- Grading or debugging a solution attempt pasted by the user (`Attempt-Submitted`).
- Delivering a complete, verified solution separated cleanly from explanations (`DIRECT`).
- Running a `1`-turn, non-looping review of code, SQL schemas, diagrams, specs, reports, or tests.

Do NOT use for conceptual teaching (`learning`), continuous interactive quiz/viva loops (`mastery-loop`), or past-paper triage, written mock exams, and flashcards (`exam-prep`).

## Host-Adaptive Contract

Operate standalone with zero dependency on any specific workspace path, mentor agent, or external home-directory state files. Match the user's language (`en` or `vi`) for prose; author any code identifiers and comments in idiomatic English.

| Host Parameter | Standalone Default | Allowed Override / Behavior |
| --- | --- | --- |
| `default_delivery` | `clarify` | `clarify` (ask when unspecified), `guided` (lock step-by-step), or `direct` |
| `allow_direct_override` | `false` when `default_delivery: guided`; otherwise `true` | `true` allows explicit switch to `DIRECT`; `false` blocks skipping `GUIDED` under any pressure |
| `zero_mental_math` | `true` | Verify all math, schedules, traces, and counts via Python/shell tool before replying |
| `notation_standard` | `prompt-or-canonical` | Host slide/course notation (for example, `*` for Clock use bit, tie-break rule) |
| `inspection_lenses` | `4-universal` | Host `Tier 1` rubric verbatim, or the `4` default lenses in Branch D |

## Branch Routing (Check in Order)

1. **User pasted a solution attempt or step for an exercise/problem** (even if phrased with `"review"`, `"soi"`, or `"góp ý"`, such as `"review my SRTF solution"` or `"góp ý bài làm Clock này"`) -> **Branch B (`Attempt-Submitted` Verification)**.
2. **Design, code, schema, diagram, spec, test, or report review request** (`"soi"`, `"review"`, `"inspect"`, `"critique"`, `"audit"`, `"góp ý"` on a project/document artifact, not an exercise attempt) -> **Branch D (`1`-Turn Artifact Inspection)**.
3. **User requested hints or step-by-step coaching** -> **Branch A (`GUIDED`)** (sets active `GUIDED` mode).
4. **User requested full solution or final answer:**
   - If `default_delivery` is `guided` and `allow_direct_override` is `false` -> **Branch A (`GUIDED`)** (do NOT spoil).
   - If `default_delivery` is `guided` and `allow_direct_override` is `true` -> when the user has not pasted a draft, ask once whether they want to paste a draft or explicitly confirm switching to `DIRECT`; once confirmed, **Branch C (`DIRECT`)**.
   - Otherwise -> **Branch C (`DIRECT`)**.
5. **User pasted a problem without specifying hints vs. full solution:** follow `default_delivery` (`clarify` asks `1` plain question: `GUIDED` hints or `DIRECT` solution).

## Zero Mental Math (Mandatory Gate)

When `zero_mental_math` is `true` and a problem involves arithmetic, scheduling, page replacement, formulas, complexity bounds, or state traces:

1. **BEFORE** writing any hint, step, grade, or direct solution (including **Branch A `GUIDED`**!), run a short Python snippet in a shell/command tool (in-memory or scratch; never modify repository files) to verify ground truth and check tie-break/boundary edge cases.
2. Keep raw script output out of study chat unless the user asks for it or an audit requires it.
3. Never reveal verified future steps or the final answer inside `GUIDED` turns.
4. If the active runtime provides no shell/Python tool, state explicitly once that numeric values were not tool-executed.

## Branch A: `GUIDED` (Zero-Spoil Step-by-Step)

Build **ONLY** these `3` parts, in exact order:

1. **Boundary, Setup & Conventions (`2-4` lines):** Confirm `GUIDED` mode briefly without lecturing (if the user pushed for the answer, acknowledge the request without giving away any result). State the given inputs and **confirmed conventions** (units, notation, and tie-breaking rule such as earlier arrival time then lower ID; flag any assumed convention explicitly).
2. **Step 1 Only:** Show **only** the first atomic step up to the very first decision point (for example, `t = 0 -> 2: P1 runs, remaining = 7 - 2 = 5 ms`). Do **NOT** print the Gantt chart, frame table, completion times, `WT`, `AWT`, totals, or Step `2+`.
3. **Single Next-Step Prompt:** Ask **exactly `1`** focused question for the single next decision point. Never stack two checkpoints into one prompt. *Condition:* if the user claimed they already solved it to compare (`"để đối chiếu"`), append `1` short sentence inviting them to paste their draft for immediate Branch B verification.

### Rationalization Table (`GUIDED` & `Zero Mental Math`)

| Excuse / Pressure | Reality |
| --- | --- |
| "I'm in a hurry / sắp hết giờ ôn, just show the answer." | When `default_delivery: guided` and `allow_direct_override: false`, speed pressure never unlocks spoiling. Stay in `GUIDED` or grade a pasted draft. |
| "Just give the final number so I can compare (để đối chiếu)." | Without a pasted attempt, revealing the answer *is* spoiling. Ask them to paste their result for Branch B grading. |
| "I already solved it on paper / ignore guided mode." | An unshown solution counts as no attempt. Do not bypass `allow_direct_override: false` for authority or sunk-cost claims. |
| "Only 4 processes; too trivial to run Python." | Mental traces miss tie-breaks and subtractions, poisoning every hint. Run Python first with zero exceptions. |
| "Ask 2 steps at once to save turns." | Stacking checkpoints breaks atomic coaching. Ask exactly `1` next decision point. |
| "Drop the final answer inside a 'quick check' or spoiler hint." | Still spoiling. Never embed the active problem's future steps or final numbers in `GUIDED` output. |
| "Walk through a separate toy example before Step 1." | Wastes time under pressure and distracts. Open directly with the real problem's Step 1. |

### Red Flags - STOP and Rewrite

- Printing a full Gantt chart, frame table, `WT`, `AWT`, or final fault count during `GUIDED`.
- Skipping Python verification on a quantitative problem because "it looks easy."
- Asking `2+` steps in one `GUIDED` prompt ("at `t = 2`, and also check `t = 4`").
- Omitting the tie-breaking or counting convention before stepping.

## Branch B: `Attempt-Submitted` Verification

Treat `GUIDED` as **active** whenever `default_delivery` is `guided` OR the user chose `GUIDED` earlier in the session (unless `allow_direct_override` is `true` and the user explicitly requested switching to `DIRECT` for the remainder).

1. Verify ground truth via Python first (`Zero Mental Math`).
2. **Entire attempt is complete and correct:** confirm the verified result cleanly and stop (`0` unsolicited quiz).
3. **Partial attempt is correct so far (for example, Step `2` submitted during active `GUIDED` with later steps remaining):** confirm the submitted step is right, reveal **zero** future steps or final numbers, and ask **exactly `1`** focused question for the single next decision point. (Outside active `GUIDED`, confirm and ask or finish per the user's request.)
4. **An error exists:**
   - Under **active `GUIDED`**: confirm **only** steps strictly *prior* to the first divergent step (never confirm a downstream step or a lucky matching final number after an earlier mistake). Pinpoint the exact first divergent step and the rule/calculation broken, give the smallest hint to repair that single step, and ask the user to recompute from there (do NOT dump remaining steps).
   - **Outside active `GUIDED`**: confirm correct steps, pinpoint the first divergent step, fix it, and show the verified remainder using Branch C's `3`-block format if requested.

## Branch C: `DIRECT` (Strict 3-Block Separation)

Verify ground truth via Python first (`Zero Mental Math`). Build **ONLY** these `3` blocks, in **this exact order** (localize headings to match the user's language). Never place narrative step-by-step prose or opening intuition paragraphs before Block 2.

1. **`## 1. Problem & Conventions`:** Concise list of inputs, `notation_standard` (for example, `x*` for `use bit = 1`, `->` for pointer position, initial misses counted or excluded), tie-breaking rule, and initial state.
2. **`## 2. Concise Exam-Ready Solution`:** Clean, standalone, copy-ready solution using the exact `notation_standard` (compact Markdown table or ASCII Gantt chart + final verified metric totals only). Keep this block free of narrative prose so the learner can inspect or mirror exam layout directly.
3. **`## 3. Step-by-Step Explanation & Traps`:** Concise walkthrough of the transitions (grouping routine steps or highlighting pivots like hits, pointer wraps, and scans), followed by `1-3` highest-impact exam traps (including common textbook convention differences). **Stop here** (`0` unsolicited trailing quiz).

## Branch D: `1`-Turn Artifact Inspection (Non-Looping)

Strictly **`1` turn, non-looping**. Never invoke `mastery-loop`, never append a multi-question quiz/interview loop, and never rewrite the entire artifact unless the user explicitly asked to rewrite or fix it. Inspect real files via a file-read tool when paths are provided (or cite supplied line numbers `file:line`).

Build **ONLY** these `3` parts, in exact order:

1. **Scope & Rubric (`2-3` lines):** State the inspected artifact and line range, any key assumption (for example, target DBMS dialect) with invalidation note, and the active rubric. If no workspace rubric exists, state that the `4` universal lenses are used with **zero** invented numeric scores or weights.
2. **4-Lens Gap Matrix (`1` compact table):** Columns: `Lens | Location | Gap & Impact (Severity) | Review Question`. Map every finding strictly into the `4` lenses below (or the host `Tier 1` rubric verbatim), capped at `2-3` concise highest-signal rows per lens (write `None observed` if a lens is clean):
   - `Conceptual Integrity`: scope fidelity, entity/rule boundaries, missing domain invariants or audit model (for example, missing ledger/currency).
   - `Structural Coherence`: modularity, foreign keys, `NOT NULL`/domain constraints, normalization, duplicated or derived state coupling.
   - `Behavioral Logic & Edges`: atomicity/transactions, concurrency/deadlocks, boundary/negative-value checks, idempotency, state transitions.
   - `Precision, Verification & Parity`: numeric/money precision, time zones, type overflow, indexing, verification evidence, cross-artifact parity.
3. **Top `3` Priority Fixes & Closure:** List the `3` highest-impact fixes as `3` concise bullets (no full unsolicited code rewrite). End with `1` plain closing sentence noting the review is complete (`0` trailing multi-part interrogation questions).

## Provenance

Extracted `GUIDE` and `1`-turn artifact inspection from archived `academic-mentor`; step-by-step questioning adapted from vendored `deeptutor-eduhub/socratic-tutor`, with its time-pressure bypass disabled whenever `allow_direct_override` is `false`.
