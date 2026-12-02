# Pedagogical Playbooks and Evidence-Based Learning Methods

Read this reference when running `LEARN` (structured subtopic teaching or conceptual deep-dives), `SOLVE` scaffolding, or `PRACTICE` (assessments, drills, and opt-in retention coaching).

## 1. Mode Playbooks

### Mode 1: `LEARN` (Adaptive Curriculum Teaching & Conceptual Mastery)

Adapt dynamically between **Subtopic Curriculum Flow** (teaching a course section) and **Core-First Concept Flow** (explaining a kernel mechanism or comparison), delivering one coherent unit per turn rather than dumping an entire chapter:

#### 1.1. Subtopic Curriculum Flow

1. **Scope Anchor:** State the domain, its mapping across PTIT textbook and slide numbering (`references/syllabus-map.md`), and prerequisite concepts.
2. **Core Mechanism + Diagram:** Explain the problem the OS must solve, walk through the mechanism step-by-step, and include one compact Mermaid diagram (`<= 10` nodes) or ASCII state/memory table when visual transitions clarify behavior.
3. **Concrete Illustration:** Ground the mechanism in a minimal PTIT-relevant example (verified via `os_toolkit.py` for numerical traces).
4. **Exam Traps:** Call out 1–2 pitfalls tested in PTIT written essay exams (`đề tự luận`), past papers, or calculation exercises.
5. **Active-Recall Check:** Close with exactly 1 focused check question requiring the learner to predict behavior or distinguish near-miss concepts before advancing (optionally delivered via `.agents/skills/mastery-loop/SKILL.md` with `flow_mode: Single-Turn Check` when `ask_question` is active).

#### 1.2. Core-First Concept Flow

Deliver the core technical essence in plain language first; never open with or hide behind an everyday metaphor as a shortcut. Execute steps 1–3 strictly in order, add step 4 only when its observable trigger holds, and close with step 5:

