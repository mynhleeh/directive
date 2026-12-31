---
name: checkpoint-review
domain: workflow
version: 1.0.0
tags: [workflow, review, decisions, execution, audit]
description: "Use when checking a completed decision boundary, an execution step, or an artifact for errors, omissions, or readiness to proceed. Includes discussions with no artifact, post-step evidence checks, formal artifact reviews, and scoped re-reviews. Do not use for every chat turn, direct fixes, academic manuscript peer review, or unattended multi-hour audits."
---

# Checkpoint Review

Review one bounded unit of work against its actual evidence before the next dependent action. A checkpoint can be a user decision, an executed step, or an artifact; no artifact is required. The reviewer reports findings but never edits the reviewed target.

## 1. When to Check

- Review after a consequential decision has been discussed, before acting on it; do not infer approval from silence or an answer to another question.
- Review after a coherent execution step has produced an observable result, before a dependent step relies on it.
- Review an artifact, diff, or revised section when its quality or correctness is in question.
- Do not trigger after every message or while an exchange is still exploratory with no conclusion or dependent action. If a partial answer is treated as approval before a dependent action, check the boundary and flag missing consent. Reuse an already sufficient checkpoint result instead of reviewing the same unchanged unit again.
- Stay read-only: do not change files, conversation records, indexes, branches, or commits. Return fixes or questions to the caller.

## 2. Select the Lens

Read the selected checklist completely. A decision plus its implementation may require two lenses, but report one checkpoint with separate evidence for each.

| Checkpoint Type | Checklist | Evidence |
| --- | --- | --- |
| `decision` | [decision-checklist.md](references/decision-checklist.md) | Exact question, user response, recorded choice, unresolved conditions |
| `step` | [step-checklist.md](references/step-checklist.md) | Step objective, actions actually taken, output, observed checks |
| `artifact` (brainstorm) | [brainstorm-checklist.md](references/brainstorm-checklist.md) | Problem framing, options, decisions |
| `artifact` (spec or plan) | [spec-plan-checklist.md](references/spec-plan-checklist.md) | Requirements, interfaces, task map, checks |
| `artifact` (docs, rules, config) | [docs-rules-checklist.md](references/docs-rules-checklist.md) | Living sources, links, boundaries |
| `artifact` (code or test) | [code-checklist.md](references/code-checklist.md) | Diff, tests, downstream contracts |

For decisions and steps, pass a bounded evidence snapshot, not an invented file or the whole conversation history. Identify the objective, authorized scope, exact user verdict if any, observed result, and what remains open. Mark absent evidence as unknown; never manufacture consent, a passing check, or an artifact.

## 3. Choose Effort and Reviewer

| Depth | When | Mode |
| --- | --- | --- |
| `Trivial` | Lookup, quiet study, unchanged state, or a one-spot meaning-preserving correction | Inline point check; no formal report |
| `Standard` | One bounded decision or step without changed shared contracts, or a small non-semantic edit | Inline checklist and 4-bucket self-review; compact report |
| `Material` | Spec, plan, design, behavior-changing rule, skill, config, code or test logic, shared interface, or edits spanning 3+ files | Fresh-context independent reviewer with scoped evidence and verification output |

Escalate when uncertain. If independent dispatch is unavailable, label the Material mode `inline self-review (no independent reviewer available)`; never present it as independent. Do not convert a missing source or conflicting choice into an autonomous default.

## 4. Review and Re-Review

1. For a first full pass, read [round-1-reviewer-prompt.md](references/round-1-reviewer-prompt.md). Pass only checkpoint type, depth, reviewer mode, bounded scope, requirements or exact decision, evidence reference, observed checks, and governing constraints. Inspect the entire active unit and directly coupled dependents.
2. Classify each finding into exactly one bucket: Bucket 1 (`critical`, `important`, `objective_minor`) for an objective defect inside approved scope; Bucket 2 (`needs_decision`) for an unresolved choice or out-of-scope direct dependent; Bucket 3 (`blocked_external`) for an unavailable dependency with an unblock step; Bucket 4 (`out_of_scope_suggestion`) for an unrelated or aesthetic suggestion. A generic deferred minor closure is forbidden for Bucket 1.
3. The caller resolves findings, confirms choices with the user when needed, and supplies fresh evidence. This skill does not apply fixes or treat a proposed change as an executed change.
4. For a fix pass, read [re-review-prompt.md](references/re-review-prompt.md). Verdict each open finding `ADDRESSED`, `PARTIAL`, or `NOT_ADDRESSED`; review only the fix evidence, affected checks, and immediate ripple. Keep unchanged open findings and root-cause keys; do not re-audit unrelated history.

## 5. Output Contract

For Standard, report the checkpoint, what was verified, only relevant bucketed findings (or `None`), and the next action or blocking question. Material and explicitly requested formal reviews use this exact order:

1. `Header`: `Checkpoint Type`, `Depth`, `Reviewer Mode`, `Pass` (`Round 1` or `Re-review Round N`), `Scope`.
2. `Strengths`: 1–3 concrete observations backed by evidence.
3. `Re-review verdict table` (Rounds 2+ only): `Finding ID | Root-cause key | Status | Evidence`.
4. `Findings by Bucket`: Bucket 1 (`critical`, `important`, `objective_minor`), Bucket 2 (`needs_decision`), Bucket 3 (`blocked_external`), Bucket 4 (`out_of_scope_suggestion`). Each finding: `ID | Severity/Label | Root-cause key | Location | Evidence | Expected fix or Options`; write `None` for empty buckets.
5. `Declined to judge`: set-aside observation and reason, or `None`.
6. `Overall status`: `Needs Fixes` if Bucket 1 remains; else `Needs Decision` if Bucket 2 remains; else `Blocked External` if an external dependency directly blocks an active fix; else `Clean`.

An empty decision checkpoint does not authorize the next step: if the user's verdict is missing, report `needs_decision`, not `Clean`. Check claims against the actual snapshot, files, diffs, and observed verification output. Distinguish declared configuration from behavior actually exercised.
