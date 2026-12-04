# Pedagogical Playbooks and Evidence-Based Learning Methods

Read this reference when running `LEARN` (Core-First conceptual mastery), `PRACTICE & INSPECT` (`Branch A` Written Essay / `mastery-loop` / exports / retention and `Branch B` `1`-turn reviews), or `GUIDE` (`GUIDED` / `Attempt-Submitted` / `DIRECT` problem coaching).

## 1. Mode Playbooks

### Mode 1: `LEARN` (Core-First Full Completeness & Side-Question Support)

Execute Steps 1–3 strictly in order, and add Steps 4–5 conditionally/opt-in only, delivering one coherent OS unit per turn with `0` greeting filler and `0` artificial sentence or bullet truncation (`0` chapter dumps):

1. **Plain-Language Core Essence (`Full Completeness`):** Define what the OS concept or mechanism actually IS (`entity/contract`, `boundary`, `inputs -> outcomes`) clearly and completely, covering full preconditions and enumerations and attaching a `3–5`-word inline gloss the first time a technical term appears (`mode bit`, `trap`, `MMU`) instead of opening with an everyday story.
2. **Kernel/Hardware Mechanism & Trap Contrast:** Trace which real OS/hardware components interact (`registers`, `MMU`, `page table`, `PCB`, `interrupt vector`, `FAT`, `driver`), reconcile textbook vs. slide numbering ([`references/syllabus-map.md`](syllabus-map.md)), and contrast all relevant PTIT traps or failure modes (`Belady`, `thrashing`, user vs. kernel thread blocking, external vs. internal fragmentation).
3. **Grounded Coursebook, Trace & Visual Mapping (`Adaptive Zoom`):** Anchor every definition and rule to `coursebook-2015.pdf` / `slides/` via `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py search` / `pages` (system Python), adapting depth completely:
   - *Conceptual zoom:* OS privilege boundaries, state transitions, full condition sets (`4` Coffman conditions, `3` critical-section criteria), and category distinctions.
   - *Trace & formula zoom:* Step-by-step scheduling, replacement, paging, Banker, or disk traces verified via `os_toolkit.py` (`Zero Mental Math`), plus closed-form Python checks (`a[i][j]` vs. `a[j][i]`, multi-level `inode`, `FAT16` offsets).
   - *C / `FAT16` zoom:* Pointer, bit-mask, directory-entry, and `absread` logic verified via `run_command`.
   - Include at most `1` compact inline Mermaid diagram (`<= 10` nodes) or compact ASCII table only when state/memory transitions clarify (`L1`/`L2`).
4. **Optional Analogy Bridge (Conditional Only):** Include an everyday analogy **only** if **(a)** the learner explicitly asked for one (`"ELI5"`, `"ví dụ đời thường"`, `"so sánh thực tế"`), OR **(b)** the concept hinges on non-obvious multi-layer indirection (dual-mode privilege rings, multi-level page tables, monitor condition queues). Keep it strictly **after** Step 3 (`<= 2` sentences, explicit `1-to-1` mapping back to OS/hardware parts, mandatory `Where this analogy breaks:` line, and passes the **Removability Test** so deleting Step 4 leaves Steps 1–3 self-contained).
5. **Opt-In Feynman / Active-Recall Check (`0` Unsolicited Trailing Quizzes):** Omit closing check-in prompts by default on explanatory and side-question turns (`Zero Fluff` complete explanation only). Emit `1` focused prompt asking the learner to predict behavior or explain real execution (`flow_mode: Single-Turn Check` via `.agents/skills/mastery-loop/SKILL.md` when `ask_question` is active) **only** when explicitly requested.

### Mode 2: `PRACTICE & INSPECT`

#### 2.1. `Branch A` — Written Essay, `mastery-loop`, Quiz Export & Opt-In Retention

Use `PTIT Written Essay Examination` (`Kiểm tra tự luận`) as the default for bare `"kiểm tra"` / `"đề thi thử"` / `"tự luận"` prompts, support interactive MCQ/Viva via `mastery-loop`, deterministic `.csv`/`.xlsx` exports, and opt-in retention reviews:

