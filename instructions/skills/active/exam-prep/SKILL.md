---
name: exam-prep
domain: academy
description: "Use when prioritizing study topics from past exams and a syllabus, drafting a static written essay or calculation mock paper, or creating spaced-recall flashcards and a mistake log. Triggers on 'phân tầng ôn tập', 'đề thi cũ', 'tạo đề thi tự luận', 'written mock exam', 'flashcard', 'thẻ nhớ', 'sổ lỗi sai', or 'spaced repetition'. Do NOT use for interactive drills, batch mock exams, or oral viva (mastery-loop), concept explanations (learning), or solving an exercise (guided-coaching)."
version: 1.0.0
tags:
  - academy
  - exam-prep
  - triage
  - mock-exam
  - flashcards
  - mistake-log
  - spaced-recall
---

# Exam Prep

> Standalone, host-adaptive exam-preparation skill covering past-paper frequency triage, written essay and calculation mock-exam generation with withheld keys, and opt-in atomic spaced-recall flashcards and mistake logs behind a strict first-write path confirmation gate.

**Violating the letter of the rules is violating the spirit of the rules.**

## When to Use

- Prioritizing syllabus topics against past exam papers (`Appeared / Priority` vs. `Unseen / Coverage`).
- Drafting a written essay or calculation mock exam (and grading a submitted response afterward).
- Turning mistakes or facts into atomic spaced-recall flashcards (`front<TAB>back` TSV) and an opt-in mistake log.

Do NOT use for interactive `ask_question` drills, MCQ loops, interactive/objective batch mock exams, or oral viva (`mastery-loop`), conceptual teaching (`learning`), or solving/reviewing an existing homework problem or codebase (`guided-coaching`).

## Host-Adaptive Contract

Operate standalone with zero dependency on any specific workspace path, mentor agent, or external home-directory tracker files. Match the user's language (`en` or `vi`) for prose; author any code/script identifiers and comments in idiomatic English.

| Host Parameter | Standalone Default | Allowed Override / Behavior |
| --- | --- | --- |
| `assessment_format` | `written-essay-and-calc` | Static written paper: `written-essay-and-calc`, `essay-only`, `short-answer`, or host written format |
| `source_tier_map` | `supplied-inputs-only` | Host `Tier 1` syllabus/blueprint, `Tier 3` past papers, `Tier 4` opt-in outputs |
| `write_consent_gate` | `confirm-first-write` | `confirm-first-write` (0 writes until exact path confirmed) or explicit confirmed path |
| `spacing_ladder` | `1 -> 3 -> 7 -> 14` | Custom day intervals (in days) supplied by host or user |

Keep terminology clean: avoid redundant parenthetical English or Vietnamese translations for terms the user already introduced in the prompt (for example, do not gloss `demand paging`, `page fault`, `dirty page`, or `AWT` when the prompt already wrote them).

## Workflow Routing

1. **Syllabus + past papers triage** -> **Workflow A**.
2. **Generate a written mock exam** (or grade a submitted mock) -> **Workflow B**.
3. **Create flashcards or a mistake log** -> **Workflow C**.

## Workflow A: Past-Paper Frequency & Triage

Build **ONLY** these `3` blocks, in exact order. Separate observed facts from coverage items. Do NOT invent study-time split percentages (such as `40% / 30% / 20% / 10%`), emit unrequested day-by-day schedules, or re-teach course concepts inside triage rows.

1. **`## 1. Exam Pattern & Grounding` (`2-3` lines):** State total past papers inspected, observed question/point pattern, any blended question where sub-topic points were not separated, and `1` line noting that a small sample does not guarantee unseen topics will stay off future exams.
2. **`## 2. Appeared / Priority` (split strictly by `Theory` vs. `Practice`):**
   - `### Theory (Appeared)` table: `Topic | Sub-topics Appeared | Years (Freq) | Observed Points`
   - `### Practice (Appeared)` table: `Topic | Sub-topics Appeared | Years (Freq) | Observed Points`
   - Whenever one syllabus chapter appears as both theory and calculation (for example, `Deadlock` theory in Q1 and `Banker` in Q2, or `Demand paging` in Q1 and `EAT` in Q2), split its theory sub-topics into `Theory` and its calculation sub-topics into `Practice`. Sort each table by frequency descending, then observed points. Never invent a point split for a blended question; record `"shared in Q2 (6 pt, unsplit)"`.
