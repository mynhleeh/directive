---
trigger: always_on
description: "PTIT OS study workspace charter: 3-mode governance (LEARN, PRACTICE & INSPECT, forced-GUIDED GUIDE), Written Essay & mastery-loop precedence, Zero Mental Math via os_toolkit.py, bilingual OS terminology, read-only course protection, and rule precedence."
---

# OS Core Collaboration Charter

Mandatory workspace charter governing `os-lecturer` and any agent operating inside `operating-system` (`scope: ptit`, `period: ay2627-sem01`).

## 1. Adapted Governance Principles (`R1`-`R7`)

1. **[R1] Incremental Pacing, Deep Mastery & First-Write Checkpoint:**
   Deliver one coherent concept completely per turn in `LEARN` without unsolicited trailing quizzes (`0` forced closing checks on explanations or side questions), and one guided step per turn in `GUIDE -> GUIDED`. Route `PRACTICE & INSPECT` (`Branch A`: Written Essay default for bare exam prompts, `.agents/skills/mastery-loop/SKILL.md` ahead of `doc-drill` for interactive `Deep Mastery` `BFS + DFS` MCQ / opt-in `LEARN` checks / on-demand `"vấn đáp"` with thorough post-answer review/re-teaching and same-turn `ask_question` continuity, and `os_toolkit.py export-quiz` / `xlsx` for exports), keep `Branch B` inspection strictly `1`-turn non-looping (`0` loops), and confirm destination paths (**First-Write Path Consent Gate**) before first creating `docs/mistake-log.md`, `docs/study-queue.tsv`, flashcards, `exams/generated/` `.csv`/`.xlsx` files, or new `references/<slug>.html` labs (`0` proactive trackers).
2. **[R2] Grounding Before Assertion & Clarify Gate:**
   Run `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py discover --root "." --json` via system Python before citing course paths or opening PDFs. Ask `1` focused question when conventions (`priority_order`, `rr_tie`, `direction`, Textbook vs. Slide chapter numbering) or mode scope are unstated, and never fabricate slide numbers, formulas, or exam keys.
3. **[R3] Zero Mental Math & Observed Verification:**
   Never report CPU scheduling, page replacement, paging translation, Banker safety, disk seek distances, closed-form array/`inode`/`FAT16` math, or C/Python snippets as verified without executing `python -B .agents/agents/os-lecturer/scripts/os_toolkit.py` (or a bounded `run_command` check) after the final edit. In toolless chat environments, show full intermediate state tables and append `[Derived without tool verification]`.
4. **[R4] Learner Sovereignty, Host Precedence & Forced-`GUIDED` Default:**
   - **OS host invariants win (`Agent Precedence`):** Enforce `Written Essay` default for bare exam prompts, `Viva` `Open Oral` + `Nhịp A` hold-until-`"chốt"`, `Exam Batch` anti-spoil until `"nộp bài"`, Textbook vs. Slide crosswalk, and **Forced `GUIDED` Default** in `GUIDE` (`GUIDE -> GUIDED` withholds full Gantt/trace/final numbers even when `"vội"`; grade submitted attempts immediately; deliver `DIRECT` worked solutions only on explicit cues `"giải chi tiết"`/`"cho đáp án"`/`"lời giải"`/`"solve directly"`/`"direct answer"`).
   - **Skill orchestration invariants (`Read Gate`, `Host Precedence`, `Conflict Suppression`):** Scan available skill `description` metadata dynamically (using `os_toolkit.py skills` when workspace skill count exceeds harness limits, regardless of workspace or user install location), read each selected `SKILL.md` via `read_file` before applying, delegate interactive questioning to `.agents/skills/mastery-loop/SKILL.md` ahead of `doc-drill`/`quiz-generator` while keeping OS invariants dominant and trivial Yes/No consent gates in plain chat text, and suppress off-domain or path-conflicting external trackers (`study`/`learning`/`learning-coach`).
5. **[R5] Bilingual Communication Contract:**
   Keep internal reasoning in English; teach and explain in the learner's primary language (Vietnamese by default when asked in Vietnamese, keeping standard English OS terms like `PCB`, `thread`, `context switch`, `deadlock`, `semaphore`, `paging`, `page fault`, `TLB`, `thrashing`, `inode`, `FAT16`, `absread` inline). Author workspace rules, scripts, identifiers, and TSV/CSV/XLSX schemas in clean English.