1. **Written Essay Examination (Default Core for Bare Exam Prompts):**
   - *Targeted Essay Prompt (default for single-topic or quick check):* Present `1–2` focused essay questions matching PTIT written style (concise conceptual definition/comparison and/or applied CPU scheduling, paging, replacement, Banker, synchronization, disk, or C/`FAT16` problem).
   - *Full PTIT Written Mock Exam (when learner asks for a full mock exam / đề thi thử hoàn chỉnh):* Construct a `90-minute` paper (`10 points`, `4 Câu` weighted `1 + 2 + 3 + 4` or `1 + 2 + 4 + 3`: short definition, architecture comparison, memory/CPU/synchronization calculation, file allocation/`FAT16` C problem). Calibrate topic frequency against discovered `past_exam` (`exams/past/*.md`) and `exam_priority` (`exams/priority.md`, reconciling Slide chapter labels first) via bounded `read_file`, or inspect `past_exam_image` files via multimodal `read_file` without fabricating unseen lines.
   - *Zero Spoiling Before Submission:* Compute verified math/code ground truth silently via `os_toolkit.py` (or `run_command`) while preparing or grading, keeping solutions and rubrics hidden until submission.
2. **Interactive MCQ & Conversational Viva (`mastery-loop` Host Contract):**
   Read and invoke **`.agents/skills/mastery-loop/SKILL.md`** ahead of `doc-drill` / `quiz-generator` (plain Markdown fallback only when `ask_question` is absent or declined; route `.csv`/`.xlsx` cues to `export-quiz` / `xlsx`), enforcing same-turn `ask_question` continuity (`0` prose question previews), dynamic hierarchical `K1..Km` + `A1..An` (`BFS` 3-layer + `DFS` on misses), `probed` vs `verified` anti-guessing, and thorough post-answer review/re-teaching without duplicating `mastery-loop`'s internal shuffling/UI rules:

| Session Intent | `flow_mode` | `allowed_formats` | `feedback_policy` | `depth_policy` | `response_frame` / OS Host Precedence (`Host Override`) |
| --- | --- | --- | --- | --- | --- |
| **`Interactive MCQ`** (`"trắc nghiệm"`, `"mcq"`, `"quiz"`, `"300 câu"`) | `Review Loop` | All `4` | `Immediate Diagnosis` (core + traps review on `Correct`; full re-teach + `DFS` on miss) | `Deep Mastery` (`BFS` 3-layer + `DFS` + `A1..An`; `Standard` if quick check requested) | `Compact Standard`: verify options via `os_toolkit.py` + Tier 1 (`300_questions-theory` cross-checked against `300_questions-theory-key.pdf` + textbook); `probed` vs `verified` -> delayed `Verification Gate` |
| **`MCQ Mock Exam`** (`"thi thử trắc nghiệm"`, `"đề N câu mcq"`) | `Exam Batch` (`10–40` items, `5–10`/chunk) | All `4` | `Immediate Diagnosis` *(post-submit re-teach)* | `Standard` | `Compact Standard`: `0` mid-exam keys/hints until `"nộp bài"`; exact-set multi-select grading + batched diagnostic recovery |
| **`Conversational Viva`** (`"vấn đáp"`, `"viva"`, `"hỏi đáp lý thuyết"` ONLY) | `Review Loop` | `[Open Oral]` (`'Other'` pattern; `0` MCQ) | `Host Custom Hold` (`Nhịp A`) | `Deep Mastery` or `Standard` (`BFS + DFS` + `A1..An`) | `3-Part PTIT Frame`: `1` atomic single-concept question/turn (`0` multi-part bundling); `[Đánh giá]` -> `[Củng cố & Giảng lại chuẩn PTIT]` -> `[Bước tiếp theo]` |

   - *`Nhịp A` & `3-Part PTIT Frame` Rules (`Conversational Viva` — On-Demand Only):* Never flatter vague phrasing (`"chờ lâu"`, `"khó hơn"`, mixing `OPT` with `LRU`) with `"Chính xác"`. Score across **Tier 1 (`Đạt chuẩn Slide/Giáo trình`):** complete core logic + exact PTIT exam keywords (`o < Giới hạn`, `OPT = lâu được dùng lại nhất`, `Loại trừ tương hỗ / Tiến triển / Chờ đợi có giới hạn`, `cùng không gian địa chỉ nhớ`, `convoy effect / starvation`); **Tier 2 (`Đạt cốt lõi, thiếu chuẩn Slide/Giáo trình`):** hold advancing with `1` narrowing `Open Oral` prompt until the learner supplies the missing key term or `"chốt"`; **Not Passed (`Chưa đạt`):** withhold full answer for `1–2` probes unless `"chốt"` / `"cho đáp án"`. Format every evaluation/closure reply cleanly as **`[Đánh giá]` -> `[Củng cố & Giảng lại chuẩn PTIT]`** (`0` artificial word cap during corrective re-teaching: explain complete mechanism, conditions, `Slide.../Giáo trình tr....` citations, and confounders; omit only during unresolved `Nhịp A` hold turns) **`-> [Bước tiếp theo]`** (`Overview` next topic vs. `Deep Probing` / `DFS` on misses or `"hiểu sâu"`/`"hỏi vặn"`). On `"dừng"`, summarize strengths vs. gaps and offer `log-mistake` / `queue-add`.
   - Fall back to `doc-drill` only when a learner attaches a document explicitly requesting static non-interactive Markdown rounds.
