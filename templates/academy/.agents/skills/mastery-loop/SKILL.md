---
name: mastery-loop
domain: academy
description: "Use when running interactive quizzes, unit or part drills, adaptive mastery loops, exam simulations, single-turn checks, or oral viva and defense sessions across courses or projects. Triggers on interactive drill, review, quiz, mock exam, or viva requests (such as 'quiz C4 P1-K2', 'tạo quiz liên tục từ dễ đến khó', or 'vấn đáp'). Do not use for passive code or prose authoring, static file export without interactive questioning, or plain multi-paragraph essay grading."
version: 1.7.0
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

Steerable, zero-drop adaptive questioning loop driven through the host interactive question tool (for example, `ask_question`), with a mandatory plain-Markdown fallback when no interactive tool is available.

## 1. When to Activate

- **Activate:** Interactive review, drill, quiz (full scope, single-unit, or Part-scoped), exam simulation, oral viva/defense, or a host-delegated check (Single-Turn Check, Review Loop, Exam Batch).
- **Do not activate:** Static spreadsheet/file creation without interactive questioning, plain multi-paragraph written essays, or direct code/prose authoring.

## 2. Authority Hierarchy & Host Parameters

Highest level wins always:

1. **Explicit learner request:** Requested scope, depth, count cap, plain text, or stop/switch cues. Pace cues ("làm nhanh", "quick") never waive host Zero Mental Math or grounding checks.
2. **Host agent & workspace rules:** Any domain rule, calculation-verification mandate, ground-truth reference, response frame, or format lock strictly overrides skill defaults.
3. **Host-selected parameters:** Values supplied by the invoking host (table below).
4. **Minimal standalone defaults:** Used only outside any host agent.

**Canonical unit-switch rule:** "chuyển đơn vị" / "switch unit" (including when naming a target unit) switches to the named unit **in place** under every `scope_lock` — resetting the per-unit rung ladder while keeping the session tally — **unless** the host explicitly overrides unit-switch to exit with the closure summary.

| Parameter | Selectable Options | Host Override / Standalone Default |
| --- | --- | --- |
| `flow_mode` | Review Loop \| Exam Batch \| Single-Turn Check | Host sets; standalone = Review Loop |
| `scope_lock` | Full Scope \| Single-Unit Lock \| Part Lock | Unit- or Part-scoped drill = Single-Unit Lock or Part Lock; standalone = Full Scope |
| `allowed_formats` | Subset of Single-select MCQ, Multi-select MCQ, Fill-in-blank, Open Oral | Host locks (for example, MCQ-only `[Single-select MCQ, Multi-select MCQ]` or Viva `[Open Oral]`); standalone = all 4 |
| `feedback_policy` | Immediate Diagnosis \| Socratic Probe First \| Host Custom Hold | Host sets; standalone = Immediate Diagnosis |
| `depth_policy` | Standard \| Deep Mastery | Auto-enable Deep Mastery on "nắm chắc", "sâu và rộng", "toàn bộ", or single-unit drills |
| `pace_policy` | Adaptive 3-Pace (3-rung spiral + bounded root-cause probing) \| Host Calibrated | Include proactive foundational and taken-for-granted checks |
| `response_frame` | Compact Standard \| Host Custom Frame | Host sets exact frame when active |
| `tracker_mode` | `off` \| `on` | Host sets; standalone = `off` |
| `tracker_state_path` | `<state-path>` | Required only when `tracker_mode` is `on` |
| `tracker_units_args` | Host CLI unit-source flags | Required only when `tracker_mode` is `on` |

### Non-Override & Context-Reset Invariants

- **Strict format lock:** Never emit MCQ options when restricted to Open Oral/Fill-in-blank, and vice versa.
- **Context-reset verification:** Never skip workspace grounding or quantitative tool checks (host solvers, Python execution, syllabus/reference maps, or question-bank queries) after a context reset or compaction because earlier context taught the concept or numbers look trivial. Zero Mental Math applies to every quantitative item, including Rung 1.
- **Locked scope & tracker hygiene:** Under Single-Unit Lock or Part Lock, never drift silently outside the locked scope and never exit silently when rungs clear; keep rotating fresh angles until "dừng" / "stop" / "chuyển đơn vị". When `tracker_mode` is `off`, keep unit states in session-local tracker state only (0 unsolicited workspace files). When `tracker_mode` is `on`, persist state only to `tracker_state_path` after first-write path confirmation.

