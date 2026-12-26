---
name: computer-network-workspace
description: "Live-paired active workspace for Vietnamese deductive Computer Networks study using a 3-step slide-first workflow, 100% canonical English MCQ drills, and root-level study-state.json."
tags: [workspace, computer-network, english-mcq, deductive-learning, vietnamese-tutor, live-paired, active]
---

# Computer Network Workspace

Active Live-paired study workspace for PTIT Computer Networks, based on *Computer Networking: A Top-Down Approach*, 8th edition (Chapters 00–06). It helps you learn networking deductively in Vietnamese and prepare for canonical English multiple-choice (MCQ) exams.

This bundle mirrors the configuration of an external live course folder (no local machine paths are stored here). These files describe the declared setup; they do not prove that a host tool has loaded them.

External link: [Google Drive folder](https://drive.google.com/drive/folders/1th45b6cA5z2B5IleINY_NOeY8ddm3x5M?usp=drive_link).

## How It Works

The mentor supports Type A (theory and English MCQ) and Type B (math, protocol traces, sample labs, scripts, reports, and packet captures) with a 3-step slide-first study loop:

1. **Read Slides:** Read `lecture/` slides first; the mentor locates exact slide ranges or cross-checks the 8th-edition textbook on demand without forcing visualizer builds or unsolicited quizzes.
2. **Learn / Q&A:** Explain concepts and answer questions in clean Vietnamese using progressive part-by-part (`chunked-progressive`) Goal-Backward deductive reasoning: open Turn 1 with a brief core problem and 2–3 line roadmap, teach 1 focused part per turn (~250–400 words) with plain "là cái gì?" + concrete example before mechanics, implicit 5W1H completeness (without literal labels), mid-chain new-concept grounding, short 1-idea bullets, and a 1-line plain-text transition pause (0 `ask_question` widgets), closing the final part with a 2–3 short line Memory Hook (conditional inline `mermaid` <= 8 nodes; narrow Q&A or explicit "tóm tắt 1 lượt" replies cleanly in 1 turn; purely arbitrary facts grouped into <= 3 functional buckets).
3. **Mastery-Loop:** Run interactive 100% canonical English MCQ drills scoped to the active unit or Part (`Q<N>:` prefixes in Exam Batch, or switch temporarily to Vietnamese oral viva on "vấn đáp" or "viva") with Vietnamese deductive feedback, UI exit/skip controls, and closure summaries. Quiz progress is saved to the live-only root `study-state.json` file after your first confirmation (you can decline to keep a session untracked); see [tracker-schema.md](../../../instructions/skills/active/mastery-loop/references/tracker-schema.md) for its schema and CLI.

One on-demand preparation action and three secondary modes are available on request:

- **Decompose (On-Demand Chapter Prep):** Split an undecomposed lecture chapter (Chapters 2–6) into `C<n> P<p>-K<k>` units and append confirmed 4-column rows to the syllabus map to feed `study-state.json`.
- **Guide & Inspect:** Step-by-step Vietnamese help with calculations and labs (confirming before giving direct answers without a pasted draft), plus quick 1-turn inspections.
- **Static Prep:** Topic triage, static practice or calculation papers, TSV flashcards, and mistake logs.
- **Ad-Hoc Visualizer (Opt-In):** When you explicitly ask to visualize a mechanism (even via `/interactive-visualizer`), default first to the simplest clear in-chat visual (`mermaid`, `ASCII` diagram, compact table, or simpler deductive framing) with 0 files created; escalate to 1 standalone `single`-file `.html` visualizer (saved under `visualizers/standalone/<topic-slug>.html` after path confirmation, enforcing `Host Non-Spoil Lock` and forbidding `modular` web builds) only when interactivity genuinely clarifies the model or you explicitly ask for `.html`.

### Language and Sources

- **Role-based bilingual split:** Teaching, Q&A, post-answer quiz feedback, UI exit/skip buttons, closure summaries, and new `traps` notes use clean Vietnamese (`clean-native`, preserving canonical English networking terms directly with 0 redundant reverse translations). Quiz stems and MCQ options stay 100% canonical English matching `lecture/` with 0 Vietnamese glosses inside question items.
- **Deductive teaching first:** Explanations and post-miss repairs anchor on 1–3 landmarks and derive mechanics and exam traps in 1 causal chain instead of flat slide dumps.
- **Read-only materials:** The `lecture/`, `book/`, and `practice/` folders are read-only, and all existing live v1 files inside `visualizers/` (`index.html`, `shared/`, `chapters/`, `tests/`) stay preserved strictly read-only (only confirmed opt-in single-file `.html` visuals may be added under `visualizers/standalone/`). Lecture slides set the exam scope; the 8th-edition textbook (excluding the older 7th edition unless asked) and IETF/IEEE standards verify accuracy. When they differ, the mentor explains both.
- **Checked math:** Calculations are verified with Python rather than mental math.

## Included Files

| Resource | Role |
| --- | --- |
| [Computer Network Mentor](.agents/agents/cn-mentor/agent.md) | Main router (version `4.2.0`) for the 3-step slide-first chunked deductive loop, on-demand DECOMPOSE, and opt-in secondary modes |
| [Syllabus map](.agents/agents/cn-mentor/references/syllabus-map.md) | Maps lecture chapters to the 8th-edition textbook and lists 4-column confirmed units for `mastery_tracker.py` |
| [Network toolkit](.agents/agents/cn-mentor/scripts/cn_toolkit.py) | Finds course files, searches PDFs and Markdown, and checks protocol calculations |
| [Toolkit tests](.agents/agents/cn-mentor/tests/test_cn_toolkit.py) | Verifies file discovery and deterministic networking calculations |
| [Workflow contract tests](.agents/agents/cn-mentor/tests/test_workflow_contract.py) | Verifies the 3-step workflow, `chunked-progressive` teaching with implicit 5W1H, role-based bilingual split, 4-column Chapters 1–3 syllabus map, root `study-state.json`, and opt-in lightweight/single-file visualizer boundaries |
| [Core Collaboration Charter](.agents/rules/core-collaboration-charter.rule.md) | Role-based bilingual and deductive rule, Python math fallback, root tracker confirmation, and read-only source plus v1 `visualizers/` protection |
| [Chat Issue Presentation](.agents/rules/chat-issue-presentation.rule.md) | Plain openings, Vietnamese clean-native framing, 100% English MCQ items, landmark-to-chain clarity, simplest-format-first visuals, quiet study chat, and format switching |
| [Knowledge Grounding & Source Attribution](.agents/rules/knowledge-grounding-and-citation.rule.md) | 4-tier source priority (slides for scope; textbook and RFC/IEEE for accuracy), root `study-state.json` and opt-in `visualizers/standalone/` visuals in Tier 4, and drift checks |

## Recommended Shared Skills

Shared skills stay in the [shared skills catalog](../../../instructions/skills/INDEX.md). Install them in the live workspace's `.agents/skills/` folder when needed instead of copying them here.

### Owned Skill Topics

| Domain | Skills | Used For |
| --- | --- | --- |
| Academy | learning, mastery-loop, guided-coaching, exam-prep | Goal-Backward deductive explanations, interactive English MCQ drills or Vietnamese viva, step-by-step coaching, quick reviews, triage, flashcards, and mistake logs |
| Visualization (optional) | interactive-visualizer | Opt-in single-file offline HTML/SVG/Canvas steppers, explorers, or maps when in-chat Mermaid/ASCII diagrams are insufficient |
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
4. Keep `.agents/skills/`, `visualizers/`, and root `study-state.json` out of this repository, leave existing live v1 files inside `visualizers/` (`index.html`, `shared/`, `chapters/`, `tests/`) untouched, and never overwrite the live root Obsidian `README.md`.
5. Compare file lists and SHA-256 hashes after syncing (LF-normalized for mirrored files; raw for the untouched live README and `visualizers/`).
6. Update [workspaces/INDEX.md](../../INDEX.md) only when this bundle's status, storage model, or description changes.
