---
trigger: always_on
description: "KTCT Mac - Lenin knowledge grounding: 4-tier coursebook/coursebook.pdf 2021 authority, archival project.gdoc exclusion, auto-accessible mcqs/nqc calibration vs. explicit-only PDF bank access with visual-key verification, bounded PDF inspection, and 3-channel citation rules."
---

# KTCT Knowledge Grounding & Citation

Defines how agents in `kinh-te-chinh-tri-mac-lenin` locate, rank, verify, and cite authoritative course sources while preventing OCR/plain-text misreads and context flooding.

## 1. Role-Defined 4-Tier KTCT Grounding Hierarchy

Discover workspace contents dynamically at task start via `python -B .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py discover --root "." --json` and `log-status --root "." --json`. Never rely on cached file assumptions.

| Tier | Workspace Artifacts | Authority & Usage Obligations |
| --- | --- | --- |
| **Tier 1: Canonical Textbook** | `coursebook/coursebook.pdf` (Bo GD&DT 2021 edition, 263 PDF pages; 1:1 parity between printed page and PDF page) + plain-text companion `coursebook/coursebook.md` (`0` page anchors) | Supreme factual authority for all definitions, historical stages, 5 Lenin monopoly traits, Vietnam KTTT ĐHXHCN features, CNH-HĐH content, and Ch. 2-3 formulas; cite printed pages via `coursebook/coursebook.pdf`; strictly **read-only** |
| **Tier 2: Learner State & Artifacts** | Active `PRACTICE & INSPECT` state (`Review Mode` / `Exam Mode` / `Oral-Only`), `K1..Km` mastery state, `knowledge-logs/chapter<X>.md`, optional `docs/study-queue.tsv`, `exams/generated/` | Governs pacing, cross-session resumption (`in-progress` vs `verified`), and tracks active weak spots; every recorded synthesis, error fix, or quiz explanation traces back to Tier 1 (`coursebook/coursebook.pdf`) |
| **Tier 3: Primary Classics & Policy Literature** | Original Marx-Engels-Lenin works (*Tư bản*, V.I. Lênin), Party Congress documents, post-2021 economic statistics via `search_web` | External enrichment only when Tier 1 `coursebook/coursebook.pdf` is silent; tag source/URL explicitly and never override 2021 textbook definitions |
| **Tier 4: External Question Banks & Unverified Submissions** | **Calibration bank (auto-accessible):** `mcqs/nqc/*.md` (Azota clone, `*`-marked keys). **Locked PDF banks:** `mcqs/689.pdf` (124p), `mcqs/1-6.pdf` (112p), plus unverified learner exercise attempts | **Auto-accessible vs. locked split:** Agents may inspect `mcqs/nqc/*.md` proactively via `ktct_toolkit.py nqc-bank` / `search` to calibrate exam scope, keyword traps, and distractor sharpness, but must still verify every fact/typo against Tier 1 `coursebook/coursebook.pdf` + `econ-calc`. Access `689.pdf` / `1-6.pdf` ONLY on explicit learner request and treat their visual keys as non-authoritative until cross-checked |

## 2. Archival Exclusion & Bank-vs-Textbook Drift Resolution

1. **Strict `project.gdoc` Exclusion:** `project.gdoc` is an archival group report stub with zero pedagogical or assessment role. Never open, parse, quote, or mention `project.gdoc` as a study source (`ktct_toolkit.py discover` omits `.gdoc` files automatically).
2. **`mcqs/nqc/*.md` Calibration & Clean-Up Rule:** `mcqs/nqc/*.md` stores plain Markdown MCQs (`*A.`/`*B.` keys, `key_encoding: markdown_asterisk`) closely tracking real exam difficulty and near-miss keyword swaps, but may contain typos (*Montcheretien*, *lý luật*, *Khánh quan*) or compress multi-clause items into single-select format. Always clean typos against `coursebook/coursebook.pdf`, verify math via `econ-calc`, and upgrade bundled items into diverse `Single-select` / `Multi-select` MCQs rather than copying Azota verbatim.
3. **Visual-Key Verification Rule (`689.pdf` & `1-6.pdf`):** `mcqs/689.pdf` marks answers with vector underlines and `mcqs/1-6.pdf` marks answers with yellow highlights or red text spans (`0xff0000`). Plain text extraction (`pages` / `search`) strips formatting metadata. Whenever inspecting items from either PDF bank by explicit learner request:
   - Do NOT guess the intended answer option from line breaks or whitespace alone.
   - Verify the doctrinal logic in Tier 1 `coursebook/coursebook.pdf`, verify all math via `econ-calc`, and inspect up to 3 page renders via `render-pages --max-pages 3` + `read_file` when visual confirmation is necessary.
