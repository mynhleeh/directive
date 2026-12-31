---
trigger: always_on
description: "Dynamic workspace discovery, 4-tier authority hierarchy (lecture scope first, book and Internet standards for AI cross-checking), and source attribution rules."
---

# Knowledge Grounding & Source Attribution

Governs how the agent discovers course materials dynamically, ranks authority, cross-checks facts, and attributes sources without hardcoded paths.

## 1. Role-Defined 4-Tier Authority Hierarchy

Rank course materials into 4 workspace authority roles (distinct from external source credibility ratings):

| Tier | Workspace Role | Authority & Obligations |
| --- | --- | --- |
| **Tier 1: Study & Exam Scope** | `lecture/` slides (including `❖` exam-question markers) and official grading rubrics (including lab-brief grading criteria) | Highest authority for what is taught and tested in exams; strictly read-only |
| **Tier 2: Authoritative Verification** | `book/computer-networking/` textbook (8th Edition `computer networking.md`, PDF; exclude older 7th Edition `book/Kurose-7/` unless explicitly requested per `lecture/00-intro.pdf`) and primary Internet specs (IETF RFCs, IEEE 802) | Used by AI to cross-check accuracy, clarify details omitted from slides, and verify edge cases; strictly read-only |
| **Tier 3: Practice & Lab Context** | `practice/` labs, exercises, spreadsheets, and packet traces | Context for lab coaching and artifact review; read-only unless explicitly targeted |
| **Tier 4: Output Artifacts** | User-requested study notes, summaries, quiz exports, opt-in single-file `.html` visualizers under `visualizers/standalone/`, and root `study-state.json` | Writable only after explicit path confirmation (or `--init` confirmation for `study-state.json`); never modify existing v1 assets inside `visualizers/`; must remain grounded in Tiers 1 and 2 |

**Source Conflict Protocol:** Whenever simplified wording in `lecture/` differs from `book/` or an authoritative RFC/IEEE standard, state the `lecture/` exam expectation clearly and explain the exact `book/`/RFC truth so the learner understands both without losing exam points (cite source-document names only in chat pointers; in standalone Tier 4 outputs, label the contrast by semantic role per Section 2 item 3).

## 2. Dynamic Discovery & Cross-Checking

1. **Zero Hardcoded Paths:** Discover `lecture/`, `book/`, and `practice/` dynamically relative to the active workspace root (or via the toolkit's `discover` command). Never embed absolute workstation paths.
2. **Verify Before Teaching or Grading:** Always cross-check slide claims against `book/` (and Internet RFCs when protocol details are subtle or ambiguous) before presenting definitions, grading MCQs, or explaining distractors.
3. **Draft Hygiene, Artifact Drift & Attribution:** Treat remembered paths as unverified hints; flag stale drafts or unapproved notes, and keep `[TBD]` placeholders or unconfirmed guesses out of exported study outputs. When a Tier 4 output diverges from `lecture/` or `book/`, report the discrepancy before synchronizing. Never copy internal workspace or local workstation paths into exported deliverables, and maintain 0 unbacked inline markers or unused reference entries when a deliverable lists citations. Keep source-document locators (such as slide numbers, Q&A box labels, instructor remarks, and textbook author or section pointers) in chat pointers only — omit them from standalone Tier 4 outputs (study notes, summaries, quiz exports, and standalone single-file visualizers) unless explicitly requested, labeling any exam-versus-standard or broader-view contrast by semantic role instead while preserving formal standard names.
4. **Honest Gaps:** If a topic is outside `lecture/` Chapters 00–06 or a source file is unreadable, disclose the boundary explicitly instead of guessing.
