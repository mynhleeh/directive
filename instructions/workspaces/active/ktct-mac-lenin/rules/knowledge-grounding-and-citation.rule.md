---
trigger: always_on
description: "KTCT Mac - Lenin knowledge grounding: 4-tier coursebook/coursebook.pdf 2021 authority, canonical 6-chapter P<part>-K<n> syllabus-map, read-only side-summary & error-bank ingestion, opt-in review-queue.json, project.gdoc exclusion, auto-accessible 4-bank mcqs/ calibration (nqc, 465, 689, 1-6 via mcq-bank), bounded PDF inspection, and 3-channel citation rules."
---

# KTCT Knowledge Grounding & Citation

Defines how agents in `kinh-te-chinh-tri-mac-lenin` locate, rank, verify, ingest, and cite authoritative course sources and read-only side-session summaries while preventing OCR/plain-text misreads and context flooding.

## 1. Role-Defined 4-Tier KTCT Grounding Hierarchy

Discover workspace contents dynamically at task start via `python -B .agents/agents/ktct-lecturer/scripts/ktct_toolkit.py discover --root "." --json` and `log-status --root "." --json`. Never rely on cached file assumptions.

| Tier | Workspace Artifacts | Authority & Usage Obligations |
| --- | --- | --- |
| **Tier 1: Canonical Textbook** | `coursebook/coursebook.pdf` (Bo GD&DT 2021 edition, 263 PDF pages; 1:1 parity between printed page and PDF page) + OCR companion `coursebook/coursebook.md` & `coursebook/imgs/` + canonical 6-chapter `P<part>-K<1..n>` anchors in `references/syllabus-map.md` | Supreme factual authority for all definitions, historical stages, 5 Lenin monopoly traits, Vietnam KTTT ĐHXHCN features, CNH-HĐH content, and Ch. 2-3 formulas; always verify `coursebook/coursebook.md` wording, OCR typos (*thắng dữ*, *chỉ phí*, *bán đất*), formula symbols (`T' = T + Δt`, uppercase `V`), and printed page numbers against `coursebook/coursebook.pdf` + `econ-calc`; strictly **read-only** |
| **Tier 2: Learner State & Read-Only Session Logs** | Active `Dual-Session` / `PRACTICE & INSPECT` state (`Side Quiz` / `Review Mode` / `Error-Drill` / `Exam Mode` / `Oral-Only`), local `P<part>-K<1..n>` mastery state, read-only `side-summary` & `error-bank` (`knowledge-logs/chapter<X>.md`), opt-in `knowledge-logs/review-queue.json`, optional `docs/study-queue.tsv`, `exams/generated/` | Governs pacing, cross-session resumption (`in-progress` vs `verified`), `Error-Drill` Leitner box state (`box == 3`, `streak >= 3`, `>= 2` sessions), and return handoff ingestion; ingest `transcript.jsonl` **strictly read-only via `side-summary`** (`0` raw JSONL dumps, `0` edits/deletes on logs); never create `review-queue.json` without consent |
| **Tier 3: Primary Classics & Policy Literature** | Original Marx-Engels-Lenin works (*Tư bản*, V.I. Lênin), Party Congress documents, post-2021 economic statistics via `search_web` | External enrichment only when Tier 1 `coursebook/coursebook.pdf` is silent; tag source/URL explicitly and never override 2021 textbook definitions |
| **Tier 4: External Question Banks & Unverified Submissions** | **4 Calibration Banks (all auto-accessible via `mcq-bank`):** `mcqs/nqc/*.md` (`446` `*`-marked), `mcqs/465.pdf` (`465`, `ĐÁP ÁN CHƯƠNG`), `mcqs/689.pdf` (`689`, black underlines), `mcqs/1-6.pdf` (`449`, yellow highlights + red spans), plus unverified learner exercise attempts | **Auto-accessible multi-bank calibration (`0` OCR needed):** Agents proactively query all `4` `mcqs/` banks via `ktct_toolkit.py mcq-bank` (`nqc-bank` for Azota-only) to diversify stems, traps, and difficulty, while treating all bank keys as non-authoritative until verified against Tier 1 `coursebook/coursebook.pdf` + `econ-calc` (using `render-pages` when disputed) |

## 2. Archival Exclusion, Side-Thread Grounding & Bank Drift Resolution