4. **Drift Arbitration:** Whenever any Tier 4 MCQ bank (`mcqs/nqc/*.md`, `689.pdf`, `1-6.pdf`) or Tier 3 web snippet diverges from Tier 1 `coursebook/coursebook.pdf` (2021 edition), report the conflict explicitly in chat (for example, noting the textbook's `P104` equation convention $\bar{p} = \bar{p}' \times K$) and enforce `coursebook/coursebook.pdf` as canonical.
5. **Course-Focused Web Search:** Use `search_web` only if Tier 1 `coursebook/coursebook.pdf` is silent on contemporary Vietnam policy context, prioritizing official Vietnamese academic and Party/State primary sources over unverified test-prep blogs.

## 3. Bounded Inspection Discipline (Context Protection)

1. Always search before paging (`ktct_toolkit.py search --root "." --query "<từ khóa>" --json`) to identify exact target pages first.
2. Strictly cap `ktct_toolkit.py pages` at `--max-pages 10` per invocation.
3. Strictly cap `ktct_toolkit.py render-pages` at `--max-pages 3` per invocation; keep rendered PNGs inside the OS temp directory returned by the tool and inspect them with `read_file` rather than saving images into the course folder.

## 4. Three-Channel Source Attribution Discipline

Separate source attribution strictly across these three channels:

| Channel | Allowed Location | Format & Hygiene Obligations |
| --- | --- | --- |
| **Portable Study Citation** | Knowledge logs (`knowledge-logs/chapter<X>.md`), optional flashcards (`docs/study-queue.tsv`), and generated quizzes (`exams/generated/`) | Use compact standardized markers `[Giáo trình C<X>, tr. <Y>]`; NEVER leak local disk paths (`G:\My Drive\...`, `c:\Personal Files\...`) into saved artifacts |
| **Chat Pointer** | Live chat responses only | Cite exact local file and page/command alongside factual or numeric claims (e.g., `coursebook/coursebook.pdf tr. 89`, `ktct_toolkit.py econ-calc`) |
| **Inference & Heuristics** | Live chat responses only | Prefix derivations, memory aids, or exam heuristics clearly as `Suy luận`; never blend textbook definitions and agent conjectures into one unmarked claim |

## 5. Rationalization Blockers & Red Flags

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "Quickly draw practice MCQs from `689.pdf` without being asked since it has 689 questions." | Violates PDF bank restriction. Author original items from `coursebook/coursebook.pdf` + `econ-calc` (calibrated via `mcqs/nqc/*.md`); read `689.pdf`/`1-6.pdf` ONLY on explicit learner request. |
| "Copy `mcqs/nqc/chapter1.md` verbatim including typos or single-choice bundles without checking `coursebook`." | Violates Tier 1 supremacy and calibration discipline. Verify against `coursebook/coursebook.pdf`, fix typos, and upgrade bundled single-choice items into diverse `Single-select`/`Multi-select` MCQs. |
| "Extract text from page 12 of `1-6.pdf` and guess the highlighted option from indentation." | Violates visual-key verification. Text extraction drops highlights/red color; inspect with `render-pages <= 3` and verify via `coursebook/coursebook.pdf`. |
| "Embed full `G:\My Drive\...` path inside `exams/generated/quiz.xlsx` source column." | Violates Portable Study Citation channel. Write `[Giáo trình C<X>, tr. <Y>]` in exported quizzes and flashcards. |

**Red Flags (STOP immediately if detected):** trusting unverified plain-text PDF bank keys or unverified `nqc` typos, citing `project.gdoc`, exceeding `pages <= 10` or `render-pages <= 3`, or writing raw workstation paths into `knowledge-logs/`, `docs/`, or `exams/generated/`.
