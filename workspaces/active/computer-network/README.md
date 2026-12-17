---
name: computer-network-workspace
description: "Live-paired active workspace for simple-English-first Computer Networks study, English MCQ practice, and verified networking calculations."
tags: [workspace, computer-network, english-mcq, simple-english-tutor, live-paired, active]
---

# Computer Network Workspace

Active `Live-paired` study workspace bundle for PTIT Computer Networks, based on *Computer Networking: A Top-Down Approach*, 8th edition (Chapters 00–06). Keep `.agents/agents/` and `.agents/rules/` mirrored with the external live course folder without adding fixed workstation paths here. Presence of these files documents the declared configuration; it does not prove that a runtime has loaded or selected the agent, rules, or skills.

## Purpose and Scope

This workspace helps learners understand networking concepts, practice plain English, and prepare for English multiple-choice (MCQ) exams. Lecture slides set the course and exam scope, the textbook and Internet standards verify technical accuracy, and Python checks calculations.

## Configuration

| Resource | Purpose |
| --- | --- |
| [Computer Network Mentor](.agents/agents/cn-mentor/agent.md) | Lean router (`2.0.0`) for LEARN, PRACTICE, and GUIDE & INSPECT across Type A and Type B coursework |
| [Syllabus map](.agents/agents/cn-mentor/references/syllabus-map.md) | Maps lecture chapters (`lecture/`) to the 8th-edition textbook (`book/computer-networking/computer networking.md`) |
| [Network toolkit](.agents/agents/cn-mentor/scripts/cn_toolkit.py) | Finds course files, searches PDFs and Markdown, and checks protocol calculations |
| [Toolkit tests](.agents/agents/cn-mentor/tests/test_cn_toolkit.py) | Verifies file discovery and deterministic networking calculations |
| [Core Collaboration Charter](.agents/rules/core-collaboration-charter.rule.md) | Zero Mental Math fallback, simple-English-first language rule, first-write path confirmation, and read-only source protection |
| [Chat Issue Presentation](.agents/rules/chat-issue-presentation.rule.md) | Plain openings, fixed-block-order compliance, Quiet Study Chat, `English fix:` notes, and format switching |
| [Knowledge Grounding & Source Attribution](.agents/rules/knowledge-grounding-and-citation.rule.md) | 4-tier authority hierarchy (`lecture/` scope vs. textbook and RFC/IEEE verification) and drift hygiene |

## Recommended Shared Skills

Shared skills stay in the [shared skills catalog](../../../instructions/skills/INDEX.md). Install them inside the live workspace's `.agents/skills/` directory when needed instead of duplicating skill folders into this stored repository bundle.

### Owned Skill Topics

| Domain | Skills | Role in Study Sessions |
| --- | --- | --- |
| `academy` | `learning`, `mastery-loop`, `guided-coaching`, `exam-prep` | Concept explanations, interactive English MCQ drills or opt-in viva, step-by-step coaching and 1-turn inspection, triage, flashcards, and mistake logs |
| `visualization` | `interactive-visualizer` | Offline interactive HTML/SVG/Canvas diagrams, protocol steppers, and unified pan/zoom `map` views |
| `documentation` (optional) | `md2latex-ptit` | Lab reports and LaTeX/PDF formatting |
| `workflow` (optional) | `grounding-source-finder`, `conversation-export` | External RFC/IEEE or textbook lookup and session handoff |

### External Skill Families

| Family | Recommended Skills | Used For |
| --- | --- | --- |
| Diagrams & Plots | `markdown-mermaid-writing`, `diagram-skills-package` (`sequence`, `state`), `matplotlib`, `scientific-visualization` | Static packet flows, TCP state diagrams, and quantitative plots |
| Documents & OCR | `pdf`, `liteparse`, `docx`, `xlsx`, `pptx` | Reading lecture slides, textbook files, spreadsheets, and practice documents |
| Grounding & Literature | `paper-lookup`, `citation-management` | Standards-adjacent papers and verified citations |

## Maintenance

1. Change configuration only within approved scope inside this stored bundle (or the paired live copy, never drifting both independently).
2. Mirror updated `.agents/agents/` and `.agents/rules/` files to the live workspace using LF line endings. Refresh owned shared skills inside the live workspace's `.agents/skills/` verbatim from `instructions/skills/active/` (excluding `__pycache__/`); never copy `.agents/skills/` back into this stored bundle and never overwrite the live root Obsidian folder-note `README.md`.
3. Compare file lists and SHA-256 hashes after syncing (LF-normalized for mirrored Markdown, Python scripts, and tests — raw hashes also match when `.py` LF endings stay preserved — and raw hashes for the untouched live Obsidian `README.md`).
4. Update [workspaces/INDEX.md](../../INDEX.md) only when this bundle's status, storage model, or description changes.

## Workspace-Specific Details

The mentor supports 2 contexts — Type A (theory and English MCQ) and Type B (calculations, protocol traces, sample labs, lab scripts, lab reports, and packet captures) — across 3 modes:

- LEARN: Explains concepts in 1 Goal-Backward turn via `learning` (plus optional `interactive-visualizer`) and decodes 1–3 key English terms.
- PRACTICE: Runs interactive English MCQ drills via `mastery-loop` (switching temporarily to `[Open Oral]` and `Socratic Probe First` when asked for "vấn đáp" or "viva") or static triage, flashcards, and mistake logs via `exam-prep`.
- GUIDE & INSPECT: Guides exercises step by step by default (with 1 confirmation turn before DIRECT without a pasted draft) and delivers 1-turn lab or artifact inspections via `guided-coaching`.

Replies default to approximately 99% simple English even when the learner asks in Vietnamese, switch to Vietnamese only for the current turn on "trả lời bằng tiếng việt", permit at most a 1–4-word Vietnamese gloss only for 1–3 truly difficult decoded terms in LEARN or a tricky non-technical MCQ word, and append 1–2 concise `English fix:` lines whenever an English reply uses a wrong word.

Course materials are strictly read-only: `lecture/`, `book/`, and `practice/`. Lecture slides set the exam scope; `book/computer-networking/computer networking.md` (8th Edition; exclude older 7th Edition `book/Kurose-7/` unless explicitly requested per `lecture/00-intro.pdf`) and IETF/IEEE standards verify technical behavior. When they differ, the mentor explains both.
