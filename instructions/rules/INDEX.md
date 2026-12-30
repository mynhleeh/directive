---
name: rules-index
description: "Catalog of maintained and archived rules under instructions/rules/. Read to find a rule, its trigger, and its precedence."
version: 1.13.0
tags: [rules, index, tiers, lifecycle, governance, constraints, standards]
metadata:
  author: "directive"
  scope: "All active and archived rule specifications under instructions/rules/"
---

# Rules Index

Find a rule by its purpose, then read its full body and applicability declaration before relying on it. This catalog covers only rules stored under `instructions/rules/`. The [repository README](../../README.md) defines source-trust tiers.

Every active rule in this library is strictly standalone, MECE, and generalized across projects, domains, and harnesses, with 0 cross-references to other agents, rules, or skills. Cross-references belong strictly in runtime stores (`.agents/`, `.opencode/`, `workspaces/`), and copied library resources obey one-way dependency.

## Choose a Rule

| State | Use | Tier | Rules |
| --- | --- | --- | --- |
| [`active/`](active/) | Maintained rules for matching tasks and files | Tier 5 | 9 |
| [`archive/`](archive/) | Retired rules for historical reference | Tier 6 | 3 |

A catalog entry does not prove that a rule was loaded or applies to the current task. Check its `trigger` and, for a `glob` rule, its `globs` in the full file. The priority values below describe conflicts between applicable rules; source-trust tiers describe provenance, not precedence.

## Active Rules

| Rule | When it applies | Priority | Purpose |
| --- | --- | --- | --- |
| [`chat-issue-presentation`](active/chat-issue-presentation.rule.md) | Always | 4 | Enforces context-anchor-first chat openings, concrete examples instead of empty analogies, single-idea bullets, first-use-only glosses, format switching on confusion, and compact Evidence. |
| [`clean-engineering-and-testing`](active/clean-engineering-and-testing.rule.md) | Matching code and test files | 5 | Enforces language-agnostic alignment, zero-guesswork halting, cohesive <= 25-line functions, conditional exact-decimal arithmetic, edge-case test coverage, and dual verification (Gate 2 protects confirmed requirements/deliverable specs, not closed execution plans). |
| [`core-collaboration-charter`](active/core-collaboration-charter.rule.md) | Always | 2 and 3 | Sets R1–R8 collaboration invariants (including isolated demo/spike carve-out, Output-as-Truth living artifact sync, confirmed-rule protection, disposable execution specs, and MECE standalone resources), whole-unit scope, generic autonomous read-only waiver, workspace safety, and role-based precedence. |
| [`decision-autonomy-and-batching`](active/decision-autonomy-and-batching.rule.md) | Always | 3 | Enforces Level 1–3 autonomy (act, decide with upfront 3-field notice, stop and ask), Level 3 4-step checkpoint loop, one-decision batching, adaptive 4-condition spec/plan trigger with skip notice (Level 1 silent), outside-repo default storage, isolated demo/spike lane, scoped doc-gate override, interactive questioning, single-topic prompts, no read-only audit waiver, and no silent consent. |
| [`file-folder-organization`](active/file-folder-organization.rule.md) | Matching workspace paths | 4 | Defines single-source delimiter rules (`-` vs. `_`), date/sequence tokens, ASCII charset, language tiers, 4-level depth, plural categories, and root hygiene. |
| [`knowledge-grounding-and-citation`](active/knowledge-grounding-and-citation.rule.md) | Always | 5 | Defines the 4-tier workspace authority hierarchy (Tier 1–Tier 4; Artifact Drift Protocol applies to confirmed/deliverable specs, not closed execution plans), dynamic local-over-shared discovery, external verification, and 3-channel source attribution hygiene. |
| [`markdown-formatting-and-layout`](active/markdown-formatting-and-layout.rule.md) | Matching Markdown files | 4 | Sets Markdown form selection, density caps, whitespace, zero thematic breaks, compact tables, inline-code boundaries, and a portable zero-defect checklist. |
| [`review-fix-convergence`](active/review-fix-convergence.rule.md) | Always | 3 | Overrides delegated defer-minor and no-human-wait shortcuts with 4-bucket finding triage, 3-depth reviewer routing, bounded 3-round convergence (plus explicit unbounded override with safety brakes), and a compact Loop Receipt on Standard/Material deliverables. |
| [`task-workflow-and-construction`](active/task-workflow-and-construction.rule.md) | Always | 6 | Defines the six-phase pipeline, dynamic skill discovery, adaptive 4-condition plan and scaffold-first gate, minimal-slice demo/spike option, outside-repo disposable storage, FIFO/LIFO ordering, subagent isolation, output-as-truth sweep, and handover. |

"Always" means `trigger: always_on`; other rows use `trigger: glob`. The table summarizes scope but does not replace the exact patterns in each rule.

## Archived Rules

| Rule | Historical purpose |
| --- | --- |
| [`database-design-and-sql`](archive/database-design-and-sql.rule.md) | Database modeling, SQL implementation, and verification standards. |
| [`software-architecture-and-modeling`](archive/software-architecture-and-modeling.rule.md) | Requirements, object-oriented analysis and design, and UML modeling boundaries. |
| [`technical-writing-principles`](archive/technical-writing-principles.rule.md) | Retired from active rules; non-duplicated engineering documentation standards and gates were consolidated into `technical-doc-author` so the skill is standalone and self-verifying. |

Archived rules are reference material. Do not include them in active rule selection by default.

## Maintenance Rules

1. List each rule under its matching `active/` or `archive/` state. Record the correct priority for each active rule.
2. Record source-trust tiers here: Tier 5 for active rules and Tier 6 for archived rules. Do not add tier metadata to individual `*.rule.md` files.
3. Keep active library rules standalone, generalized, and free of peer cross-references. A workspace may select, adapt, combine, or split rules to fit its domain and harness; do not assume its native rule set must match this catalog file for file.
4. Validate each workspace's active rule declarations and behavior against that workspace's requirements and native format. Do not impose this catalog's trigger schema on another harness without checking its format.
5. When a workspace explicitly maintains paired source and deployed stores, verify the intended relationship for that pair. Report approved customizations and unresolved differences rather than claiming exact parity by default.
