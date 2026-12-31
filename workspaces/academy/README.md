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

| Resource | Role |
| --- | --- |
| [Academy Mentor](.agents/agents/mentor/agent.md) | Routes requests across Learn, Practice, and Guide & Inspect for Types A, B, and C |
| [Core Collaboration Charter](.agents/rules/core-collaboration-charter.rule.md) | Sets rules for read-only sources, Python math checks, storage limits, language hygiene, and first-write consent |
| [Decision Autonomy & Batching](.agents/rules/decision-autonomy-and-batching.rule.md) | Enforces Level 1–3 autonomy, Level 2 upfront notices, 1-decision batching, incremental spec/plan gates, interactive question prompts, and no silent consent |
| [Review-Fix Convergence](.agents/rules/review-fix-convergence.rule.md) | Enforces 4-bucket finding triage, 3-depth reviewer routing, bounded 3-round convergence (plus explicit unbounded override with safety brakes), and a Loop Receipt on Standard/Material deliverables |
| [Knowledge Grounding & Source Attribution](.agents/rules/knowledge-grounding-and-citation.rule.md) | Ranks course sources in 4 tiers and resolves slide-versus-textbook conflicts |
| [Chat Issue Presentation](.agents/rules/chat-issue-presentation.rule.md) | Keeps replies plain, visual-first, and quiet, switching format when unclear |

## Storage Rules

- Keep personal study files (PDFs, slides, notes, flashcards, mistake logs, and exam drafts) **outside** the git-tracked Directive repository.
- Do not copy shared skill folders into `.agents/skills/` here.
- The optional mastery-loop quiz tracker starts off (optional for Type A or Type B; keep off for Type C). If enabled, save its JSON state file outside Directive too; see [tracker-schema.md](../../skills/owned/mastery-loop/references/tracker-schema.md) for its schema and CLI.

## Recommended Shared Skills

Shared skills are listed in the [shared skills catalog](../../skills/INDEX.md) rather than copied into this bundle. The catalog is a locator, not proof that a host loaded a skill.

### Owned Skill Topics

| Domain | Skills | Used For |
| --- | --- | --- |
| Academy | learning, mastery-loop, guided-coaching, exam-prep | Teaching, interactive quizzes or viva, step-by-step coaching, quick reviews, triage, written mocks, and flashcards |
| Visualization | interactive-visualizer | Offline interactive HTML, SVG, or Canvas diagrams, steppers, and zoomable map views |
| Documentation (optional) | md2latex-ptit, technical-doc-author | Course reports, LaTeX/PDF conversion, and capstone specs |
| Workflow (optional) | grounding-source-finder, conversation-export, artifact-review | External standard lookup, session handoff, and formal Type C project artifact review when the host exposes the review skill |

### External Skill Families

| Family | Recommended Skills | Used For |
| --- | --- | --- |
| Diagrams & Plots | markdown-mermaid-writing, diagram-skills-package (erd, sequence, state), matplotlib, scientific-visualization | Static diagrams, editable schema or UML figures, and plots (plus drawio if installed) |
| Documents & OCR | pdf, liteparse, xlsx, docx, pptx, scientific-slides | Reading slides, PDFs, and spreadsheets, and creating lab or slide files |
| Grounding & Literature | paper-lookup, literature-review, citation-management | Academic papers, structured reviews, and verified citations |

## Creating a Course Workspace

Follow these 4 steps to spin off a workspace for one subject:

1. Copy `workspaces/academy/.agents/` into the independent course workspace; keep its configuration at that original location rather than creating a second copy in Directive.
2. Edit the mentor file (rename it if helpful, such as cn-mentor) and the 5 rule files in `.agents/rules/` to match the course language, exam style, notation, and guided-versus-direct policy. Remove or avoid any path, link, URL, symlink/junction, import, or name pointing back to Directive or Academy unless explicitly requested.
3. Add a syllabus map, helper script, and tests only if the course needs chapter mappings or repeatable calculations.
4. For required skills, either copy only the approved needed subset into the target workspace's native skill store (preserving third-party license and attribution notices) or write an entry document listing them by bare name and role only as host-provided prerequisites; in either case, keep zero pointers back to Directive or Academy inside the target files (including copied skills) unless explicitly requested. When you want Directive to consult that workspace later, supply its location in a Markdown workspace-reference list with your request.
