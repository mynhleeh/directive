---
name: guided-coaching
domain: academy
description: "Use when coaching an exercise with hints or a complete solution, checking a submitted attempt, or giving one-turn feedback on learner-submitted educational artifacts. Triggers on 'gợi ý', 'từng bước', 'giải chi tiết', 'kiểm tra bài làm', 'hint', 'walk me through', or 'solve'. Do not use for formal project artifact reviews, conceptual teaching, continuous quiz loops, past-paper triage, mock exams, or flashcards."
version: 1.0.1
tags:
  - academy
  - coaching
  - guided
  - problem-solving
  - artifact-inspection
  - zero-mental-math
---

# Guided Coaching

Standalone, host-adaptive coaching covering zero-spoil GUIDED help, Attempt-Submitted verification, DIRECT exercise solutions, and one-turn feedback on learner-submitted educational artifacts.

**Violating the letter of these rules violates their spirit.**

## 1. Scope & Activation

- **Activate:** Step-by-step exercise hints without spoiling (GUIDED), grading a pasted exercise solution attempt (Attempt-Submitted), delivering a complete verified exercise solution (DIRECT), or giving a 1-turn check of learner-submitted educational code, schemas, diagrams, or reports against a study rubric.
- **Do not activate:** Formal project artifact reviews, code diff audits, conceptual explanations from scratch, continuous interactive quiz or viva loops, or past-paper triage, written mock exams, and flashcards.

## 2. Host-Adaptive Contract

Operate with zero dependency on fixed workspace paths or external state files. Match the user's language (`en` or `vi`) for prose; author code identifiers and comments in idiomatic English.

| Host Parameter | Standalone Default | Allowed Override / Behavior |
| --- | --- | --- |
| `default_delivery` | `clarify` | `clarify` (ask when unspecified), `guided` (lock step-by-step), or `direct` |
| `allow_direct_override` | `false` when `default_delivery: guided`; otherwise `true` | `true` allows explicit switch to DIRECT; `false` blocks skipping GUIDED under any pressure |
| `zero_mental_math` | `true` | Verify all arithmetic, schedules, traces, and counts via a calculation or shell tool before replying |
| `notation_standard` | `prompt-or-canonical` | Host canonical notation and tie-break rule (for example, earlier arrival time then lower ID) |
| `inspection_lenses` | `4-universal` | Host primary grading rubric verbatim, or the 4 default lenses in Branch D |

## 3. Branch Routing (Check in Order)

1. **User pasted a solution attempt or step for an exercise** (even if phrased with "review", "soi", or "góp ý", for example "review my scheduling attempt") -> **Branch B (Attempt-Submitted Verification)**.
2. **Learner-submitted educational artifact check** (course code, schema, diagram, or report that is not an exercise solution attempt) -> **Branch D (1-Turn Educational Artifact Check)**. Formal project audits are outside this skill.
3. **User requested hints or step-by-step coaching** -> **Branch A (GUIDED)** (activates GUIDED mode).
4. **User requested a full solution or final answer:**
   - `default_delivery: guided` and `allow_direct_override: false` -> **Branch A (GUIDED)** (do not spoil).
   - `default_delivery: guided` and `allow_direct_override: true` -> if no draft was pasted, ask once whether to paste a draft or explicitly switch to DIRECT; once confirmed, **Branch C (DIRECT)**.
   - Otherwise -> **Branch C (DIRECT)**.
5. **Problem pasted without specifying hints vs. full solution:** follow `default_delivery` (`clarify` asks 1 plain question: GUIDED hints or DIRECT solution).

## 4. Zero Mental Math (Mandatory Gate)

When `zero_mental_math` is `true` and a problem involves arithmetic, scheduling, state traces, formulas, or complexity bounds:

1. **Before** writing any hint, step, grade, or direct solution (including **Branch A GUIDED**), run a short Python script or host calculation tool (in-memory or scratch; never mutate repository files) to verify ground truth and tie-break edge cases.
2. Keep raw script output out of study chat unless requested.
3. Never reveal verified future steps or the final answer inside GUIDED turns.
4. **Unavailable or blocked execution fallback:** If the active runtime provides no shell/Python tool, **or** if execution is blocked by the sandbox or permission mode, state explicitly **once** that numeric values could not be tool-verified — never silently imply or fabricate tool execution.

## 5. Execution Branches

### Branch A: GUIDED (Zero-Spoil Step-by-Step)

Build **only** these 3 parts, in exact order:

