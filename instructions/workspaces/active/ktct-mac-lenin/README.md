---
name: ktct-mac-lenin-workspace
description: "Active PTIT Political Economy (Kinh te chinh tri Mac - Lenin) study workspace bundle mirroring the live module `.agents/` configuration (ktct-lecturer agent v2.7.0, Dual-Session Main Teaching & Part Synthesis <-> Side-Question unit/Part quiz workflow, canonical 6-chapter local P<part>-K<n> syllabus-map, mastery-loop v1.3.0 with scope_lock, side-summary CLI log parser, econ-calc/discovery/nqc-bank scripts, and adapted rules)."
version: 2.7.0
tags: [workspace, ktct-mac-lenin, ptit, ktct-lecturer, dual-session, active]
---

# Political Economy Study Workspace (`ktct-mac-lenin`)

Active 1:1 mirror of the `.agents/` configuration deployed for the PTIT Marxist-Leninist Political Economy course module (`02-modules/kinh-te-chinh-tri-mac-lenin`, period `ay2627-sem01`), maintained here as the Git-tracked copy (`2` synced copies total: live module workspace <-> `instructions/workspaces/active/ktct-mac-lenin/`).

## Context & System Coupling

- **Core Persona (`agents/ktct-lecturer/`):** Specializes `academic-mentor`'s symmetric 3-mode structure (`LEARN`, `PRACTICE & INSPECT`, `GUIDE` with forced-`GUIDED` default) for 2021 Bo GD&DT Political Economy theory, Chapter 2–3 quantitative economics, and **Dual-Session Chapter Study** (Main Session teaching `1` local `P<part>-K<1..n>` unit/turn with `Intuition-First` + `Mẹo nhớ nhanh:`, `1`-line Side-Quiz Cue, `side-summary` return ingestion, and Part-end synthesis + incremental `chapter<X>.md` checkpoints <-> isolated Side-Question quiz loops locked via `mastery-loop v1.3.0` `Single-Unit Lock`/`Part Lock`, Turn-1 zero-preamble `ask_question`, and mandatory `## Tổng kết phiên quiz` closures), while keeping inline `Review Mode`, `Exam Mode`, `Oral-Only`, and 1-turn `Branch B` inspections intact.
- **Adapted Rules (`rules/`):** Inherits and tightens `core-collaboration-charter` and `knowledge-grounding-and-citation` around `coursebook/coursebook.pdf` (263p, 1:1 parity) supremacy, canonical 6-chapter `syllabus-map.md`, read-only `side-summary` log ingestion, `project.gdoc` exclusion, auto-accessible `mcqs/nqc/*.md` calibration (`coursebook`-verified), explicit-request visual-key verification for `mcqs/689.pdf` and `mcqs/1-6.pdf`, and `Zero Mental Math` (Main and Side).
- **Deterministic Tooling (`agents/ktct-lecturer/scripts/`):** Provides `ktct_toolkit.py` (`discover`, `log-status`, `side-summary`, `nqc-bank`, `search`, `pages`, `render-pages`, `econ-calc`, `export-quiz`) and paired `pytest` suites (supplemented by the stdlib `test_ktct_discovery.py` `__main__` verification in environments without `pytest`).
- **External Course Assets (Read-Only at Runtime):** `coursebook/coursebook.pdf`, `coursebook/coursebook.md`, `coursebook/imgs/`, `mcqs/nqc/*.md`, `mcqs/689.pdf`, `mcqs/1-6.pdf`, canonical `knowledge-logs/chapter<X>.md` logs, and opt-in `docs/study-queue.tsv` flashcard exports reside in the live course folder outside `directive/`.

## Used Skills

Rather than duplicating `272` installed workspace skill directories inside `directive/`, companion skills are resolved dynamically from the shared catalog under `ktct-lecturer` host precedence:

- **Primary Interactive & Export Skills (`instructions/skills/active/`):** `mastery-loop` (`v1.3.0`), `knowledge-visualizer`, `md2latex-ptit`.
- **Supporting Flashcard, Diagram & Document Skills (`instructions/skills/external/`):** `xlsx`, `pdf`, `markdown-mermaid-writing`, `flashcard-deck`, `deep-flashcard-generator`, `doc-drill`, `quiz-generator` (conflicting external trackers `study`/`learning`/`learning-coach` and off-domain OS/CS skills are suppressed).
