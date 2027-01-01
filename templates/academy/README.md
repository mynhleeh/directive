---
name: academy-template
description: "Self-contained starter template for general academic study, exam preparation, and course-specific setup."
tags: [template, academy, study, mentor, self-contained]
---

# Academy Template

Self-contained study template bundling a mentor agent, study rules, and five study skills. Copy it directly into a standalone course folder or compose it into an existing project without linking back to its source location. These files describe the declared setup; they do not prove that a host tool has loaded them.

## Purpose

Use Academy in two ways:

- Run everyday study sessions across Type A (theory), Type B (math, algorithms, and sample repos), and Type C (active projects or capstones).
- Copy it to start an independent folder for one course, such as Operating Systems or Computer Networks, with no link, path, symlink/junction, or runtime dependency back to this template source.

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

- Keep personal study files (PDFs, slides, notes, flashcards, mistake logs, and exam drafts) **outside** the shared template directory.
- The five Academy skills live in `.agents/skills/` as part of this self-contained template.
- The optional mastery-loop quiz tracker starts off (optional for Type A or Type B; keep off for Type C). If enabled, save its JSON state file outside the shared template directory too; see [tracker-schema.md](.agents/skills/mastery-loop/references/tracker-schema.md) for its schema and CLI.

## Optional Complementary Skills

Optional skills below are listed by bare name and role as host-provided prerequisites rather than copied into this template. Listing a name does not prove a host loaded or installed it.

### Documentation & Workflow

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

1. Copy `.agents/` from this template into the independent course folder. This includes the mentor agent, the 5 rules, and the five Academy skills; when adding to a folder that already has agent configuration, compare overlapping agents, rules, and skills and agree with the user on what to merge, split, rename, keep, add, or drop before writing.
2. Adapt the mentor, the 5 rules, and the Academy skills to the course's verified syllabus, grading rubric, notation, language, and exam style. Keep general behavior where the course does not specify an override; do not invent course-specific parameters.
3. Remove Academy skills the course will not use and remove their routes from the course mentor. Add a syllabus map, helper script, and tests only if the course needs chapter mappings or repeatable calculations.
4. For optional complementary skills, copy only the approved needed subset into the target's native skill store (preserving third-party license and attribution notices), or leave them listed by bare name and role as host-provided prerequisites. Keep the resulting folder independent: no path, link, URL, symlink/junction, import, or name pointing back to its template source.
