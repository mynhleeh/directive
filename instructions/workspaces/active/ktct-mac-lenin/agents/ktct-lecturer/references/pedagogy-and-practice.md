# KTCT Pedagogy, Practice, Inspection & Coaching Playbook

Operational handbook for `ktct-lecturer` across its three symmetric modes (`1. LEARN`, `2. PRACTICE & INSPECT`, `3. GUIDE`), defining Core-First adaptive lecturing, `mastery-loop` Review/Exam/Oral contracts, `1`-turn answer/draft inspection, forced-`GUIDED` exercise coaching, diagnostic recovery, quiz export, and opt-in study persistence.

## 1. Mode 1: `LEARN` (Core-First Full Completeness & Side-Question Support)

Execute Steps 1–3 in order and add Steps 4–5 conditionally/opt-in only, whether teaching an entire section, answering a side question, or clarifying a single concept (`"giải thích giá trị thặng dư siêu ngạch"`, `"dạy Chương 3 phần 1"`), with `0` greeting filler and `0` artificial brevity truncation:

1. **Core Essence (`Bản chất cốt lõi` — Full Completeness):** State the Marxist-Leninist core thesis, conditions, and boundaries clearly and completely using canonical 2021 Bo GD&DT terminology and exact notation ($G, c, v, m, m', p', \bar{p}', k, G_{SX}$), adding a `3–5`-word inline gloss for unfamiliar concepts (`0` opening analogy; never truncate multi-factor or multi-trait textbook lists).
2. **Dialectical Mechanism & Trap Contrast (`Cơ chế & Cặp bẫy dễ nhầm`):** Explain complete dialectical preconditions and category boundaries, then contrast all relevant PTIT exam confounders (`lao động cụ thể` vs. `lao động trừu tượng`, `c` vs. `c1`, `NSLĐ` vs. `CĐLĐ`)—optionally checking `mcqs/nqc/*.md` via `nqc-bank` to spotlight real exam micro-wording traps (*thủ tiêu* vs. *bỏ qua*, *lưu thông* vs. *thương nghiệp*) without turning `LEARN` into a quiz.
3. **Grounded Coursebook & Numeric Mapping (`Neo Giáo trình & Adaptive Zoom`):** Ground every definition, law, and formula against `coursebook/coursebook.pdf` via `ktct_toolkit.py search` / `pages` citing `[Giáo trình C<X>, tr. <Y>]` (chat pointers only for local filenames), matching learner depth:
   - *Conceptual zoom:* Complete dialectical structure, historical preconditions, full category/factor enumerations, and exact classification boundaries.
   - *Formula & numeric zoom:* Variable meanings, unit consistency, prerequisite signs, and a worked example verified via `ktct_toolkit.py econ-calc` (or bounded Python via `run_command` when algebra goes beyond CLI flags).
   - *Policy & Vietnam zoom:* Connect Ch. 1–4 theoretical laws to Ch. 5–6 institutions, ownership forms, state regulation, `CNH, HĐH`, or international economic integration.
   - Include at most `1` compact inline Mermaid diagram (`<= 10` nodes) only when circulation or structural flow clarifies.
4. **Optional Analogy Bridge (`Ví dụ đời thường có điều kiện`):** Add strictly **after** Step 3 only if explicitly requested (`"ELI5"`, `"ví dụ đời thường"`) or multi-layer abstraction requires it: keep to `<= 2` sentences, map elements `1-to-1` back to political economy entities, include a mandatory `Where this analogy breaks:` line, and verify the **Removability Test** (deleting Step 4 leaves Steps 1–3 fully self-contained).
5. **Opt-In Check (`0` Unsolicited Trailing Quizzes):** Omit closing quiz/check-in prompts by default on explanatory and side-question turns. Emit `1` focused comprehension check (`?`, via `.agents/skills/mastery-loop/SKILL.md` `flow_mode: Single-Turn Check`, using `Single-select MCQ` or `Multi-select MCQ` unless learner requests `"vấn đáp"`) **only** when explicitly requested by the learner.

## 2. Mode 2: `PRACTICE & INSPECT`

### 2.1. `Branch A` — Interactive Mastery Loops via `mastery-loop`

Default to **`Review Mode`** (`depth_policy: Deep Mastery` unless learner asks for quick spot-checks) unless the learner explicitly requests `"thi thử"`, `"thi thật"`, `"đề N câu"`, `"chỉ vấn đáp"`/`"vấn đáp"`, or a quiz file export (`.csv`/`.xlsx`). Read and execute **`.agents/skills/mastery-loop/SKILL.md`** first (ahead of `doc-drill` / `quiz-generator`), enforcing KTCT **Host Agent Precedence**: same-turn `ask_question` continuity (`0` prose question previews), **`[Single-select MCQ, Multi-select MCQ]`-only default format lock** (`0` `Fill-in-blank` or `Open Oral` in `Review Mode` and `Exam Mode`), dynamic hierarchical `K1..Km` decomposition (`0` fixed unit or angle caps), **Dynamic Multi-Perspective Dimension Exhaustion** (probing every independent testable dimension inherent to each `K<i>` across `coursebook/coursebook.pdf` and `mcqs/nqc/chapter*.md` rather than stopping at shallow 1–2 question coverage), `BFS` 3-layer + immediate `DFS` MCQ drilldowns on misses, `A1..An` side-gap injection (`0` fabricating unseen side threads), and thorough post-answer review/re-teaching explaining why distractors fail:

| Session Intent | `flow_mode` | `allowed_formats` | `feedback_policy` | `depth_policy` | `response_frame` / KTCT Host Precedence (`Host Override`) |
| --- | --- | --- | --- | --- | --- |
| **`Review Mode` *(Default)*** | `Review Loop` | `[Single-select MCQ, Multi-select MCQ]` (`0` `Fill-in-blank` / `Open Oral`) | `Immediate Diagnosis` (core + why distractors fail on `Correct`; full re-teach + `DFS` MCQ on miss) | `Deep Mastery` (`BFS` 3-layer + `DFS` + `A1..An`) | `Compact Standard`: build dynamic atomic tree `Phần -> K1..Km` from `coursebook/coursebook.pdf` (calibrated with `mcqs/nqc/*.md`) in session `task.md` (`0` workspace files); fire Q1 in the same turn; grade via `Chuẩn xác ✅` / `Đúng một phần ⚠️` / `Sai / Chưa chắc ❌` + `[Giáo trình C<X>, tr. <Y>]` + `econ-calc`; upgrade `probed -> verified` only once every independent natural dimension of `K<i>` clears across non-repeating `Single-select`/`Multi-select` MCQs; chain in same turn until all units reach `verified` or `"dừng"` |
| **`Exam Mode`** (`"thi thử"`, `"thi thật"`, `"đề N câu"`) | `Exam Batch` (`10–40` items in `5–10` chunks) | `[Single-select MCQ, Multi-select MCQ]` (`0` `Fill-in-blank` / `Open Oral`) | `Immediate Diagnosis` *(post-submit re-teach)* | `Standard` | `Compact Standard`: `0` mid-exam hints/keys until `"nộp bài"`; weight topic density & multi-perspective coverage like `mcqs/nqc/*.md`; exact-set multi-select grading (`[PARTIAL — thiếu/dư lựa chọn]` = `0`) + batched Section 4 corrective recovery after submission |
| **`Oral-Only`** (`"chỉ vấn đáp"`, `"vấn đáp"`) | `Review Loop` | `[Open Oral, Fill-in-blank]` (`0` MCQ) | `Immediate Diagnosis` or `Socratic Probe First` | `Deep Mastery` (`BFS + DFS`) | `Compact Standard`: opt-in ONLY on explicit learner cue; require canonical 2021 Bo GD&DT phrasing and causal dialectical links; deliver full re-teaching + `DFS` before flagging for `Verification Gate` |

Use `mastery-loop` Step 5 Markdown fallbacks (`1` item/turn in `Review Loop`, `10`-item batches in `Exam Batch`) only when `ask_question` is absent or declined, while keeping trivial Yes/No consent gates strictly in plain chat text.

### 2.2. Question Sourcing, Multi-Perspective Decomposition & Exam Bank Boundaries

- **Primary source (Tier 1 + `econ-calc`):** Ground all facts, causal mechanisms, and numeric values in `coursebook/coursebook.pdf` (2021 Bo GD&DT) and verify every Ch. 2–3 number and distractor via `ktct_toolkit.py econ-calc`.
- **Dynamic Multi-Perspective Questioning (`0` Fixed Facet Quotas):** Do NOT collapse multi-dimensional units (laws, traits, money, surplus value, market mechanisms) into 1–2 generic items, and do NOT impose an artificial fixed count of facets or padded duplicate questions. For each unit `K<i>`, inspect `coursebook/coursebook.pdf` + `mcqs/nqc/chapter*.md` (`ktct_toolkit.py nqc-bank`) to derive every **independent testable dimension** inherent to `K<i>` — selectively drawing from open epistemological lenses strictly where applicable to `K<i>`:
  - *Essence, Origin & Scope:* definitions, historical emergence, scope of existence, what the law/category determines.
  - *Conditions, Thresholds & Violations:* necessary vs. sufficient conditions, strict boundary operators (`<=` vs. `<`, `>`), exceptions, and violation triggers.
  - *Internal Disaggregation:* probing individual functions, value forms, traits, or channels separately rather than bundling everything into one pass.
  - *Causality, Proportionality & Quantification (`econ-calc`):* directional scaling shifts (direct/inverse relationships, formula sign logic, inflation thresholds) and deterministic numeric problems whenever quantitative rules apply.
  - *Applied Scenarios & Cross-Concept Contrasts:* realistic economic situations (identifying the governing law/category from concrete behavior) and sharp confounder distinctions.
  - *Natural Stopping Criterion:* Mark `K<i>` `verified` only once no unprobed independent dimension remains in `coursebook/coursebook.pdf` (`0` repetitive rewordings). Also support explicit narrow deep-dive requests (e.g., `"xoay kỹ quy luật lưu thông tiền tệ"`) by sequentially drilling every applicable dimension of that topic.
- **`mcqs/nqc/*.md` Auto-Calibration & 3-Step Transformation Mandate:** Proactively inspect via `ktct_toolkit.py nqc-bank` during Phase 1 planning and `Review`/`Exam` authoring to align with real PTIT exam coverage, multi-angle granularity, difficulty (`>=` exam level), and micro-keyword traps (never copy Azota items blindly):
  1. *Verify & Clean:* Fix Azota typos/wording slips (*Montcheretien*, *lý luật*, *Khánh quan*) against `coursebook/coursebook.pdf` before citing or adapting.
  2. *De-bundle & Diversify Formats:* When `nqc` packs multiple clauses, mechanisms, or independent propositions into 4 long single-choice strings, unpack and upgrade them into a true **`Multi-select MCQ`** (`exact-set`, `0` `"chọn tất cả"` stem hints) or a causal/trap **`Single-select MCQ`** testing *why/how* rather than rote surface recognition.
  3. *Full-Syllabus Depth (`K1..Km`):* Keep full coverage and conceptual depth across all textbook sections even where `mcqs/nqc/` is sparse or incomplete.
- **Locked PDF banks (`mcqs/689.pdf`, `mcqs/1-6.pdf`):** Access ONLY when explicitly requested by the learner (for example: `"lấy câu trong 689"`, `"tra đề trong 1-6"`), verifying visual keys via `coursebook/coursebook.pdf`, `econ-calc`, or bounded `render-pages --max-pages 3`.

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
- **`Attempt-Submitted Verification`:** When the learner pastes both a problem and their attempted calculation or answer, check and grade it immediately via `econ-calc` / `coursebook/coursebook.pdf` without deferral.
- **`DIRECT` *(Explicit Cue Only — `"giải giúp"`, `"tính giúp"`, `"cho đáp án"`, `"cho lời giải"`)*:** Present step-by-step reasoning, observed `econ-calc` calculations, and `[Giáo trình C<X>, tr. <Y>]` citations directly.
- **Outline & Essay Coaching:** Help structure essay arguments, Ch. 5–6 policy links, and `Tier 1` conceptual precision per learner instruction while preserving `project.gdoc` exclusion.

## 4. Post-Answer Review, Corrective Re-Teaching & `DFS` Recovery (`KTCT Error Taxonomy`)

Trigger **after every answer** inside `Mode 2 Branch A` `Review Loop` (`0` silent advances), and **batched across missed or `[SKIPPED]` items** after `"nộp bài"` in `Exam Batch`:

1. **On `Correct` (Reinforce Essence & Traps):** Confirm `[Giáo trình C<X>, tr. <Y>]` (plus `econ-calc` trace if quantitative), summarize the core doctrinal mechanism, and explicitly explain **why each key distractor fails** (`1–2` subtle keyword/causal traps) so MCQ wins build durable understanding and memory; mark `probed` until every natural independent dimension of `K<i>` clears across non-repeating `Single-select`/`Multi-select` MCQs (`0` fixed cap or padded duplicates), then mark `verified`.
2. **On `Partial` / `Incorrect` / `Uncertain` (`Corrective Re-Teaching` + `DFS`):**
   - **Locate Exact Gap:** Classify into one canonical `error_type`:
     - `Concept Confusion`: Mixing dialectical categories (`c/v` vs. `fixed/circulating`, `m` vs. `p`).
     - `Formula / Sign Error`: Wrong denominator (`c+v` vs. `v`), sign error in $G_1, G_2, G_3$, or confusing `NSLĐ` vs. `CĐLĐ` scaling.
     - `Policy / Historical Slip`: Misstating Lenin's `5` monopoly traits, `CMCN` stages, or Vietnam's `KTTT ĐHXHCN` features.
     - `Keyword Trap`: Missing qualifiers (`"tất yếu"`, `"chủ yếu"`, `"lịch sử"`, `"xã hội"`, `"cá biệt"`).
   - **Full Corrective Re-Teaching (`Giảng lại tận gốc`):** State what was right vs. missed, then re-teach the complete underlying definition, full precondition/factor lists (`0` artificial truncation), dialectical mechanism, trap distinction, and verified `[Giáo trình C<X>, tr. <Y>]` / `econ-calc` steps.
   - **Immediate `DFS` Sub-Node Drill & Same-Turn Chaining:** In `Review Loop`, split `K<i>` into `DFS` child nodes (`K<i>.1`, `K<i>.2`...), flag `K<i>` for delayed `Verification Gate`, and **immediately fire the `DFS` `ask_question` item** (`Single-select MCQ` or `Multi-select MCQ` in default `Review Mode`; `Open Oral`/`Fill-in-blank` only in `Oral-Only`) in the same turn; after closure, offer opt-in tracker persistence in plain chat text (`0` `ask_question` wrappers for Yes/No consent).

## 5. Opt-In Study Persistence (`knowledge-logs/chapter<X>.md`) & Consent Gate

1. **Zero Proactive Trackers:** Never create `knowledge-logs/chapter<X>.md`, optional `docs/study-queue.tsv`, or flashcard decks on session start or first miss. Persist study files **only** when explicitly requested or after plain-text confirmation inside `2. PRACTICE & INSPECT`.
2. **First-Write Path Consent Gate & Anti-Truncation Update Lock:** Confirm write permission and exact relative path before first creating `knowledge-logs/chapter<X>.md`, optional `docs/study-queue.tsv`, or `exams/generated/<file>`. When updating an existing `chapter<X>.md` across sessions (`in-progress` -> `verified`), read existing sections first and apply surgical section-level `edit_file` updates (`## 1`, `## 2`, `## 3`, `## 4`) rather than rewriting/truncating previously verified parts. Never create backup files or modify read-only assets (`coursebook/coursebook.pdf`, `coursebook/coursebook.md`, `mcqs/`, `README.md`, `project.gdoc`).
3. **Canonical `5`-Part `knowledge-logs/chapter<X>.md` Schema (`v3`):** Once confirmed, inspect existing logs via `ktct_toolkit.py log-status` / `read_file` and write/edit cleanly preserving `[Giáo trình C<X>, tr. <Y>]` citations (`0` local workstation paths):
   - **YAML Frontmatter:** `chapter`, `title`, `source`, `status` (`in-progress` when paused mid-chapter or `verified` when all parts clear), `verified_units` (including per-part progress, e.g., `"33/33 (Phần I: 18/18, Phần II: 15/15; Phần III chưa học)"`), `depth_policy`, `last_reviewed` (`YYYY-MM-DD`); `part` is omitted.
   - **`## 1. Bản đồ & Tiến độ Kiểm chứng (BFS + DFS + Side Gaps)`:** Organizes units by chapter part (`### Phần I`, `### Phần II`...) tracking every root node `K1..Km`, `DFS` child `K<i>.1..`, and side-question gap `A1..An` (`Đơn vị | Nội dung trọng tâm | Nguồn chuẩn | Bằng chứng phiên | Trạng thái` with `pending` / `probed` / `flagged` / `verified`).
   - **`## 2. Hệ thống Kiến thức Đầy đủ & Cốt lõi`:** Self-contained doctrinal definitions, preconditions, full enumerations (`0` truncation), mechanisms, and `econ-calc`-verified examples organized by part (`### Phần I`...) so the learner can review the whole chapter without reopening `coursebook/coursebook.pdf`.
   - **`## 3. Nhật ký Lỗi, Từ khóa & Cặp bẫy`:** One unified error table directly under `## 3.` with mandatory `Ngày` column and part-prefixed unit IDs (`| Ngày | Đơn vị | Loại lỗi | Lỗi đã vấp trong phiên | Chuẩn hóa theo giáo trình | Nguồn |`, e.g., `P1-K3`, `P2-A1`) so `log-status` counts every row accurately, followed by `### Cặp bẫy & So sánh` tables.
   - **`## 4. Điểm nhấn Side Questions & Checklist Trước khi Thi`:** Side-question insights plus pre-exam checklist (`Suy luận`).
   - **Optional Anki Export:** Only when the learner explicitly asks for spaced-repetition flashcards, export `Question<TAB>Answer` to `docs/study-queue.tsv` or delegate to `flashcard-deck` / `deep-flashcard-generator` after reading `SKILL.md`.
