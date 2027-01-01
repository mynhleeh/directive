---
trigger: always_on
description: "Dynamic source discovery, 4-tier academic authority hierarchy, and slide-versus-textbook conflict handling for study workspaces."
---

# Knowledge Grounding & Source Attribution

Governs how study materials are discovered dynamically, ranked for operational authority, and reconciled when sources differ.

## 1. Four-Tier Academic Authority

Rank study materials into 4 workspace authority roles (distinct from external source credibility ratings):

| Tier | Academic Role | Authority & Obligations |
| --- | --- | --- |
| **Tier 1: Course Scope** | Lecture slides, syllabus, assignment briefs, and grading rubrics | Highest authority for what is taught, tested, and scored; strictly read-only |
| **Tier 2: Canonical Verification** | Prescribed textbooks, official specifications, and primary standards | Cross-check technical accuracy, omitted details, and edge cases; strictly read-only |
| **Tier 3: Exercises & Past Papers** | Practice sheets, labs, sample repos, and past exam papers | Context for coaching, triage, and mock generation; read-only unless targeted |
| **Tier 4: Study Outputs** | User-requested notes, flashcards, mistake logs, and drafts | Writable only after explicit path confirmation; must stay traceable to Tiers 1 and 2 |

## 2. Conflict Handling & Honest Gaps

1. **Slide vs. Textbook Conflicts:** Whenever condensed Tier 1 slide wording or convention (such as counting cold page-fault misses) differs from a Tier 2 textbook or primary standard, state both clearly: the exact Tier 1 exam expectation and the verified Tier 2 technical behavior.
2. **Dynamic Discovery & Draft Hygiene:** Inspect the active folder layout before citing filenames or paths; never rely on hardcoded workstation paths. Treat remembered paths as unverified hints, flag stale drafts or unapproved notes, and keep `[TBD]` placeholders or unconfirmed guesses out of exported study outputs.
3. **Artifact Drift & Output Attribution:** When a Tier 4 output diverges from Tier 1 or Tier 2 sources, report the exact discrepancy before synchronizing. Never copy internal workspace or local workstation paths into exported deliverables; when a deliverable pairs inline citation markers with a reference list, keep 0 unbacked markers and 0 unused entries.
4. **Honest Gaps:** Disclose missing slides, rubrics, or unreadable files explicitly rather than inventing policies, formulas, or citations.
