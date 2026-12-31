---
name: artifact-review
domain: workflow
version: 1.0.0
tags: [workflow, review, quality, audit, checklist]
description: "Use when performing a structured, read-only review of a brainstorm, execution spec, plan, documentation, rule, skill, or code diff. Supports Round 1 full reviews and scoped re-reviews with fresh-context isolation and strict 4-bucket triage. Do not use for academic manuscript peer review, unattended multi-hour repository audits, or editing target files directly."
---

# Artifact Review

Performs a rigorous, strictly read-only review across four artifact families using tailored checklists and reusable reviewer prompt templates. Produces structured, evidence-backed findings without modifying target files, version-control state, or history.

## 1. Scope and Exclusions

- Use for interactive or delegated reviews of brainstorm notes, execution specs and implementation plans, docs/rules/skills/configs, or code diffs and tests.
- Do not use for formal scholarly manuscript evaluation, unattended multi-hour batch audits, or direct implementation fixes (return findings to the caller).
- **Read-only guarantee:** never mutate target files, staging indexes, branches, or commits during review. Inspect history and diffs with read-only commands only.

## 2. Artifact Selector

Select the matching checklist file and read it completely before evaluating the artifact:

| Artifact Type | Checklist | Typical Inputs |
| --- | --- | --- |
| `brainstorm` | [brainstorm-checklist.md](references/brainstorm-checklist.md) | Problem framing, candidate options, trade-offs, open questions |
| `spec-plan` | [spec-plan-checklist.md](references/spec-plan-checklist.md) | Design spec, execution plan, file map, interface contracts, verification steps |
| `docs-rules` | [docs-rules-checklist.md](references/docs-rules-checklist.md) | Guides, READMEs, policies, rules, skills, configs, catalogs |
| `code` | [code-checklist.md](references/code-checklist.md) | Code diffs, scripts, schemas, migrations, automated test suites |

When a single change spans two artifact families (for example, a script change plus updated docs), load both matching checklists and report findings in one unified bucketed list.

## 3. Review Depth Selection

Choose the lowest depth that honestly matches risk; escalate upward whenever uncertain:

| Depth | Qualifying Criteria | Required Reviewer Mode |
| --- | --- | --- |
| `Trivial` | Pure Q&A, read-only lookups, throwaway prototypes with zero target mutations, or a single-spot typo/formatting fix preserving meaning and behavior | Inline point check plus deterministic tool output if available |
| `Standard` | 1–2 file edits with no new or changed logic, rules, specs, plans, or shared contracts (or 2-spot meaning-preserving typo fixes) | Inline 4-bucket checklist pass plus deterministic checks |
| `Material` | Any production, script, or test logic change; specs, plans, or design docs; behavior-changing rules, agents, skills, or configs; edits spanning 3+ files; or changes to shared contracts, interfaces, or indexes | Fresh-context independent reviewer (zero prior session history) using the prompt template for the current pass |

If a `Material` review runs in an environment without isolated reviewer dispatch, fall back to an inline 4-bucket pass and label the reviewer mode explicitly as `inline self-review (no independent reviewer available)`. Never present an inline pass as independent.

## 4. Four-Bucket Finding Triage

Assign every observation to exactly one bucket. Never lump verifiable defects into generic deferred minor notes:

| Bucket | Label | Qualifying Criteria | Required Disposition |
| --- | --- | --- | --- |
| 1 | Objective unit defect | Verifiably wrong, incomplete, drifted, or missing inside approved write scope | Must be fixed by caller; forbidding generic deferred minor closures |
| 2 | `needs_decision` | Multiple defensible options, tied-authority conflicts, missing authoritative source, cross-section design trade-off, or defect in a direct dependent outside approved scope | Escalate to human with impact analysis and ranked options; never edit silently |
| 3 | `blocked_external` | Cannot be verified or fixed due to an external dependency outside current control | Record concrete blocker evidence and unblock step; blocks completion only if directly blocking an active Bucket 1 fix |
| 4 | `out_of_scope_suggestion` | Purely aesthetic preference, speculative future flexibility, or unrelated pre-existing dead code | Record 1-line rationale; leave untouched |

