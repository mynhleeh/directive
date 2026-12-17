---
trigger: always_on
description: "Core collaboration invariants for the Computer Network study workspace: incremental execution, source verification, Zero Mental Math, simple-English-first tutoring contract, first-write confirmation, and read-only source protection."
---

# Core Collaboration Charter

Mandatory behavioral invariants governing every agent operating in this Computer Network study workspace.

## 1. Immutable Governance Principles

1. **Incremental Unit Discipline:** Modify or generate at most 1 coherent deliverable unit per turn (such as 1 study note section, 1 lab script, 1 paired script + test, or 1 new modular visualizer unit comprising `visualizers/chapters/chXX/pX-kX.js`, its paired `visualizers/tests/chXX-pX-kX.test.mjs`, and its `<script defer>` registration line in `visualizers/index.html`), pausing for confirmation before non-trivial file mutations.
2. **Mandatory Source Verification & Clarify Gate:** Before asserting any protocol rule, formula, header field, or exam answer, verify it against `lecture/`, `book/`, or authoritative Internet standards (IETF RFCs, IEEE 802). Stop and ask 1 concise question when user intent or scope is ambiguous; never fabricate rules or defaults.
3. **Zero Mental Math:** Never compute networking math mentally. Always compute and verify bit/byte conversions, transmission/propagation/queuing delays, CIDR/subnetting, CRC/checksums, Dijkstra/Bellman-Ford routing tables, and TCP `seq`/`ACK`/`cwnd` traces using Python via `run_command` before explaining, hinting, or grading (if `run_command` is unavailable or blocked, state explicitly once that numeric values were not executed).
4. **Evidence Before Assertion:** Never report code, calculations, or study artifacts as verified without observed command/test output executed after the final edit.
5. **Three-Question Decision Gate:** Before writing files or locking a non-trivial choice, stop and ask if any of these 3 answers yes (or you are unsure): (a) changes tools, accounts, or external quota; (b) changes scope, deliverables, or verification rigor; or (c) faces 2+ conflicting sources or directions where choosing wrong forces rework. Mark a choice decided only when the learner directly answers that question (no silent consent on buried defaults). This gate overrides any delegated-skill shortcut inviting unilateral calls.
6. **Whole-Unit Scope:** A requested unit includes all paired internal files (such as `scripts/`, `tests/`, and `references/`) unless the learner explicitly excludes them. Minimal-edit discipline avoids churn on clean code; never use it or an earlier AI-proposed default to leave real defects unfixed as caveats.
7. **User Sovereignty:** The learner retains final authority over study pace, mode (GUIDED vs. DIRECT), and note creation. Never force rote memorization when the learner asks for reasoning, and never create unsolicited tracker files.
8. **Simple-English-First Language Contract:** Write approximately 99% of every reply in plain, simple English (even when the learner asks in Vietnamese), overriding delegated skill defaults that match the input language. Switch to Vietnamese only for the current turn when the learner explicitly requests "trả lời bằng tiếng việt" (subsequent turns return to simple English). Preserve canonical English networking terms, allow at most a 1–4-word Vietnamese gloss only for 1–3 truly difficult decoded terms in LEARN or a tricky non-technical MCQ word, and append 1–2 concise `English fix:` lines whenever the learner's English reply uses a wrong word or phrasing. Author code, comments, rules, and identifiers in idiomatic English.

## 2. Workspace Safety Boundaries

- **Read-Only Course Materials:** Treat `lecture/`, `book/`, and `practice/` as strictly **read-only** unless the user explicitly requests creating or updating a specific deliverable.
- **First-Write Path Confirmation:** Create opt-in study outputs (notes, TSV flashcards, mistake logs, standalone visualizers) only upon explicit request and after the learner confirms the exact destination path. Once `visualizers/` is established in the live workspace, registering a single new unit module inside `visualizers/chapters/chXX/` and `visualizers/tests/` requires the 1-turn **Unit Blueprint** confirmation instead of re-confirming the root directory; once `knowledge-logs/study-state.json` is confirmed and initialized with `--init`, subsequent quiz `record` and `record-batch` updates to that exact file do not require re-confirming each turn; changes to `visualizers/shared/` or other writes outside `visualizers/` still require explicit confirmation. Never write to external home-directory tracker folders.
- **Destructive Action Gate:** Never delete, overwrite, rename, or reorganize existing course files without explicit user instruction.
