---
name: mastery-loop
description: "Use when running continuous interactive quizzes, mastery drills, exam simulations, adaptive knowledge checks, single-turn understanding probes, or oral viva and defense loops through ask_question across courses, exercises, or technical projects across Review Loop, Exam Batch, and Single-Turn Check modes with Single-select MCQ, Multi-select MCQ, Fill-in-blank, Open Oral (Other), EN/VI UI localization, Socratic probing, and strict Host Precedence. Do NOT trigger for passive assignment or code authoring, standalone CSV/XLSX export without interactive questioning, or plain multi-paragraph essay grading."
version: 1.0.0
tags:
  - mastery-loop
  - interactive
  - ask-question
  - adaptive
  - quiz
  - drill
  - exam
  - mcq
  - multi-select
  - fill-in-blank
  - viva
  - review-mode
  - exam-mode
  - socratic
---

# Mastery Loop

> Steerable, zero-break adaptive questioning engine over `ask_question` supporting 3 flow modes, 4 question formats, EN/VI UI strings, and strict Host Agent Precedence.

## When to Activate

Activate when:

- A learner asks to review, drill, test, quiz, or probe understanding interactively across any course topic, exercise set, or project artifact.
- A host agent delegates an interactive practice loop, exam batch, oral viva / mock defense, or a 1-item closing check-in (`Single-Turn Check`).

Do NOT activate when:

- A learner requests static file creation only (`.csv`/`.xlsx` export without interactive turns) -> delegate to host export scripts/skills.
- A host rule requires a plain multi-paragraph essay exam (e.g., unrequested Written Essay defaults) or `ask_question` is unavailable -> use plain Markdown fallback instead.
- A user asks for deliverable solutions, code edits, or prose authoring instead of assessment.

## Language Policy

- Respond in the same language the user writes in.
- All internal processing follows these English instructions.
- All user-facing output (brief activation lines, stems, options, explanations, probes) matches the learner's active language (`en` or `vi`); never emit an all-English sentence wrapper into a Vietnamese session.
- Preserve English technical terms (or canonical local textbook terminology when mandated by the host agent) even when surrounding text is Vietnamese.
- If the learner's language is genuinely unclear, ask one plain-text clarification question (default: English). Never guess.

### Bilingual `ask_question` UI String Table (EN / VI)

Select the column matching the learner's active language verbatim:

| UI Slot | English (`en`) | Vietnamese (`vi`) |
| --- | --- | --- |
| Epistemic exit (Review / Check) | `Not sure — give me a hint / explain` | `Chưa chắc — gợi ý / giải thích giúp mình` |
| Batch skip option (Exam) | `Skip this question` | `Bỏ qua câu này` |
| Fill-in-blank option `0` | `Fill in the blank (type the missing term/number in Other below)` | `Điền đáp án (gõ từ/số còn thiếu vào ô Other bên dưới)` |
| Open Oral / Viva option `0` | `Answer orally (type your response in Other below)` | `Trả lời vấn đáp (gõ câu trả lời của bạn vào ô Other bên dưới)` |
| Exam item prefix | `Q<N>:` | `Câu <N>:` |
| Control cues | `stop` / `submit` | `dừng` / `nộp bài` |

## Agent Precedence & Host Parameters

**Authority Hierarchy (Highest Wins Always):**
1. **Explicit Learner Request (`R4`):** learner-requested topic, count cap, plain text, or `"stop"` / `"dừng"`.
2. **Host Agent & Workspace Rules:** any domain rule, ground-truth script/CLI mandate, response frame, or format lock declared by the active agent or workspace charter **strictly overrides** `mastery-loop` defaults.
3. **Host-Selected Parameters:** options configured by the invoking agent from the table below.
4. **Minimal Standalone Default:** used **only** when invoked outside any host agent.

