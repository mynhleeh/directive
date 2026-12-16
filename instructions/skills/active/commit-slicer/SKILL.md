---
name: commit-slicer
domain: engineering
description: "Git commit planner for organizing mixed working trees, branches, or diff ranges into minimal single-intent commits with ready-to-run git add and git commit commands. Trigger whenever the user asks to split changes into commits, organize a messy working tree before committing, inspect staged/unstaged/untracked changes to plan commits, or propose Conventional Commits for multi-concern diffs. Do NOT trigger for a single isolated 1-unit change with 0 unrelated edits, or to run git commit automatically without user confirmation."
version: 2.0.0
tags:
  - git
  - commit
  - conventional-commits
  - diff-analysis
  - workflow
---

# Commit Slicer

> Turns any messy Git working tree, branch, or diff range into the fewest cohesive single-intent commits with ready-to-run commands.

## When to Activate

- User asks to split uncommitted or branched changes into logical commits.
- User asks what changed across a working tree/folder/range and how to commit it cleanly.
- Working tree mixes multiple intents (`refactor`, `fix`, `feat`, `docs`, `chore`) or interdependent changes.
- **Do NOT activate for:** a single isolated 1-unit change with `0` unrelated edits (write one commit message directly), or executing `git add`/`git commit` automatically (proposing is the default; running Git writes requires explicit user confirmation).

## Overview

`commit-slicer` inspects actual Git status and diffs read-only, groups changes into the minimum number of independently reviewable, single-intent commits, orders them by dependency, and outputs copy-pasteable `git add` and `git commit` commands. Every grouping decision must trace to observed diff evidence, never filename guesses.

## Language Policy

- Keep all internal processing and `references/` rules in English.
- Render **every user-facing element**—section headings, field labels, explanations, hold reasons, and order notes—consistently in the user's language (`0` mixed-language headings or English field labels inside non-English output).
- Keep Git CLI commands (`git add`, `git commit`) and Conventional Commits `type(scope):` tokens intact; write commit descriptions in the user's requested language (or English by default when unspecified).

## Instructions

### Step 1 — Scope & Inspect Read-Only

Determine what changes are in scope: current working tree (default), a named repo/folder (`git -C <path>`), or a commit range (`git diff <base>...<head>`). Never mutate Git state (`git add`, `git add -N`, `git commit`, `git init`) during analysis.

Verify repository and `HEAD` state first:

```bash
git rev-parse --is-inside-work-tree
git rev-parse --verify HEAD
```

- **Normal repository (`HEAD` exists):** Run `git status --porcelain=v1 -uall`, `git diff HEAD --stat`, `git diff -M HEAD --stat`, and `git diff --cached --name-only` so staged edits, `git mv` renames, unstaged edits, and individual untracked files inside new directories are all visible.
- **Unborn initial branch (`0` commits yet):** Run `git status --porcelain=v1 -uall`, `git diff --cached -M --stat`, and `git diff --cached --name-only` instead of stopping.
- **Commit range / already-committed branch (`<base>...<head>`):** Run `git diff --stat <base>...<head>` and `git diff -M --stat <base>...<head>` (read-only). Note that `git add` / `git commit` commands apply only to uncommitted changes; omit staging commands for already-committed ranges unless the user asks for history-rewrite guidance.
- **Not a Git repository:** Report that clearly and stop (ask before any `git init`).

### Step 2 — Classify Paths, Renames & Mixed Hunks

For each changed path, inspect and tag:
1. **Change kind:** `A` (added), `M` (modified), `D` (deleted), `R` (renamed), or `??` (untracked).
   - Never assume a `D` + `??` pair is a rename or separate rewrite without checking content: read `references/grouping-heuristics.md` and compare `git show HEAD:<old>` against `<new>` read-only.
2. **Domain / Layer:** Respect explicit project conventions (`AGENTS.md`, `CLAUDE.md`, `.agents/rules/*`, `README.md`) when present.
3. **Single-file mixed concerns:** When a modified file spans multiple symbols or likely intents, inspect `git diff HEAD -- <file>` (or `git diff --cached -- <file>`) to check whether its hunks serve one intent or separate intents.

### Step 3 — Form Minimum Cohesive Groups

Minimize total commits without mixing unrelated intents (see `references/grouping-heuristics.md` for edge rules):

