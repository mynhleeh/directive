---
name: operating-system-workspace-archive
description: "Archived setup for the PTIT Operating Systems study workspace."
version: 2.4.0
tags: [workspace, archive, operating-systems, ptit, os-lecturer]
---

# Archived Operating Systems Study Workspace (`operating-system`)

This archive holds the setup for the PTIT Operating Systems course module (`02-modules/operating-system`, period `ay2627-sem01`). It is a historical reference. The live course workspace was not changed or checked during archiving.

## Purpose and scope

This bundle preserves the course agent, adapted rules, scripts, tests, and references. Shared skills are referenced, not copied.

## Configuration

| Resource | Purpose |
| --- | --- |
| `.agents/agents/os-lecturer/` | Course agent, references, scripts, and tests |
| `.agents/rules/` | Rules adapted for the course |
| `.agents/agents/os-lecturer/scripts/os_toolkit.py` | Course discovery, study tools, and quiz export |

## Shared skills

Skills are found from the shared catalog at runtime. The archive does not copy skill folders.

| Source group | Skills |
| --- | --- |
| `instructions/skills/active/` | `mastery-loop`, `knowledge-visualizer`, `md2latex-ptit` |
| `instructions/skills/external/` | `markdown-mermaid-writing`, `drawio`, `matplotlib`, `seaborn`, `scientific-visualization`, `xlsx`, `pdf`, `liteparse`, `doc-drill`, `quiz-generator`, `exam-blueprint` |

The `os-lecturer` rules take priority. Conflicting trackers, including `study`, `learning`, and `learning-coach`, are not used.

## Workspace-specific details

The `os-lecturer` adapts `academic-mentor` with three modes: `LEARN`, `PRACTICE & INSPECT`, and `GUIDE`. It supports kernel theory, written exams, MCQ and viva drills, and algorithm walkthroughs without mental arithmetic.

The course rules preserve these distinctions:

- CPU scheduling uses `--priority-order`.
- `total_faults` and `replacement_faults` have different meanings.
- `cscan` and `clook` use different seek calculations.
- Textbook and slide content for Chapters 2–4 is cross-checked.
- Course source files remain read-only during use.

The toolkit supports `discover`, `search`, `pages`, `cpu`, `page`, `paging`, `banker`, `disk`, `export-quiz`, and `skills`. Paired Pytest tests are included.

At runtime, the course folder provides `coursebook-2015.pdf`, slides, past exams, priority exam topics, review spreadsheets, and HTML references. These files are outside this repository and remain read-only.

The toolkit finds skills through `skill_router.py` and `os_toolkit.py skills`. At the time of the archive, the setup referenced 272 installed skill folders but did not copy them into this bundle.

### Archive limits

This archive records the setup at the time of capture. It does not confirm the current live configuration or runtime behavior.