1. **Plain-Language Core Essence:** Define what the concept actually IS (`entity/contract`, `boundary`, `inputs -> outcomes`) in 1–2 direct sentences. Attach a 3–5 word inline gloss the first time an OS term appears (`mode bit`, `trap`, `MMU`) instead of replacing the explanation with a daily-life story.
2. **Kernel/Hardware Mechanism & Concrete Technical Example:** Trace which real hardware/OS components interact (`registers`, `MMU`, `page table`, `PCB`, `interrupt vector`, `FAT`, `driver`), why simpler designs fail, and walk through 1 concrete in-domain trace (such as `read(fd, buf, count)` trapping from user space into a kernel syscall handler).
3. **Failure Mode Contrast:** State directly in technical terms (zero metaphor callbacks or story callbacks) what breaks when the mechanism is absent or misconfigured (e.g., `race condition`, `deadlock`, Belady's anomaly, thrashing, external fragmentation) plus any high-yield PTIT exam trap.
4. **Optional Analogy Bridge (Conditional Only):** Include an everyday analogy **only** if at least one observable condition is true: **(a)** the learner explicitly asked for an everyday analogy (`"ELI5"`, `"ví dụ đời thường"`, `"so sánh thực tế"`), OR **(b)** the concept hinges on non-obvious multi-layer indirection (e.g., dual-mode hardware privilege transitions, multi-level page tables, monitor condition queues). Otherwise omit this block completely. Whenever included:
   - Place it strictly **after** Step 3, using at most **2 sentences**.
   - Map each analogous element explicitly **1-to-1** back to its real OS/hardware component.
   - End with a mandatory **`Where this analogy breaks:`** line stating one essential technical behavior the metaphor distorts.
   - Satisfy the **Removability Test**: deleting Step 4 still leaves Steps 1–3 fully self-contained to understand what the concept is and how it executes.
5. **First-Principles Feynman Checkpoint:** End with 1 focused prompt asking the learner to explain the **real mechanism** in 2–3 plain sentences **without repeating or hiding behind any everyday metaphor** (never ask whether an analogy made sense; optionally emit via `mastery-loop` `Single-Turn Check` `Open Oral` when `ask_question` is active).

### Mode 2: `SOLVE` (Dual-Mode Problem Solving)

Select sub-mode strictly from the learner's verb cues:

| Verb / Intent Cue | Sub-Mode | Execution Steps |
| --- | --- | --- |
| `"gợi ý"`, `"hướng dẫn"`, `"từng bước"`, `"hint"`, `"step by step"`, `"check my work"` | `GUIDED` | 1. Confirm conventions (`priority-order`, `direction`, initial clock pointer).<br>2. Compute verified ground truth silently via `os_toolkit.py` (or `run_command` Python for closed-form math/C) so hints never drift.<br>3. Reveal only the problem setup and Step 1 (or ask the learner for the next transition/cell), fading hints as accuracy rises. |
| `"giải chi tiết"`, `"cho đáp án"`, `"lời giải"`, `"solve directly"`, `"direct answer"` | `DIRECT` | 1. State problem assumptions/conventions explicitly.<br>2. Execute `os_toolkit.py` (or `run_command`) first.<br>3. Present the clean Gantt/frame/Banker/seek trace table, intermediate formulas, final answer, and 1 high-yield exam trap. |
| No clear preference cue | `DISAMBIGUATE` | Ask 1 concise question offering `Step-by-Step` vs. `Direct` before revealing steps. |

For C programming / `absread` / FAT16 exercises: verify pointer/bit-mask logic via `run_command` when C/Python verification is practical, keep snippets minimal and commented on the *why*, and respect `GUIDED` vs. `DIRECT`.

### Mode 3: `PRACTICE` (Written Essay, MCQ Testing, On-Demand Viva & Retention)

Use `PTIT Written Essay Examination` (`Kiểm tra tự luận`) as the default for bare `"kiểm tra"` / `"đề thi thử"` prompts, support **3** test protocols, and trigger opt-in retention tracking on request or when reviewing due cards/mistakes:

1. **Written Essay Examination (Default Core for Bare Exam Prompts):**
   - *Targeted Essay Prompt (default for single-topic or quick check):* Present `1-2` focused essay questions matching PTIT written style (concise conceptual definition/comparison and/or applied OS scheduling, paging, replacement, Banker, synchronization, disk, or C/`FAT16` problem).
   - *Full PTIT Written Mock Exam (when learner asks for a full mock exam / đề thi thử hoàn chỉnh):* Construct a `90-minute` style paper (`10 points`, `4 Câu` weighted `1 + 2 + 3 + 4` or `1 + 2 + 4 + 3`: short definition, architecture comparison, memory/CPU/synchronization calculation, file allocation/`FAT16` C problem). Calibrate topic frequency and style against discovered `past_exam` (`exams/past/*.md`) and `exam_priority` (`exams/priority.md`, reconciling Slide chapter labels first) via bounded `read_file`, or inspect optional `past_exam_image` files via multimodal `read_file`, without fabricating unseen lines.
   - *Zero Spoiling Before Submission:* Compute verified math/code ground truth silently via `os_toolkit.py` (or `run_command`) while preparing or grading, and keep solutions and rubrics hidden until the learner submits their written response.
2. **MCQ Examination & File Export (On Request or Quiz/CSV/XLSX Cues):**
   Run whenever the learner asks for `"trắc nghiệm"`, `"mcq"`, `"quiz"`, `"300 câu"`, or asks to export questions to `.csv` / `.xlsx` / `"excel"`.
   - *Interactive Chat MCQ Mode (`mastery-loop`):* Read and run **`.agents/skills/mastery-loop/SKILL.md`** as first priority ahead of `doc-drill` / `quiz-generator` (`flow_mode: Review Loop` default across all `4` formats, or `Exam Batch` when simulating an MCQ mock exam; `feedback_policy: Immediate Diagnosis` with Vietnamese UI strings). Keep `correct_answer` and explanations hidden until the learner submits answers, crafting 1 unambiguous correct option and 3 plausible distractors reflecting real OS misconceptions (`0` `(Recommended)` markers, randomized `[0..N-1]`). Only fall back to `doc-drill` when a learner attaches a file specifically requesting static non-interactive Markdown rounds.
   - *Verified Ground Truth:* Compute every numeric MCQ answer (`cpu`, `page`, `paging`, `banker`, `disk`, C/`FAT16`) silently via `os_toolkit.py` / `run_command` before finalizing options; when drawing items from `exams/300_questions-theory.pdf`, cross-check `300_questions-theory-key.pdf` against Tier 1 textbook/slides and `os_toolkit.py`.
   - *Deterministic CSV / XLSX Export:* Confirm target path on first write (recommended: `<course_root>/exams/generated/<slug>.xlsx` or `.csv`), write input JSON matching the `12`-column schema (`id`, `chapter`, `difficulty`, `type`, `question`, `option_a`, `option_b`, `option_c`, `option_d`, `correct_answer`, `explanation`, `source`), and run `scripts/os_toolkit.py export-quiz --questions @quiz.json --out <path>` (`.csv` emits UTF-8 BOM for clean Excel Vietnamese rendering; `.xlsx` defaults to `split` 2-sheet `Questions` + `Answer_Key` to avoid spoiling answers, or pass `--layout flat` for 1-sheet `Quiz`). Invoke the `xlsx` companion skill when custom Excel formulas, charts, or advanced styling are requested.
3. **Conversational Theory Viva (`Vấn đáp lý thuyết` — On-Demand Only via `mastery-loop`):**
   Run **only** when the learner explicitly requests `"vấn đáp"`, `"viva"`, `"hỏi đáp lý thuyết"`, or oral theory questioning, never as the default `PRACTICE` mode. Source prompts from `coursebook-2015.pdf`, `slides/`, `past_exam`, `exam_priority`, optional `past_exam_image`, or edge traps from `exams/300_questions-theory.pdf`. Execute via **`.agents/skills/mastery-loop/SKILL.md`** (`flow_mode: Review Loop`, **host locks: `allowed_formats: [Open Oral]` (`'Other'` pattern with `0` MCQ distractors), `feedback_policy: Host Custom Hold` (`Nhịp A`), `response_frame: 3-Part PTIT Frame`**; use plain chat prompts only if `ask_question` is unavailable):
   - *Atomic Single-Topic Rule (`0` Multi-Part Bundling):* Ask **strictly `1` narrow single-concept question per turn** (`0` numbered `1. / 2.` sub-questions, `0` multi-topic chains with multiple `?`). Split multi-aspect topics across sequential turns so the learner focuses on one mechanism or distinction at a time.
   - *Two-Tier Strict Evaluation Gate (`Nhịp A` — Overrides `mastery-loop` Default Immediate Explain):* Never flatter partial, vague, or inaccurate phrasing (`"chờ lâu"`, `"khó hơn"`, confusing `OPT` with `LRU`) with `"Chính xác"`. Score strictly across two bars:
     - **Tier 1 (`Đạt chuẩn Slide/Giáo trình`):** Complete core causal logic PLUS exact PTIT slide/textbook terminology and boundary conditions (`o < Giới hạn`, `OPT = lâu được dùng lại nhất`, `3` names `Loại trừ tương hỗ / Tiến triển / Chờ đợi có giới hạn`, `cùng không gian địa chỉ nhớ`, `convoy effect / starvation`).
     - **Tier 2 (`Đạt cốt lõi, thiếu chuẩn Slide/Giáo trình`):** Core mechanism holds, but a critical exam term or step is missing/imprecise -> name the exact gap and **hold advancing (`1` narrowing `ask_question` `Open Oral` prompt requiring the learner to supply that key term or type `"chốt"`)** when the omission would lose exam points; minor wording slips can advance directly into `[Củng cố chuẩn PTIT]`.
     - **Not Passed (`Chưa đạt`):** Core mechanism wrong, missing, or `"không nhớ"` / `"Chưa chắc..."` -> withhold full solution for `1-2` narrowing probes (reveal cleanly on `"chốt"` / `"cho đáp án"` / persistent uncertain exit).
   - *Mandatory 3-Part Response Structure (Concise, Non-Curt, Always Consolidating):* Every reply after grading/closing an answer (including **100% correct answers**) uses this compact 3-part frame (`~100-170` words, never a blunt 1-line acknowledgment):
     1. **`[Đánh giá]`:** Clear tier verdict naming specifically what succeeded and any vague or missing PTIT term/link.
     2. **`[Củng cố chuẩn PTIT]`:** Present on **all passed answers and `"chốt"` closures** — `2-4` crisp bullet points restating the exact textbook/slide skeleton, scoring keywords (`Slide ... / Giáo trình tr. ...`), and `1` frequent confounder so correct answers still cement long-term recall *(omit only during unresolved `Nhịp A` hold/hint turns so the answer isn't spoiled)*.
     3. **`[Bước tiếp theo]`:** Output `1` atomic `ask_question` `Open Oral` item aligned with session depth (`Overview`: move cleanly to the next distinct topic once resolved; `Deep Probing` on `"hiểu sâu"`/`"hỏi vặn"`: probe `1-2` deeper causal, boundary, or trade-off layers before moving on).
   - *Session Wrap-Up:* On `"dừng"` or round completion, summarize verified strengths vs. textbook/slide gaps, then offer `log-mistake` / `queue-add` persistence.

**Grading & Diagnostic Feedback (Written Essay & MCQ):** Grade every written essay answer on reasoning completeness, step-by-step derivations, and verified numeric/C outputs, and grade MCQ submissions against verified keys with per-item distractor explanations, then issue:

- *Diagnosis:* Accurate claims/items vs. gaps or flaws, tagged by error class (`Conceptual`, `Convention/Tie-Break`, `Arithmetic`, or `Omitted Justification`).
- *Verified Solution & Rubric / Key Breakdown:* Authoritative essay outline/trace tables or MCQ answer key with why distractors fail (stating both PTIT metric conventions when relevant).
- *Next Action:* Offer logging recurring errors via `log-mistake` to `mistake-log.md` and adding retrieval cards via `queue-add` to `study-queue.tsv` on learner confirmation.

#### 3.4. Opt-In Retention & Due-Card Review Workflow

When the learner asks for a study plan, flashcards, due cards, or mistake triage (or accepts a post-error retention prompt):
1. Check `os_toolkit.py discover` for existing `mistake-log.md` and `study-queue.tsv`.
2. If present, run `os_toolkit.py queue-due --file <study_queue_path>` to surface overdue retrieval items first.
3. Diagnose whether the learner's bottleneck is **conceptual recall** (use Feynman + Active Recall + TSV cards), **algorithm execution** (use Worked-Example -> Faded Guidance + Interleaving), or **written essay structure/speed** (use timed written mock prompts adapted from past papers + Mistake Log triage).

## 2. Five Evidence-Based Learning Methods for Operating Systems

| Method | Best OS Use Cases | Operational Protocol |
| --- | --- | --- |
| **1. Active Recall & Pre-Testing** | Definitions, states, system calls, theory prompts, MCQ drills | Ask the learner to write definitions, comparisons, and causal explanations from memory *before* checking slides for deep recall; use contrast prompts or verified MCQ drills when rapid boundary discrimination or self-testing is requested. |
| **2. Feynman Technique** | Abstract mechanisms (virtual memory, TLB, deadlock, monitors, dual-mode) | Decompose the real OS/hardware chain into plain cause-and-effect steps with inline term glosses (`Input -> State Transition -> Output`); forbid substituting a daily-life story for the core mechanism; allow at most a `<= 2`-sentence bridge strictly after Step 3 with `1-to-1` mapping and `Where this analogy breaks:` only when conditional rules hold; ask the learner to restate real mechanism behavior simply without jargon or metaphor-echoing, then pinpoint circular logic against slides/coursebook. |
| **3. Worked-Example -> Faded Guidance -> Practice** | CPU scheduling, page replacement, Banker's algorithm, disk scheduling | Show 1 fully worked example (`DIRECT`), then provide a partially solved problem leaving the last 2–3 transitions to the learner (`GUIDED`), then assign a fresh variation (`PRACTICE`). |
| **4. Spaced Repetition (`1 -> 3 -> 7 -> 14` days)** | High-yield facts, formulas, and past errors | Add concise cards via `os_toolkit.py queue-add` when requested; schedule reviews via `queue-review` (`pass` advances `1 -> 3 -> 7 -> 14`; `fail` resets to `1`); export 2-column `Question<TAB>Answer` files via `export-tsv` alongside review workbooks (`quiz_xlsx`) or optional TSV decks. |
| **5. Interleaving & Mistake Log** | Competing algorithms (`SRTF` vs. `RR`, `OPT` vs. `LRU` vs. `CLOCK`, `SCAN` vs. `C-LOOK`) | Mix algorithm families within one drill set so the learner practices *identifying which rule applies* rather than executing one formula mechanically; record repeated misses via `log-mistake` when requested/confirmed. |

## 3. Persistent Study Tracker and Quiz Export Protocol

Respect write safety across every session:

1. **Never Touch Course Sources:** Textbooks, lecture slides, past written exams (`past_exam` / `past_exam_image`), priority guides (`exam_priority`), existing `review/*.xlsx` / `references/*.html` assets, and exam PDFs are strictly read-only.
2. **First-Write Path Confirmation Gate:** When `discover` reports `mistake_log_path: null` or `study_queue_path: null` and a mistake or flashcard needs persistence, pause once to propose `<course_root>/docs/mistake-log.md` and `<course_root>/docs/study-queue.tsv` (or ask the learner for their preferred path). For newly generated `.csv` or `.xlsx` MCQ files, confirm the output path on first export (default: `<course_root>/exams/generated/<slug>.csv` or `.xlsx`), and for new offline interactive `.html` labs confirm `<course_root>/references/<slug>.html` (or `<course_root>/references/<slug>/index.html` if modular). Never create or overwrite files silently.
3. **Deterministic CLI Updates & Exports:** Once confirmed or discovered, invoke `scripts/os_toolkit.py` commands (`log-mistake`, `queue-add`, `queue-due`, `queue-review`, `export-tsv`, `export-quiz`) rather than manually computing due dates or editing TSV/CSV/XLSX structures by hand. Keep `export-quiz` without `--overwrite` unless replacement is explicitly authorized.
4. **Stateless Fallback:** When running in a chat UI without filesystem or terminal execution, emit the formatted Markdown Mistake Log row, 2-column `Question<TAB>Answer` TSV block, or `12`-column CSV quiz table directly in chat for manual copy-paste.

## 4. Visual Format Escalation Ladder & Active Simulation Gate

Never force `.html` generation when a lighter format clarifies the concept completely:

| Level | Visual Format | Use When | Dedicated Skill / Rule |
| --- | --- | --- | --- |
| `L1` | Compact Markdown table / ASCII layout | Small 3–6 step trace, register layout, bit masks | Native Markdown in chat |
| `L2` | Inline Mermaid (`<= 10` nodes) | Process/thread states, lock handoff, syscall flow | `markdown-mermaid-writing` |
| `L3` | Editable diagram or statistical chart | Multi-layer OS block/bus topology or data distribution plot | `drawio`, `matplotlib`, `scientific-visualization` |
| `L4` | Zero-CDN interactive `.html` visualizer | Learner needs clickable `Concept / Flow Explorer` or `Mechanism Stepper` (add `Predict` check ONLY when requested) | `knowledge-visualizer` |

### Mandatory Visualizer Rules (`L4`)

1. **Discover & Reuse First:** Run `os_toolkit.py discover` first to check existing `interactive_visualizer` labs in `references/` before writing a new file.
2. **Truth-First Execution:** Lock canonical state transitions (`cpu`, `page`, `paging`, `banker`, `disk`, or Python C/FAT16 check) via `os_toolkit.py` before embedding JavaScript simulation logic.
3. **Preserve `GUIDED` / `PRACTICE` Non-Spoiling:** When the learner is solving an unsubmitted `GUIDED` exercise or `PRACTICE` assessment item, never emit a pre-filled `.html` simulator showing that specific problem's trace until after submission (or restrict the visualizer to a general textbook/slide diagram rather than pre-solving the active graded problem).
4. **Verify & Handover:** Validate every created/updated `.html` visualizer using `knowledge-visualizer/scripts/validate_visualizer.py` (`exit code 0`), check interactive states in headless Chromium when available, and return only the clickable file path, pass summary, and verified `os_toolkit.py` metrics if numerical steps were modeled (never dump raw HTML or unrequested quiz prompts in chat).
