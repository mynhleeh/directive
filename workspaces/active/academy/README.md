---
name: academy-workspace
description: "Single-store starter workspace configuration for general academic study, exam preparation, and course-specific workspace creation."
tags: [workspace, academy, study, mentor, single-store, active]
---

# Academy Workspace

Canonical `Single-store` study workspace for general coursework and research study, and a self-contained starter configuration for creating independent subject-specific workspaces. Unlike `Live-paired` bundles, `academy` has no external live mirror directory on disk.

## Purpose and Scope

Use `academy` directly for ad-hoc study sessions, or copy its `.agents/` folder to launch a dedicated course workspace (for example, Operating Systems or Computer Networks). Presence of these files documents the declared configuration; it does not prove that a runtime has loaded or selected the agent or rules.

| Resource | Purpose |
| --- | --- |
| [Academy Mentor](.agents/agents/mentor/agent.md) | Lean router for `LEARN`, `PRACTICE`, and `GUIDE & INSPECT` across `Type A`, `Type B`, and `Type C` contexts |
| [Core Collaboration Charter](.agents/rules/core-collaboration-charter.rule.md) | `Zero Mental Math`, read-only course sources, storage boundary, first-write gate, and language hygiene |
| [Knowledge Grounding & Source Attribution](.agents/rules/knowledge-grounding-and-citation.rule.md) | `4`-tier academic authority and slide-versus-textbook conflict handling |
| [Chat Issue Presentation](.agents/rules/chat-issue-presentation.rule.md) | Plain opening, visual-first order, `Quiet Study Chat`, and format switching on confusion |

### Single-Store Git Hygiene

When studying directly inside `workspaces/active/academy/`, keep all personal course PDFs, slides, lecture notes, flashcards, mistake logs, and exam drafts **outside** the git-tracked `directive` repository. Do not copy shared skill folders into `.agents/skills/` here.

## Recommended Shared Skills

Shared skills stay flat in the [shared skills catalog](../../../instructions/skills/INDEX.md) and are discovered dynamically by the host harness instead of being duplicated inside this bundle.

### Owned Skill Topics

| Domain | Skills | Role in Study Sessions |
| --- | --- | --- |
| `academy` | `learning`, `mastery-loop`, `guided-coaching`, `exam-prep` | Core teaching, interactive drills/viva, step-by-step coaching & `1`-turn inspection, triage, written mocks, and flashcards |
| `visualization` | `interactive-visualizer` | Offline interactive HTML/SVG/Canvas diagrams, steppers, and unified pan/zoom `map` views |
| `documentation` (optional) | `md2latex-ptit`, `technical-doc-author` | Course reports, LaTeX/PDF conversion, and capstone specs |
| `workflow` (optional) | `grounding-source-finder`, `conversation-export` | External standard/textbook lookup and session handoff |

### External Skill Families

| Family | Recommended Skills | Used For |
| --- | --- | --- |
| Diagrams & Plots | `markdown-mermaid-writing`, `diagram-skills-package` (`erd`, `sequence`, `state`), `matplotlib`, `scientific-visualization` | Static diagrams, editable schema/UML figures, and empirical plots (plus host-installed `drawio` if available) |
| Documents & OCR | `pdf`, `liteparse`, `xlsx`, `docx`, `pptx`, `scientific-slides` | Reading slides, PDFs, spreadsheets, and authoring lab or slide deliverables |
| Grounding & Literature | `paper-lookup`, `literature-review`, `citation-management` | Academic papers, structured reviews, and verified citations |

## Creating a Subject-Specific Workspace

Follow these `4` steps to create an independent workspace for a specific course with zero runtime link back to `academy`:

1. Copy `workspaces/active/academy/.agents/` into the target course directory (and create a matching `Live-paired` mirror under `workspaces/active/<course>/` if you want it tracked here).
2. Tailor `.agents/agents/mentor/agent.md` (renaming if helpful, such as `cn-mentor`) and the `3` files in `.agents/rules/` to the course's language, assessment format, notation, and `GUIDED` vs. `DIRECT` lock policy.
3. Add course-specific `references/syllabus-map.md` and `scripts/<course>_toolkit.py` (with `tests/`) only when chapter crosswalks or repeatable numeric calculations exist.
4. Write a `README.md` listing the course's tailored owned skill topics and external skill families, and register the new workspace in [workspaces/INDEX.md](../../INDEX.md) if mirrored under `workspaces/active/`.
