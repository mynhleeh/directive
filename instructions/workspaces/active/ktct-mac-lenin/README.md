---
name: ktct-mac-lenin-workspace
description: "Active PTIT Political Economy (Kinh te chinh tri Mac - Lenin) study workspace bundle mirroring the live module `.agents/` configuration (ktct-lecturer agent v2.5.0, chapter-by-chapter study & chapter<X>.md logs, MCQ-only default Review/Exam with dynamic multi-perspective dimension exhaustion via mcqs/nqc, adapted rules, econ-calc/discovery/nqc-bank scripts, and skill references)."
version: 2.5.0
tags: [workspace, ktct-mac-lenin, ptit, ktct-lecturer, active]
---

# Political Economy Study Workspace (`ktct-mac-lenin`)

Active 1:1 mirror of the `.agents/` configuration deployed for the PTIT Marxist-Leninist Political Economy course module (`02-modules/kinh-te-chinh-tri-mac-lenin`, period `ay2627-sem01`), maintained here as the Git-tracked copy (`2` synced copies total: live module workspace <-> `instructions/workspaces/active/ktct-mac-lenin/`).

## Context & System Coupling

- **Core Persona (`agents/ktct-lecturer/`):** Specializes `academic-mentor`'s symmetric 3-mode structure (`LEARN`, `PRACTICE & INSPECT`, `GUIDE` with forced-`GUIDED` default) for 2021 Bo GD&DT Political Economy theory, Chapter 2–3 quantitative economics, `mastery-loop` drills locked by default to `[Single-select MCQ, Multi-select MCQ]` (`Oral-Only` opt-in), `mcqs/nqc/*.md` exam calibration, and 1-turn essay inspections.
- **Adapted Rules (`rules/`):** Inherits and tightens `core-collaboration-charter` and `knowledge-grounding-and-citation` around `coursebook/coursebook.pdf` (263p, 1:1 parity) supremacy, `project.gdoc` exclusion, auto-accessible `mcqs/nqc/*.md` calibration (`coursebook`-verified), explicit-request visual-key verification for `mcqs/689.pdf` and `mcqs/1-6.pdf`, and `Zero Mental Math`.
- **Deterministic Tooling (`agents/ktct-lecturer/scripts/`):** Provides `ktct_toolkit.py` (`discover`, `log-status`, `nqc-bank`, `search`, `pages`, `render-pages`, `econ-calc`, `export-quiz`) and paired `pytest` suites (supplemented by the stdlib `test_ktct_discovery.py` `__main__` verification in environments without `pytest`).
- **External Course Assets (Read-Only at Runtime):** `coursebook/coursebook.pdf`, `coursebook/coursebook.md`, `mcqs/nqc/*.md`, `mcqs/689.pdf`, `mcqs/1-6.pdf`, canonical `knowledge-logs/chapter<X>.md` logs, and opt-in `docs/study-queue.tsv` flashcard exports reside in the live course folder outside `directive/`.

## Used Skills

Rather than duplicating `272` installed workspace skill directories inside `directive/`, companion skills are resolved dynamically from the shared catalog under `ktct-lecturer` host precedence:

- **Primary Interactive & Export Skills (`instructions/skills/active/`):** `mastery-loop`, `knowledge-visualizer`, `md2latex-ptit`.
- **Supporting Flashcard, Diagram & Document Skills (`instructions/skills/external/`):** `xlsx`, `pdf`, `markdown-mermaid-writing`, `flashcard-deck`, `deep-flashcard-generator`, `doc-drill`, `quiz-generator` (conflicting external trackers `study`/`learning`/`learning-coach` and off-domain OS/CS skills are suppressed).
