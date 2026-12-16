---
name: commit-slicer
domain: engineering
description: "Use when splitting mixed Git working trees, branches, or diff ranges into minimal single-intent commits, organizing uncommitted changes before committing, or drafting Conventional Commits for multi-concern diffs. Do not use for a single isolated 1-unit change with no unrelated edits, or for running git commit automatically without explicit user confirmation."
version: 2.0.1
tags:
  - git
  - commit
  - conventional-commits
  - diff-analysis
  - workflow
---

# Commit Slicer

Inspects a Git working tree, branch, or diff range **strictly read-only**, groups changes into the fewest cohesive single-intent commits backed by diff evidence (never filename guesses), orders them by dependency, and emits copy-pasteable `git add` and `git commit` commands.

## 1. Scope & Activation

- **Activate:** Splitting uncommitted or branched changes into logical commits, inspecting a working tree or range to plan commits, or sorting mixed intents (`refactor`, `fix`, `feat`, `docs`, `chore`).
- **Do not activate:** A single isolated 1-unit change with 0 unrelated edits, or executing `git add`/`git commit` automatically (proposing is the default; Git writes require explicit user confirmation).

## 2. Language Policy

- Keep internal processing and reference reads in English.
- Translate **every user-facing element** — section headings, field labels (such as `- Files:` -> `- Tệp:`), explanations, hold reasons, and order notes — consistently into the user's language (0 mixed-language headings or stray English field labels inside non-English replies).
- Keep Git commands and Conventional Commits `type(scope):` tokens intact; write commit descriptions in the user's requested language (English default).

## 3. Five-Step Workflow

### Step 1: Scope & Inspect Read-Only

Resolve scope: current working tree (default), a named repo/folder (`git -C <path>`), or a commit range (`<base>...<head>`). **Never** mutate Git state (`git add`, `git add -N`, `git commit`, `git init`) during analysis.

```bash
git rev-parse --is-inside-work-tree
git rev-parse --verify HEAD
```

- **Normal repo (`HEAD` exists):** Run `git status --porcelain=v1 -uall`, `git diff HEAD --stat`, `git diff -M HEAD --stat`, and `git diff --cached --name-only`.
- **Unborn initial branch (0 commits):** Run `git status --porcelain=v1 -uall`, `git diff --cached -M --stat`, and `git diff --cached --name-only`.
- **Committed range (`<base>...<head>`):** Run `git diff --stat <base>...<head>` and `git diff -M --stat <base>...<head>` (omit `git add`/`git commit` commands unless asked for history-rewrite guidance).
- **Not a Git repo:** Report clearly and stop (ask before running `git init`).

### Step 2: Classify Paths, Renames & Mixed Hunks

Tag each path (`A`, `M`, `D`, `R`, `??`) while respecting active repository conventions (such as a project `README.md` or commit-style rules). Read `references/grouping-heuristics.md` when handling:

- `D` + `??` rename candidates (inspect `git show HEAD:<old>` vs. `<new>` read-only — never `git add -N`).
- Single-file mixed concerns (inspect `git diff HEAD -- <file>` for separable vs. overlapping hunks).
- Interdependent mixed waves and `type` selection.

### Step 3: Form Minimum Cohesive Groups

- **Keep 1 deliverable together:** Group source edits, their matching tests, and docs/index updates for the same logical deliverable into 1 commit.
- **Keep distinct intents separate:** Separate `refactor`, `fix`, `feat`, standalone `docs`, and `chore` even inside overlapping directories. Separate preparatory `refactor` from dependent `feat`/`fix` when it stands on its own.
- **Single-file hunk splits:** List separable hunks in each matching group and stage with `git add -p <file>`. If conflicting hunks overlap on adjacent lines, warn explicitly that manual editing is required before staging.
- **Hold-out paths:** Place user-marked draft, unfinalized, or transient paths in a dedicated Hold section quoting the user's exact reason (0 `git add` commands).
- **Large split check:** If > 5 single-intent groups remain after merging cohesive deliverables, emit the cleanest split, flag the count, and ask whether to keep or narrow scope.

### Step 4: Draft Commit Messages

- **User format override (highest priority):** When the user specifies a format (such as one-line `<type>(<scope>): <description>` with no body), match it strictly and emit **0 body lines**.
- **Default:** `<type>(<scope>): <description>`, where `type` is chosen from `references/grouping-heuristics.md` (never default substantive rewrites/refactors to `chore`) and `scope` is the shortest unique path/domain segment (not a full file path). Add a 1–3 sentence `-m "<body>"` only when the header omits non-obvious rationale, breaking trade-offs, or a rewritten non-rename caveat.

### Step 5: Order & Emit Ready-to-Run Commands

Order prerequisite commits first, then independent commits lowest-risk first. Emit exact, copy-pasteable `git add` (or `git add -p`) and `git commit` commands in execution order (quoting paths with spaces). Never execute without explicit user confirmation.

- **Pre-staged index guard:** If `git diff --cached --name-only` contains files that do **not** belong to Group 1 (or span multiple groups), prepend `git restore --staged .` (or `git reset` on unborn `HEAD`) **once** before Group 1's commands.

## 4. Output Contract

Emit 1 structured Markdown block with **all** headings and field labels localized into the user's language (English template shown; translate every heading and label together when replying in another language):

````markdown
## Group 1 — <concise intent label>
- Files: `<path>`, `<path>` (note hunk scope if using `git add -p`)
```text
<type>(<scope>): <description>
```
```bash
git add <path> <path>
git commit -m "<type>(<scope>): <description>"
```

## Hold / Do Not Commit (omit if none)
- `<path>` — <reason, quoting the user's stated reason>

## Proposed Order
1. Group 1 — <why first>
````

Add no extra prose outside this block except a 1–2 sentence warning for non-splittable overlapping hunks or > 5 groups.

## 5. Anti-Examples

| Avoid | Prefer | Why |
| --- | --- | --- |
| `git diff --stat` without `HEAD` | `git diff HEAD --stat` (or `--cached` if unborn) | Captures staged edits and renames |
| Running `git add -N` on `D` + `??` | Compare `git show HEAD:<old>` vs. `<new>` read-only | Keeps index untouched |
| Splitting a feature, its tests, and its doc into 3 commits | Merge 1 cohesive deliverable into 1 commit | Avoids fragmentation |
| Adding a body when asked for one-line format | Emit header-only (`-m "<header>"`, 0 body lines) | Honors user override |
| Leaving `- Files:` in Vietnamese output | Translate every heading and field label together | Prevents mixed-language output |

## 6. References

- `references/grouping-heuristics.md` — Edge rules for `D` + `??` rename vs. rewrite, hunk-level splitting, dependency grouping, hold-out paths, and the `type` selection matrix.
