---
name: rules-index
description: "Catalog of maintained and archived rules under instructions/rules/. Read to find a rule, its trigger, and its precedence."
version: 1.9.0
tags: [rules, index, tiers, lifecycle, governance, constraints, standards]
metadata:
  author: "directive"
  scope: "All active and archived rule specifications under instructions/rules/"
---

# Rules Index

Find a rule by its purpose, then read its full body and applicability declaration before relying on it. This catalog covers only rules stored under `instructions/rules/`. The [repository README](../../README.md) defines source-trust tiers.

## Choose a Rule

| State | Use | Tier | Rules |
| --- | --- | --- | --- |
| [`active/`](active/) | Maintained rules for matching tasks and files | Tier 5 | 8 |
| [`archive/`](archive/) | Retired rules for historical reference | Tier 6 | 2 |

A catalog entry does not prove that a rule was loaded or applies to the current task. Check its `trigger` and, for a `glob` rule, its `globs` in the full file. The priority values below describe conflicts between applicable rules; source-trust tiers describe provenance, not precedence.

## Active Rules

| Rule | When it applies | Priority | Purpose |
| --- | --- | --- | --- |
| [`chat-issue-presentation`](active/chat-issue-presentation.rule.md) | Always | 4 | Makes chat explanations plain-first, uses an example before internals, and keeps evidence summaries brief. |
| [`clean-engineering-and-testing`](active/clean-engineering-and-testing.rule.md) | Matching code and test files | 5 | Requires small, grounded code changes, edge-case tests, and verification after edits. |
| [`core-collaboration-charter`](active/core-collaboration-charter.rule.md) | Always | 2 and 3 | Sets the R1–R8 collaboration rules, source checks, decision boundaries, and rule precedence. |
| [`file-folder-organization`](active/file-folder-organization.rule.md) | Matching workspace paths | 4 | Sets naming, folder-depth, and directory-hygiene checks. |
| [`knowledge-grounding-and-citation`](active/knowledge-grounding-and-citation.rule.md) | Always | 5 | Defines workspace source roles, discovery, verification, and attribution. |
| [`markdown-formatting-and-layout`](active/markdown-formatting-and-layout.rule.md) | Matching Markdown files | 4 | Sets Markdown structure, spacing, table, and syntax checks. |
| [`task-workflow-and-construction`](active/task-workflow-and-construction.rule.md) | Always | 6 | Sets the task phases, decision-group workflow, review, and handover checks. |
| [`technical-writing-principles`](active/technical-writing-principles.rule.md) | Matching Markdown files | 5 | Sets technical-document writing and quality checks. |

`Always` means `trigger: always_on`; other rows use `trigger: glob`. The table summarizes scope but does not replace the exact patterns in each rule.

## Archived Rules

| Rule | Historical purpose |
| --- | --- |
| [`database-design-and-sql`](archive/database-design-and-sql.rule.md) | Database modeling, SQL implementation, and verification standards. |
| [`software-architecture-and-modeling`](archive/software-architecture-and-modeling.rule.md) | Requirements, object-oriented analysis and design, and UML modeling boundaries. |

Archived rules are reference material. Do not include them in active rule selection by default.

## Maintenance Rules

1. List each rule under its matching `active/` or `archive/` state. Record the correct priority for each active rule.
2. Record source-trust tiers here: Tier 5 for active rules and Tier 6 for archived rules. Do not add tier metadata to individual `*.rule.md` files.
3. Keep active source rules aligned with their direct `.agents/rules/` mirrors for this repository. When adapting a rule elsewhere, check that it fits the target domain; do not copy an archived or software-only rule into an unrelated active setup by default.
4. For this repository's source rules and direct mirrors, require `trigger: always_on` or `trigger: glob` with a nonempty `globs` declaration. Validate each declaration before comparing source and mirror bodies. Do not impose this schema on a different harness without checking its format.
5. Preserve the selected rule body and activation meaning across corresponding stores of the same configuration. A customized deployment may differ from the reusable library source.
