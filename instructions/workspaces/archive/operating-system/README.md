---
name: operating-system-workspace-archive
description: "Historical snapshot of the PTIT Operating Systems study workspace bundle and its `.agents/` configuration (os-lecturer agent, adapted rules, simulation/discovery scripts, and skill references)."
version: 2.4.0
tags: [workspace, archive, operating-systems, ptit, os-lecturer]
---

# Archived Operating Systems Study Workspace (`operating-system`)

Historical snapshot of the `.agents/` configuration for the PTIT Operating Systems course module (`02-modules/operating-system`, period `ay2627-sem01`), preserved as the Git-tracked archive at `instructions/workspaces/archive/operating-system/`. The external operational workspace was not changed or revalidated during this archive move.

## Context & System Coupling

- **Core Persona (`agents/os-lecturer/`):** Specializes `academic-mentor`'s symmetric 3-mode structure (`LEARN`, `PRACTICE & INSPECT`, `GUIDE` with forced-`GUIDED` default) for kernel theory, Written Essay exams, `mastery-loop` MCQ/Viva drills, and `Zero Mental Math` algorithm traces.
- **Adapted Rules (`rules/`):** Inherits and tightens `core-collaboration-charter` and `knowledge-grounding-and-citation` specifically for PTIT OS conventions (`cpu --priority-order`, `total_faults` vs. `replacement_faults`, `cscan`/`clook` seek separation, Textbook vs. Slide Ch. 2–4 crosswalk, and read-only source protection).
- **Deterministic Tooling (`agents/os-lecturer/scripts/`):** Provides `os_toolkit.py` (`discover`, `search`, `pages`, `cpu`, `page`, `paging`, `banker`, `disk`, `export-quiz`, `skills`) and paired `pytest` suites.
- **External Course Assets (Read-Only at Runtime):** `coursebook-2015.pdf`, `slides/`, `exams/past/*.md`, `exams/priority.md`, `review/*.xlsx`, and `references/*.html` reside in the live course folder outside `directive/`.

## Used Skills

Rather than duplicating `272` installed workspace skill directories inside `directive/`, companion skills are resolved dynamically at runtime via `skill_router.py` (`os_toolkit.py skills`) and sourced from the shared catalog:

- **Primary Interactive & Visual Skills (`instructions/skills/active/`):** `mastery-loop`, `knowledge-visualizer`, `md2latex-ptit`.
- **Supporting Diagram, Export & Document Skills (`instructions/skills/external/`):** `markdown-mermaid-writing`, `drawio`, `matplotlib`, `seaborn`, `scientific-visualization`, `xlsx`, `pdf`, `liteparse`, `doc-drill`, `quiz-generator`, `exam-blueprint` (strictly subordinate to `os-lecturer` invariants; conflicting external trackers such as `study`/`learning`/`learning-coach` are suppressed).
