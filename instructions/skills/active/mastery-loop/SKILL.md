---
name: mastery-loop
description: "Use when running continuous interactive quizzes, side-question single-unit or part drills, mastery loops, exam simulations, single-turn understanding checks, or oral viva and defense loops via ask_question across courses or projects. Trigger on interactive drill, review, quiz, mock exam, viva/defense, or unit-locked side-quiz requests ('quiz C4 P1-K2', 'tạo quiz liên tục từ dễ đến khó', 'vấn đáp') while enforcing Host Precedence. Do NOT trigger for passive assignment/code authoring, standalone CSV/XLSX export without interactive questioning, or plain multi-paragraph essay grading."
version: 1.3.1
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
  - scope-lock
---

# Mastery Loop

> Steerable, zero-drop adaptive questioning engine over `ask_question` supporting `3` flow modes, `scope_lock` (`Full Scope` | `Single-Unit Lock` | `Part Lock`), `4` formats, `3`-Rung Spiral + `BFS/DFS` Spaced Recall, mandatory closure summaries, and strict Host Precedence.

## When to Activate

Activate when a learner asks to review, drill, test, quiz (including isolated side-question unit/Part quizzes), simulate an exam, or run an oral viva/defense interactively via `ask_question`, or when a host agent delegates interactive checks (`Single-Turn Check`, `Review Loop`, `Exam Batch`).

Do NOT activate when requesting static CSV/XLSX file creation only, plain multi-paragraph essay exams (`Written Essay`), or direct code/prose authoring.

## Language Policy

- Keep internal reasoning in English; write all user-facing text (confirmations, stems, options, reviews, re-teaching, closure summaries) in the learner's active language (`en` or `vi`), preserving canonical host terminology. If unclear, ask `1` plain-text question (English default).

### Bilingual `ask_question` UI String Table (EN / VI)

| UI Slot | English (`en`) | Vietnamese (`vi`) |
| --- | --- | --- |
| Epistemic exit (Review / Check) | `Not sure — give me a hint / explain` | `Chưa chắc — gợi ý / giải thích giúp mình` |
| Batch skip option (Exam) | `Skip this question` | `Bỏ qua câu này` |
| Fill-in-blank option `0` | `Fill in the blank (type the missing term/number in Other below)` | `Điền đáp án (gõ từ/số còn thiếu vào ô Other bên dưới)` |
| Open Oral / Viva option `0` | `Answer orally (type your response in Other below)` | `Trả lời vấn đáp (gõ câu trả lời của bạn vào ô Other bên dưới)` |
| Exam item prefix | `Q<N>:` | `Câu <N>:` |
| Control cues | `stop` / `submit` / `switch unit` | `dừng` / `nộp bài` / `chuyển đơn vị` |

## Agent Precedence & Host Parameters

**Authority Hierarchy (Highest Wins Always):**
1. **Explicit Learner Request:** learner-requested scope, depth, count cap, plain text, or stop/switch cues. Learner pace cues (`"làm nhanh"`, `"quick"`) never waive host `Zero Mental Math` or grounding checks; under a host-configured `Single-Unit Lock` / `Part Lock`, `"chuyển đơn vị"` / `"switch unit"` triggers exit-to-main closure unless the learner explicitly requests unlocking in-place.
2. **Host Agent & Workspace Rules:** any domain rule, `Zero Mental Math` CLI mandate, ground-truth reference, response frame, or format lock **strictly overrides** `mastery-loop` defaults.
3. **Host-Selected Parameters:** options set by the invoking host agent below.
4. **Minimal Standalone Default:** used only outside any host agent.

