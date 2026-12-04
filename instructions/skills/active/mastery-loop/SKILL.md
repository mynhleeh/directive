---
name: mastery-loop
description: "Use when running continuous interactive quizzes, mastery drills, exam simulations, adaptive knowledge checks, single-turn understanding probes, or oral viva and defense loops through ask_question across courses, exercises, or technical projects across Review Loop, Exam Batch, and Single-Turn Check modes with Deep Mastery BFS+DFS traversal, Single-select MCQ, Multi-select MCQ, Fill-in-blank, Open Oral (Other), EN/VI UI localization, corrective re-teaching, and strict Host Precedence. Do NOT trigger for passive assignment or code authoring, standalone CSV/XLSX export without interactive questioning, or plain multi-paragraph essay grading."
version: 1.1.0
tags:
  - mastery-loop
  - interactive
  - ask-question
  - adaptive
  - deep-mastery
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

> Steerable, zero-break adaptive questioning engine over `ask_question` supporting `3` flow modes, `4` question formats, dynamic `BFS + DFS` deep-mastery traversal, thorough post-answer review with corrective re-teaching, EN/VI UI strings, and strict Host Agent Precedence.

## When to Activate

Activate when:

- A learner asks to review, drill, test, quiz, or probe understanding interactively across any course topic, exercise set, or project artifact.
- A host agent delegates an interactive practice loop, exam batch, oral viva / mock defense, or a `1`-item closing check-in (`Single-Turn Check`).

Do NOT activate when:

- A learner requests static file creation only (`.csv`/`.xlsx` export without interactive turns) -> delegate to host export scripts/skills.
- A host rule requires a plain multi-paragraph essay exam (e.g., unrequested Written Essay defaults) or `ask_question` is unavailable -> use plain Markdown fallback instead.
- A user asks for deliverable solutions, code edits, or prose authoring instead of assessment.

## Language Policy

- Respond in the same language the user writes in.
- All internal processing follows these English instructions.
- All user-facing output (brief activation lines, stems, options, reviews, corrective re-teaching, probes) matches the learner's active language (`en` or `vi`); never emit an all-English sentence wrapper into a Vietnamese session.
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
1. **Explicit Learner Request:** learner-requested topic, depth, count cap, plain text, or `"stop"` / `"dừng"`.
2. **Host Agent & Workspace Rules:** any domain rule, ground-truth script/CLI mandate, response frame, or format lock declared by the active agent or workspace charter **strictly overrides** `mastery-loop` defaults.
3. **Host-Selected Parameters:** options configured by the invoking agent from the table below.
4. **Minimal Standalone Default:** used **only** when invoked outside any host agent.

| Parameter | Selectable Options | Host Override / Standalone Default |
| --- | --- | --- |
| `flow_mode` | `Review Loop` \| `Exam Batch` \| `Single-Turn Check` | Host sets; standalone default = `Review Loop` |
| `allowed_formats` | Any subset of `Single-select MCQ`, `Multi-select MCQ`, `Fill-in-blank`, `Open Oral` | Host locks (e.g., `Open Oral` only, `0` MCQ); standalone = all `4` (`Open Oral` when reviewing user artifacts) |
| `feedback_policy` | `Immediate Diagnosis` \| `Socratic Probe First` \| `Host Custom Hold` | Host sets (e.g., hold incomplete terms until explicit learner lock-in); standalone default = `Immediate Diagnosis` |
| `depth_policy` | `Standard` \| `Deep Mastery` | Auto-enable `Deep Mastery` when learner skimmed source or asks for *"nhớ chắc"* / *"nắm chắc"* / *"sâu và rộng"* / *"toàn bộ"* (host may set default) |
| `pace_policy` | `Adaptive 3-Pace` (`BFS` 3-layer + `DFS` sub-tree) \| `Host Calibrated` | Include proactive Foundational & Taken-for-Granted checks |
| `response_frame` | `Compact Standard` \| `Host Custom Frame` (e.g., 3-part Rubric or institutional summary frame) | Host sets exact frame when active |

**Non-Override Invariant:** Never invoke MCQ options when a host agent restricts the session to `Open Oral` / `Fill-in-blank` (`Vấn đáp`), never override a host default mode (such as `Written Essay`), and never invent answers without running required host verification tools (`Zero Mental Math`) first.

## Overview

`mastery-loop` runs interactive assessment over `ask_question` using a dynamic hierarchical mastery tree (`K1..Km` + side-gap `A1..An`), `3`-layer `BFS` breadth + immediate `DFS` sub-tree drilldowns on misses, anti-guessing multi-angle gating (`probed` vs `verified`), and thorough post-answer review with corrective re-teaching inside the exact same turn as the next `ask_question` call.