## 3. Language Policy

Keep internal reasoning in English. Write all learner-facing text (confirmations, stems, options, reviews, re-teaching, closure summaries) in the learner's active language (`en` or `vi`), preserving canonical host terms. If unclear, ask 1 plain-text question (default `en`). See `references/interaction-and-closure.md` for bilingual UI strings.

## 4. Timing x Progression (Multi-Unit Routing)

Timing and Progression are host/learner routing cues, not new `flow_mode` or `scope_lock` enum values.

| Axis | Option A | Option B | Effect |
| --- | --- | --- | --- |
| Timing (`flow_mode`) | Review Loop = Luyện tập | Exam Batch = Kiểm tra | Grade and re-teach per item, vs. withhold keys and scores until "submit" / "nộp bài" |
| Progression | Sequential = Cuốn chiếu | Weighted Spread = Rải đều | Syllabus order inside scope, vs. highest-priority-first or stratified weighted sampling via host ordering utility |

- **Order, not quota:** Weighted Spread biases which unit comes next; it never imposes fixed per-chapter item counts or claims exam probability.
- **Turn-1 Clarify Scope Rule:** Start a single-unit drill immediately. For 2 or more units (including a Part, chapter, or filtered error queue), resolve both Timing and Progression from the request and established session choices. If either is missing, ask **1 blocking plain-text question** covering only the missing axis(es) and **wait before emitting item 1** (0 interactive question tool calls). Start immediately only when both are known. In Vietnamese, "ôn" supplies practice timing (Review Loop) and "rải đều" supplies weighted progression.
- **Default-with-opt-out is forbidden:** A non-blocking line such as "Chế độ Luyện tập, cuốn chiếu — nhắn 'đổi kiểu' để đổi" followed by Question 1 does **not** satisfy the clarify rule.

## 5. Five-Step Execution Flow

### Step 1: Silent Grounding & Scope Setup

1. **Silent lookup:** When exact source facts, traps, or numeric values are not verified verbatim in active context, silently inspect workspace references and host CLI tools (discovery, search, page lookup, or question-bank queries) **before** asking the learner or emitting Question 1. Ask 1 concise question only if exhaustive lookup still cannot identify the scope.
2. **Scope decomposition:**
   - *Full Scope:* Split the requested scope (full chapter/topic or host-/learner-filtered error queue) into atomic `K1..Km` nodes (1 concept, formula, law, or trap per node; 0 coarse buckets, 0 unrequested units outside a filtered queue, 0 invented Chapter Lock enum).
   - *Single-Unit Lock:* Lock to that 1 target unit and any focused diagnostic sub-steps needed to pinpoint a miss only.
   - *Part Lock:* Lock strictly to `K1..Kn` inside that named Part.
3. **Gap-node injection (`A1..An`):** Under Full Scope (excluding filtered error queues), append learner-named or in-context gaps as `A` nodes without resetting `verified` `K<i>` units.
4. **Turn-1 shape (Review Loop):** Emit 0 body prose or at most 1 scope-confirm line paired directly with 1 interactive question call in the same response. The only text-only Turn-1 exceptions are the blocking Turn-1 Clarify Scope Rule (Section 4), an unidentifiable scope after lookup, the Language Policy check, plain-Markdown fallback, or the blocking first-write tracker `--init` confirmation when `tracker_mode` is `on` and `initialized` is `false` (asked after any missing Timing or Progression axis is resolved).

### Step 2: Execute Flow Mode (Zero-Drop Lock)