| Parameter | Selectable Options | Host Override / Standalone Default |
| --- | --- | --- |
| `flow_mode` | `Review Loop` \| `Exam Batch` \| `Single-Turn Check` | Host sets; standalone default = `Review Loop` |
| `scope_lock` | `Full Scope` \| `Single-Unit Lock` \| `Part Lock` | Side-question unit/Part quizzes = `Single-Unit Lock` or `Part Lock`; standalone = `Full Scope` |
| `allowed_formats` | Subset of `Single-select MCQ`, `Multi-select MCQ`, `Fill-in-blank`, `Open Oral` | Host locks (e.g., KTCT `[Single-select MCQ, Multi-select MCQ]`, Viva `[Open Oral]`); standalone = all `4` |
| `feedback_policy` | `Immediate Diagnosis` \| `Socratic Probe First` \| `Host Custom Hold` | Host sets; standalone default = `Immediate Diagnosis` |
| `depth_policy` | `Standard` \| `Deep Mastery` | Auto-enable `Deep Mastery` on *"nắm chắc"* / *"sâu và rộng"* / *"toàn bộ"* / side drills |
| `pace_policy` | `Adaptive 3-Pace` (`BFS` 3-layer + `DFS` sub-tree) \| `Host Calibrated` | Include proactive Foundational & Taken-for-Granted checks |
| `response_frame` | `Compact Standard` \| `Host Custom Frame` | Host sets exact frame when active |

**Non-Override & Side-Thread Invariants:**
- Never emit MCQ options when host restricts to `Open Oral`/`Fill-in-blank`, and never emit `Open Oral`/`Fill-in-blank` when host locks to `[Single-select MCQ, Multi-select MCQ]`.
- **Side-Thread Tool Verification Inheritance:** Never skip workspace grounding or quantitative CLIs (such as host calculation solvers, Python `run_command`, syllabus/reference maps, or exam-bank queries) inside an isolated side thread or post-compaction chat just because parent context taught the concept or numbers look trivial (`Zero Mental Math` holds on every quantitative item, including Rung 1).
- **Locked Scope & Tracker Discipline:** Under `Single-Unit Lock` or `Part Lock`, never advance outside the locked unit/Part or silently exit when rungs clear; keep drilling fresh angles within that scope until `"dừng"` / `"stop"` / `"chuyển đơn vị"`. Track node states in session `task.md` only (`0` unsolicited workspace files without host/learner consent).

## Overview

`mastery-loop` runs interactive assessment over `ask_question` using atomic mastery nodes (`K1..Km` + `A1..An` side gaps), a **3-Rung Easy-to-Hard Spiral**, `DFS` drilldowns on misses, **Interleaved Spaced Recall** (`probed -> consolidated -> Verification Gate -> verified`), zero-drop `ask_question` turns, and standardized closure summaries.

## Instructions

### Step 1: Silent Grounding Lookup, Scope Initialization & Side-Gap Injection

1. **Turn-1 Silent Grounding Lookup:** Whenever exact source facts, exam-bank traps, or quantitative values for the requested unit/Part/topic are not verified verbatim in active context (standalone, side thread, or post-compaction `CHECKPOINT`), silently consult workspace references (syllabus/reference maps via `read_file`) and host CLI tools (`discover`, `search`, `pages`, or bank queries such as `mcq-bank`) **before** asking the learner or firing Question `1` (`0` guessed facts). Ask `1` concise text question **only** if exhaustive workspace/CLI lookup still cannot identify the target scope.
2. **Scope Construction:**
   - Under `Full Scope`: decompose the requested scope—whether a full chapter/topic OR a host-/learner-filtered queue (e.g., `error-bank` items for one chapter)—into atomic `K1..Km` nodes (`1` concept/formula/law/trap per `K<i>`; `0` coarse multi-page buckets, `0` unrequested units outside the filtered queue, and `0` new `Chapter Lock` enum).
   - Under `Single-Unit Lock`: lock onto that `1` target unit + its internal `DFS` child nodes (`K<i>.1..`) only (`0` sibling units).
   - Under `Part Lock`: lock strictly to `K1..Kn` within that named Part (`0` crossing to the next Part).
