---
name: academy-template
description: "Self-contained starter template for general academic study, exam preparation, and course-specific setup."
tags: [template, academy, study, mentor, self-contained]
---

# Academy Template

Self-contained study template bundling a mentor agent, 3 academic rules, and 5 study skills. Copy it directly into a standalone course folder or compose it into an existing project without linking back to its source location. These files describe the declared setup; they do not prove that a host tool has loaded them.

## Purpose & Role Split

Use Academy across Type A (theory), Type B (math, algorithms, and sample repos), and Type C (active projects or capstones), or copy it to start an independent single-course folder (for example, Operating Systems or Computer Networks).

- **Agent** (`mentor`): classifies learning intent, routes requests to skills, and sets only non-default host overrides.
- **Rules** (3 files): own cross-cutting academic invariants (verification, interaction, source authority, storage, and study chat presentation).
- **Skills** (5 folders): own standalone workflows, default parameters, rubrics, schemas, and deterministic scripts.

## Included Files

### Agent

| Resource | Role |
| --- | --- |
| [Academy Mentor](.agents/agents/mentor/agent.md) | Classifies Type A/B/C contexts, routes Learn/Practice/Guide & Inspect requests, and declares non-default host overrides. |

*(Adapt the `tools:` frontmatter list in `agent.md` to the target harness's native tool identifiers if deploying outside its default format.)*

### Rules

| Resource | Role |
| --- | --- |
| [Core Collaboration Charter](.agents/rules/core-collaboration-charter.rule.md) | Zero Mental Math, defect closure, lean decision/interaction rules, source safety, storage consent, and language hygiene. |
| [Knowledge Grounding & Source Attribution](.agents/rules/knowledge-grounding-and-citation.rule.md) | 4-tier academic authority map and slide-versus-textbook conflict handling. |
| [Chat Issue Presentation](.agents/rules/chat-issue-presentation.rule.md) | Plain openings, examples/diagrams first, Quiet Study Chat, and format switching on confusion. |

When composing Academy into an existing non-study repository, restrict all 3 rules to study contexts so they do not override engineering mandates or inline-citation conventions.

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
- The 5 Academy skills live in `.agents/skills/` as part of this self-contained template.
- The optional mastery-loop quiz tracker starts `off` (opt-in for Type A/B; always `off` for Type C). If enabled, save its JSON state file outside the shared template directory; see [tracker-schema.md](.agents/skills/mastery-loop/references/tracker-schema.md).

## Optional Complementary Skills

Optional skills below are listed by bare name and role as host-provided prerequisites rather than copied into this template. Listing a name does not prove a host loaded or installed it.

| Family | Optional Skills / Capabilities | Used For |
| --- | --- | --- |
| Documentation & Workflow | technical-doc-author, grounding-source-finder, conversation-export, checkpoint-review (plus a course-report LaTeX/PDF skill if installed) | Capstone specs, external standard lookup, session handoff, and formal Type C artifact checkpoints |
| Diagrams & Plots | markdown-mermaid-writing, diagram-skills-package (erd, sequence, state), matplotlib, scientific-visualization (plus drawio if installed) | Static diagrams, editable schema or UML figures, and plots |
| Documents & OCR | pdf, liteparse, xlsx, docx, pptx, scientific-slides | Reading slides, PDFs, and spreadsheets, and creating lab or slide files |
| Grounding & Literature | paper-lookup, literature-review, citation-management | Academic papers, structured reviews, and verified citations |

## Creating a Course Workspace

Follow these 4 steps to spin off a workspace for one subject:

1. Copy `.agents/` from this template into the independent course folder (the mentor agent, the 3 academic rules, and the 5 Academy skills). When adding to a folder that already has agent configuration, compare overlapping agents, rules, and skills and agree with the user on what to merge, split, rename, keep, add, or drop before writing.
2. Adapt `mentor`, the 3 rules (including `tools:` frontmatter and activation scope if needed), and the skills to the course's verified syllabus, grading rubric, notation, language, and exam style. Keep standalone defaults where the course specifies no override; do not invent course-specific parameters.
3. Remove Academy skills the course will not use and remove their routes from the course mentor. Add a syllabus map, helper script, and tests only if the course needs chapter mappings or repeatable calculations.
4. For optional complementary skills, copy only the approved needed subset into the target's native skill store (preserving third-party license and attribution notices), or leave them listed by bare name and role as host-provided prerequisites. Keep the resulting folder independent: no path, link, URL, symlink/junction, import, or name pointing back to its template source.