## Instructions

### Step 1: Initialize Scope, Hierarchical Tree & Side-Gap Injection

1. Decompose the active scope dynamically from verified host sources into an atomic mastery tree `K1..Km` (`0` guessed facts, `0` fixed numeric unit caps):
   - Map `1` distinct concept, condition set, classification, factor list, formula, or textbook box per atomic node (`0` collapsing multi-page subchapters into `1` coarse bucket). For multi-chapter scopes, organize hierarchically (`Chapter -> Section -> Atomic Node`).
   - Track states (`pending`, `probed`, `flagged` + `DFS` children `K<i>.1..`, `verified`) in session `task.md` only when available; never create tracker files inside user folders without host/learner consent.
2. **Side-Question Gap Injection (`A1..An`):** Whenever the learner names or pastes side-question topics mid-session (or side context is present in session), append targeted `A1..An` units directly into the active queue without resetting already-verified `K<i>` units. Never fabricate unseen side-thread content; if side threads are isolated and unnamed, ask `1` concise line for the topic keywords.
3. Launch Question `1` **immediately** in the same turn (even if emitting an initial `K1..Km` overview) unless a critical scope ambiguity prevents starting.

### Step 2: Execute the Selected Flow Mode (`Turn-Termination Lock`)

1. **`Review Loop` *(Default Continuous Mode)*:**
   - Emit **strictly `1` item per `ask_question` call**.
   - **Zero-Drop Same-Turn `ask_question` Invariant (`Turn-Termination Lock`):** Every turn MUST attach `1` `ask_question` tool call in the **exact same response** as any initial overview, post-answer review, corrective re-teaching, or transition (including immediately after `run_command`/`write_file`). A text-only response (`0` `ask_question` calls) mid-loop is **strictly prohibited** unless: (a) the learner triggers `"stop"` / `"dừng"`, (b) ALL `K1..Km` (+ `A1..An`) units reach `verified`, or (c) plain-text fallback is authorized.
   - **No Prose Question Previews:** Keep the complete, self-contained question stem inside `ask_question.question` (`0` printing the upcoming stem or `"Câu tiếp theo:"` / `"Câu đầu tiên:"` in chat prose without calling `ask_question`).
   - **Interruption Recovery:** If a turn is interrupted (restart/cancel) or the user replies in chat to continue, immediately re-emit `1` `ask_question` call for the next pending/flagged unit without restarting `K1..Km`.
2. **`Exam Batch`:**
   - Deliver `10–40` items grouped into `5–10` question `ask_question` batch calls using global `Q<N>:` / `Câu <N>:` prefixes and the `Skip` option last.
   - Withhold all keys, scores, and hints until `"submit"` / `"nộp bài"`; grade everything afterwards with thorough review/re-teaching for misses and targeted follow-up drills.
3. **`Single-Turn Check`:**
   - Emit strictly **`1` `ask_question` item** (when explicitly requested or inside an active drill block), review once using host citations, and return control cleanly to the host agent unless the learner asks to keep drilling.

### Step 3: Build Deep-Mastery Items (`BFS` 3 Layers + Anti-Guessing Widget Contract)

1. **`BFS` 3-Layer Traversal & Anti-Guessing (`probed` vs `verified`):**
   - **Layer 1 (`BFS` Foundation Essence & Taken-for-Granted Assumptions):** Probe foundational preconditions, exact doctrinal boundaries, and assumptions learners treat as obvious (`0` trivial verbatim copy-paste recalls).
   - **Layer 2 (`BFS` Applied Distinction & Real Scenarios):** Test boundary contrasts, multi-factor selections, realistic cases, and deterministic calculations verified via host tools before emitting options.
   - **Layer 3 (`BFS` Cross-Unit Synthesis & Unassisted Recall):** Connect concepts across sections using `Fill-in-blank` or `Open Oral` without MCQ crutches.
   - **Anti-Guessing Gate:** Passing `1` `Single-select MCQ` moves a unit only to `probed` (`0` single-MCQ `verified` shortcuts). Under `Deep Mastery`, a unit reaches `verified` only after clearing `>= 2` distinct cognitive angles/formats including unassisted active recall (`Fill-in-blank` / `Open Oral`) or cross-unit application (`0` verbatim repeats; re-queue `probed`-only or flagged units `>= 2` turns later in a recall-heavier format).