3. **Side-Question Gap Injection (`A1..An`):** Under `Full Scope` (excluding host-filtered `error-bank` queues), append learner-named or in-context side gaps into the queue without resetting verified `K<i>` units.
4. **Turn-1 Zero-Preamble Shape Contract:** On Turn 1 of `Review Loop` (especially side quizzes), emit **either `0` body prose OR max `1` scope-confirm line** paired **directly with `1` `ask_question` tool call in the exact same response**. Never emit a multi-line roadmap or standalone `"qua bảng chọn bên dưới"` message without `ask_question`.

### Step 2: Execute Flow Mode (`Zero-Drop Turn-Termination Lock`)

1. **`Review Loop` *(Default Continuous Mode)*:**
   - Emit **strictly `1` item per `ask_question` call**.
   - **Every-Turn `ask_question` Invariant (`Turn 1 through Exit`):** Every non-exit turn MUST attach `1` `ask_question` call in the **exact same response** as any `0–1` line Turn-1 confirmation, post-answer review, corrective re-teaching, or `DFS` drill. A text-only response (`0` `ask_question` calls) is **strictly prohibited** unless: (a) an explicit or satisfied conditional stop cue triggers exit, (b) `Full Scope` reaches `100%` `verified`, (c) `"chuyển đơn vị"` / `"switch unit"` triggers exit under `Single-Unit Lock` / `Part Lock`, (d) target scope remains unidentifiable after exhaustive workspace/CLI lookup (`Step 1.1`), or (e) plain-text fallback is authorized.
   - **No Prose Question Previews:** Keep the complete stem inside `ask_question.question` (`0` `"Câu đầu tiên:"` / `"Câu tiếp theo:"` promises without attaching `ask_question`).
   - **Locked-Scope Cycling:** When all primary dimensions of a `Single-Unit Lock` / `Part Lock` scope reach `verified`, rotate fresh cross-angle, near-miss trap, applied, or verified calculation variations inside that same scope rather than jumping out or exiting silently.
   - **Interruption Recovery:** On retry/resume, immediately emit `1` `ask_question` for the active/flagged node without resetting progress.
2. **`Exam Batch`:** Deliver `10–40` items in `5–10` question `ask_question` chunks (`Q<N>:` / `Câu <N>:`, `Skip` last); withhold keys/scores until `"submit"` / `"nộp bài"`, then grade and re-teach all misses.
3. **`Single-Turn Check`:** Emit `1` `ask_question` item when explicitly requested, review once, and return control to the host agent.

### Step 3: Build Deep-Mastery Items (`3`-Rung Spiral + Spaced Recall + Widget Contract)

1. **`3`-Rung Easy-to-Hard Spiral & Spaced Interleaved Recall (`probed -> consolidated -> Verification Gate -> verified`):**
   - **Rung 1 — Warm-Up Core (`1` Core Idea):** First item on any `K<i>` MUST be short (`1–2` line stem, concise `1`-line options, `0` paragraph walls or multi-variable math dumps; run host CLI/Python first for any quantitative or calculation check).
   - **Rung 2 — Distinction, Mechanism & Multi-Perspective Breadth:** Probe all natural independent dimensions (near-miss keyword swaps, `Multi-select` de-bundling, thresholds, causal links) across multiple distinct angles (`probed -> consolidated`).
   - **Rung 3 — Applied Scenarios & Quantitative Checks:** Test realistic applications and `Zero Mental Math` verified calculations.
   - **Verification Gate (`Spaced Recall`):** Every `3–5` turns (or `1–2` turns for `flagged` misses), interleave `1` fresh-angle spaced-recall variation on an earlier `consolidated` unit (`0` verbatim repeats); clear this `Verification Gate` to promote `consolidated -> verified`.
   - **Zero Verbatim Repeats (In-Session & `error-bank`):** Apply `0 verbatim repeats` across both in-session spaced recall AND session-level/historical `error-bank` items—always re-test the same trap/concept via a fresh stem, scenario, numbers, or distractors unless the host/learner explicitly requests verbatim past-paper replay.
