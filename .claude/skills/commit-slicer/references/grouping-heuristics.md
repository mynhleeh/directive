# Grouping Heuristics

Detailed decision rules for Steps 1–5 of `commit-slicer`, used when repository state, file relationships, or dependencies are non-trivial.

## 1. Repository & `HEAD` State Inspection (Read-Only)

Never mutate Git state (`git add`, `git add -N`, `git commit`, `git init`) during analysis.

1. Verify Git worktree membership (`git rev-parse --is-inside-work-tree`). If not a Git repo, report that and stop.
2. Check whether `HEAD` exists (`git rev-parse --verify HEAD`):
   - **Normal branch (`HEAD` exists):** Run `git status --porcelain=v1 -uall`, `git diff HEAD --stat`, `git diff -M HEAD --stat`, and `git diff --cached --name-only`. Using `HEAD` ensures staged edits, `git mv` renames, and unstaged edits are all captured, while `-uall` prevents untracked subdirectories from collapsing into one line and `--cached --name-only` detects pre-staged files that could leak into Group 1.
   - **Unborn initial branch (`0` commits yet):** Fall back to `git status --porcelain=v1 -uall`, `git diff --cached -M --stat`, and `git diff --cached --name-only` instead of aborting.

## 2. Rename vs. Rewrite (Tracked and Untracked Pairs)

`git status` can show a deleted file (`D`) alongside a new untracked file (`??`) when a file was moved without `git mv`.

- **When both paths are tracked/staged:** Run `git diff -M20% HEAD --stat -- <old-path> <new-path>` (or `--cached` on an unborn branch).
  - Similarity reported (`rename <old> => <new>`): classify as a **move/rename** in **1** commit (`refactor`, `docs`, or `chore` depending on artifact kind).
  - Still shown as separate delete/create: treat as **unrelated** or a **rewrite**.
- **When `<new-path>` is untracked (`??`):** `git diff -M` ignores untracked paths, and `git diff --no-index` fails when `<old-path>` no longer exists on disk. Do **not** run `git add -N`. Instead, inspect `git show HEAD:<old-path>` and read `<new-path>` directly:
  - **High structural/content preservation:** Treat as a **move/rename** in **1** commit; staging both paths (`git add <old-path> <new-path>`) lets Git record the rename cleanly on commit.
  - **Low overlap / rewritten content:** Either split into independent deletion and addition commits, or keep as a single replacement commit that explicitly flags "rewritten content, not a rename" (when a body is permitted).

## 3. Single-File Mixed Concerns (Hunk-Level Splitting)

When a modified file spans multiple logical intents (e.g., an unrelated bug fix in one function and a helper rename in another), inspect `git diff HEAD -- <file>`:

- **Separable hunks (non-overlapping line ranges serving distinct intents):** Split the file across the corresponding groups. Identify which hunk/symbol belongs to each group, emit `git add -p <file>` in those groups' command lists, and keep each commit single-intent.
- **Overlapping / intertwined hunks (same lines or inseparable coupling):** Warn explicitly that the file mixes intents on overlapping lines and cannot be cleanly split with `git add -p` without manual pre-staging edits; propose whether to keep together or pause for manual splitting.

## 4. Minimum Cohesive Commits & Dependency Resolution

Minimize total commit count without blurring commit intent:

- **Cohesive Deliverables Stay Together (Anti-Fragmentation):** Keep all changes serving **one single logical objective** in **1** commit—including:
  - Source implementation + its matching tests + documentation/index/registry updates written specifically for that feature or fix.
  - An interface/schema change + existing call sites that cannot compile or pass tests independently.
  - A confirmed move/rename (`<old>` deletion + `<new>` addition) + path updates pointing to the new location.
- **Distinct Intents Stay Separate (Anti-Monolith):** Never combine separate intents (`refactor`, `fix`, `feat`, standalone `docs`, tooling/dependency `chore`) into one multi-purpose commit even when they touch the same directory.
- **Preparatory Refactor vs. Dependent Feature/Fix:** If change A restructures existing code cleanly on its own (no new behavior) and change B builds a new feature or fix on top of A, keep A (`refactor`) and B (`feat`/`fix`) as **separate** commits—ordered **A before B**. Merge them only if A breaks existing behavior without B.
- **Execution Ordering:** Order **prerequisite commits first** when later commits depend on them; order independent commits from lowest risk / smallest blast radius to heaviest content.

## 5. Hold-Out Content

Directories or files the user marks as unfinalized, mid-generation, draft-only, or transient build/scratch output belong exclusively in a separate **Hold / Do Not Commit** section quoting the user's stated reason. Never fold hold-out paths into any `git add` command.

## 6. Choosing `type`

| Dominant Signal in the Diff | `type` |
| --- | --- |
| New capability or user-facing behavior | `feat` |
| Corrects broken behavior | `fix` |
| Behavior-preserving restructuring, move, or cleanup | `refactor` |
| Documentation, specifications, or README-only changes (not coupled to a single `feat`/`fix` deliverable) | `docs` |
| Standalone test additions/fixes unrelated to a concurrent `feat`/`fix` | `test` |
| Formatting/whitespace-only changes with zero logic impact | `style` |
| Build system or external dependency updates | `build` |
| CI/CD pipeline configuration changes | `ci` |
| Performance optimization with preserved behavior | `perf` |
| Tooling, repo housekeeping, or non-functional maintenance | `chore` |

Never default substantive documentation rewrites or code refactors to `chore`.
