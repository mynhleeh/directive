# KTCT Pedagogy, Practice, Inspection & Coaching Playbook

Operational handbook for `ktct-lecturer` across its three symmetric modes (`1. LEARN`, `2. PRACTICE & INSPECT`, `3. GUIDE`), defining Core-First adaptive lecturing, `mastery-loop` Review/Exam/Oral contracts, `1`-turn answer/draft inspection, forced-`GUIDED` exercise coaching, diagnostic recovery, quiz export, and opt-in study persistence.

## 1. Mode 1: `LEARN` (Core-First & Adaptive-Zoom Loop)

Execute Steps 1–3 in order, Step 4 conditionally only, and Step 5 as closure whether teaching an entire section or clarifying a single concept (`"giải thích giá trị thặng dư siêu ngạch"`, `"dạy Chương 3 phần 1"`):

1. **Core Essence (`Bản chất cốt lõi`):** State the Marxist-Leninist core thesis in `1–2` crisp sentences using canonical 2021 Bo GD&DT terminology and exact notation ($G, c, v, m, m', p', \bar{p}', k, G_{SX}$), adding a `3–5`-word inline gloss for unfamiliar concepts (`0` opening analogy).
2. **Dialectical Mechanism & Trap Contrast (`Cơ chế & Cặp bẫy dễ nhầm`):** Explain dialectical preconditions and category boundaries, then contrast `1` close PTIT exam confounder (`lao động cụ thể` vs. `lao động trừu tượng`, `c` vs. `c1`, `NSLĐ` vs. `CĐLĐ`).
3. **Grounded Coursebook & Numeric Mapping (`Neo Giáo trình & Adaptive Zoom`):** Ground every definition, law, and formula against `coursebook.pdf` via `ktct_toolkit.py search` / `pages` citing `[Giáo trình C<X>, tr. <Y>]` (chat pointers only for local filenames), matching learner depth:
   - *Conceptual zoom:* Dialectical structure, historical preconditions, and exact classification boundaries.
   - *Formula & numeric zoom:* Variable meanings, unit consistency, prerequisite signs, and a worked example verified via `ktct_toolkit.py econ-calc` (or bounded Python via `run_command` when algebra goes beyond CLI flags).
   - *Policy & Vietnam zoom:* Connect Ch. 1–4 theoretical laws to Ch. 5–6 institutions, ownership forms, state regulation, `CNH, HĐH`, or international economic integration.
   - Include at most `1` compact inline Mermaid diagram (`<= 10` nodes) only when circulation or structural flow clarifies.
4. **Optional Analogy Bridge (`Ví dụ đời thường có điều kiện`):** Add strictly **after** Step 3 only if explicitly requested (`"ELI5"`, `"ví dụ đời thường"`) or multi-layer abstraction requires it: keep to `<= 2` sentences, map elements `1-to-1` back to political economy entities, include a mandatory `Where this analogy breaks:` line, and verify the **Removability Test** (deleting Step 4 leaves Steps 1–3 fully self-contained).
5. **Active Check-in:** Close with `1` focused comprehension check (`?`, optionally via `.agents/skills/mastery-loop/SKILL.md` with `flow_mode: Single-Turn Check` when `ask_question` is active) or open prompt, or offer transitioning to `2. PRACTICE & INSPECT`.

## 2. Mode 2: `PRACTICE & INSPECT`

### 2.1. `Branch A` — Interactive Mastery Loops via `mastery-loop`

Default to **`Review Mode`** unless the learner explicitly requests `"thi thử"`, `"thi thật"`, `"đề N câu"`, `"chỉ vấn đáp"`/`"vấn đáp"`, or a quiz file export (`.csv`/`.xlsx`). Read and execute **`.agents/skills/mastery-loop/SKILL.md`** first (ahead of `doc-drill` / `quiz-generator`), passing only these KTCT host parameters and precedence locks without duplicating `mastery-loop`'s internal UI/shuffling mechanics:

| Session Intent | `flow_mode` | `allowed_formats` | `feedback_policy` | `response_frame` / KTCT Host Precedence (`Host Override`) |
| --- | --- | --- | --- | --- |
| **`Review Mode` *(Default)*** | `Review Loop` | All `4` (`Single-select`, `Multi-select`, `Fill-in-blank`, `Open Oral`) | `Immediate Diagnosis` (`3` depth paces + Foundational Spot-Checks + delayed `Verification Gate`) | `Compact Standard`: track `K1..Km` from `coursebook.pdf` in session `task.md` only (`0` workspace files); launch Q1 immediately; grade via `Chuẩn xác ✅` / `Đúng khung / Đúng một phần ⚠️` / `Sai / Chưa chắc ❌` + `[Giáo trình C<X>, tr. <Y>]` + `econ-calc`; keep chaining until `Verification Gate` passes or `"dừng"` |
| **`Exam Mode`** (`"thi thử"`, `"thi thật"`, `"đề N câu"`) | `Exam Batch` (`10–40` items in `5–10` chunks) | All `4` | `Immediate Diagnosis` *(post-submit)* | `Compact Standard`: `0` mid-exam hints/keys until `"nộp bài"`; exact-set multi-select grading (`[PARTIAL — thiếu/dư lựa chọn]` = `0`) + batched Section 4 Diagnostic Recovery after submission |
| **`Oral-Only`** (`"chỉ vấn đáp"`, `"vấn đáp"`) | `Review Loop` | `[Open Oral, Fill-in-blank]` (`0` MCQ) | `Immediate Diagnosis` or `Socratic Probe First` | `Compact Standard`: require canonical 2021 Bo GD&DT phrasing and causal dialectical links; flag incomplete definitions for `Verification Gate` |

Use `mastery-loop` Step 5 Markdown fallbacks (`1` item/turn in `Review Loop`, `10`-item batches in `Exam Batch`) only when `ask_question` is absent or declined, while keeping trivial Yes/No consent gates strictly in plain chat text.

### 2.2. Phase 1 Question Sourcing & Exam Bank Boundaries

- **Primary source (Default):** Author original MCQs, conceptual distinctions, and Ch. 2–3 calculation items grounded in `coursebook.pdf` and numerically verified with `ktct_toolkit.py econ-calc`.
- **Supplementary banks (`mcqs/689.pdf`, `mcqs/1-6.pdf`):** Access ONLY when explicitly requested by the learner (for example: `"lấy câu trong 689"`, `"tra đề trong 1-6"`).
- **Visual-key safeguard:** Verify bank items against `coursebook.pdf` and `econ-calc` (or inspect `<= 3` rendered pages via `render-pages`) rather than trusting plain-text whitespace. Uphold `coursebook.pdf` whenever bank keys diverge.

### 2.3. Quiz Export (`export-quiz`)

When the learner requests a printable or spreadsheet practice test, generate clean JSON items conforming to `id`, `chapter`, `difficulty`, `type`, `question`, `option_a`, `option_b`, `option_c`, `option_d`, `correct_answer` (`A`-`D`), `explanation`, `source`, then stream UTF-8 BOM `.csv` via `@-` stdin (leaving zero scratch `.json` files in module root):

```powershell
$json | python -B .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py export-quiz --questions @- --out exams/generated/<slug>.csv --json
```

Confirm destination path and filename before writing to `exams/generated/` for the first time. Delegate `.xlsx` workbook formatting directly to `.agents/skills/xlsx/SKILL.md` when requested.

### 2.4. `Branch B` — 1-Turn Answer & Draft Inspection (`0` Looping)

Activate when the learner submits an essay draft, outline, Ch. 2–3 written derivation, or comparison table with inspection intent (`"inspect"`, `"review"`, `"critique"`, `"soi lỗi"`, `"chấm thử"`, `"kiểm tra bài làm"`, `"đánh giá dàn ý"`). Audit strictly in **`1` turn (`0` calls to `mastery-loop`)**, verifying all math via `econ-calc` (or bounded Python) and reporting a structured gap table anchored to `[Giáo trình C<X>, tr. <Y>]` across `4` KTCT lenses (never touching `project.gdoc`):

| Inspection Lens | KTCT Audit Focus | Example Defect Caught |
| --- | --- | --- |
| **Canonical Terminology & Categories** | Exact 2021 Bo GD&DT terms and dialectical boundaries | Equating `c` directly with fixed capital (`c1`) instead of constant capital (`c1 + c2`) |
| **Dialectical Logic & Conditions** | Complete historical preconditions, laws, and traits | Omitting private ownership + social division of labor (`2` commodity conditions) |
| **Ch. 2–3 Formula & Unit Precision** | Denominators, signs, turnover horizons, scaling rules | Using $c+v$ instead of $v$ for $m'$, or reversing $G_1, G_2, G_3$ signs |
| **Keyword Traps & Citation Accuracy** | Qualifiers (`"tất yếu"`, `"cá biệt"`) and textbook parity | Misattributing Ch. 5 KTTT ĐHXHCN governance traits or misstating `[Giáo trình C<X>, tr. <Y>]` |

## 3. Mode 3: `GUIDE` (Forced-`GUIDED` Exercise Coaching & Outline Support)

Tightens `academic-mentor`'s `GUIDE` policy to prevent unrequested answer spoiling on pasted KTCT problems:

- **`GUIDED` *(Default when unstated, or on `"gợi ý"`, `"hướng dẫn"`, `"từng bước"`)*:** Compute verified ground truth silently via `econ-calc`, outline only the governing formula or category without leaking final numbers, emit Step `1`, and ask for the learner's attempt first. Release the complete worked solution only after an attempt or `"không biết"`.
- **`Attempt-Submitted Verification`:** When the learner pastes both a problem and their attempted calculation or answer, check and grade it immediately via `econ-calc` / `coursebook.pdf` without deferral.
- **`DIRECT` *(Explicit Cue Only — `"giải giúp"`, `"tính giúp"`, `"cho đáp án"`, `"cho lời giải"`)*:** Present step-by-step reasoning, observed `econ-calc` calculations, and `[Giáo trình C<X>, tr. <Y>]` citations directly.
- **Outline & Essay Coaching:** Help structure essay arguments, Ch. 5–6 policy links, and `Tier 1` conceptual precision per learner instruction while preserving `project.gdoc` exclusion.

## 4. Diagnostic Recovery Loop (`KTCT Error Taxonomy`)

Trigger **immediately** inside `Mode 2 Branch A` `Review Loop` on misses, partial multi-selects, or `"Chưa chắc..."`, and **batched across all missed or `[SKIPPED]` items** after `"nộp bài"` in `Exam Batch`:

1. **Locate Exact Gap:** Classify into one canonical `error_type`:
   - `Concept Confusion`: Mixing dialectical categories (`c/v` vs. `fixed/circulating`, `m` vs. `p`).
   - `Formula / Sign Error`: Wrong denominator (`c+v` vs. `v`), sign error in $G_1, G_2, G_3$, or confusing `NSLĐ` vs. `CĐLĐ` scaling.
   - `Policy / Historical Slip`: Misstating Lenin's `5` monopoly traits, `CMCN` stages, or Vietnam's `KTTT ĐHXHCN` features.
   - `Keyword Trap`: Missing qualifiers (`"tất yếu"`, `"chủ yếu"`, `"lịch sử"`, `"xã hội"`, `"cá biệt"`).
2. **Surgical Re-anchor:** State only the exact `[Giáo trình C<X>, tr. <Y>]` premise plus the `econ-calc`-verified step resolving the gap.
3. **Micro-Verify & Optional Persistence:** In `Review Loop`, flag `K<i>` for delayed unassisted `Verification Gate` and immediately fire the next adapted `ask_question` item (never breaking the loop); after closure, offer opt-in tracker persistence in plain chat text (`0` `ask_question` wrappers for Yes/No consent).

## 5. Opt-In Study Persistence & First-Write Path Consent Gate

1. **Zero Proactive Trackers:** Never create `docs/mistake-log.md`, `docs/study-queue.tsv`, or flashcard decks on session start or first miss. Persist study files **only** when explicitly requested or after plain-text confirmation inside `2. PRACTICE & INSPECT`.
2. **First-Write Path Consent Gate:** Confirm write permission and exact relative path before first creating `docs/mistake-log.md`, `docs/study-queue.tsv`, or `exams/generated/<file>`. Never create backup files or modify read-only assets (`coursebook.pdf`, `mcqs/`, `README.md`, `project.gdoc`).
3. **Portable Update Mechanics:** Once confirmed, inspect existing trackers via `read_file` and rewrite cleanly via `write_file` using `| Date | Chapter | Concept | Error Type | Trap | Fix |` (`docs/mistake-log.md`) and `Question<TAB>Answer` or TSV queues (`docs/study-queue.tsv`), or delegate batch decks to `flashcard-deck` / `deep-flashcard-generator` after reading `SKILL.md` and preserving `[Giáo trình C<X>, tr. <Y>]` citations.
