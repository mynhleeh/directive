---
name: commit-slicer
domain: engineering
description: "Use when analyzing Git changes (whole working tree, current conversation, specific folder, feature group, branch, or diff range) to organize balanced single-intent commits, avoid over-splitting or dumping unrelated edits together, and draft plain-English Conventional Commits with optional body or footer. Do not use for a single tiny isolated edit with no grouping needed, or for running git commit automatically without explicit user confirmation."
version: 2.1.0
tags:
  - git
  - commit
  - conventional-commits
  - diff-analysis
  - workflow
---

# Commit Slicer

Inspects Git changes **strictly read-only**, states the exact scope being analyzed, groups edits into balanced single-intent commits backed by diff evidence (neither over-fragmented nor dumped into one commit), orders them by dependency, and emits copy-pasteable `git add` and `git commit` commands.

## 1. Scope & Activation

- **Activate:** Planning or splitting uncommitted, conversation-scoped, folder-scoped, feature-scoped, or branched changes into clean commits; deciding how to group mixed intents (`refactor`, `fix`, `feat`, `docs`, `chore`) and draft Conventional Commits.
- **Do not activate:** A single tiny isolated edit where grouping adds no value, or running `git add` / `git commit` automatically (proposing commands is the default; mutating Git state requires explicit user confirmation).

## 2. Defaults, User Overrides & Language

- **User overrides take priority everywhere:** The scope, grouping, commit format, language, wording, and execution rules below are defaults. Whenever the user asks for something different — such as one squashed commit, header-only messages, no scope token, Vietnamese commit text, or running the commits after confirmation — follow the user's explicit request.
- **Reply language:** Keep internal analysis and reference reads in English. Translate **every user-facing element** — section headings, field labels (such as `## Scope` -> `## Phạm vi`, `- Files:` -> `- Tệp:`, `- Why:` -> `- Lý do:`), explanations, hold reasons, and order notes — consistently into the user's language (no mixed-language headings or stray English labels in non-English replies).
- **Commit message language:** Keep Git commands and Conventional Commits `type(scope):` tokens intact. Default commit text (description, body, and footer) to **simple, plain English**: short imperative verbs (`add`, `fix`, `update`, `remove`, `move`, `rename`, `simplify`, `keep`), everyday nouns, and short sentences that scan easily in `git log`. Avoid buzzwords, heavy jargon, or dense abstract wording unless the user asks for a different style or language.

## 3. Five-Step Workflow

### Step 1: Identify Scope & Inspect Read-Only

Resolve the target scope before analyzing diffs. When the user does **not** specify a scope, **default to all changes in the working tree**. Always name the **concrete scope** explicitly in the output (for example: all uncommitted changes in the working tree, edits from the current conversation, folder `src/auth/`, feature group billing retry, repository `<repo-path>`, or commit range `<base>...<head>`).

When the user asks for a subset (conversation, folder, or feature group):

- Cross-check the subset against live Git status and diffs rather than relying on memory alone.
- For conversation scope, match files actually changed in this session; if a file also contains earlier edits outside the session, note the uncertainty and inspect hunks.
- Leave dirty changes outside the chosen scope untouched and list them briefly under Out of Scope (never emit `git add` for them).

**Never** mutate Git state (`git add`, `git add -N`, `git commit`, `git init`) during analysis.

```bash
git rev-parse --is-inside-work-tree
git rev-parse --verify HEAD
```

- **Normal repo (`HEAD` exists):** Run `git status --porcelain=v1 -uall`, `git diff HEAD --stat`, `git diff -M HEAD --stat`, and `git diff --cached --name-only`.
- **Unborn initial branch (no commits yet):** Run `git status --porcelain=v1 -uall`, `git diff --cached -M --stat`, and `git diff --cached --name-only`.
- **Committed range (`<base>...<head>`):** Run `git diff --stat <base>...<head>` and `git diff -M --stat <base>...<head>` (omit `git add` / `git commit` commands unless asked for history-rewrite guidance).
- **Not a Git repo:** Report clearly and stop (ask before running `git init`).

### Step 2: Classify Paths, Renames & Mixed Hunks

Tag each in-scope path (`A`, `M`, `D`, `R`, `??`) while respecting active repository conventions (such as a project `README.md` or commit-style rules). Read `references/grouping-heuristics.md` when handling:

- `D` + `??` rename candidates (inspect `git show HEAD:<old>` vs. `<new>` read-only — never `git add -N`).
- Single-file mixed concerns (inspect `git diff HEAD -- <file>`, `git diff --cached -- <file>` if unborn, or `git diff <base>...<head> -- <file>` for a committed range to separate vs. flag overlapping hunks).
- Borderline split/merge choices, interdependent waves, body/footer criteria, or `type` selection.

### Step 3: Analyze & Balance Commit Groups

Evaluate changes by **intent and coupling** — backed by diff content, not just filenames — so history stays easy to read, review, and revert. Aim for balanced commits: neither fragmented into noisy micro-commits nor dumped into one catch-all commit.

Run three quick checks on every candidate boundary:

- **Revert check (avoid dumping):** If you revert this commit later, does it undo one clear goal without reverting unrelated work? If not, split it.
- **Stand-alone check (avoid over-splitting):** Would splitting two pieces leave either half incomplete, broken, or unclear on its own? If yes, merge them.
- **Noise check (avoid micro-commits):** Keep tightly coupled small edits (matching tests, docs, or index updates for the same deliverable, or a typo fix in a file already being changed) inside that deliverable rather than pulling them out.

Apply the remaining grouping rules:

- **Separate distinct intents:** Keep `refactor`, `fix`, `feat`, standalone `docs`, and `chore` apart even inside shared folders. Put a stand-alone preparatory `refactor` before the `feat` or `fix` that builds on it.
- **Single-file hunk splits:** List separable hunks in each matching group and stage with `git add -p <file>`. If conflicting hunks overlap on the same or adjacent lines, warn explicitly that manual editing is required before staging.
- **Hold-out & out-of-scope paths:** Put user-marked draft, unfinalized, or transient paths in Hold / Do Not Commit (quoting the user's exact reason), and put dirty files outside a narrowed scope in Out of Scope. Never emit `git add` for either.
- **Sanity check on group count:** If more than 5 groups remain after merging cohesive deliverables, emit the cleanest split, flag the count, and ask whether to keep it or narrow scope — do not cram unrelated intents into one commit just to lower the count. Conversely, if a mixed diff collapses to 1 commit, re-check the revert check before keeping it together (1 commit is right when all edits serve one deliverable).

### Step 4: Draft Clear Commit Messages

Follow any user-specified format, language, or tone first (Section 2). Otherwise pick the lightest Conventional Commits structure that still explains the change clearly:

- **Small / light commit** (single clear tweak, small fix, typo, minor config or doc update): header only, with no body or footer.

```text
<type>(<scope>): <description>
```

- **Larger / multi-change commit** (several related edits in one commit, non-obvious reason, side effects, rewritten non-rename caveat, breaking change, or issue/ticket link): keep the same header and add an optional body and/or footer only when it adds context the header cannot show.

```text
<type>(<scope>): <description>

[optional body]

[optional footer]
```

- **Header:** Pick `type` from `references/grouping-heuristics.md` (do not default substantive refactors or doc rewrites to `chore`). Use the shortest clear path or feature segment as `scope` (not a full file path). Write `<description>` in imperative mood, lowercase start, no trailing period, using plain English.
- **Body (when warranted):** Write 1–3 short sentences or a few plain bullets covering what changed and why — skip file-by-file narration.
- **Footer (when warranted):** Use standard trailers such as `BREAKING CHANGE: <plain explanation>`, `Closes #123`, or `Refs #45`. For breaking changes, you may also add `!` before `:` (for example, `feat(api)!: rename user endpoint`).
- **Plain-English examples:**
  - Small commit (header only): prefer `refactor(auth): simplify session token refresh logic` over `refactor(auth): harmonize session token lifecycle orchestration`.
  - Larger commit (header + body + footer):
    - Header: `feat(billing): retry failed invoice webhooks`
    - Body: `Retry 5xx responses with short delays and log failed attempts so brief outages do not drop events.`
    - Footer: `Refs #142`

### Step 5: Order & Emit Ready-to-Run Commands

Order prerequisites first, then independent commits lowest-risk first. Emit exact, copy-pasteable `git add` (or `git add -p`) and `git commit` commands in execution order, quoting paths with spaces. Never execute without explicit user confirmation.

- **Multi-part message flags & quoting:** For a header, single-paragraph body, and single-line footer, pass each section with its own `-m` flag (`git commit -m "<header>" -m "<body>" -m "<footer>"`). When the body has bullets or multiple paragraphs, or the footer has multiple trailers (for example, `BREAKING CHANGE:` plus `Closes #123`), pass the complete message via `-F <message-file>` or a single multi-line `-m` string so Git keeps bullets and trailer lines contiguous instead of inserting blank lines between them. If a message contains `!:`, `$`, backticks, or `"`, prefer `-F <message-file>` or shell-safe quoting (single quotes in POSIX shells) over double quotes, since interactive Bash treats `!:` inside double quotes as history expansion.
- **Pre-staged index guard:** Check `git diff --cached --name-only` before Group 1:
  - **All-changes scope:** If staged files do not all belong to Group 1 (or span multiple groups), prepend `git restore --staged .` (or `git reset` on unborn `HEAD`) **once** before Group 1.
  - **Narrowed scope (conversation, folder, or feature):** Never emit `git restore --staged .`, which would unstage out-of-scope work. Unstage only conflicting in-scope paths (`git restore --staged -- <paths>`, or `git reset -- <paths>` on unborn `HEAD`). Remember that a bare `git commit` commits **every** staged file, including out-of-scope ones. When out-of-scope files are already staged: either withhold `git commit` and ask the user to commit or unstage them first (always required when using `git add -p`), or use `git commit --only -m ... -- <paths>` strictly for whole-file groups with no partial hunk staging.

## 4. Output Contract

Emit one structured Markdown block with **all** headings and field labels localized into the user's language (English template shown; translate every heading and label together when replying in another language):

````markdown
## Scope
<concrete scope resolved — e.g. All uncommitted changes in the working tree / Current conversation edits / Folder `src/auth/` / Feature group: billing retry / Range `main...feat`>

## Group 1 — <concise intent label>
- Files: `<path>`, `<path>`
- Why: <1 short line on why these edits belong together or stand apart>
```text
<type>(<scope>): <description>
```
```bash
git add <path> <path>
git commit -m "<type>(<scope>): <description>"
```

## Hold / Do Not Commit
- `<path>` — <reason, quoting the user's stated reason>

## Out of Scope
- `<path>` — <outside the requested scope; left untouched>

## Proposed Order
1. Group 1 — <why first>
````

Apply these conditional rules without printing placeholder notes inside the block:

- Omit Hold / Do Not Commit when no paths are held; omit Out of Scope when analyzing all changes.
- For committed `<base>...<head>` ranges, omit `git add` and `git commit` blocks unless the user asks for history-rewrite guidance.
- Add hunk ranges on `- Files:` when using `git add -p <file>`.
- Include optional body/footer lines in the `text` block only when warranted (or requested); emit matching `-m` flags for single-paragraph sections or `-F <message-file>` for multi-bullet bodies and multi-trailer footers.
- Keep prose outside the block to at most a 1–2 sentence warning for overlapping hunks, pre-staged out-of-scope files (with pause or `--only` choice), more than 5 groups, or a questionable single-commit collapse.

## 5. Anti-Examples

| Avoid | Prefer | Why |
| --- | --- | --- |
| Omitting the resolved scope from output | Default to all changes when unstated and name the concrete scope | Lets the user verify what is covered |
| `git diff --stat` without `HEAD` | `git diff HEAD --stat` (or `--cached` if unborn) | Captures staged edits and renames |
| Running `git add -N` on `D` + `??` | Compare `git show HEAD:<old>` vs. `<new>` read-only | Keeps index untouched |
| Running `git restore --staged .` or bare `git commit` with staged out-of-scope files | Unstage only conflicting in-scope paths (`git reset -- <paths>` if unborn); pause or use `git commit --only -- <paths>` for whole-file groups | Protects and avoids committing out-of-scope work |
| Splitting a feature, its tests, and its doc into 3 commits | Keep one cohesive deliverable in one commit | Prevents over-fragmentation |
| Dumping unrelated `feat`, `fix`, and standalone `docs` into 1 commit | Split by revertable intent | Keeps history clean and revertable |
| Writing `feat(cli): introduce scope resolution paradigm` | Write `feat(cli): let users pick which folder to commit` | Plain English scans faster |
| Adding a body or footer to a tiny typo or one-line fix | Use header only (or follow user override) | Avoids message noise |
| Ignoring a user override for scope, grouping, format, or language | Follow the user's explicit request | Defaults yield to user intent |
| Leaving `- Files:` or `## Scope` untranslated inside Vietnamese output | Translate every heading and field label together | Prevents mixed-language output |

## 6. References

- `references/grouping-heuristics.md` — Edge rules for `D` + `??` rename vs. rewrite, hunk-level splitting, balance checks and dependency grouping, hold-out vs. out-of-scope paths, `type` selection, and body/footer criteria.