1. **Strict `project.gdoc` Exclusion:** `project.gdoc` is an archival group report stub with zero pedagogical or assessment role. Never open, parse, quote, or mention `project.gdoc` as a study source (`ktct_toolkit.py discover` omits `.gdoc` files automatically).
2. **Side-Session & Post-Compaction Grounding:** In isolated Side-Question sessions (including after `CHECKPOINT` compaction), consult `references/syllabus-map.md` (local `P<part>-K<1..n>` tables), `coursebook/coursebook.pdf`, `mcq-bank`, and `econ-calc` silently before Turn-1 `ask_question` (`0` guessing from memory; `0` skipping `econ-calc` because Main already taught theory).
3. **`mcqs/` Multi-Bank Calibration & Clean-Up Rule (`nqc`, `465`, `689`, `1-6`):** Clean Azota/PDF typos (*Montcheretien*, *lý luật*, *Khánh quan*) against `coursebook/coursebook.pdf`, verify math via `econ-calc`, and upgrade bundled items into diverse `Single-select` / `Multi-select` MCQs rather than copying banks verbatim (`0` OCR needed since all `4` PDFs carry UTF-8 text layers).
4. **Visual-Key Verification Rule (`689.pdf` & `1-6.pdf`):** Whenever a visual key extracted by `mcq-bank` looks disputed or missing (`warnings: ["no_marked_answer"]`), verify doctrinal logic in Tier 1 `coursebook/coursebook.pdf`, verify math via `econ-calc`, or inspect up to `3` page renders via `render-pages --max-pages 3` + `read_file`.
5. **Drift Arbitration:** Whenever any Tier 4 bank or Tier 3 web snippet diverges from Tier 1 `coursebook/coursebook.pdf` (2021 edition), report the conflict explicitly in chat (e.g., `P104` $\bar{p} = \bar{p}' \times K$ convention) and enforce `coursebook/coursebook.pdf` as canonical.
6. **Course-Focused Web Search:** Use `search_web` only if Tier 1 `coursebook/coursebook.pdf` is silent on contemporary Vietnam policy context, prioritizing official Vietnamese academic and Party/State primary sources.

## 3. Bounded Inspection Discipline (Context Protection)

1. Always search before paging (`ktct_toolkit.py search --root "." --query "<từ khóa>" --json`) to identify exact target pages first.
2. Strictly cap `ktct_toolkit.py pages` at `--max-pages 10` per invocation.
3. Strictly cap `ktct_toolkit.py render-pages` at `--max-pages 3` per invocation; keep rendered PNGs inside the OS temp directory returned by the tool and inspect them with `read_file`.
4. Always summarize side-question sessions via `ktct_toolkit.py side-summary --session <uuid> --json` (`0` `Get-ChildItem` or raw `read_file` on `transcript.jsonl`).

## 4. Three-Channel Source Attribution Discipline

Separate source attribution strictly across these three channels:

| Channel | Allowed Location | Format & Hygiene Obligations |
| --- | --- | --- |
| **Portable Study Citation** | Knowledge logs (`knowledge-logs/chapter<X>.md`), optional flashcards (`docs/study-queue.tsv`), and generated quizzes (`exams/generated/`) | Use compact standardized markers `[Giáo trình C<X>, tr. <Y>]`; NEVER leak local disk paths (`G:\My Drive\...`, `c:\Personal Files\...`, `%USERPROFILE%\.gemini\...`) into saved artifacts |
| **Chat Pointer *(On-Demand / Conflict Only)*** | Live chat responses (only when learner asks `"trang nào?"`, a bank-vs-textbook drift occurs, or in `Branch B` inspections) | Verify every claim and number internally against `coursebook/coursebook.pdf` + `econ-calc` first, then **omit** inline page/tool clutter during normal `LEARN`/`Side Quiz`/`Review Loop`/`GUIDE` chat unless requested or resolving a conflict |
| **Inference & Heuristics** | Live chat responses & `knowledge-logs/` Section 4 | Separate textbook rules from derivations, memory hooks, or exam heuristics (`Suy luận` in saved logs); never blend agent guesses with textbook claims |

## 5. Rationalization Blockers & Red Flags

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "Just run `Get-ChildItem` and `read_file` on the side session's `transcript.jsonl` to tally results." | Violates Bounded Inspection (`3.4`). Use `ktct_toolkit.py side-summary --session <uuid> --json` for deterministic `1`-call ingestion. |
| "Parent lecture already explained $m'$, so skip `econ-calc` in the side-quiz thread." | Violates Side-Thread Grounding (`2.2`) and `R3`. Run `econ-calc` before emitting quantitative options or answers in any session. |
| "Copy `mcqs/nqc/chapter1.md` or `465.pdf`/`689.pdf`/`1-6.pdf` verbatim without verifying keys." | Violates Tier 1 supremacy. Verify extracted keys against `coursebook/coursebook.pdf` + `econ-calc` and transform items cleanly via `mcq-bank`. |
| "Embed full `G:\My Drive\...` or `~/.gemini/...` paths inside `knowledge-logs/` or exported quizzes." | Violates Portable Study Citation channel. Write `[Giáo trình C<X>, tr. <Y>]` in saved study artifacts. |

**Red Flags (STOP immediately if detected):** reading raw `transcript.jsonl` with `read_file` instead of `side-summary`, skipping `econ-calc` in side sessions, trusting unverified PDF/Azota keys, citing `project.gdoc`, exceeding `pages <= 10` or `render-pages <= 3`, or writing workstation paths into `knowledge-logs/`, `docs/`, or `exams/generated/`.
