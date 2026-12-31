# Compression Format — Extended Reference

Read this reference when running `handoff` mode and needing strict section line budgets, step-by-step compression details, extended examples, or optional audit sections.

## 1. Context Prompt Line Budgets

| Section | Max Lines | Format |
| --- | --- | --- |
| `[CONTEXT HANDOFF]` header | 3 | Label + session title + date |
| `## GOAL` | 3 lines max | Verb-object bullets ("Build X", "Fix Y") |
| `## CONTEXT` | 5 lines max | Noun-phrase bullets (facts, constraints, environment) |
| `## DECISIONS` | Unlimited | 1 decision per line, verb-first |
| `## ARTIFACTS` | Unlimited | `filename.ext — one-line description` |
| `## OPEN ITEMS` | Unlimited | Action-item bullets, or literal `None.` |

If a capped section exceeds its budget: combine related bullets first; if still over budget, keep only the final version of each concept.

## 2. Compression Algorithm

```text
Input: Raw conversation turns (or pulled transcript converted to User:/Agent: blocks)
Output: Compressed Context Prompt <= 30% of raw token count (approx: words * 1.33)

Step 1: Drop FILLER turns entirely.
Step 2: For each DECISION turn, extract the conclusion only (verb-first bullet).
Step 3: For each GOAL turn, keep the user's final stated objective.
Step 4: For each CODE/DATA turn:
    a. Preserve the artifact verbatim by default (never paraphrase).
    b. Truncate to first 20 + last 10 lines with [... N lines omitted ...]
       ONLY when the user explicitly opts in (or passes --max-code-lines N).
    c. List the artifact name in ## ARTIFACTS.
Step 5: For each CONSTRAINT turn, keep the rule verbatim under ## CONTEXT.
Step 6: Check token count. If > 30% of raw, repeat Steps 2–3 once;
        after 1 retry, accept and note "Compression limit reached."
```

## 3. Extended Example (Short Session)

Raw (~80 tokens):

```text
User: How do I center a div in CSS?
Agent: Use flexbox: `display:flex; justify-content:center; align-items:center;`
User: What about for an absolute-positioned element?
Agent: Use `top:50%; left:50%; transform:translate(-50%,-50%);`
User: Thanks!
```

Compressed Context Prompt (~25 tokens):

```text
[CONTEXT HANDOFF]
Session: CSS Centering Techniques
Date: 2026-09-24

## GOAL
- Center elements in CSS

## CONTEXT
- None.

## DECISIONS
- Use flexbox: `display:flex; justify-content:center; align-items:center;`
- Use absolute positioning: `top:50%; left:50%; transform:translate(-50%,-50%);`

## ARTIFACTS
- None.

## OPEN ITEMS
- None.
```

## 4. Optional Audit Sections (Markdown Report)

Append inside Artifact 2 when compliance or audit traceability is requested:

```markdown
## Model / Agent Used

{Name and version, if known}

## Session Duration

{Estimated wall-clock time, if trackable}

## Change Log

| Turn # | Change | Reason |
| --- | --- | --- |
| 12 | Switched runtime | Performance requirement emerged |
```

## 5. Edge Cases

| Case | Rule |
| --- | --- |
| Non-English conversation | Preserve the original language in both artifacts; do not translate |
| Sensitive data (passwords, PII, keys) | Redacted automatically to `[REDACTED]` by default; note redaction count in `## Summary` |
| Multiple users | Tag bullets `[User A]` / `[User B]` under `## DECISIONS` |
| Images | List `image-{N}.png — [description]` under `## ARTIFACTS` |
| Empty decisions or open items | Write `None.` explicitly; do not omit the section |