2. **Mechanical `ask_question` Widget Contract:**
   - `Single-select MCQ`: `is_multi_select: false`; `3–4` unnumbered plausible options omitting `'Other'`; localized `Not sure` / `Skip` last; randomize correct index uniformly across `[0..N-1]`.
   - `Multi-select MCQ`: `is_multi_select: true`; `3–4` unnumbered plausible options omitting `'Other'`; `1..N` correct items in `[0..N-1]`; localized `Not sure` / `Skip` last; `0` `"select all"` / `"chọn tất cả"` hints in stems.
   - `Fill-in-blank`: `is_multi_select: false`; explicit `_____` blank; `options = [Fill-in-blank 'Other' instruction, Not sure / Skip]`.
   - `Open Oral / Vấn đáp`: `is_multi_select: false`; `1` atomic topic; `options = [Oral 'Other' instruction, Not sure / Skip]`.
   - **Prohibited UI Text:** `0` `(Recommended)` markers; `0` `"Câu 1 (Chọn 1):"` tags inside `Review Loop`; keep math on `1` compact line inside options.
3. **Edge Selections & Control Routing:**
   - **Mixed `[option(s) + Not sure]`:** treat as `Uncertain` (`Review Loop`) or `[SKIPPED]` (`Exam Batch`).
   - **Blank `'Other'` click:** `1`-line reminder to type in `Other` + re-emit same `ask_question`.
   - **Dual Payload (`Selected option(s)` + `'Other'` question, conditional stop, or `"chuyển đơn vị"`):** Execute strictly in order in the same response: `(1)` grade the selected answer, `(2)` update unit mastery state and include this final turn inside the session tally, and `(3)` honor the stop/switch directive—if stop/exit applies (`"dừng"`, satisfied conditional stop, or `"chuyển đơn vị"` under `Single-Unit Lock`/`Part Lock`), emit the closure summary (`0` new `ask_question`); if a conditional stop is not yet met, explain briefly and attach the next `ask_question`.
   - **Stop & Unit-Switch Cues:** `"dừng"`, `"stop"`, `"dừng và tổng kết"` always exit immediately with the closure summary. Under `Single-Unit Lock` / `Part Lock`, `"chuyển đơn vị"` / `"switch unit"` (even naming another unit) ALSO exits immediately with the closure summary so the learner returns cleanly to the main session (`0` silent in-place unit hopping unless explicitly unlocked in-place). Under `Full Scope`, `"chuyển đơn vị"` switches to the named target unit cleanly.

### Step 4: Post-Answer Review, Intuition-First Re-Teaching & `DFS` Drilldown

- **On `Correct`:** State verdict (`Chuẩn xác ✅` / `Correct ✅`), reinforce plain intuition + why key distractors fail + brief `Mẹo nhớ nhanh:`, and attach the next `ask_question` in the exact same turn (emit `## Tổng kết phiên quiz` / `## Quiz Session Summary` ONLY when an authorized exit rule in `Step 2.1` triggers—never stop on praise alone awaiting `"tiếp tục"`).
- **On `Partial` / `Incorrect` / `Uncertain` (`Immediate Diagnosis`):** State verdict + `error_type` + what was right vs. missed -> re-teach **Intuition First -> Canonical Core & Traps -> `Mẹo nhớ nhanh:`** -> split `K<i>` into `DFS` child nodes (`K<i>.1..`), flag `K<i>` for `1–2`-turn spaced recall, and attach `1` simple `DFS` `ask_question` in the exact same turn (respecting `Socratic Probe First` or `Host Custom Hold` when configured by the host).

### Step 5: Mandatory Closure Summary & Fallbacks

- **Closure Contract (`0` Bare-Grade Exits):** Whenever ending a `Review Loop` or `Exam Batch`, ALWAYS emit a structured closure block (`## Tổng kết phiên quiz` in `vi`, or `## Quiz Session Summary` in `en`) containing:
  1. `- **Phán quyết kiểm chứng:**` / `Verification Verdict:` (`verified` vs `in-progress` and locked scope ID)
  2. `- **Thống kê phiên:**` / `Session Tally:` (`Số câu đã trả lời`, `Chuẩn xác`, `Đúng một phần`, `Sai`, `Chưa chắc` — including any final Dual-Payload item)
  3. `- **Đã nắm chắc:**` / `Mastered:` + `- **Điểm còn vấp & bẫy cần nhớ:**` / `Gaps & Traps:` (with `error_type` or `"Không có"` / `"None"`)
  4. `- **Bước tiếp theo:**` / `Next Step:` (e.g., returning to the main session for the next unit or Part synthesis)
