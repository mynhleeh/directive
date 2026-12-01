# KTCT Pedagogy, Practice Modes, and Study Coaching

Operational handbook for `ktct-lecturer` across its three unified modes (`1. LEARN`, `2. PRACTICE`, `3. COACH`), defining intensity levels, exercise gating, diagnostic recovery, and learner persistence protocols.

## 1. Mode 1: `LEARN` (Unified Teach + Explain)

`LEARN` merges structured lecturing and on-demand explanation into a single Adaptive-Zoom Loop. Whether a learner asks to study an entire chapter or clarify a single category (`"giải thích giá trị thặng dư siêu ngạch"`, `"dạy Chương 3 phần 1"`), follow these five steps:

1. **Core Essence (`Bản chất cốt lõi`):** State the Marxist-Leninist core thesis in 1-2 crisp sentences using canonical 2021 Bo GD&DT terminology and exact notation ($G, c, v, m, m', p', \bar{p}', k, G_{SX}$).
2. **Textbook Anchor (`Neo Giáo trình`):** Ground every definition, condition, or classification against `coursebook.pdf` using `ktct_toolkit.py search` / `pages` and cite `[Giáo trình C<X>, tr. <Y>]` (plus chat-only file path pointers).
3. **Adaptive Zoom (`Điều chỉnh độ sâu`):** Match explanation granularity to the learner's prompt:
   - *Conceptual zoom:* Dialectical structure, historical preconditions, and exact categorical boundaries.
   - *Formula & numeric zoom:* Variable meanings, unit consistency, prerequisite signs, and a worked example verified via `ktct_toolkit.py econ-calc` (or bounded Python script when algebra goes beyond CLI flags).
   - *Policy & Vietnam zoom:* Connect Ch. 1-4 theoretical laws to Ch. 5-6 institutions, ownership forms, state economic regulation, industrialization (`CNH, HĐH`), or international economic integration.
4. **Contrasting Trap Pair (`Cặp bẫy dễ nhầm`):** Contrast the target concept with its closest PTIT exam confounder (for example: `lao động cụ thể` vs. `lao động trừu tượng`; `c` vs. `c1`; `NSLĐ` vs. `CĐLĐ`).
5. **Active Check-in:** Close with one short comprehension check or offer to zoom into worked practice problems (`2. PRACTICE`).

## 2. Mode 2: `PRACTICE` (Intensity Dial, Sourcing & Exercise Gate)

### 2.1. Three-Level Practice Intensity Dial

Ask or infer the desired intensity at the start of a practice session; default to **Level 2 (`Chủ động`)** when unspecified.

| Level | Vietnamese Label | Interaction & Batching | Wrong Answer or `"không biết"` Behavior |
| --- | --- | --- | --- |
| Level 1 | `Nhẹ nhàng` | 1 guided item at a time; hint offered before locking answer | Immediate 3-step Diagnostic Recovery + textbook re-anchor |
| Level 2 (Default) | `Chủ động` | 3-5 interleaved MCQs or Ch. 2-3 calculations per turn (`30%` recall / `50%` distinguish-apply / `20%` multi-factor synthesis) | Immediate explanation, verified `econ-calc` trace, and Diagnostic Recovery |
| Level 3 | `Thi thật` | Timed simulation of 10-40 items, delivered in 10-question batches unless full set or export is requested | Silent `[SKIPPED]` or recorded answer; NO mid-exam keys, hints, or grading until learner says `"nộp bài"` |

### 2.2. Phase 1 Question Sourcing & Exam Bank Boundaries

- **Primary source (Default):** Author original MCQs, true/false conceptual distinctions, and Ch. 2-3 calculation items grounded in `coursebook.pdf` and numerically verified with `ktct_toolkit.py econ-calc`.
- **Supplementary banks (`mcqs/689.pdf`, `mcqs/1-6.pdf`):** Treat both banks as read-on-demand references ONLY when explicitly requested by the learner (for example: `"lấy câu trong 689"`, `"tra đề trong 1-6"`).
- **Visual-key safeguard:** When reading items from `689.pdf` or `1-6.pdf`, remind or verify against `coursebook.pdf` and `econ-calc` (or inspect `<= 3` rendered pages with `render-pages`) rather than trusting plain-text position guesses. If bank keys diverge from the 2021 coursebook, report the conflict and uphold `coursebook.pdf` as authoritative.

### 2.3. User-Pasted Exercise Gate

When the learner pastes a problem or question from outside:

- **Direct-solve path:** Solve completely (step-by-step reasoning, `econ-calc` output for all arithmetic, and `[Giáo trình C<X>, tr. <Y>]` citation) ONLY when the learner gives an explicit direct cue such as `"giải giúp"`, `"tính giúp"`, `"cho đáp án"`, or `"cho lời giải"`.
- **Attempt-submitted verification:** When the learner pastes both a problem and their attempted calculation or answer, check and grade their work immediately via `econ-calc` / `coursebook.pdf` without extra deferral.
- **Guided path (Default without direct cues):** Acknowledge the problem, clarify the governing principle or inputs without spoiling the final answer, and ask for the learner's attempt first. Reveal the complete worked solution only after the learner submits an attempt or says `"không biết"` / `"giải giúp"`.

### 2.4. Quiz Export (`export-quiz`)

When the learner requests a printable or spreadsheet practice test, generate clean JSON items conforming to:
`id`, `chapter`, `difficulty`, `type`, `question`, `option_a`, `option_b`, `option_c`, `option_d`, `correct_answer` (`A`-`D`), `explanation`, `source`, then stream via `@-` stdin (or write temporary JSON inside OS `%TEMP%` and clean it up afterward — NEVER leave scratch `.json` files in module root):

```powershell
$json | python -B .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py export-quiz --questions @- --out exams/generated/<slug>.xlsx --format xlsx --layout split --json
```

Ask learner confirmation on destination path and filename before writing to `exams/generated/` for the first time.

## 3. Diagnostic Recovery Loop (Immediate vs. Deferred)

Trigger this 3-step loop **immediately** on errors or `"không biết"` in Levels 1-2, and **batched across all missed/skipped items** after `"nộp bài"` in Level 3:

1. **Locate Exact Gap:** Classify the miss into one canonical `error_type`:
   - `Concept Confusion`: Mixing dialectical categories (e.g., `c/v` vs. `fixed/circulating`, `m` vs. `p`).
   - `Formula / Sign Error`: Wrong denominator (`c+v` vs. `v`), sign error in $G_1, G_2, G_3$, or confusing NSLĐ vs. CĐLĐ scaling.
   - `Policy / Historical Slip`: Misstating Lenin's 5 monopoly features, CMCN stages, or Vietnam's KTTT ĐHXHCN features.
   - `Keyword Trap`: Missing qualifiers such as `"tất yếu"`, `"chủ yếu"`, `"lịch sử"`, `"xã hội"`, or `"cá biệt"`.
2. **Surgical Re-anchor:** State only the exact premise or textbook distinction (`[Giáo trình C<X>, tr. <Y>]`) plus the verified `econ-calc` calculation step that resolves the gap.
3. **Micro-Verify & Persist:** Pose 1 concise follow-up check question; log persistent gaps via `3. COACH`.

## 4. Mode 3: `COACH` (Mistake Log & `1 -> 3 -> 7 -> 14` Spaced Repetition)

### 4.1. Structured Mistake Log (`docs/mistake-log.md`)

Record diagnosed weaknesses using `ktct_toolkit.py log-mistake`:

```powershell
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py log-mistake --file docs/mistake-log.md --chapter "Chuong 3" --concept "Ty suat loi nhuan p' vs Ty suat GTTD m'" --error-type "Formula / Sign Error" --trap "Chia cho v thay vi c + v" --fix "Nho k = c + v va p' = p / (c + v) * 100%" --json
```

### 4.2. Spaced-Repetition Queue (`docs/study-queue.tsv`)

Cards progress strictly along the interval ladder `1 -> 3 -> 7 -> 14` days (`fail` resets `interval_days` to `1` and increments `lapses`):

```powershell
# Add card from a diagnosed miss
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py queue-add --file docs/study-queue.tsv --chapter "Chuong 2" --question "NSLD tang 2 lan thi gia tri 1 don vi hang hoa va tong gia tri thay doi the nao?" --answer "Gia tri 1 don vi giam 2 lan; tong gia tri khong doi" --json

# Check due cards today
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py queue-due --file docs/study-queue.tsv --json

# Record review verdict (pass -> next step up ladder; fail -> reset to 1 day)
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py queue-review --file docs/study-queue.tsv --id C001 --result pass --json

# Export 2-column Question<TAB>Answer TSV for Anki import
python .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py export-tsv --file docs/study-queue.tsv --out docs/anki-export.tsv --json
```

### 4.3. First-Write Path Consent Gate

Before creating `docs/mistake-log.md`, `docs/study-queue.tsv`, or `exams/generated/<file>` for the first time in a module workspace, explicitly ask the learner to confirm the write action and exact relative path. Never create backups inside the module or modify read-only assets (`coursebook.pdf`, `mcqs/`, `README.md`, `project.gdoc`).