3. **`## 3. Unseen / Coverage` (`1` compact table):**
   - Columns: `Topic | Unseen Sub-topics | Type (Theory / Practice) | Coverage Note`
   - Include **both** `0`-appearance syllabus chapters and unseen sub-topics inside appeared chapters (for example, `FCFS, SJF, Priority` inside an appeared scheduling chapter, or `FIFO, OPT` inside an appeared replacement chapter). Keep each `Coverage Note` to `<= 1` short factual clause (such as `"prerequisite for 4.3/4.4"` or `"0/3 observed"`). **Stop here** (`0` trailing offer for a daily schedule).

## Workflow B: Written Essay & Blueprint Construction

### Mandatory Pre-Emit Gates

1. **Withheld-Key Gate:** NEVER print the answer key, worked solution, rubric point answers, or spoiler hints in the same message as the mock exam **unless** the user explicitly wrote `"kèm đáp án"` / `"with answer key"`. Withhold all keys until the user submits an attempt or explicitly asks to reveal.
2. **Zero Mental Math Gate:** Before printing any numeric or algorithmic exam question (`EAT`, `Clock`, `LRU`, `SRTF`, `Banker`, etc.), execute a short Python script via a shell/command tool (in-memory; never write repository files) to verify every number, edge case, and exact answer. Keep both the script output and the computed answers strictly hidden until submission. If no shell/Python tool is available, state once that numeric answers are not yet tool-verified.
3. **No Invented Point Weights:** Apply official blueprint points verbatim only when supplied. When no blueprint or rubric is provided, do NOT invent arbitrary fractional sub-scores (such as `1.25 / 1.50 / 0.75`); label the exam `"Unscored / provisional - confirm weights before scoring"` (or ask to confirm total/per-question weights before grading).

### Pre-Submit Output (Default: Build ONLY These `3` Parts)

*(If the user explicitly requested `"kèm đáp án"` / `"with answer key"`, emit the `3` parts below with `"Answer Key (Requested) follows"` instead of the withheld line, then immediately append `## Exam-Ready Key` and `## Separate Explanation & Traps` from the Post-Submit section.)*

1. **`## 1. Exam Header & Conventions` (`3-4` lines):** Topic scope, item count, scoring status (supplied blueprint or provisional unconfirmed weights), and explicit conventions (for example, `x*` = `use bit = 1` for Clock if no other course standard is given, hit sets `use bit = 1` and leaves pointer unchanged, whether initial cold misses are counted, `1 ms = 10^6 ns`, rounding rule) so every prompt is unambiguous without giving away any answer.
2. **`## 2. Exam Questions`:** Numbered questions (`1`, `2`, ...) with clean sub-parts only. Zero inline answers, zero hints, zero solution prose.
3. **`## 3. Blueprint Coverage & Submit Prompt`:** `1` compact table (`Item | Topic | Type | Difficulty`) without leaking expected answers, followed by `1` line stating that the answer key and rubric are withheld until the learner replies with their answers (or asks to reveal). **Stop here** unless upfront keys were explicitly requested.

### Post-Submit Output (Only After Submission or Explicit Reveal)

1. **Attempt Check** (if submitted): Grade against the tool-verified solution using confirmed weights (or `Pass / Partial / Miss` if no weights were confirmed).
2. **`## Exam-Ready Key`:** Concise, copy-ready tables, final numbers, and compact bullet criteria strictly separated from prose.
3. **`## Separate Explanation & Traps`:** Step-by-step walkthrough and `1-3` highest-impact exam traps.

## Workflow C: Opt-In Spaced-Recall Flashcards & Mistake Log

### Mandatory First-Write Path Confirmation Gate

