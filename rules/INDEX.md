---
name: rules-index
description: "Catalog of reusable rules under rules/. Read to find a rule, its trigger, and its precedence."
version: 1.15.0
tags: [rules, index, tiers, governance, constraints, standards]
metadata:
  author: "directive"
  scope: "Reusable rule specifications under rules/"
---

# Rules Index

Find a rule by purpose, then read its full body and applicability declaration. This catalog covers only rules stored in `rules/`; the [repository README](../README.md) defines source-trust tiers.

Library rules stay standalone and generalized, with no references to peer agents, rules, or skills. Cross-references belong in runtime stores; copied library resources follow one-way dependencies.

| Rule | Applies when | Priority | Tier | Purpose |
| --- | --- | --- | --- | --- |
| [`chat-issue-presentation`](chat-issue-presentation.rule.md) | Always | 4 | 5 | Context-first chat findings, examples, and silent-when-green verification. |
| [`clean-engineering-and-testing`](clean-engineering-and-testing.rule.md) | Matching code and test files | 5 | 5 | Clean implementation, edge-case testing, and dual verification. |
| [`core-collaboration-charter`](core-collaboration-charter.rule.md) | Always | 2 | 5 | Collaboration, scope, evidence, and resource boundaries. |
| [`decision-autonomy-and-batching`](decision-autonomy-and-batching.rule.md) | Always | 3 | 5 | Level 1–3 decisions, planning gates, batching, and approval prompts. |
| [`file-folder-organization`](file-folder-organization.rule.md) | Matching workspace paths | 4 | 5 | Portable naming, directory depth, and root hygiene. |
| [`knowledge-grounding-and-citation`](knowledge-grounding-and-citation.rule.md) | Always | 5 | 5 | Source authority, discovery, verification, and attribution. |
| [`markdown-formatting-and-layout`](markdown-formatting-and-layout.rule.md) | Matching Markdown files | 4 | 5 | Markdown structure, spacing, presentation, and check discipline. |
| [`review-fix-convergence`](review-fix-convergence.rule.md) | Always | 3 | 5 | Four-bucket triage and evidence-based fix/re-review convergence. |

"Always" means `trigger: always_on`; other rows use `trigger: glob`. Priority resolves applicable-rule conflicts (recording the highest rule-level rank when a rule spans multiple clause priorities; check the rule body for clause-level ranks), whereas source-trust tier describes provenance. A catalog entry alone does not prove a rule was loaded.

## Maintenance

1. Record each stored rule and its priority and source-trust tier here; do not add tier metadata to the rule files.
2. Keep library rules standalone and generalized. A target workspace may adapt triggers and contents to its own native harness; verify its declared activation and behavior separately.
3. When a workspace explicitly maintains paired source and runtime stores, report approved customizations and unresolved differences rather than assuming byte-for-byte parity.
