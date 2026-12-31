# Grouping Heuristics

Edge-case decision rules for `commit-slicer` when rename pairs, mixed-hunk files, dependencies, or commit `type` choices are non-trivial.

## 1. Rename vs. Rewrite (`D` + `??` and Tracked Pairs)

`git status` shows a deleted path (`D`) beside an untracked path (`??`) when a file moved without `git mv`.

- **Both paths tracked/staged:** Run `git diff -M20% HEAD --stat -- <old-path> <new-path>` (or `--cached` on an unborn branch).
  - Similarity reported (`rename <old> => <new>`): classify as 1 **move/rename** commit (`refactor`, `docs`, or `chore` by artifact kind).
  - Still separate delete/create: treat as unrelated or a rewrite.
- **`<new-path>` is untracked (`??`):** `git diff -M` ignores untracked paths, and `git diff --no-index` fails when `<old-path>` no longer exists on disk. Never run `git add -N`. Instead compare `git show HEAD:<old-path>` against `<new-path>` directly (read-only):
  - **High structural/content preservation:** Treat as 1 **move/rename** commit; `git add <old-path> <new-path>` lets Git detect the rename on commit.
  - **Low overlap / rewritten content:** Split into separate delete and add commits, or keep 1 replacement commit flagging "rewritten content, not a rename" (when a body is allowed).
  - **Not yet inspected:** Keep the pair flagged pending read-only verification before calling it a rename.

## 2. Single-File Mixed Concerns (Hunk-Level Splitting)

Inspect `git diff HEAD -- <file>` (or `git diff --cached -- <file>`) when one file mixes intents:

- **Separable hunks (non-overlapping ranges):** Place the file in each matching group, name the exact hunk/line range per group, and emit `git add -p <file>`.
- **Overlapping hunks (same or adjacent lines):** Warn explicitly that `git add -p` cannot split cleanly without manual pre-staging edits; ask whether to combine or pause for manual splitting.

## 3. Dependency & Cohesion Rules

- **Cohesive deliverables (keep in 1 commit):**
  - Source implementation + matching tests + docs/index updates written specifically for that feature or fix.
  - Interface/schema change + existing call sites that cannot compile or pass tests independently.
  - Confirmed move/rename + path updates pointing to the new location.
- **Preparatory refactor vs. dependent change:** If change A restructures code without altering behavior and change B builds on A, emit A (`refactor`) before B (`feat`/`fix`). Merge only if A breaks existing behavior without B.
- **Execution order:** Prerequisites first; independent commits ordered lowest risk / smallest blast radius first.

## 4. Hold-Out Content

Place any directory or file marked by the user as unfinalized, mid-generation, draft-only, or transient build/scratch output in **Hold / Do Not Commit**, quoting the user's exact reason. Never emit `git add` for hold-out paths.

## 5. Choosing `type`

| Dominant Signal in the Diff | `type` |
| --- | --- |
| New capability or user-facing behavior | `feat` |
| Corrects broken behavior | `fix` |
| Behavior-preserving restructuring, move, or cleanup | `refactor` |
| Standalone docs, specs, or README-only changes (not tied to 1 `feat`/`fix`) | `docs` |
| Standalone test additions/fixes unrelated to a concurrent `feat`/`fix` | `test` |
| Formatting/whitespace-only changes with 0 logic impact | `style` |
| Build system or external dependency updates | `build` |
| CI/CD pipeline configuration changes | `ci` |
| Performance optimization with preserved behavior | `perf` |
| Tooling, repo housekeeping, or non-functional maintenance | `chore` |

Never default substantive documentation rewrites or code refactors to `chore`.