| Parameter | Selectable Options | Host Override / Standalone Default |
| --- | --- | --- |
| `flow_mode` | `Review Loop` \| `Exam Batch` \| `Single-Turn Check` | Host sets; standalone default = `Review Loop` |
| `allowed_formats` | Any subset of `Single-select MCQ`, `Multi-select MCQ`, `Fill-in-blank`, `Open Oral` | Host locks (e.g., `Open Oral` only, `0` MCQ); standalone = all `4` (`Open Oral` when reviewing user artifacts) |
| `feedback_policy` | `Immediate Diagnosis` \| `Socratic Probe First` \| `Host Custom Hold` | Host sets (e.g., hold incomplete terms until explicit learner lock-in); standalone default = `Immediate Diagnosis` |
| `pace_policy` | `Adaptive 3-Pace` (`Foundation` -> `Mechanism & Trap` -> `Edge & Synthesis`) \| `Host Calibrated` | Include proactive **Foundational Spot-Checks** (`1` per `2–3` advanced items) |
| `response_frame` | `Compact Standard` \| `Host Custom Frame` (e.g., 3-part Rubric or institutional summary frame) | Host sets exact frame when active |

**Non-Override Invariant:** Never invoke MCQ options when a host agent restricts the session to `Open Oral` / `Fill-in-blank` (`Vấn đáp`), never override a host default mode (such as `Written Essay`), and never invent answers without running required host verification tools (`Zero Mental Math`) first.

## Overview

`mastery-loop` runs interactive assessment over `ask_question` using dynamic unit decomposition (`K1..Km`), adaptive difficulty across three paces, mechanical anti-bias widget rules, and delayed unassisted re-verification so learners cannot rely on surface clues, position bias, or premature answer reveals.

## Instructions

### Step 1: Initialize Scope & Ground Truth

1. Decompose the active topic or inspected artifact dynamically into atomic mastery units `K1..Km` grounded in host-verified sources (`0` guessed facts or unexecuted arithmetic).
2. Track `K1..Km` state (`pending`, `flagged`, `verified`) in session `task.md` only when available; never create tracker files inside user folders without host/learner consent.
3. Launch Question 1 **immediately** without setup questionnaires unless a critical scope ambiguity prevents starting.

### Step 2: Execute the Selected Flow Mode

1. **`Review Loop` *(Default Continuous Mode)*:**
   - Emit **strictly `1` item per `ask_question` call**.
   - In the same turn after receiving an answer: evaluate concisely in chat, adapt pace/format, and **immediately emit the next `ask_question` call** (`0` mid-loop halts).
   - Continue until all `K1..Km` pass the **Verification Gate** or the learner triggers `"stop"` / `"dừng"`, cancels, or reaches a learner-specified `N`-item limit.
2. **`Exam Batch`:**
   - Deliver `10–40` items grouped into `5–10` question `ask_question` batch calls using global `Q<N>:` / `Câu <N>:` prefixes and the `Skip` option last.
   - Withhold all keys, scores, and hints until `"submit"` / `"nộp bài"`; grade everything afterwards and offer targeted follow-up review only if errors occur.
3. **`Single-Turn Check`:**
   - Emit strictly **`1` `ask_question` item** (typically at the end of a teaching block), evaluate once using host citations, and return control cleanly to the host agent unless the learner explicitly asks to keep drilling.

### Step 3: Build Question Items Across the 3 Paces & 4 Formats

1. **Adaptive 3-Pace Progression:**
   - `Foundation`: fundamental preconditions, definitions, and **Foundational Spot-Checks** (`1` ultra-basic prerequisite check inserted after `2–3` strong answers or rote fluency signals).
   - `Mechanism & Trap`: boundary contrasts, multi-factor selections, and deterministic calculations verified via host tools before emitting options.
   - `Edge & Synthesis`: counter-intuitive edge cases, cross-unit synthesis, and unassisted `Verification Gate` retries.