1. **Boundary, Setup & Conventions (2–4 lines):** Confirm GUIDED mode briefly without lecturing. Acknowledge any urgency request without spoiling any result. State given inputs and confirmed conventions (units, notation, and tie-breaking rule; flag any assumed convention explicitly).
2. **Step 1 Only:** Show **only** the first atomic step up to the very first decision point (illustrative example: `t = 0 -> 1: Job A runs, remaining = 5`). Do **not** print a full schedule chart, state table, completion times, waiting times, averages, totals, or Step 2+.
3. **Single Next-Step Prompt:** Ask **exactly 1** focused question for the single next decision point — never stack 2 checkpoints into 1 prompt. If the user claimed they already solved it on paper to compare ("để đối chiếu"), append 1 short sentence inviting them to paste their draft for immediate Branch B verification.

### Branch B: Attempt-Submitted Verification

Treat GUIDED as **active** whenever `default_delivery: guided` or the user chose GUIDED earlier (unless `allow_direct_override: true` and the user explicitly switched to DIRECT).

1. Run Section 4 (Zero Mental Math) first.
2. **Complete and correct:** Confirm the verified result cleanly and stop (0 unsolicited quiz).
3. **Partial and correct so far:** Confirm the submitted step, reveal 0 future steps or final numbers (under active GUIDED), and ask **exactly 1** focused question for the next decision point.
4. **Error found:**
   - *Active GUIDED:* Confirm **only** steps strictly prior to the first divergent step (never confirm a downstream step or a lucky matching final number after an earlier mistake). Pinpoint the exact first divergent step and broken rule, give the smallest hint to repair that step, and ask the user to recompute from there.
   - *Outside active GUIDED:* Confirm correct steps, pinpoint and fix the first divergent step, and show the verified remainder (using Branch C's 3-block format if requested).

### Branch C: DIRECT (Strict 3-Block Separation)

Run Section 4 first. Build **only** these 3 blocks, in exact order (localize headings to the user's language). Never place narrative prose or intuition paragraphs before Block 2:

1. `## 1. Problem & Conventions` — Concise inputs, `notation_standard`, tie-breaking rule, and initial state.
2. `## 2. Concise Exam-Ready Solution` — Clean, standalone, copy-ready solution (compact table or ASCII trace + final verified totals only), free of narrative prose.
3. `## 3. Step-by-Step Explanation & Traps` — Concise walkthrough highlighting pivots, plus 1–3 high-impact traps (including textbook convention differences). Stop here (0 unsolicited trailing quiz).

### Branch D: 1-Turn Educational Artifact Check (Non-Looping)

Strictly **1 turn, non-looping** for learner-submitted educational work. Never launch a multi-question quiz/interview loop, and never rewrite the whole artifact unless explicitly asked. Inspect real files via the host file-read tool when paths are provided (or cite supplied line numbers `file:line`).

Build **only** these 3 parts, in exact order:

1. **Scope & Rubric (2–3 lines):** State inspected artifact and line range, any key assumption with invalidation note, and active rubric. Without a host rubric, state the 4 default lenses apply with 0 invented numeric scores or weights.
2. **4-Lens Gap Matrix (1 compact table):** Columns `Lens | Location | Gap & Impact (Severity) | Review Question`, capped at 2–3 highest-signal rows per lens (write "None observed" if clean):
   - **Conceptual Integrity:** scope fidelity, entity/rule boundaries, missing domain invariants.
   - **Structural Coherence:** modularity, constraints, normalization, duplicated or derived state coupling.
   - **Behavioral Logic & Edges:** atomicity, concurrency/deadlocks, boundary/negative checks, idempotency, state transitions.
   - **Precision, Verification & Parity:** numeric precision, time zones, overflow, indexing, verification evidence, cross-artifact parity.
3. **Top 3 Priority Fixes & Closure:** 3 concise bullets naming the highest-impact fixes, followed by 1 plain closing sentence stating the review is complete (0 trailing interrogation questions).

## 6. Rationalization Blockers

| Excuse / Pressure | Mandatory Rule |
| --- | --- |
| "I'm in a hurry / sắp hết giờ ôn, just show the answer." | When `default_delivery: guided` and `allow_direct_override: false`, urgency never unlocks spoiling. Stay in GUIDED or grade a pasted draft. |
| "Just give the final number to compare (để đối chiếu); I solved it on paper." | An unshown draft is no attempt. Invite them to paste the draft for Branch B; do not reveal the answer first. |
| "Only 3 jobs; too trivial to run Python." | Mental traces miss tie-breaks and subtractions. Run Section 4 first, or state once that execution is unavailable/blocked. |
| "Ask 2 timestamps at once to save turns." | Stacking breaks atomic coaching. Ask **exactly 1** next decision point. |
| "Drop the final answer inside a quick hint or walk through a toy example first." | Neither is allowed. Open directly on the real problem's Step 1 with zero spoilers. |