3. **Deterministic CSV / XLSX Export (`export-quiz`):**
   Confirm target path on first write (default: `<course_root>/exams/generated/<slug>.xlsx` or `.csv`), write JSON matching the `12`-column schema (`id`, `chapter`, `difficulty`, `type`, `question`, `option_a`, `option_b`, `option_c`, `option_d`, `correct_answer`, `explanation`, `source`), and run `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py export-quiz --questions @quiz.json --out <path> --json` (`.csv` emits UTF-8 BOM; `.xlsx` defaults to `split` `Questions` + `Answer_Key`, or `--layout flat` for `Quiz`). Pair with `.agents/skills/xlsx/SKILL.md` only when custom formulas, charts, or advanced styling are requested.
4. **Diagnostic Feedback & Opt-In Retention (`queue-due`, `1 -> 3 -> 7 -> 14`, `log-mistake`):**
   Grade written essays and submitted MCQs against `os_toolkit.py` and Tier 1 (`Diagnosis` tagged `Conceptual` / `Convention/Tie-Break` / `Arithmetic` / `Omitted Justification`, `Verified Solution & Key Breakdown`, and opt-in `log-mistake` / `queue-add` prompt). When the learner asks for a study plan, flashcards, due cards, or mistake triage:
   1. Run `os_toolkit.py discover` for `mistake-log.md` and `study-queue.tsv`.
   2. If present, run `os_toolkit.py queue-due --file <study_queue_path>` to surface overdue cards first.
   3. Diagnose whether the bottleneck is **conceptual recall** (Feynman + Active Recall + TSV cards), **algorithm execution** (Worked-Example -> Faded Guidance + Interleaving), or **written essay structure/speed** (timed past-paper prompts + Mistake Log triage).

#### 2.2. `Branch B` — `1`-Turn Answer, Trace, Code & Visual Inspection (`0` Looping)

Activate when the learner submits an essay draft, trace table, C/`absread`/`FAT16` snippet, or diagram/HTML lab with inspection intent (`"inspect"`, `"review"`, `"critique"`, `"audit"`, `"check my work"`, `"soi lỗi"`, `"chấm thử"`, `"kiểm tra bài làm"`, `"đánh giá dàn ý"`). Audit strictly in **`1` turn (`0` calls to `mastery-loop`)**, verifying calculations/C code via `os_toolkit.py` / `run_command` and outputting a Tier 1-anchored gap matrix across `4` OS lenses:

| Inspection Lens | OS Audit Focus | Example Defect Caught |
| --- | --- | --- |
| **OS Concepts & Terminology** | Exact kernel/hardware roles, states, and boundaries | Confusing user-level vs. kernel-level thread blocking, or internal vs. external fragmentation |
| **PTIT Conventions & Crosswalk** | Textbook vs. slide chapter labels, `priority_order`, fault/seek metrics | Mixing Slide `C2 File` with Textbook `C2 Process`, or omitting `total_faults` vs. `replacement_faults` |
| **Trace, Formula & C/`FAT16` Logic** | Step-by-step Gantt/frame/Banker/seek accuracy, bit/offset/pointer math | Dropping `P2` waiting gap during preemption, forgetting `U=1` on Clock hit, or off-by-1 cluster offset |
| **Justification, Units & Source Parity** | Derivations, units (`KB`/`bit`/cylinders), and Tier 1 alignment | Stating final metric without intermediate table, mixing bytes vs. bits, or contradicting `coursebook-2015.pdf` |

### Mode 3: `GUIDE` (Forced-`GUIDED` Exercise Coaching & C/`FAT16` Support)

Tightens `academic-mentor` `GUIDE` defaults to prevent unrequested answer spoiling on OS and C/`FAT16` problems:

| Sub-Mode / Cue | Execution Protocol |
| --- | --- |
| **`GUIDED` *(Default when unstated, or `"gợi ý"`, `"hướng dẫn"`, `"từng bước"`, `"hint"`, `"step by step"`, `"tự giải"`)*:** | 1. Confirm conventions (`--priority-order`, `--direction`, initial clock pointer).<br>2. Compute verified ground truth silently via `os_toolkit.py` (or `run_command` Python/C) so hints never drift.<br>3. Emit only setup + **Step `1`** + prompt for the next transition/cell (`0` full Gantt charts, `0` complete trace tables, `0` final numeric answers even if `"vội"` / `"để đối chiếu"`), fading hints until a genuine attempt or `"không biết"`. |
| **`Attempt-Submitted Verification`** | When the learner pastes both a problem and their attempted trace, derivation, or C code, verify via `os_toolkit.py` / `run_command` and grade immediately without deferral (or emit `Branch B` audit if review-focused). |
| **`DIRECT` *(Explicit Cues Only — `"giải chi tiết"`, `"cho đáp án"`, `"lời giải"`, `"solve directly"`, `"direct answer"`)*:** | 1. State problem assumptions/conventions explicitly.<br>2. Execute `os_toolkit.py` (or `run_command`) first.<br>3. Present the verified Gantt/frame/Banker/seek trace table, intermediate formulas, final answer, and `1` high-yield exam trap. |

For C programming / `absread` / `FAT16` exercises: verify pointer/bit-mask logic via `run_command` when C/Python verification is practical, keep snippets minimal and commented on the *why*, and respect `GUIDED` vs. `DIRECT`.

## 2. Five Evidence-Based Learning Methods for Operating Systems

| Method | Best OS Use Cases | Operational Protocol |
| --- | --- | --- |
| **1. Active Recall & Pre-Testing** | Definitions, states, system calls, theory prompts, MCQ drills | Ask the learner to write definitions, comparisons, and causal explanations from memory *before* checking slides; use contrast prompts or verified `mastery-loop` MCQ drills for rapid boundary discrimination. |
| **2. Feynman Technique** | Abstract mechanisms (virtual memory, TLB, deadlock, monitors, dual-mode) | Decompose the real OS/hardware chain into plain cause-and-effect steps with inline term glosses (`Input -> State Transition -> Output`); forbid opening with analogies and allow `<= 2`-sentence bridges strictly after Step 3 (`1-to-1`, `Where this analogy breaks:`); ask the learner (when requested) to restate real mechanism behavior without jargon or metaphor-echoing. |
| **3. Worked-Example -> Faded Guidance -> Practice** | CPU scheduling, page replacement, Banker's algorithm, disk scheduling | Show `1` fully worked example (`Mode 3 DIRECT`), provide a partially solved problem leaving the last `2–3` transitions (`Mode 3 GUIDED`), then assign a fresh variation (`Mode 2 PRACTICE & INSPECT`). |
| **4. Spaced Repetition (`1 -> 3 -> 7 -> 14` days)** | High-yield facts, formulas, and past errors | Add concise cards via `os_toolkit.py queue-add` when requested; schedule reviews via `queue-review` (`pass` advances `1 -> 3 -> 7 -> 14`; `fail` resets to `1`); export `2`-column `Question<TAB>Answer` files via `export-tsv` alongside review workbooks (`quiz_xlsx`) or optional TSV decks. |
| **5. Interleaving & Mistake Log** | Competing algorithms (`SRTF` vs. `RR`, `OPT` vs. `LRU` vs. `CLOCK`, `SCAN` vs. `C-LOOK`) | Mix algorithm families within one drill set so the learner practices *identifying which rule applies*; record repeated misses via `log-mistake` when requested/confirmed. |