2. **Mechanical `ask_question` Widget Contract (Countable Invariants):**
   - `Single-select MCQ`: `is_multi_select: false`; `3–4` unnumbered plausible options omitting `'Other'`; place localized `Not sure` (`Review Loop` / `Single-Turn Check`) or `Skip` (`Exam Batch`) last at index `N`; randomize the single correct answer uniformly across `[0..N-1]` (never keep it predictable at index `0`).
   - `Multi-select MCQ`: `is_multi_select: true`; `3–4` unnumbered plausible options omitting `'Other'`; `1..N` correct items in `[0..N-1]`; place localized `Not sure` (`or Skip in Exam Batch`) last; **write `0` `"select all"` / `"chọn tất cả"` / `"chọn nhiều đáp án"` hints in stems**.
   - `Fill-in-blank`: `is_multi_select: false`; stem uses explicit blank `_____` (`0` MCQ distractors); `options = [Fill-in-blank 'Other' instruction, Not sure (or Skip in Exam Batch)]` from the Bilingual Table.
   - `Open Oral / Vấn đáp`: `is_multi_select: false`; ask strictly `1` focused single-topic question (`0` multi-part bundling, `0` MCQ distractors); `options = [Oral 'Other' instruction, Not sure (or Skip in Exam Batch)]` from the Bilingual Table. Always use this `2`-option pattern on open oral/Socratic probes instead of dropping `ask_question`.
   - **Prohibited UI Text:** `0` `(Recommended)` markers anywhere; `0` redundant mode/type labels (`"Câu 1 (Chọn 1):"` / `"Multi:"`) inside `Review Loop` stems; keep math/formulas on `1` compact Unicode/ASCII line inside options.
   - **Edge Selections:**
     - Mixed checkbox (`[option(s) + Not sure]`): treat as `Uncertain` (`Review Loop`) or `[SKIPPED]` (`Exam Batch`).
     - Blank/empty `'Other'` click (user picks option `0` without typing text): in `Review Loop`, issue a `1`-line retry reminding the user to type into `Other` and re-emit the same `ask_question`; in `Exam Batch`, mark `[SKIPPED]`.

### Step 4: Post-Answer Review, Corrective Re-Teaching & `DFS` Sub-Tree Drilldown

1. **Mandatory Post-Answer Knowledge Review (`0` Silent Advances):**
   - **On `Correct`:** Explicitly state verdict + source citation (`page`, `file_path:line`, or tool trace), briefly review **the core essence & causal mechanism** (`why it holds`) and **why the main distractors/traps fail** so lucky/skimmed guesses consolidate real mastery. Mark `probed` (if only `1` MCQ passed in `Deep Mastery`) or `verified` (once multi-angle criteria pass).
   - **On `Partial` / `Incorrect` / `Uncertain` (`Corrective Re-Teaching`):** Under `Immediate Diagnosis`, never give a terse `1`-line dismissal: (a) state exact verdict, `error_type`, and what was right vs. wrong/missing; (b) **re-teach the missed concept thoroughly** (canonical keywords/definitions, full precondition/factor enumerations without artificial `<= 3` truncation, underlying mechanism, trap distinction against the confused neighbor, concrete example if helpful, and verified citation/calculation); (c) trigger **Immediate `DFS` Drilldown**—split `K<i>` into finer child nodes (`K<i>.1`, `K<i>.2`...), flag `K<i>` for delayed `Verification Gate` (`>= 2` turns later), and emit the first `DFS` child check immediately via `ask_question` in the same turn before resuming `BFS` breadth.
2. **`Socratic Probe First` & `Host Custom Hold`:**
   - **`Socratic Probe First`:** When an open-prompt answer is flawed/incomplete (and NOT `Not sure`), withhold the full fix for `1` downward first-principles `Open Oral` `ask_question` probe targeting the flawed premise; deliver full **Corrective Re-Teaching** + source citation immediately if the learner picks `Not sure` or remains stuck after `1` probe, then run `DFS` / advance.
   - **`Host Custom Hold`:** Enforce stricter host hold rules verbatim during unresolved probes (e.g., holding missing keywords until explicit lock-in), then deliver full **Corrective Re-Teaching** once resolved or on `Not sure` / closure cue.

### Step 5: Authorized Fallbacks (Never Silent Bypass)

Use plain Markdown (`1` question/turn in `Review Loop`, `10`-item batches in `Exam Batch`) **only** if `ask_question` is absent from the toolset, the learner explicitly asks for plain text, or a host agent mandates long written essays. Route `.csv`/`.xlsx` requests directly to export tools.

## Output Contract