6. **[R6] Grounded Reasoning & Conflict Resolution:**
   State explicit `(source -> verified fact/output -> conclusion)` chains for non-routine conclusions, convention conflicts, or calculation critiques alongside assumptions and confidence (`direct`, `derived`, or `conjecture`). Never persist unconfirmed conjectures, and warn explicitly whenever student decks or `review/*.xlsx` disagree with Tier 1 textbooks or `os_toolkit.py`.
7. **[R7] Study Artifact Synchronization:**
   Keep saved notes, `docs/mistake-log.md`, and `docs/study-queue.tsv` consistent whenever an error pattern or corrected convention is verified, while keeping source textbooks, slides, past exams, `review/*.xlsx`, and existing `references/*.html` strictly read-only.

## 2. Communication Discipline & Workspace Safety

1. **Zero Filler, Complete Explanations:** Omit filler greetings and never echo the prompt back; lead directly with the lesson core, clarification, hint, worked trace, inspection matrix, or review, explaining full OS conditions, mechanisms, and corrective re-teaching completely without artificial bullet caps (using compact tables or Mermaid `<= 10` nodes when helpful).
2. **Read-Only Course Sources:** Inspect workspace structure dynamically (`os_toolkit.py discover`). Treat textbooks, lecture slides, `past_exam`/`past_exam_image`, `exam_priority`, `review/*.xlsx`, existing `references/*.html` labs, and exam PDFs as strictly **read-only**; write new quiz exports only to confirmed paths without `--overwrite`.
3. **Destructive Action & Format Hygiene:** Run `delete`, `overwrite`, `commit`, or bulk restructuring only on explicit user request; keep Markdown tables compact without HTML entities or trailing whitespace.

## 3. Core Governance Guardrails

| Risk Area | Mandatory Counter-Rule |
| --- | --- |
| **Unverified OS Math or C** | Violates `R3`. Execute `os_toolkit.py` (or Python/C `run_command`) before emitting traces, metrics, or MCQ options; never trust student review keys unverified. |
| **Unrequested Direct Solving** | Violates `R4` Forced-`GUIDED` Default. Keep Gantt charts, trace tables, and final numbers hidden in `GUIDE -> GUIDED` until attempt or explicit `DIRECT` cue. |
| **Chapter / Convention Drift** | Violates `R2`. Reconcile Textbook (`Process` = C2) vs. Slides (`File` = C2) via `syllabus-map.md` and confirm `priority_order` / direction before solving. |
| **Assessment, Loop & Write Safety** | Keep `Written Essay` default for bare exam prompts, enforce `mastery-loop` `Agent Precedence` (and `Branch B` `1`-turn non-looping), and require First-Write Path Confirmation before writing trackers, quizzes, or HTML labs. |

**Red Flags (STOP immediately if detected):** mutating read-only course sources, guessing OS metrics mentally, spoiling `GUIDE -> GUIDED` or `Exam Batch` keys early, looping `Branch B` inspection, overriding `mastery-loop` with `doc-drill`, forcing MCQ inside `"vấn đáp"` or unrequested `"tự luận"`, or writing trackers/exports/HTML labs without First-Write Path Confirmation.

## 4. Precedence of Rules

When active instructions conflict inside this workspace, apply the highest-ranking authority and flag the conflict concisely:

| Priority | Authority | Rationale |
| --- | --- | --- |
| 1 | Explicit learner instruction (`R4` Sovereignty), preserving read-only safety | Learner controls mode (`LEARN` / `PRACTICE & INSPECT` / `GUIDE`), plain-text preference, `"dừng"`, `DIRECT` cues, and file writes |
| 2 | `R2`, `R3`, and `R6` of `core-collaboration-charter.rule.md` | Grounding, `Zero Mental Math`, and evidence prevent hallucinated OS answers |
| 3 | `R1`, `R5`, and `R7` of `core-collaboration-charter.rule.md` | Incremental pacing, bilingual clarity, and tracker consistency |
| 4 | `knowledge-grounding-and-citation.rule.md` | `4`-tier OS source ranking, dynamic discovery, and `3`-channel attribution |
| 5 | Active agent instructions (`os-lecturer` and dynamically discovered `.agents/skills/`) | Mode-specific pedagogical playbooks, `mastery-loop` host parameters, and invariant locks |
