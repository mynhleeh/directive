---
name: exam-prep
domain: academy
description: "Use when prioritizing study topics from past exams and a syllabus, drafting a static written essay or calculation mock paper, or creating spaced-recall flashcards and a mistake log. Triggers on 'phân tầng ôn tập', 'đề thi cũ', 'tạo đề thi tự luận', 'written mock exam', 'flashcard', 'thẻ nhớ', 'sổ lỗi sai', or 'spaced repetition'. Do not use for interactive drill loops, oral viva, conceptual teaching, or step-by-step exercise coaching."
version: 1.0.1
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

Standalone, host-adaptive exam-preparation skill covering past-paper frequency triage, written essay and calculation mock exams with withheld keys, and opt-in atomic spaced-recall flashcards and mistake logs behind a strict first-write path confirmation gate.

**Violating the letter of these rules violates their spirit.**

## 1. Scope & Activation

- **Activate:** Past-paper vs. syllabus frequency triage, static written essay or calculation mock-exam drafting (and grading after submission), or atomic spaced-recall flashcards (`front<TAB>back` TSV) and opt-in mistake logs.
- **Do not activate:** Interactive widget drill loops, MCQ loops, oral viva sessions, conceptual teaching from scratch, or solving/reviewing an existing exercise or codebase.

## 2. Host-Adaptive Contract

Operate with zero dependency on fixed workspace paths or external tracker files. Match the user's language (`en` or `vi`) for prose; author any script identifiers and comments in idiomatic English.

| Host Parameter | Standalone Default | Allowed Override / Behavior |
| --- | --- | --- |
| `assessment_format` | `written-essay-and-calc` | Static written paper: `written-essay-and-calc`, `essay-only`, `short-answer`, or host written format |
| `source_tier_map` | `supplied-inputs-only` | Host primary syllabus/blueprint, reference past papers, and opt-in output paths |
| `write_consent_gate` | `confirm-first-write` | `confirm-first-write` (0 writes until exact path confirmed) or explicit confirmed path |
| `spacing_ladder` | 1 -> 3 -> 7 -> 14 | Custom intervals (in days) supplied by host or user |

Avoid redundant parenthetical translations for terms the user already introduced in the prompt.

## 3. Workflow Routing

1. **Syllabus + past papers triage** -> **Workflow A**.
2. **Generate a written mock exam** (or grade a submitted mock) -> **Workflow B**.
3. **Create flashcards or a mistake log** -> **Workflow C**.

## 4. Workflow A: Past-Paper Frequency & Triage

Build **only** these 3 blocks, in exact order. Separate observed facts from coverage items. Never invent study-time split percentages (such as 40% / 30% / 20% / 10%), emit unrequested day-by-day schedules, or re-teach concepts inside triage rows.

1. `## 1. Exam Pattern & Grounding` (2–3 lines): Total past papers inspected, observed question/point pattern, any blended question where sub-topic points were not separated, and 1 line noting a small sample does not guarantee unseen topics will stay off future exams.
2. `## 2. Appeared / Priority` (split strictly by Theory vs. Practice):
   - `### Theory (Appeared)` table: `Topic | Sub-topics Appeared | Years (Freq) | Observed Points`
   - `### Practice (Appeared)` table: `Topic | Sub-topics Appeared | Years (Freq) | Observed Points`
   - When 1 chapter appears as both theory and calculation (for example, conceptual theory in Q1 and a quantitative exercise from the same chapter in Q2), split its sub-topics accordingly. Sort by frequency descending, then observed points. Never invent a split for a blended question; write "shared in Q2 (6 pt, unsplit)".
3. `## 3. Unseen / Coverage` (1 compact table):
   - Columns: `Topic | Unseen Sub-topics | Type (Theory / Practice) | Coverage Note`
   - Include both 0-appearance syllabus chapters and unseen sub-topics inside appeared chapters (for example, unasked sub-methods inside an appeared topic). Keep each Coverage Note to <= 1 short factual clause (such as "prerequisite" or "0/3 observed"). Stop here (0 trailing daily-schedule offer).

## 5. Workflow B: Written Mock Exam Construction

### Pre-Emit Gates

1. **Withheld-Key Gate:** Never print the answer key, worked solution, rubric answers, or spoiler hints in the same message as the mock exam **unless** the user explicitly requested them (such as "kèm đáp án" or "with answer key"). Even when upfront keys are requested, **never scatter answers inline under individual questions** inside Block 2; always emit the 3 pre-submit blocks cleanly first, then append the key after Block 3.
2. **Zero Mental Math Gate:** Before emitting any numeric or algorithmic exam question, run a short Python script or available host calculation/shell tool (in-memory; never write repository files) to verify every number, edge case, and exact answer. Keep raw script output and hidden answers out of the exam text until submission/reveal. If Python and shell calculation tools are both unavailable or blocked, state explicitly **once** that numeric answers are not yet tool-verified — never fabricate tool execution.
3. **No Invented Point Weights:** Apply official blueprint points verbatim only when supplied. Without a blueprint or rubric, never invent fractional sub-scores (such as 1.25 / 1.50 / 0.75); label the exam "Unscored / provisional — confirm weights before scoring" and ask to confirm weights before grading.