Bucket 1 severity rubric (rank by effect on a reasonable user, not solely by whether a spec explicitly names the trigger):

- `critical`: data loss, security flaw, crash or broken core contract, failing required test, or false claim contradicting observed evidence.
- `important`: missing required behavior or edge case, spec or interface drift, unverified new branch, or regression risk affecting callers.
- `objective_minor`: verifiably wrong or drifted detail with bounded blast radius (broken link, stale count/index/hash, line-ending or format drift in touched files, missing small assertion for new behavior, clarity-altering typo).

Forbidden disposition: generic deferred minor, follow-up minor, or accept-with-minor-caveats closures are prohibited for Bucket 1 items.

## 5. Pass Protocol (Round 1 vs. Scoped Re-Review)

- **Round 1 (full unit pass):** Load [round-1-reviewer-prompt.md](references/round-1-reviewer-prompt.md) and pass only `{ARTIFACT_TYPE}`, `{DEPTH}`, `{REVIEWER_MODE}`, `{SCOPE_AND_FILES}`, `{REQUIREMENTS_OR_SPEC}`, `{DIFF_OR_CONTENT_REF}`, `{VERIFICATION_OUTPUT}`, and `{GLOBAL_CONSTRAINTS}`. Never pass conversation history. Audit the full unit plus directly coupled interfaces, tests, indexes, and mirrors.
- **Rounds 2+ (scoped re-review):** Load [re-review-prompt.md](references/re-review-prompt.md) and pass `{ARTIFACT_TYPE}`, `{DEPTH}`, `{REVIEWER_MODE}`, `{ROUND_NUMBER}`, open findings verbatim, requirements/spec, global constraints, the fix diff or updated sections, and fresh verification output. Verdict each prior finding as `ADDRESSED`, `PARTIAL`, or `NOT_ADDRESSED`. Check only the fix diff for regressions, constraint drift, and direct ripple impacts; place unrelated observations on untouched material strictly in Bucket 4 (`out_of_scope_suggestion`).
- **Independence rules:** For `Material` reviews, reviewers never dispatch child reviewers and never modify files. Supply a compact canonical root-cause key (`cause@path-or-section`) for every open finding so callers can track repeated failures across consecutive rounds.

## 6. Output Schema

Emit Round 1 and Rounds 2+ reports in this exact section order:

1. `Header`: `Artifact Type`, `Depth`, `Reviewer Mode`, `Pass` (`Round 1` or `Re-review Round N`), `Scope`.
2. `Strengths`: 1–3 concrete, evidence-backed observations.
3. `Re-review verdict table` (Rounds 2+ only; omit on Round 1): `Finding ID | Root-cause key | Status | Evidence` using only `ADDRESSED`, `PARTIAL`, or `NOT_ADDRESSED`.
4. `Findings by Bucket`: grouped under Bucket 1 (`critical`, `important`, `objective_minor`), Bucket 2 (`needs_decision`), Bucket 3 (`blocked_external`), and Bucket 4 (`out_of_scope_suggestion`). On Rounds 2+, include both carried-over `PARTIAL`/`NOT_ADDRESSED` items in their original bucket (retaining their original `Root-cause key`) and any new findings introduced in the fix diff or direct ripple. Each item carries `ID | Severity/Label | Root-cause key | Location | Evidence | Expected fix or Options` (write "None" for empty buckets).
5. `Declined to judge`: 1 line per set-aside observation with its reason (write "None" if nothing was set aside).
6. `Overall status`: exactly one of `Clean`, `Needs Fixes`, `Needs Decision`, or `Blocked External`, applying strict precedence: `Needs Fixes` (any open Bucket 1 item) > `Needs Decision` (any open Bucket 2 item) > `Blocked External` (only when a Bucket 3 item directly blocks an active Bucket 1 fix) > `Clean`.

## 7. Verification Discipline

- Report every claim against observed file contents, diffs, or command output inspected in the current pass.
- Flag missing diff ranges, absent files, or unrun tests explicitly as unverified gaps or Bucket 3 blockers rather than assuming correctness.
- Never claim a finding is fixed solely because a caller asserted it; verify against the updated artifact and observed check output.