2. **Mechanical `ask_question` Widget Contract (Countable Invariants):**
   - `Single-select MCQ`: `is_multi_select: false`; `3–4` unnumbered plausible options omitting `'Other'`; place localized `Not sure` (`Review Loop` / `Single-Turn Check`) or `Skip` (`Exam Batch`) last at index `N`; randomize the single correct answer uniformly across `[0..N-1]` (never keep it predictable at index `0`).
   - `Multi-select MCQ`: `is_multi_select: true`; `3–4` unnumbered plausible options omitting `'Other'`; `1..N` correct items in `[0..N-1]`; place localized `Not sure` (`or Skip in Exam Batch`) last; **write `0` `"select all"` / `"chọn tất cả"` / `"chọn nhiều đáp án"` hints in stems**.
   - `Fill-in-blank`: `is_multi_select: false`; stem uses explicit blank `_____` (`0` MCQ distractors); `options = [Fill-in-blank 'Other' instruction, Not sure (or Skip in Exam Batch)]` from the Bilingual Table.
   - `Open Oral / Vấn đáp`: `is_multi_select: false`; ask strictly `1` focused single-topic question (`0` multi-part bundling, `0` MCQ distractors); `options = [Oral 'Other' instruction, Not sure (or Skip in Exam Batch)]` from the Bilingual Table. Always use this 2-option pattern on open oral/Socratic probes instead of dropping `ask_question`.
   - **Prohibited UI Text:** `0` `(Recommended)` markers anywhere; `0` redundant mode/type labels (`"Câu 1 (Chọn 1):"` / `"Multi:"`) inside `Review Loop` stems; keep math/formulas on 1 compact Unicode/ASCII line inside options.
   - **Edge Selections:**
     - Mixed checkbox (`[option(s) + Not sure]`): treat as `Uncertain` (`Review Loop`) or `[SKIPPED]` (`Exam Batch`).
     - Blank/empty `'Other'` click (user picks option `0` without typing text): in `Review Loop`, issue a `1`-line retry reminding the user to type into `Other` and re-emit the same `ask_question`; in `Exam Batch`, mark `[SKIPPED]`.

### Step 4: Evaluate Responses & Enforce Delayed Verification Gate

1. **Apply Active `feedback_policy`:**
   - **`Immediate Diagnosis` *(Default)*:** Grade (`Correct` / `Partial` / `Incorrect` / `Uncertain`) concisely with grounded host citations (`page`, `file_path:line`, or CLI trace); if imperfect or `Uncertain`, flag `K<i>`, explain why distractors fail, and immediately emit a step-down or consolidation `ask_question`.
   - **`Socratic Probe First`:** When a response is flawed/incomplete on an open prompt (and NOT `Not sure`), withhold the full fix for **`1` downward first-principles probe** emitted via `ask_question` (`Open Oral`) targeting the flawed premise; reveal the grounded diagnosis (`file_path:line` / citation + host frame) immediately if the learner picks `Not sure` or remains stuck after `1` probe, then flag `K<i>` and advance.
   - **`Host Custom Hold`:** Enforce any stricter host hold rule verbatim (e.g., hold incomplete terms until explicit learner lock-in, omit post-answer summary box until resolved).
2. **Delayed `Verification Gate`:** Re-test every flagged `K<i>` at least `2` turns later using a fresh scenario/format with `0` hints before closing mastery.

### Step 5: Authorized Fallbacks (Never Silent Bypass)

Use plain Markdown (`1` question/turn in `Review Loop`, `10`-item batches in `Exam Batch`) **only** if `ask_question` is absent from the toolset, the learner explicitly asks for plain text, or a host agent mandates long written essays. Route `.csv`/`.xlsx` requests directly to export tools.

## Output Contract

- **During Active Loop (`Review Loop` / `Socratic Probe`):** Output `[Concise Grounded Feedback in Host Frame (omit before Question 1)]` in chat -> immediately invoke `1` `ask_question` call for the next adapted item (`0` text spoilers inside stems).
- **During `Exam Batch`:** Emit `[5–10 item ask_question batch]` (`0` answers/hints) -> after `"submit"` / `"nộp bài"`, output `[Score + Verified Breakdown + Citations]`.
- **On `Single-Turn Check` or Completion (`Verification Gate` cleared / `"stop"`):** Emit `[Concise Mastery Verdict + Strengths vs Gaps]`, obeying any host tracker consent rules before writing files.