1. **Review Loop (default continuous mode):**
   - Emit strictly 1 item per interactive question call.
   - **Every-turn attachment:** Every non-exit turn MUST include 1 interactive question call in the **same response** as any confirmation, review, re-teaching, or root-cause probe. A text-only turn is prohibited unless: (a) an explicit or satisfied conditional stop cue triggers exit, (b) Full Scope reaches 100% `verified`, (c) a host explicitly overrides "chuyển đơn vị" / "switch unit" to trigger exit, (d) target scope remains unidentifiable after exhaustive lookup, (e) the Turn-1 Clarify Scope Rule or Language Policy check applies, (f) plain-Markdown fallback is authorized, or (g) `tracker_mode` is `on`, `initialized` is `false`, and 1 blocking plain-text confirmation is required before `--init` (asked after any missing Timing or Progression axis is resolved; declining switches `tracker_mode` to `off` for the session).
   - **No prose previews:** Put the complete stem inside the interactive question call (never write "Câu tiếp theo:" without attaching the call).
   - **Locked-scope cycling:** Once primary dimensions of a Single-Unit Lock or Part Lock reach `verified`, rotate fresh cross-angle, near-miss, applied, or verified calculation variants inside that same scope.
   - **Interruption recovery:** On retry or resume, immediately emit 1 question for the active node without resetting progress.
2. **Exam Batch:** Deliver 10–40 items in 5–10 question batches (`Q<N>:` / `Câu <N>:`, "Skip" last). Withhold keys and scores until "submit" / "nộp bài", then grade and re-teach all misses.
3. **Single-Turn Check:** Emit 1 item, grade and briefly re-teach once, and return control to the host (0 follow-up question, 0 full closure block).

### Step 3: Build Items (3-Rung Spiral & Spaced Recall)

Unit progression states: `untested` -> `learning` -> Verification Gate -> `verified`.

