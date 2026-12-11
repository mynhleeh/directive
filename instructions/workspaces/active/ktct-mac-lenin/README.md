---
name: ktct-mac-lenin-workspace
description: "Active PTIT Political Economy (Kinh te chinh tri Mac - Lenin) study workspace bundle mirroring the live module `.agents/` configuration (ktct-lecturer agent v2.9.0, one continuous session with an explicit User Scope — teach then drill the same scope, mastery-loop v1.4.0 Timing x Progression routing, canonical 6-chapter local P<part>-K<n> syllabus-map with Ch. 6 14 units, continuous-weight hotspots drill ordering, multi-bank mcq-bank across nqc/465/689/1-6 with --unit/--balanced, cross-session error-bank & opt-in Leitner review-queue, side-summary CLI log parser, econ-calc, and 3 adapted rules)."
version: 2.9.0
tags: [workspace, ktct-mac-lenin, ptit, ktct-lecturer, exam-hotspots, active]
---

# Political Economy Study Workspace (`ktct-mac-lenin`)

Active 1:1 mirror of the `.agents/` configuration deployed for the PTIT Marxist-Leninist Political Economy course module (`02-modules/kinh-te-chinh-tri-mac-lenin`, period `ay2627-sem01`), maintained here as the Git-tracked copy (`2` synced copies total: live module workspace <-> `instructions/workspaces/active/ktct-mac-lenin/`).

## Context & System Coupling

- **Core Persona (`agents/ktct-lecturer/`):** Specializes `academic-mentor`'s symmetric 3-mode structure (`LEARN`, `PRACTICE & INSPECT`, `GUIDE` with forced-`GUIDED` default) for 2021 Bo GD&DT Political Economy theory, Chapter 2–3 quantitative economics, **One-Session Study & Drill** (`mastery-loop v1.4.0` with `Pre-Send Tool Gate`, `Full Scope`/`Single-Unit Lock`/`Part Lock`, Timing × Progression routing, and `## Tổng kết phiên quiz` closures), **Multi-Bank Calibration** (`mcqs/nqc/*.md`, `465.pdf`, `689.pdf`, `1-6.pdf` via `--unit` + `--balanced`), **Continuous-Weight `Review Mode`** (`hotspots` ranked by box bonus, error count, chapter MCQ density, and unit coverage), and **Cross-Session `Error-Drill Mode`** (`error-bank` + opt-in `review-queue.json` graduating at `box == 3`, `streak >= 3`, `>= 2` distinct sessions).
- **Adapted Rules (`rules/`):** Inherits and adapts `core-collaboration-charter`, `knowledge-grounding-and-citation`, and `chat-issue-presentation` around `coursebook/coursebook.pdf` (263p, 1:1 parity) supremacy, canonical 6-chapter `syllabus-map.md` (Ch. `6` = `14` units), read-only `side-summary` & `error-bank` ingestion, `project.gdoc` exclusion, auto-accessible `4`-bank `mcqs/` calibration (`coursebook`-verified), opt-in `review-queue.json`, and `Zero Mental Math` (teaching and drills alike).
- **Deterministic Tooling (`agents/ktct-lecturer/scripts/`):** Provides `ktct_toolkit.py` (`discover`, `log-status`, `side-summary`, `mcq-bank`, `nqc-bank`, `hotspots`, `error-bank`, `review-queue {init,due,record}`, `search`, `pages`, `render-pages`, `econ-calc`, `export-quiz`) and paired `pytest` suites (supplemented by stdlib + `PyMuPDF` `__main__` verification checks in `test_ktct_discovery.py`, `test_ktct_mcq_bank.py`, and `test_ktct_hotspots.py`).
- **External Course Assets (Read-Only at Runtime):** `coursebook/coursebook.pdf`, `coursebook/coursebook.md`, `coursebook/imgs/`, `mcqs/nqc/*.md`, `mcqs/465.pdf`, `mcqs/689.pdf`, `mcqs/1-6.pdf`, canonical `knowledge-logs/chapter<X>.md` logs, opt-in `knowledge-logs/review-queue.json`, and opt-in `docs/study-queue.tsv` flashcard exports reside in the live course folder outside `directive/`.

## Used Skills

Rather than duplicating `270` installed workspace skill directories inside `directive/`, companion skills are resolved dynamically from the shared catalog under `ktct-lecturer` host precedence:

- **Primary Interactive & Export Skills (`instructions/skills/active/`):** `mastery-loop` (`v1.4.0`), `knowledge-visualizer`, `md2latex-ptit`.
- **Supporting Flashcard, Diagram & Document Skills (`instructions/skills/external/`):** `xlsx`, `pdf`, `markdown-mermaid-writing`, `flashcard-deck`, `deep-flashcard-generator`, `doc-drill`, `quiz-generator` (conflicting external trackers `study`/`learning`/`learning-coach` and off-domain OS/CS skills are suppressed).