- **Cohesive deliverables stay together (anti-fragmentation):** Merge changes serving **one single logical deliverable** into **1** commit—including source changes, their matching tests, and docs/index updates created for that same deliverable.
- **Distinct intents stay separate (anti-monolith):** Never combine distinct intents (`refactor` vs `fix` vs `feat` vs standalone `docs` vs `chore`) into one catch-all commit, even in overlapping directories.
- **Interdependent mixed waves:** Separate preparatory refactors (`refactor`) from dependent new features/fixes (`feat`/`fix`) when the refactor stands cleanly on its own; merge only when an interface break forces callers to update together to remain valid.
- **Single-file hunk splits:** If one file has separable hunks belonging to different intents, include that file in each matching group with explicit hunk notes and stage via `git add -p <file>`. If conflicting hunks overlap on adjacent lines, warn explicitly that `git add -p` cannot split cleanly without manual editing.
- **Hold-out paths:** Any directory or file the user marks as unfinalized, draft-only, or transient output goes into a dedicated hold-out list quoting the user's stated reason (`0` `git add` commands for hold-out items).
- **Large split check:** If more than `5` distinct single-intent groups emerge after merging cohesive deliverables, still emit the cleanest split, flag the count, and ask whether to proceed as-is or narrow scope.

### Step 4 — Draft Commit Messages (Header-First Default, Strict Override)

- **User Format Override (Highest Priority):** Whenever the user specifies a commit format (e.g., `<type>(<scope>): <description>`, one-line only, custom pattern), match that format strictly and emit **`0` body lines**.
- **Default (Header-First):** Use `<type>(<scope>): <description>`:
  - `type` in `feat|fix|refactor|docs|test|chore|style|build|ci|perf` (never default substantive rewrites or refactors to `chore`).
  - `scope` = shortest path/domain segment uniquely identifying the affected area (never a full file path).
  - Append a `1–3` sentence *why* body **only** when the header alone omits non-obvious rationale, breaking trade-offs, or a rewritten non-rename caveat (`-m "<header>" -m "<body>"` in commands).

### Step 5 — Order & Emit Ready-to-Run Commands

Order **prerequisite commits first** when later commits rely on them; order independent commits lowest-risk / smallest-blast-radius first. Emit exact, copy-pasteable `git add` (or `git add -p`) and `git commit` commands for every uncommitted group in execution order (quoting any path containing spaces). Never execute those commands without explicit user confirmation.

- **Pre-staged index guard:** If `git diff --cached --name-only` shows files already staged that do **not** belong to Group 1 (or span multiple groups), prepend `git restore --staged .` (or `git reset` on unborn `HEAD`) before Group 1's commands so earlier staged files do not leak into the first commit.

## Output Contract

Emit **1** structured Markdown block with all headings and labels localized consistently into the user's language (shown in English below; translate every heading and label together when replying in another language):

````markdown
## Group 1 — <concise intent label>
- Files: `<path>`, `<path>` (note hunk scope if using `git add -p`)
```text
<type>(<scope>): <description>
```
```bash
git add <path> <path>    # prepend git restore --staged . (or git reset on unborn HEAD) once before Group 1 if unrelated files were pre-staged
git commit -m "<type>(<scope>): <description>"   # add -m "<body>" only when Step 4 conditional body applies
```

## Hold / Do Not Commit (omit if none)
- `<path>` — <reason, quoting the user's stated reason>

## Proposed Order
1. Group 1 — <why first, e.g., prerequisite refactor or independent fix>
````

Do not add extra narrative outside this block except a `1–2` sentence warning when a file has non-splittable overlapping hunks or when groups exceed `5`.

## Anti-Examples

| ❌ Avoid | ✅ Prefer | Why |
| --- | --- | --- |
| `git diff --stat` without `HEAD` | `git diff HEAD --stat` (or `--cached` if `HEAD` unborn) | Captures staged edits and `git mv` renames |
| Running `git add -N` to test `D` + `??` | Read `git show HEAD:<old>` vs `<new>` read-only | Keeps repo index untouched during analysis |
| Splitting `feat` code, its tests, and its doc into 3 commits | Merge one cohesive deliverable into 1 `feat` commit | Minimizes commit count without losing clarity |
| Adding an optional body when user asked for `<type>(<scope>): <description>` | Emit header-only (`0` body lines) matching requested format | Respects explicit user format overrides |
| Hardcoding `- File:` in non-English replies | Translate all headings and field labels together | Prevents mixed-language output |

## Common Issues

- **Not a Git repository:** Report and ask before running `git init`.
- **Unborn initial branch (`0` commits):** Inspect staged files via `git diff --cached -M --stat` and untracked files via `git status --porcelain=v1 -uall`.
- **Overlapping hunks inside one file:** Flag the exact file and warn that manual edit separation is required before clean multi-commit staging.

## References

- `references/grouping-heuristics.md` — Read when handling unborn `HEAD`, `D` + `??` rename candidates, single-file hunk splits, interdependent mixed waves, or choosing commit `type`.
