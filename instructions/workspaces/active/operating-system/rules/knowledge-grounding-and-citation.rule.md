---
trigger: always_on
description: "Role-based 4-tier OS study grounding hierarchy, dynamic course discovery, external OS literature verification, and 3-channel source attribution for chat, notes, and flashcards."
---

# Knowledge Grounding & Source Attribution (OS Study Workspace)

Establishes how agents and skills discover, rank, verify, and cite PTIT Operating Systems materials, canonical OS literature, and learner artifacts without hardcoding paths or leaking workstation paths into saved notes.

## 1. Role-Defined 4-Tier Course Grounding Hierarchy

Discover workspace assets dynamically at session start via `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py discover --root "." --json` (using system Python, which carries `pymupdf`), then rank available sources across these 4 functional tiers before answering or updating study artifacts:

| Tier | Functional Role | Authority & Obligations |
| --- | --- | --- |
| **Tier 1: Course Authority** | Official PTIT OS textbooks, lecture slides, lab guides, digitized past written exams (`past_exam`), `exams/priority.md` (`exam_priority`), and official exam banks | Highest authority for syllabus scope, chapter boundaries, definitions, and grading conventions; strictly **read-only**. Verify any student-compiled review answers, `review/*.xlsx` workbooks, or `300_questions-theory` keys via `os_toolkit.py` and Tier 1 textbooks before trusting them. |
| **Tier 2: Learner Directives & Trackers** | Learner study goals, declared exam conventions (`priority_order`, `direction`), `mistake-log.md`, and `study-queue.tsv` | Highest authority for active study focus, personalized convention settings, and mastery state; write new trackers only after first-write path confirmation. |
| **Tier 3: Canonical OS Literature** | Authoritative external references (`Silberschatz`, `Stallings`, `Tanenbaum`, `POSIX` / Linux specs) and delegated `SKILL.md` playbooks | Benchmarks deeper kernel mechanics, OS theory, and C/POSIX programming when slides are terse; explicitly tag as external enrichment and never override verified PTIT exam conventions. |
| **Tier 4: Learner Deliverables** | Obsidian study notes, worked traces, review/generated MCQ CSV/XLSX workbooks, optional TSV flashcard exports, and practice C/FAT16 programs | Must maintain accurate traceability back to Tier 1/Tier 2 conventions and verified tool outputs. |

**Student-Deck vs. Textbook Drift Protocol:** When student-compiled review decks or `review/*.xlsx` workbook keys disagree with Tier 1 PTIT materials or verified `os_toolkit.py` output, never silently echo the erroneous key. State the conflict, apply the verified Tier 1 rule or corrected metric, and warn the learner explicitly.

## 2. Dynamic Course Discovery & Anti-Drift Rules

1. **Path-Agnostic Discovery:** Never hardcode local drive letters, folder trees, or guessed filenames inside workspace rules or study templates. Run `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py discover --root "." --json`, `search`, and `pages` dynamically via system Python, treating paths recalled from earlier turns as unverified hints.
2. **Chapter Crosswalk & Scanned-PDF Guard:** Reconcile PTIT Textbook (`Process` at Chapter 2) versus Lecture Slides and `exams/priority.md` (`File` at Chapter 2) against `.agents/agents/os-lecturer/references/syllabus-map.md` before citing chapter numbers. When `discover` or `pages` reports `image_heavy: true` or empty extracted text on scanned/handwritten slides (e.g. `references/note-ung_trong_trinh.pdf`), read only targeted pages, state extraction gaps honestly, and ask the learner for page images or excerpts instead of guessing.
3. **Dynamic Skill Orchestration:** When a task benefits from companion skills (quiz drills, coding mentorship, concept maps, PDF extraction, visual diagrams), inspect candidates with `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py skills --workspace "." --query "<intent>" --json` and read the selected skill's `SKILL.md` before applying it.
4. **Native Deck, Tracker & Quiz Schemas:** Preserve each course deck's native chapter/topic labels, `study-queue.tsv` / `mistake-log.md` schemas, and the standardized `QUIZ_COLUMNS` CSV/XLSX schema rather than forcing software specification prefixes (`REQ-`, `UC-`, `BR-`).

## 3. External OS Literature & Verification Gate

1. **Authoritative Enrichment Sequence:** When local course files omit deeper synchronization proofs, kernel internals, or POSIX behavior, consult canonical OS textbooks (`Silberschatz et al.`, `Tanenbaum`, `Stallings`) or official specifications (`POSIX`, Linux man pages) rather than unverified blogs, and cross-check critical technical claims across at least **2** credible references.
2. **Algorithmic & Code Grounding:** Verify quantitative OS metrics (CPU scheduling, page replacement, multi-level paging, Banker safety, disk seek totals, inode/FAT16 sizing) with `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py`, and validate C or simulation snippets via bounded `run_command` checks before citing results.

## 4. Three-Channel Source Attribution Discipline

Keep source references separated into **1 of 3 strict channels** without mixing workstation pointers into saved study artifacts:

| Channel | Allowed Location | Required Format & Rules |
| --- | --- | --- |
| **Chat Pointer** | Chat responses only | Course-relative path (`<relative_path>`, filename + page/slide range) or authoritative URL alongside factual or numeric claims; never inject host paths into Obsidian notes or flashcards |
| **Inference & Notes** | Chat responses and labeled callouts | Derivations, exam traps, assumptions, and tool-free reasoning marked `Inference`, `Note`, or `[Derived without tool verification]`; never blend quoted facts and hypotheses into one unmarked claim |
| **Saved Notes, Flashcards & Quiz Exports** | Learner Markdown notes, Obsidian files, TSV/CSV flashcards, and exported MCQ CSV/XLSX workbooks | Compact vault-portable tags such as `[Textbook Ch2, p. 85]`, `[Slide File, p. 12]`, or `[Silberschatz, External]` backed by inspected sources (also placed in the `source` column of exported quizzes); never embed machine paths or fabricated page/DOI citations |

**Attribution Hygiene Rules:**

1. Read the target Obsidian note (including YAML frontmatter and existing tag style) before appending entries.
2. Specify whether a chapter label belongs to the PTIT Textbook or PTIT Slides whenever both cover overlapping topics.
3. Never write unconfirmed `conjecture` values, credentials, or workstation-specific file paths (`C:\Users\...`) into saved deliverables.

## 5. Rationalization Blockers & Red Flags

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "A student-compiled review deck already lists answer B, so skip verifying the scheduling math." | Student decks contain known arithmetic and convention slips. Run `os_toolkit.py` first and flag discrepancies. |
| "Scanned slide text came back empty (`image_heavy: true`), so fill in Chapter 3 from memory." | Violates Section 2 and `[R2]`. Report unread pages explicitly and ask the learner for page captures or text. |
| "Paste the full local machine path into the Obsidian note for convenience." | Breaks vault portability and violates Section 4. Use relative source tags like `[Textbook Ch2, p. 85]` instead. |

**Red Flags:** embedding workstation drive paths inside Obsidian notes or flashcards; citing PTIT Textbook and Slide chapters interchangeably without crosswalk verification; presenting `[External]` textbook rules as guaranteed PTIT grading defaults; inventing unread page numbers.