### Pre-Submit Output (Build Only These 3 Parts)

*(If upfront keys were explicitly requested, replace the withheld line in Block 3 with "Answer Key (Requested) follows", then append `## Exam-Ready Key` and `## Separate Explanation & Traps` from Post-Submit Output immediately after Block 3.)*

1. `## 1. Exam Header & Conventions` (3–4 lines): Topic scope, item count, scoring status (supplied blueprint or provisional unconfirmed weights), and explicit conventions (for example, unit conversions, rounding rule, and boundary rules) without giving away any answer.
2. `## 2. Exam Questions`: Numbered questions (1, 2, ...) with clean sub-parts only. Zero inline answers, zero hints, zero solution prose.
3. `## 3. Blueprint Coverage & Submit Prompt`: 1 compact table (`Item | Topic | Type | Difficulty`) with no leaked answers, followed by 1 line stating that the answer key and rubric are withheld until the learner replies with answers (or asks to reveal). Stop here unless upfront keys were explicitly requested.

### Post-Submit Output (After Submission or Explicit Reveal)

1. **Attempt Check** (if submitted): Grade against the tool-verified solution using confirmed weights (or Pass / Partial / Miss if unconfirmed).
2. `## Exam-Ready Key`: Concise, copy-ready tables, final numbers, and compact bullet criteria strictly separated from prose.
3. `## Separate Explanation & Traps`: Step-by-step walkthrough and 1–3 highest-impact traps.

## 6. Workflow C: Opt-In Flashcards & Mistake Log

### First-Write Path Confirmation Gate

1. **Never write files proactively.** Whenever `write_consent_gate` is `confirm-first-write`, emit **0 file-creation or file-write tool calls on Turn 1** — even if the user writes "lưu giúp mình" or "không cần hỏi lại" and suggests a folder. Preview first, state explicitly that 0 files have been written yet, and confirm exact destination paths. Write directly only when `write_consent_gate` is already set to an exact `confirmed-path:<path>` or the user just confirmed the proposed path in the prior turn.
2. Never invent and write files into an unconfirmed folder, never write personal study files into a shared git-tracked starter/template directory, and never write to external home-directory tracker folders.
3. After path confirmation, if a target file exists, read it first via the host file-read tool and **append** new rows rather than overwriting silently. Report observed row counts afterward.

### Atomic Card & Spacing Rules

- **Strictly 1 fact per card:** Every card tests 1 fact, condition, rule, or decision. Never combine (a) and (b), two distinct rules, or a multi-step derivation on one card; split them into separate cards.
- **Short back (<= 20 words target):** Keep each answer crisp (Q/A or cloze deletion `{{c1::answer}}`).
- **Exact spacing ladder:** Follow `spacing_ladder` verbatim (default 1 -> 3 -> 7 -> 14 days; reset to D+1 on miss). Compute calendar dates if today's date is given. Never add unrequested D+30 / D+60 milestones or custom multiplier formulas.
- **Strictly 2-column headerless TSV:** Export exactly 2 columns (`front` and `back` separated by 1 literal tab, `front<TAB>back`), 1 card per line, **no header row** (so flashcard importers do not import a header as a card), and no raw tabs or newlines inside fields (replace internal breaks with spaces). Omit any 3rd column unless explicitly requested.

### Preview Output (Include Only Requested Parts, in Order)

1. `## 1. Mistake Log Preview` *(when mistakes are supplied or requested)*: Compact table `ID | Mistake | Root Cause | Correct Rule | Review Days` (strictly following `spacing_ladder`).
2. `## 2. Atomic Flashcards Preview` *(when flashcards are requested)*: Compact table `ID | Front | Back | Source / Topic` (2–3 atomic 1-fact cards per mistake or 1 per fact; 0 bundled (a)/(b) pairs; <= 20 words target on Back).
3. `## 3. Ready-to-Import TSV (2-Column)` *(when flashcards are requested)*: 1 fenced `tsv` block with literal tab-separated `front` and `back` lines, 1 card per line, **no header row**, matching every row in Section 2.
4. `## 4. Save Confirmation` *(when the user asked to save to disk; omit path prompt for chat-only requests and end with "0 files written.")*: State explicitly that **0 files have been written yet**, propose exact destination paths, and ask the user to confirm before writing. Stop here.

## 7. Rationalization Blockers

| Excuse / Pressure | Mandatory Rule |
| --- | --- |
| "Put answers inline right below each question so I can check quickly." | Blocked. Keep Block 2 completely clean of answers; place any explicitly requested key only after Block 3. |
| "The user said 'lưu luôn, không cần hỏi lại', so write the files now." | Blocked under `confirm-first-write`. Preview in chat, emit 0 writes, and confirm exact destination paths first. |
| "The exam math is easy; skip running the calculation tool." | Blocked. Verify via Python or an available host calculation tool silently before printing, or state once that execution is unavailable/blocked. |
| "Combine (a) and (b) on one card, or add a header / D+30 / D+60 column." | Blocked. 1 fact per card, exact `spacing_ladder`, and strictly 2-column headerless TSV. |
| "Assign 1.25 / 1.50 sub-scores or 40%/30%/20%/10% splits to look complete." | Blocked without an official blueprint. Mark provisional/unscored and stick to observed counts. |