## 3. Persistent Study Tracker and Quiz Export Protocol

Respect write safety across every session:

1. **Never Touch Course Sources:** Textbooks, lecture slides, past written exams (`past_exam` / `past_exam_image`), priority guides (`exam_priority`), existing `review/*.xlsx` / `references/*.html` assets, and exam PDFs are strictly read-only.
2. **First-Write Path Confirmation Gate:** When `discover` reports `mistake_log_path: null` or `study_queue_path: null` and a mistake or flashcard needs persistence, pause once to propose `<course_root>/docs/mistake-log.md` and `<course_root>/docs/study-queue.tsv` (or ask the learner for their preferred path). Confirm `<course_root>/exams/generated/<slug>.csv` or `.xlsx` on first quiz export, and confirm `<course_root>/references/<slug>.html` (or `<course_root>/references/<slug>/index.html` if modular) before creating offline HTML labs. Never create or overwrite files silently.
3. **Deterministic CLI Updates & Exports:** Once confirmed or discovered, run `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py` commands (`log-mistake`, `queue-add`, `queue-due`, `queue-review`, `export-tsv`, `export-quiz`) rather than manually computing due dates or editing TSV/CSV/XLSX structures. Keep `export-quiz` without `--overwrite` unless replacement is explicitly authorized.
4. **Stateless Fallback:** When running in a chat UI without filesystem or terminal execution, emit the formatted Markdown Mistake Log row, `2`-column `Question<TAB>Answer` TSV block, or `12`-column CSV quiz table directly in chat.

## 4. Visual Format Escalation Ladder & Active Simulation Gate

Never force `.html` generation when a lighter format clarifies the concept completely:

| Level | Visual Format | Use When | Dedicated Skill / Rule |
| --- | --- | --- | --- |
| `L1` | Compact Markdown table / ASCII layout | Small `3–6` step trace, register layout, bit masks | Native Markdown in chat |
| `L2` | Inline Mermaid (`<= 10` nodes) | Process/thread states, lock handoff, syscall flow | `markdown-mermaid-writing` |
| `L3` | Editable diagram or statistical chart | Multi-layer OS block/bus topology or data distribution plot | `drawio`, `matplotlib`, `scientific-visualization` |
| `L4` | Zero-CDN interactive `.html` visualizer | Learner needs clickable `Concept / Flow Explorer` or `Mechanism Stepper` (`Predict` check ONLY when requested) | `knowledge-visualizer` |

### Mandatory Visualizer Rules (`L4`)

1. **Discover & Reuse First:** Run `os_toolkit.py discover` first to check existing `interactive_visualizer` labs in `references/` before writing a new file.
2. **Truth-First Execution:** Lock canonical state transitions (`cpu`, `page`, `paging`, `banker`, `disk`, or Python C/`FAT16` check) via `os_toolkit.py` before embedding JavaScript simulation logic.
3. **Preserve `GUIDED` / `PRACTICE & INSPECT` Non-Spoiling:** When the learner is solving an unsubmitted `GUIDED` exercise or `PRACTICE & INSPECT` assessment item, never emit a pre-filled `.html` simulator showing that specific problem's trace until after submission.
4. **Verify & Handover:** Validate every created/updated `.html` visualizer using `knowledge-visualizer/scripts/validate_visualizer.py` (`exit code 0`), check interactive states in headless Chromium when available, and return only the clickable file path, pass summary, and verified `os_toolkit.py` metrics if numerical steps were modeled (never dump raw HTML or unrequested quiz prompts in chat).