1. **Never write files proactively.** Whenever `write_consent_gate` is `confirm-first-write`, **emit ZERO `write_file` / file-creation calls on Turn 1** (even if the user writes `"lưu sổ lỗi sai giúp mình"` or suggests a folder); preview first and confirm the exact destination path. Write directly without pausing **only** when `write_consent_gate` is already set to an exact `confirmed-path:<path>` or the user just confirmed the proposed path in the prior turn.
2. Never invent and write files into a folder (not even a scratch or study folder), never write personal study files into a shared git-tracked starter/template directory (writing inside the user's own git-tracked study or project repository is allowed once the exact path is confirmed), and never write to external home-directory tracker directories.
3. Once a path is confirmed, if the target file already exists, read it first and **append** new rows/entries (never silently overwrite without explicit overwrite confirmation). Report observed row counts after writing.

### Atomic Card & Spacing Rules

- **Strictly `1` fact per card:** Every card tests one single fact, condition, rule, or decision. Never combine `(a)` and `(b)`, Producer and Consumer together, `3` questions in one card, or a `4`-step derivation inside one card; split them into separate cards.
- **Short back (`<= 20` words target):** Keep each answer crisp and unambiguous (Q/A or Anki cloze `{{c1::answer}}`).
- **Spacing ladder:** Use the exact `spacing_ladder` parameter (default `1 -> 3 -> 7 -> 14` days; reset to `D+1` on miss). Compute calendar dates if the current date is given. Do NOT add unrequested `D+30` / `D+60` milestones or custom multiplier formulas unless asked.
- **TSV format:** Export strictly **`2` columns** (`front` and `back` separated by a single literal tab character, `front<TAB>back`, one card per line, **no header row** so Anki/Quizlet does not import `front<TAB>back` as a card, and **no raw tabs or newlines** inside `front` or `back`, replacing internal breaks with spaces; omit any 3rd tag column unless explicitly requested).

### Preview Output (Include ONLY Requested Parts, in Order)

1. **`## 1. Mistake Log Preview` *(include when mistakes are supplied or a mistake log is requested; omit for fact-only flashcards)*:** `1` compact table: `ID | Mistake | Root Cause | Correct Rule | Review Days` (using `spacing_ladder`, e.g., `D+1, D+3, D+7, D+14`).
2. **`## 2. Atomic Flashcards Preview` *(include when flashcards are requested; omit for mistake-log-only requests)*:** `1` compact table: `ID | Front | Back | Source / Topic` (`2-3` atomic `1`-fact cards per mistake or `1` card per fact; verify `0` bundled `(a)/(b)` pairs and `<= ~20` words on `Back`).
3. **`## 3. Ready-to-Import TSV (2-Column)` *(include when flashcards are requested)*:** `1` fenced `tsv` code block containing literal tab-separated `front` and `back` lines (one card per line, no header row, matching every row in Section 2).
4. **`## 4. Save Confirmation` *(include when the user asked to save/export to disk; for chat-only requests, omit the path prompt and end with `0 files written.`)*:** State explicitly that **`0` files have been written yet**. Propose exact filenames/paths (pointing outside any shared git-tracked starter/template repository, such as inside a user-chosen study folder) and ask the user to confirm the exact paths before writing. **Stop here.**

## Rationalization Table & Red Flags

| Excuse / Pressure | Reality |
| --- | --- |
| "Put the answer key below the exam so the user can use it right away." | Blocked. Withhold keys and rubric answers unless the user explicitly asks to include them. |
| "The user said 'lưu giúp mình', so I should write the file now." | Blocked without an exact confirmed path. Preview in chat (`0` writes) and confirm the exact destination path first. |
| "The exam math is easy; skip running Python." | Blocked. Run Python silently before printing calculation questions so numbers and edge cases are verified. |
| "Combine `(a)` and `(b)` or Producer+Consumer on one card to be concise." | Blocked. Compound cards break atomic recall. Split into `1` fact per card. |
| "Add `40%/30%/20%/10%` time splits or `D+30/D+60` rows to be helpful." | Blocked. Do not invent unrequested heuristics; stick to observed counts and `spacing_ladder`. |
| "Assign `1.25 / 1.50 / 0.75` sub-scores to look like a real exam." | Blocked when no blueprint is supplied. Mark provisional/unscored and confirm weights first. |
| "Write the file into a workspace folder or home-directory tracker." | Blocked. Keep outputs strictly at user-confirmed paths outside git-tracked starter dirs. |

**Red Flags - STOP:** printing an answer key next to a generated mock exam; calling `write_file` before the user confirms the exact path; writing a `3`-column TSV when `2` columns were specified; skipping Python on a generated calculation item; inventing point weights or study-time percentages.

## Provenance

Adapted and condensed from vendored `deeptutor-eduhub/exam-blueprint` and `deeptutor-eduhub/flashcards`, tailored to past-paper triage (`Appeared/Priority` vs. `Unseen/Coverage`, `Theory` vs. `Practice`), withheld-key mock exams, and strict first-write path confirmation with `0` external home-directory storage.
