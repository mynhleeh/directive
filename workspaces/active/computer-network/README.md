---
name: computer-network-workspace
description: "Live-paired active workspace for simple-English-first Computer Networks study using a 4-stage decompose, modular offline visualizer, Q&A, and mastery-loop workflow."
tags: [workspace, computer-network, english-mcq, simple-english-tutor, live-paired, active]
---

# Computer Network Workspace

Active Live-paired study workspace for PTIT Computer Networks, based on *Computer Networking: A Top-Down Approach*, 8th edition (Chapters 00–06). It helps you learn networking, practice simple English, and prepare for English multiple-choice (MCQ) exams.

This bundle mirrors the configuration of an external live course folder (no local machine paths are stored here). These files describe the declared setup; they do not prove that a host tool has loaded them.

External link: [Google Drive folder](https://drive.google.com/drive/folders/1th45b6cA5z2B5IleINY_NOeY8ddm3x5M?usp=drive_link).

## How It Works

The mentor supports Type A (theory and English MCQ) and Type B (math, protocol traces, sample labs, scripts, reports, and packet captures) with a 4-stage study loop:

1. **Decompose:** Split a lecture chapter into `C<n> P<p>-K<k>` units with a roadmap and 1–3 key concepts and insights, then optionally save confirmed units to the syllabus map.
2. **Visualize & Insights:** Confirm a 1-turn blueprint, build and check 1 interactive web module inside the live-only `visualizers/` folder, and return a link plus a short takeaway card.
3. **Learn / Q&A:** Explain concepts clearly, tie answers to the active visual module when present, and decode 1–3 key English terms.
4. **Mastery-Loop:** Run interactive English MCQ drills scoped to the active unit or Part (or switch temporarily to oral viva on "vấn đáp" or "viva"). Quiz progress is saved to the live-only `knowledge-logs/study-state.json` file after your first confirmation (you can decline to keep a session untracked); see [tracker-schema.md](../../../instructions/skills/active/mastery-loop/references/tracker-schema.md) for its schema and CLI.

Two secondary modes are available on request:

- **Guide & Inspect:** Step-by-step help with calculations and labs (confirming before giving direct answers without a pasted draft), plus quick 1-turn inspections.
- **Static Prep:** Topic triage, static practice or calculation papers, TSV flashcards, and mistake logs.

### Language and Sources

- **Simple English first:** Replies use about 99% simple English even when you ask in Vietnamese. Say "trả lời bằng tiếng việt" to switch to Vietnamese for that turn only.
- **Short notes and fixes:** Brief Vietnamese notes (1–4 words) appear only for 1–3 hard terms in Learn or tricky non-technical MCQ words. When your English reply uses a wrong word, the mentor adds 1–2 short "English fix:" lines.
- **Read-only materials:** The `lecture/`, `book/`, and `practice/` folders are read-only. Lecture slides set the exam scope; the 8th-edition textbook (excluding the older 7th edition unless asked) and IETF/IEEE standards verify accuracy. When they differ, the mentor explains both.
- **Checked math:** Calculations are verified with Python rather than mental math.

## Included Files

| Resource | Role |
| --- | --- |
| [Computer Network Mentor](.agents/agents/cn-mentor/agent.md) | Main router (version 3.0.0) for the 4-stage study loop and 2 secondary modes |
| [Syllabus map](.agents/agents/cn-mentor/references/syllabus-map.md) | Maps lecture chapters to the 8th-edition textbook and lists confirmed units |
| [Modular visualizer contract](.agents/agents/cn-mentor/references/modular-visualizer-contract.md) | Offline folder layout, module registration rules, SVG rules, and checklist for visual units |
| [Network toolkit](.agents/agents/cn-mentor/scripts/cn_toolkit.py) | Finds course files, searches PDFs and Markdown, and checks protocol calculations |
| [Toolkit tests](.agents/agents/cn-mentor/tests/test_cn_toolkit.py) | Verifies file discovery and deterministic networking calculations |
| [Core Collaboration Charter](.agents/rules/core-collaboration-charter.rule.md) | Simple-English rule, Python math fallback, first-write confirmation, and read-only source rules |
| [Chat Issue Presentation](.agents/rules/chat-issue-presentation.rule.md) | Plain openings, fixed reply order, quiet study chat, "English fix:" notes, and format switching |
| [Knowledge Grounding & Source Attribution](.agents/rules/knowledge-grounding-and-citation.rule.md) | 4-tier source priority (slides for scope; textbook and RFC/IEEE for accuracy) and drift checks |

## Recommended Shared Skills

Shared skills stay in the [shared skills catalog](../../../instructions/skills/INDEX.md). Install them in the live workspace's `.agents/skills/` folder when needed instead of copying them here.

### Owned Skill Topics

| Domain | Skills | Used For |
| --- | --- | --- |
| Academy | learning, mastery-loop, guided-coaching, exam-prep | Concept explanations, interactive English MCQ drills or viva, step-by-step coaching, quick reviews, triage, flashcards, and mistake logs |
| Visualization | interactive-visualizer | Offline interactive HTML, SVG, or Canvas diagrams, protocol steppers, and zoomable map views |
| Documentation (optional) | md2latex-ptit | Lab reports and LaTeX/PDF formatting |
| Workflow (optional) | grounding-source-finder, conversation-export | External RFC/IEEE or textbook lookup and session handoff |

### External Skill Families

| Family | Recommended Skills | Used For |
| --- | --- | --- |
| Diagrams & Plots | markdown-mermaid-writing, diagram-skills-package (sequence, state), matplotlib, scientific-visualization | Static packet flows, TCP state diagrams, and plots |
| Documents & OCR | pdf, liteparse, docx, xlsx, pptx | Reading lecture slides, textbook files, spreadsheets, and practice files |
| Grounding & Literature | paper-lookup, citation-management | Standards-adjacent papers and verified citations |

## Keeping the Live Copy in Sync

1. Make approved edits in one copy only (this bundle or the live folder) so the two never drift apart.
2. Mirror the 8 files inside `.agents/agents/` and `.agents/rules/` (listed above) to the live folder using LF line endings.
3. Refresh owned shared skills in the live `.agents/skills/` folder verbatim from `instructions/skills/active/`, skipping `__pycache__`.
4. Keep `.agents/skills/`, `visualizers/`, and `knowledge-logs/study-state.json` out of this repository, and never overwrite the live root Obsidian `README.md`.
5. Compare file lists and SHA-256 hashes after syncing (LF-normalized for mirrored files; raw for the untouched live README).
6. Update [workspaces/INDEX.md](../../INDEX.md) only when this bundle's status, storage model, or description changes.
