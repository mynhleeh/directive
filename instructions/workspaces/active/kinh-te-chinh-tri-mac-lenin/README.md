---
name: kinh-te-chinh-tri-mac-lenin-workspace
description: "Active PTIT Political Economy (Kinh te chinh tri Mac - Lenin) study workspace bundle mirroring both live harness configurations: `.agents/` (ktct-lecturer agent v2.9.0, one continuous session with an explicit User Scope, mastery-loop v1.4.0 Timing × Progression routing, 6-chapter local P<part>-K<n> syllabus map, continuous-weight hotspots ordering, multi-bank mcq-bank, error-bank and opt-in Leitner review-queue, side-summary, econ-calc, and 3 adapted rules) and the self-contained `.github/` VS Code / GitHub Copilot configuration."
version: 3.0.0
tags: [workspace, ktct-mac-lenin, ptit, ktct-lecturer, exam-hotspots, dual-harness, github-copilot, active]
---

# Political Economy Study Workspace (`kinh-te-chinh-tri-mac-lenin`)

Git-tracked mirror of the PTIT Marxist-Leninist Political Economy course module (`02-modules/kinh-te-chinh-tri-mac-lenin`, period `ay2627-sem01`). The live workspace deploys two harness configurations, so this bundle holds one synchronized pair per harness tree, four locations in total: live `.agents/` <-> `.agents/`, and live `.github/` <-> `.github/`. Skill packages are never copied into this bundle: the live `.github` payload still names `.agents/skills/` on the host, and this repo keeps the shared catalog under `instructions/skills/` (see `## Used Skills`).

## Harness Layout

| Tree | Host | Entry Point | Path Resolution |
| --- | --- | --- | --- |
| `.agents/` | Hosts that read `.agents/skills/` | `.agents/agents/ktct-lecturer/agent.md` | References resolve beside the agent in `.agents/agents/ktct-lecturer/` |
| `.github/` | VS Code / GitHub Copilot | `.github/agents/ktct-lecturer.agent.md` | Payload paths resolve inside `.github/ktct-lecturer/`; skill read-gate references still name `.agents/skills/` on the host |

Both trees are byte-identical to their live counterparts. Of the 31 corresponding files, 7 differ, all because the live trees differ: the GitHub agent, its two references, `scripts/ktct_syllabus.py` (its `_SYLLABUS_REL` literal), and the `core-collaboration-charter` and `knowledge-grounding-and-citation` instruction files rewrite path literals to point inside `.github/ktct-lecturer/`; the pedagogy self-link points at its sibling file; and all three instruction files carry `applyTo: '**'` where the `.agents` rules carry `trigger: always_on`. The other 24 files are byte-identical across the two trees. The GitHub agent frontmatter omits `version:` and `tags:`, matching its live source.

## Context & System Coupling

- **Core Persona (`.agents/agents/ktct-lecturer/`):** Specializes `academic-mentor`'s symmetric 3-mode structure (`LEARN`, `PRACTICE & INSPECT`, `GUIDE` with forced-`GUIDED` default) for 2021 Bo GD&DT Political Economy theory, Chapter 2–3 quantitative economics, **One-Session Study & Drill** (`mastery-loop v1.4.0` with `Pre-Send Tool Gate`, `Full Scope`/`Single-Unit Lock`/`Part Lock`, Timing × Progression routing, and `## Tổng kết phiên quiz` closures), **Multi-Bank Calibration** (`mcqs/nqc/*.md`, `465.pdf`, `689.pdf`, `1-6.pdf` via `--unit` + `--balanced`), **Continuous-Weight `Review Mode`** (`hotspots` ranked by box bonus, error count, chapter MCQ density, and unit coverage), and **Cross-Session `Error-Drill Mode`** (`error-bank` + opt-in `review-queue.json` graduating at `box == 3`, `streak >= 3`, `>= 2` distinct sessions).
- **Adapted Rules (`.agents/rules/`):** Inherits and adapts `core-collaboration-charter`, `knowledge-grounding-and-citation`, and `chat-issue-presentation` around `coursebook/coursebook.pdf` (263p, 1:1 parity) supremacy, canonical 6-chapter `syllabus-map.md` (Ch. `6` = `14` units), read-only `side-summary` and `error-bank` ingestion, `project.gdoc` exclusion, auto-accessible `4`-bank `mcqs/` calibration (`coursebook`-verified), opt-in `review-queue.json`, and `Zero Mental Math` in teaching and drills alike.
- **Deterministic Tooling (`.agents/agents/ktct-lecturer/scripts/`):** Provides `ktct_toolkit.py` (`discover`, `log-status`, `side-summary`, `mcq-bank`, `nqc-bank`, `hotspots`, `error-bank`, `review-queue {init,due,record}`, `search`, `pages`, `render-pages`, `econ-calc`, `export-quiz`) with paired `pytest` suites in `.agents/agents/ktct-lecturer/tests/`. The standalone PyMuPDF checks are `test_ktct_discovery.py` and `test_ktct_mcq_bank.py` in that directory. The `.github/` tree carries the same scripts and suites with `.github/`-relative path literals.
- **External Course Assets (Read-Only at Runtime):** `coursebook/coursebook.pdf`, `coursebook/coursebook.md`, `coursebook/imgs/`, `mcqs/nqc/*.md`, `mcqs/465.pdf`, `mcqs/689.pdf`, `mcqs/1-6.pdf`, canonical `knowledge-logs/chapter<X>.md` logs, opt-in `knowledge-logs/review-queue.json`, and opt-in `docs/study-queue.tsv` flashcard exports live in the course folder outside `directive/`.

## Used Skills

Skill packages stay in the shared catalog and are resolved dynamically under the `ktct-lecturer` agent's host precedence. Families used here:

| Skill Family | Catalog Path | Role in This Workspace |
| --- | --- | --- |
| Workspace pedagogy family | `instructions/skills/active/` | Interactive teaching, visual explanation, and LaTeX export |
| Document family | `instructions/skills/external/anthropics/` | PDF and spreadsheet reading and generation |
| Practice family | `instructions/skills/external/deeptutor-eduhub/` | Flashcard decks and drill generation |
| Diagram family | `instructions/skills/external/scientific-agent-skills/` | Diagrams and Mermaid-style visuals |

Conflicting external trackers and off-domain skills are suppressed by the agent's own skill-orchestration rules.

## Sync and Drift

Verify a pair by comparing hashes file by file between each tree and its live counterpart; a mismatch means the live workspace moved on. Refresh a bundle tree from the live tree instead of editing a copy in place, and never introduce a third copy of the same tree.
