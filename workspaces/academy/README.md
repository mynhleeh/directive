---
name: academy-workspace
description: "Single-store starter workspace configuration for general academic study, exam preparation, and course-specific workspace creation."
tags: [workspace, academy, study, mentor, single-store]
---

# Academy Workspace

General study workspace and starter template inside Directive. This is a Single-store bundle, so it lives directly in this repository with no external live mirror. These files describe the declared setup; they do not prove that a host tool has loaded them.

## Purpose

Use Academy in two ways:

- Run everyday study sessions across Type A (theory), Type B (math, algorithms, and sample repos), and Type C (active projects or capstones).
- Copy it to start an independent workspace for one course, such as Operating Systems or Computer Networks, with no link, path, symlink/junction, or runtime dependency back to Directive or Academy unless explicitly requested.

## Included Files

### Agent

| Resource | Role |
| --- | --- |
| [Academy Mentor](.agents/agents/mentor/agent.md) | Identifies Type A/B/C study contexts and routes Learn, Practice, and Guide & Inspect requests. |

### Rules

| Resource | Role |
| --- | --- |
| [Core Collaboration Charter](.agents/rules/core-collaboration-charter.rule.md) | Source safety, Python math checks, language, and storage consent. |
| [Decision Autonomy & Batching](.agents/rules/decision-autonomy-and-batching.rule.md) | Decision levels, confirmation, and one-decision batching. |
| [Knowledge Grounding & Source Attribution](.agents/rules/knowledge-grounding-and-citation.rule.md) | Course-source authority and conflicts. |
| [Chat Issue Presentation](.agents/rules/chat-issue-presentation.rule.md) | Clear, grounded study replies. |
| [Review-Fix Convergence](.agents/rules/review-fix-convergence.rule.md) | Review findings, fixes, and verification. |

### Skills

| Resource | Role |
| --- | --- |
| [Learning](.agents/skills/learning/SKILL.md) | Concept explanations and misconception repair. |
| [Interactive Visualizer](.agents/skills/interactive-visualizer/SKILL.md) | Offline interactive maps and steppers. |
| [Mastery Loop](.agents/skills/mastery-loop/SKILL.md) | Interactive drills, quizzes, and viva. |
| [Guided Coaching](.agents/skills/guided-coaching/SKILL.md) | Exercise coaching and learner-attempt checks. |
| [Exam Prep](.agents/skills/exam-prep/SKILL.md) | Past-paper triage, written mocks, cards, and mistake logs. |

## Storage Rules

- Keep personal study files (PDFs, slides, notes, flashcards, mistake logs, and exam drafts) **outside** the git-tracked Directive repository.
- The five Academy skills live in `.agents/skills/` and are part of this cross-course starter. Do not duplicate reusable shared skill folders here.
- The optional mastery-loop quiz tracker starts off (optional for Type A or Type B; keep off for Type C). If enabled, save its JSON state file outside Directive too; see [tracker-schema.md](.agents/skills/mastery-loop/references/tracker-schema.md) for its schema and CLI.

## Recommended Shared Skills

Optional reusable skills are listed in the [shared skills catalog](../../skills/INDEX.md) rather than copied into this bundle. The five Academy-specific skills above belong to this workspace; the shared catalog is a locator, not proof that a host loaded any skill.

### Owned Skill Topics

| Domain | Skills | Used For |
| --- | --- | --- |
| Documentation (optional) | md2latex-ptit, technical-doc-author | Course reports, LaTeX/PDF conversion, and capstone specs |
| Workflow (optional) | grounding-source-finder, conversation-export, checkpoint-review | External standard lookup, session handoff, and formal Type C project artifact checkpoint when the host exposes the review skill |

### External Skill Families

| Family | Recommended Skills | Used For |
| --- | --- | --- |
| Diagrams & Plots | markdown-mermaid-writing, diagram-skills-package (erd, sequence, state), matplotlib, scientific-visualization | Static diagrams, editable schema or UML figures, and plots (plus drawio if installed) |
| Documents & OCR | pdf, liteparse, xlsx, docx, pptx, scientific-slides | Reading slides, PDFs, and spreadsheets, and creating lab or slide files |
| Grounding & Literature | paper-lookup, literature-review, citation-management | Academic papers, structured reviews, and verified citations |

## Creating a Course Workspace

Follow these 4 steps to spin off a workspace for one subject:

1. Copy `workspaces/academy/.agents/` into the independent course workspace. This includes the five Academy skills; keep the resulting course configuration at its original location rather than creating a second copy in Directive.
2. Adapt the mentor, the 5 rules, and the Academy skills to the course's verified syllabus, grading rubric, notation, language, and exam style. Keep general behavior where the course does not specify an override; do not invent course-specific parameters.
3. Remove Academy skills the course will not use and remove their routes from the course mentor. Add a syllabus map, helper script, and tests only if the course needs chapter mappings or repeatable calculations.
4. For optional shared skills, copy only the approved needed subset into the course's native skill store (preserving third-party license and attribution notices), or list them by bare name and role as host-provided prerequisites. Keep the course workspace independent: no path, link, URL, symlink/junction, import, or name pointing back to Directive or Academy unless explicitly requested. To have Directive consult that course workspace later, supply its location in a Markdown workspace-reference list with the request.