- **Authorized Fallback:** Use plain Markdown (`1` item/turn in `Review Loop`, `10`/batch in `Exam Batch`) only when `ask_question` is absent, learner asks for plain text, or host mandates essays.

## Output Contract

- **Active Loop Turn (`Turn 1`..`Pre-Exit`):** `[0–1 line scope confirm OR post-answer review/re-teaching in Host Frame] + MANDATORY 1 ask_question tool call in the same response`.
- **Exam Batch Turn:** `[5–10 item ask_question batch]` (`0` mid-exam keys) -> post-`"nộp bài"`, `[Score + Verified Breakdown + Re-Teaching]`.
- **Exit (`Review Loop` / `Exam Batch`):** `[Final answer grade if applicable] + ## Tổng kết phiên quiz (or ## Quiz Session Summary)` (obeying host file-consent gates before any tracker writes).
- **`Single-Turn Check` Completion:** `[1 answer grade + brief re-teaching]` -> return control cleanly (`0` follow-up `ask_question`, `0` full `## Tổng kết phiên quiz` session-exit block).
- **Pre-Send Tool Gate (`Review Loop`):** Before ending any `Review Loop` turn (unless plain-text fallback or a Turn-1 `Step 1.1` / `Language Policy` clarifying question is authorized), verify strictly `1` holds: **(a)** `1` `ask_question` tool call is attached in the same response, OR **(b)** an authorized closure block (`## Tổng kết phiên quiz` / `## Quiz Session Summary`) is emitted (`0` praise-only turns awaiting `"tiếp tục"`).

## Anti-Examples & Red Flags

| Avoid | Prefer | Why |
| --- | --- | --- |
| Writing `"Bắt đầu ngay từ câu đầu tiên qua bảng chọn bên dưới nhé!"` with `0` `ask_question` | Emit `0–1` line + attach `ask_question` in the same response | Prevents Turn-1 and mid-loop drops |
| Emitting multi-line `**Chuẩn xác ✅**` + `Mẹo nhớ nhanh:` with `0` `ask_question` after a crisp Rung 2/3 answer (waiting for `"tiếp tục"`) | Append the next `ask_question` in the exact same response | Prevents post-praise mid-loop drops |
| Jumping from Unit 1 to Unit 2 (or switching in-place on `"chuyển đơn vị"`) inside a locked unit side quiz | Keep `Single-Unit Lock` / `Part Lock` strict; exit with `## Tổng kết phiên quiz` on `"chuyển đơn vị"` | Preserves two-session isolation |
| Skipping workspace reference maps or calculation CLIs because parent lecture or mental math looks easy | Silently run workspace lookup / `Zero Mental Math` CLI before Turn-1 or numeric options | Prevents hallucinated numbers/facts post-compaction |
| Exiting right after a single grade line without a structured tally block | Always append the structured closure summary on every exit | Enables accurate return handoff and tracking |

**Red Flags:** `0` `ask_question` calls on Turn 1 or mid-loop; ending a `Review Loop` turn on praise-only text awaiting `"tiếp tục"`; promising `"qua bảng chọn bên dưới"` without calling `ask_question`; verbatim replay of `error-bank` items; inventing a `Chapter Lock` enum or drifting outside a filtered error queue; drifting outside `Single-Unit Lock` / `Part Lock`; ignoring `"nếu verified hãy dừng"` in `Other`; skipping `Zero Mental Math` in side sessions; exiting without `## Tổng kết phiên quiz`; `(Recommended)` or `"chọn nhiều đáp án"` in UI text.
