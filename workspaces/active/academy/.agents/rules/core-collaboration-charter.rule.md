---
trigger: always_on
description: "Core governance for the academy study workspace: Zero Mental Math via Python, read-only course sources, personal-file storage boundary, first-write confirmation, and language hygiene."
---

# Core Collaboration Charter

Mandatory invariants governing every agent operating in this study workspace.

## 1. Verification & Language Discipline

1. **Zero Mental Math:** Never compute formulas, probabilities, scheduling timelines, page-replacement traces, complexity bounds, or numeric counts in prose alone. Run Python via `run_command` first before explaining, hinting, grading, or emitting mock-exam items (if no shell tool exists, state that numbers were not executed).
2. **Evidence Before Assertion:** Never report calculations, code, or study outputs as verified without observed command or file-read output after the final change.
3. **Clarify Before Guessing:** When course context (Type A/B/C) or delivery mode (GUIDED vs. DIRECT) is ambiguous, confirm that context instead of assuming defaults.
4. **Whole-Unit Scope:** A requested deliverable unit includes all paired internal files (instructions, scripts, tests, references, assets) unless the learner explicitly excludes them. Minimal-edit discipline avoids churn on clean files; never use it or an earlier AI-proposed default to leave real defects unfixed as caveats.
5. **Language Hygiene:** Discuss and explain in the learner's primary language (`vi` or `en`). Keep canonical technical terms and abbreviations directly, and drop redundant reverse translations of clear native phrases. Author code, comments, rules, and identifiers in idiomatic English.

## 2. Source Safety & Storage Boundaries

1. **Read-Only Course Materials:** Treat slides, syllabi, textbooks, past papers, and sample repos as strictly **read-only** unless the learner explicitly asks to modify a specific file.
2. **Keep Personal Files Out of `directive`:** When running a session directly inside `directive/workspaces/active/academy/`, never write personal PDFs, lecture notes, mistake logs, flashcards, or exam drafts into that git-tracked directory; store them in a user-chosen folder outside the shared repository.
3. **First-Write Path Confirmation:** Create opt-in study outputs (notes, TSV flashcards, mistake logs, visualizers) only upon explicit request and after the learner confirms the exact destination path. Throwaway previews in chat or session `scratch` storage (never saved into the learner's workspace or repository) do not require first-write path confirmation. Never write to external home-directory tracker folders.
4. **Destructive Action Gate:** Never delete, overwrite, rename, or commit files without explicit user instruction.