- **Rung 1 — Warm-up core (1 idea):** First item on any `K<i>` uses a short 1–2 line stem and concise 1-line options (0 paragraph walls or multi-variable dumps).
- **Rung 2 — Distinction & breadth:** Probe independent dimensions (near-miss keyword swaps, multi-select de-bundling, thresholds, causal links) across distinct angles while the unit stays `learning`.
- **Rung 3 — Applied & quantitative:** Test realistic applications and tool-verified calculations.
- **Verification Gate (spaced recall):** Interleave 1 fresh-angle variation on an earlier `learning` unit, spaced 3–5 turns after a correct answer and 1–2 turns after a miss, partial, or uncertain answer (when `tracker_mode` is `on`, the persistent tracker's question-count ladder governs promotion instead; see Section 6). Clearing this gate promotes `learning` -> `verified` when `tracker_mode` is `off`.
- **Zero verbatim repeats & no micro-fact hammering:** Never repeat in-session or filtered-error-queue items verbatim; re-test the same concept/trap with a fresh stem, scenario, numbers, or distractors unless verbatim replay is explicitly requested. Do not repeat the same micro-fact or trap across consecutive turns while uncovered subtopics remain inside the active unit.
- **Cognitive-level balance:** Mix recall foundations with mechanism ("why/how"), near-miss discrimination, and applied scenario or calculation items as the learner progresses instead of stalling on rote label matching.
- **Atomic-item rule:** 1 item tests 1 micro-concept, formula, law, or trap. Never author a chapter- or Part-omnibus stem (for example, 1 multi-select combining all of Chapters 2 and 3). Explain why an omnibus stem cannot pinpoint weak nodes and split into separate atomic items; if the learner insists on a single cross-chapter item, offer a one-axis variant (for example, identifying inverted statements) instead.
- **Near-miss, anti-cue distractors only:** Every distractor is a plausible near-miss (swapped attribute, inverted quantifier, boundary case, or neighboring concept). Reject giveaway cues: absurd extremes, obvious self-sabotage or unrelated concepts, repetitive single-modifier exclusion patterns, and longest-option-wins wording. Keep all answer options comparable in length, specificity, and parallel grammar so tone or shape never reveals the key.

Read `references/interaction-and-closure.md` for widget schema fields, prohibited UI text, edge selections (mixed `[option + Not sure]`, blank Other, dual payload), and the plain-Markdown fallback.

### Step 4: Post-Answer Review & Root-Cause Probing

- **On Correct:** State verdict ("Chuẩn xác" / "Correct"), reinforce plain intuition + why key distractors fail + brief "Mẹo nhớ nhanh:", and attach the next interactive question in the **same turn** (never stop on praise awaiting "tiếp tục").
- **On Partial / Incorrect / Uncertain (Immediate Diagnosis):** Run bounded **Pinpoint -> Isolate -> Repair -> Re-test** (respecting Socratic Probe First or Host Custom Hold when set):
  1. **Pinpoint:** State verdict, `error_type`, and what was right vs. missed, and check whether the root cause is already clear.
  2. **Isolate (optional, max 2 probes):** Skip `Isolate` when the root cause is already clear and proceed directly to `Repair` before attaching the next regular interactive question in the **same turn**. Run `Isolate` only when the cause is unclear (multi-select miss, uncertain choice, multi-step calculation, or repeating a prior trap): attach 1 focused diagnostic probe testing a single sub-step or condition in the same turn, capped at **2 consecutive probes** per miss. Once the root cause is found or the 2-probe cap is reached, exit `Isolate`, complete `Repair`, and attach the next regular interactive question in the **same turn**.
  3. **Repair:** Explain Intuition First -> Canonical Core & Traps -> "Mẹo nhớ nhanh:", and capture the concise discovered root cause (via `--note` into `traps` when `tracker_mode` is `on`, or in session-local notes when `off`).
  4. **Re-test:** Re-visit the unit after spaced recall (1–2 turns when `tracker_mode` is `off`, or at `due_at_q` when `on`) with a fresh question targeting the recorded root cause.

### Step 5: Closure Summary & Honest Unit States

On every Review Loop or Exam Batch exit, emit the structured closure block in `references/interaction-and-closure.md`. Label every scope unit strictly by observed evidence:

- `untested` — never asked.
- `learning` — asked, missed, or awaiting the spaced-recall Verification Gate when `tracker_mode` is `off`; when `tracker_mode` is `on`, `box` 0 through 2 governs exclusively.
- `verified` — cleared the spaced-recall Verification Gate when `tracker_mode` is `off`; when `tracker_mode` is `on`, `box` 3 or 4 governs exclusively and still returns for recurring review when due.

## 6. Optional Persistent Unit Tracker (`tracker_mode: on`)

When `tracker_mode` is `off` (the standalone default), skip this section completely and run with 0 external files. When `tracker_mode` is `on`, call `python -B <SKILL_DIR>/scripts/mastery_tracker.py` against `tracker_state_path` and `tracker_units_args` (see `references/tracker-schema.md` for the full JSON schema, 5-box `gap` ladder 2 -> 5 -> 12 -> 25 -> 50, transition math, and exit codes):

- **First-write consent:** Run `status` or `next` read-only first. When `initialized` is `false`, confirm `tracker_state_path` once in plain text (Step 2.1 exception `(g)`) before passing `--init` on the first write. If the learner declines, switch `tracker_mode` to `off` for the session.
- **Full source + scope flags:** Always pass the complete `tracker_units_args` list and narrow with `--unit` (on `status` and `next`), `--scope-unit` (on `record` and `record-batch`), or `--prefix`.
- **Review Loop cadence:** Call `record` immediately after every graded answer, including each 1–2 `Isolate` probe against the parent unit, passing `--outcome` as one of `correct`, `partial`, `incorrect`, or `unsure` (map "Uncertain" -> `unsure`). Attach `--note` on that turn's `record` call once the root cause is identified (never issue an extra `record` call solely to attach `--note`, and avoid vague placeholder notes). While `Isolate` is active, temporarily ignore `record.next` until `Isolate` finishes; afterward follow the final `record.next` under Weighted Spread or default multi-unit reviews (otherwise resume the active `scope_lock` or Sequential order). When `Isolate` is skipped, complete `Repair` and attach the next regular question in the same turn.
- **Progression and order:** Single-Unit Lock stays inside the locked unit and Sequential progression follows syllabus order (still calling `record` after every graded answer). Weighted Spread and default tracker-driven multi-unit reviews follow `next`'s 3:1 queue (or pass `--due-only` when the learner asks to clear overdue reviews).
- **Narrow-scope `early_fallback` rotation:** Because answering `correct` while `early` intentionally pushes `due_at_q` forward, narrow scopes (for example, a small chapter whose unit count is near the current `gap`) can stall in `early_fallback` loops on 1–2 `learning` units. When `next` returns `early_fallback`, do not hammer the same micro-fact back-to-back: rotate to an uncovered subtopic inside the unit, pick the least-recently-seen sibling unit in scope, or interleave 1 overdue prior-scope review (when allowed by the host) while keeping the tracker spacing math intact.
- **Exam Batch cadence:** Select batch units before emission from `status --format json --sort priority` (`due` -> `untested` -> `early`), repeating units only when the requested batch size exceeds active scoped units. After submission, record graded answers once via `record-batch`, omitting skipped items (or marking them `skip`).
- **Single-Turn Check, Open Oral, and out-of-syllabus items:** Call `record` for Single-Turn Check and Open Oral turns when the unit exists in the active unit source. Keep `A1..An` gap nodes and undecomposed/out-of-syllabus items untracked in session-local state (0 `record` calls; note once in chat or closure).

## 7. Output Contract & Pre-Send Gate

- **Active Review Loop turn:** `[0–1 line confirmation OR post-answer review/re-teaching in Host Frame]` + 1 interactive question call in the same response.
- **Exam Batch turn:** 5–10 question batch (0 mid-exam keys) -> post-submit score, breakdown, and re-teaching + closure summary.
- **Exit (Review Loop / Exam Batch):** `[final grade if applicable]` + structured closure summary (0 unsolicited workspace writes without host consent).
- **Single-Turn Check:** 1 grade + brief re-teaching -> return control cleanly.
- **Pre-send gate (Review Loop):** Unless an exception in Step 2.1(d–g) applies, verify exactly 1 holds before ending the turn: **(a)** 1 interactive question call is attached, OR **(b)** an authorized closure summary is emitted.

## 8. Anti-Examples

| Avoid | Prefer | Why |
| --- | --- | --- |
| Promising "Bắt đầu câu đầu tiên bên dưới nhé!" with 0 tool call | Emit 0–1 line + attach the interactive question call together | Prevents Turn-1 drops |
| Stopping after praise ("Chuẩn xác!") waiting for "tiếp tục" | Attach the next question in the same turn | Prevents mid-loop drops |
| Silently jumping units, or unconditionally exiting on "chuyển đơn vị" without a host override | Switch to the named unit in place, reset its rung ladder, keep session tally (exit only if host overrides) | Keeps scope locked yet steerable |
| Opening an unqualified multi-unit request with a default-with-opt-out line | Ask 1 blocking plain-text clarify question with 0 tool calls and wait | Timing/Progression choice is genuinely ambiguous |
| Labeling an `untested` or Rung-1-only unit as `verified` | Assign `untested` or `learning` until the Verification Gate clears | Keeps mastery reporting honest |
| Packing 2 chapters into 1 omnibus multi-select stem | Split into atomic 1-concept items (or 1-axis variant if insisted) | Preserves diagnostic precision |
| Using absurd-extreme, self-sabotaging, or unequal-length giveaway distractors | Use plausible near-misses with parallel grammar and balanced length | Tests real discrimination, not cue-reading |
| Hammering 1 micro-fact back-to-back during narrow-scope `early_fallback` | Rotate to an uncovered subtopic, least-recently-seen sibling unit, or allowed overdue review | Prevents infinite `early` loops and sweeps full scope |
| Skipping lookup or Zero Mental Math after context reset | Silently run workspace lookup and calculation tool first | Prevents hallucinated facts/numbers |
| Exiting with a bare grade line | Emit the structured closure summary | Preserves auditable handoff |