- **During Active Loop (`Review Loop` / `Socratic Probe`):** Emit `[Mandatory Post-Answer Review or Corrective Re-Teaching in Host Frame (omit review before Q1)]` in chat **AND attach `1` `ask_question` tool call in the exact same response** (`0` text-only mid-loop turns, `0` prose question duplication).
- **During `Exam Batch`:** Emit `[5–10 item ask_question batch]` (`0` answers/hints) -> after `"submit"` / `"nộp bài"`, output `[Score + Verified Breakdown + Thorough Re-Teaching for Misses + Citations]`.
- **On `Single-Turn Check` or Completion (`Verification Gate` cleared / `"stop"`):** Emit `[Concise Mastery Verdict + Strengths vs Gaps]`, obeying host tracker consent rules before writing files.

## Examples

### Example 1 — `Immediate Diagnosis` + `Corrective Re-Teaching` + `DFS` Same-Turn Chaining

- **Context:** Learner answers partially wrong on `K4` (factor list & intensity vs. productivity) in `Deep Mastery` `Review Loop`.
- **Action:** In **one response**, output `[Verdict + error_type + full re-teaching of all factor groups, causal mechanism, trap distinction, and verified citation]` in chat **AND** call `ask_question` (`Fill-in-blank` or `Open Oral`) for child node `K4.1` targeting the exact missed mechanism (`0` printing `K4.1` stem in chat prose).

### Example 2 — `BFS` Anti-Guessing Upgrade (`probed` -> `verified`)

- **Context:** Learner passed `K1` via `Single-select MCQ` (`probed` only).
- **Action:** Review `K1` essence + distractor traps, continue `BFS` across `K2..Km`, then return `>= 2` turns later in `Layer 2/3` (`Multi-select` or `Open Oral`) on `K1` before marking `K1` `verified`.

## Anti-Examples

| Avoid | Prefer | Why |
| --- | --- | --- |
| Emitting `"Moving to K5:"` or printing a question stem in chat without `ask_question` | Keep stem in `ask_question.question` and attach `ask_question` in the same response | Prevents `Turn-Termination Lock` breaks |
| Marking a unit `verified` after `1` lucky `Single-select MCQ` | Mark `probed` and require `>= 2` angles (`BFS` + active recall) before `verified` | Blocks recognition guessing on skimmed material |
| Advancing silently (`0` explanation) on `Correct` or giving a `1`-line fix on `Incorrect` | Review core + traps on `Correct`; deliver full `Corrective Re-Teaching` + `DFS` on misses | Builds durable conceptual mastery |
| Skipping `ask_question` on oral/Socratic turns | Use the `2`-option `Open Oral` `'Other'` pattern (`[Oral instruction, Not sure]`) | Preserves interactive loop without MCQ spoilers |

## Common Issues

- **Competing static/batch quiz skills (`quiz-generator`, `quiz`, `doc-drill`):** Whenever `mastery-loop` is active for interactive drills, **strictly suppress** static batch-quiz rules (`"10-20 questions at once"`, `"Answer Key at end"`, `"Avoid negatives"`) unless the learner explicitly requests a non-interactive static document quiz.
- **Unresolved `'Other'` free-text confusion:** Remind the learner once in `1` concise line when option `0` is clicked empty and re-emit the same `ask_question` immediately.

## Rationalizations & Red Flags

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| *"I printed the next question in chat or wrote 'Starting Q1:', so the user can reply there."* | Violates `Turn-Termination Lock`. Every mid-loop turn MUST attach `ask_question` in the exact same response (`0` prose question previews). |
| *"User skimmed the textbook and clicked 1 right MCQ, so mark `K1` `verified` and wrap up in 6–10 items."* | Blocked under `Deep Mastery`. Expand `K1..Km` dynamically to full concept granularity (`probed` != `verified`) and enforce `BFS` 3-layer + `DFS` checks. |
| *"User missed the item; state the answer in 1 short bullet to save space."* | Blocked. Deliver thorough `Corrective Re-Teaching` (essence, full conditions/lists, trap distinction, citation) before emitting the `DFS` `ask_question`. |

**Red Flags:** `0` `ask_question` calls in an active `Review Loop` turn; `2+` items in `1` `Review Loop` call; `(Recommended)` in `options`; `"select all"`/`"chọn nhiều đáp án"` in `Multi-select` stems; `1`-MCQ `verified` shortcuts; silent `Correct` advances; truncated `1`-line error fixes; fabricating unseen side-question topics.

## References

- Self-contained core skill (`< 250` lines); domain grounding, scoring rubrics, and deterministic calculation tools belong to the active host agent and workspace rules.