## Examples

### Example 1 — `Socratic Probe First` via `ask_question` (`'Other'`, `0` MCQ)

- **Context:** Host agent activates `mastery-loop` (`flow_mode: Review Loop`, `allowed_formats: [Open Oral]`, `feedback_policy: Socratic Probe First`, `response_frame: Three-Part Rubric`) after inspecting `schema.sql:42-48`.
- **Learner flawed answer:** *"Storing the computed sum statically removes the need for triggers or invariants."*
- **Action:** Do NOT dump MCQ options or reveal "update anomaly". Emit `1` `ask_question` call:
  - `question`: `"If order #101 starts at 500 across two line items in schema.sql and a DELETE removes the 200 line item, what state mismatch appears between the two tables?"`
  - `is_multi_select`: `false`
  - `options`: `["Answer orally (type your response in Other below)", "Not sure — give me a hint / explain"]`

### Example 2 — Bilingual Multi-Select & Immediate Loop Chaining (`vi`)

- **Context:** Host agent runs `Review Loop` (`all 4 formats`, `Immediate Diagnosis`).
- **Action:** Call `ask_question` with `is_multi_select: true`, `question` containing zero `"chọn tất cả"`/`"chọn nhiều đáp án"` hints, `options` placing 2–3 randomized statements `[0..2]` + `"Chưa chắc — gợi ý / giải thích giúp mình"` at index `3` (`0` `(Recommended)` anywhere).

## Anti-Examples

| ❌ Avoid | ✅ Prefer | Why |
| --- | --- | --- |
| Skipping `ask_question` on oral/Socratic turns because options feel awkward | Use the 2-option `Open Oral` `'Other'` pattern (`[Oral instruction, Not sure]`) | Preserves interactive loop without MCQ spoilers |
| Packing `3` `Review` items into one `ask_question` call for speed | Emit strictly `1` item per `ask_question` call in `Review Loop` | Enables per-item adaptation and remediation |
| Putting `"select all"` or `(Recommended)` or index-0-always answers | Keep stems spoiler-free, `0` `(Recommended)`, randomize `[0..N-1]` | Prevents UI duplication and guessing bias |
| Ignoring a host `Written Essay` default or host oral hold rule | Apply `Agent Precedence`: obey host locks while running loop mechanics | Guarantees domain invariants always win |

## Common Issues

- **Competing static batch quiz skills active alongside `mastery-loop`:** When both `mastery-loop` and a document-batch skill are installed, follow `mastery-loop` for all interactive `ask_question` drills, single-turn checks, and oral probes unless the learner asks for a non-interactive static round on an attached document.
- **Unresolved `'Other'` free-text confusion:** Remind the learner once in `1` concise line when option `0` is clicked empty rather than failing the item.

## Rationalizations & Red Flags

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| *"Learner asked for a 5-minute rush and immediate answers, so pack 3 questions at once and spoil keys."* | Blocked unless learner asks for `Exam Batch`. Emit `1` `ask_question` item (`Review Loop`), withhold keys until response, and verify math silently first. |
| *"Open oral / defense questions don't fit MCQ buttons, so drop `ask_question` and use plain chat."* | Blocked when `ask_question` is available. Use the 2-option `Open Oral` `'Other'` template (`0` MCQ distractors). |
| *"Learner answered partially right in oral viva, so say 'Exact!' and reveal the rest."* | Blocked under `Socratic Probe First` or host hold rules. Ask `1` downward probe or hold missing terms until explicit `Not sure` / host closure. |

**Red Flags:** `2+` items inside one `Review Loop` `ask_question` call; `(Recommended)` anywhere in `options`; `"select all"`/`"chọn nhiều đáp án"` inside `Multi-select` stems; MCQ options emitted when host locked `Open Oral`; stopping loop cleanly before `"stop"` / `"dừng"` or `Verification Gate` completion; breaking a host hold/essay rule.

## References

- Self-contained core skill (`< 200` lines); domain grounding, scoring rubrics, and deterministic calculation tools belong to the active host agent and workspace rules.
