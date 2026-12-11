---
name: rules-index
description: "Index, authority hierarchy, lifecycle state, and trust classification for workspace rules under instructions/rules/ (active, archive). Read to discover active governance invariants and archived rule history."
version: 1.9.0
tags: [rules, index, tiers, lifecycle, governance, constraints, standards]
metadata:
  author: "directive"
  scope: "All active and archived rule specifications under instructions/rules/"
---

# Rules Index

Catalog, lifecycle state, authority hierarchy, and source-trust classification for workspace rules under `instructions/rules/`. Canonical definitions of the 6-tier trust scale live in [README.md](../../README.md).

## Lifecycle State & Source Trust Overview

| Lifecycle State | Focus & Provenance | Tier | Count | Notes |
| --- | --- | --- | --- | --- |
| [`active/`](active/) | Maintained in-house engineering, formatting, and collaboration governance rules | `Tier 5` | 8 rules | Operational Role: Workspace Governance; mirrored to `.agents/rules/` inside `directive`, and selectively adapted per external workspace |
| [`archive/`](archive/) | Retired domain-specific rules kept for historical reference | `Tier 6` | 2 rules | Historical reference only; excluded from active precedence and scaffolding |

## Rule Catalog by State

### Active Rules

| Rule | Scope & Purpose | Precedence | Summary |
| --- | --- | --- | --- |
| [`chat-issue-presentation`](active/chat-issue-presentation.rule.md) | Chat Presentation | Priority 4 | Plain-first problem framing, example before internals, prose defaults, aligned single-issue decisions, `<= 3`-line delta-only Evidence |
| [`clean-engineering-and-testing`](active/clean-engineering-and-testing.rule.md) | Code Quality & Testing | Priority 5 | Micro-unit inside-out delivery, zero-guesswork halting, precision arithmetic, edge-case test matrix |
| [`core-collaboration-charter`](active/core-collaboration-charter.rule.md) | Core Collaboration | Priority 2 & 3 | R1–R7 invariants, internal four-link reasoning validity, workspace safety boundaries, and rule precedence |
| [`file-folder-organization`](active/file-folder-organization.rule.md) | File & Folder Hygiene | Priority 4 | Domain-neutral naming delimiters, 4-level hierarchy, plural category pools, root hygiene, and 6 verification gates |
| [`knowledge-grounding-and-citation`](active/knowledge-grounding-and-citation.rule.md) | Knowledge Grounding | Priority 5 | Standalone, domain-agnostic 4-tier grounding roles, dynamic discovery, external verification, and 3-channel attribution |
| [`markdown-formatting-and-layout`](active/markdown-formatting-and-layout.rule.md) | Markdown Layout | Priority 4 | Content density, compact tables, zero thematic breaks, zero HTML entities, deterministic awk checks |
| [`task-workflow-and-construction`](active/task-workflow-and-construction.rule.md) | Task Orchestration | Priority 6 | Six-phase pipeline, scaffold-first construction, binary deliverable safety, cross-platform whole-scope sweeps |
| [`technical-writing-principles`](active/technical-writing-principles.rule.md) | Technical Writing | Priority 5 | Ten universal authoring principles, anti-AI filters, 2-tier quality gates, and pre-export deliverable hygiene |

### Archived Rules

| Rule | Scope & Purpose | Summary |
| --- | --- | --- |
| [`database-design-and-sql`](archive/database-design-and-sql.rule.md) | Database Design & SQL | Retired ER/EER modeling, 1NF-BCNF normalization proofs, exact DECIMAL math, symmetric triggers, 5-category SQL verification |
| [`software-architecture-and-modeling`](archive/software-architecture-and-modeling.rule.md) | Software Architecture | Retired separation of Requirements/OOA/OOD, Inside-Out dependencies, SOLID principles, and UML modeling |

## Maintenance Rules

1. Register each new rule in `Rule Catalog by State` under its corresponding lifecycle state table (`active/` or `archive/`), including active `Precedence` where applicable.
2. Manage source tiers exclusively within this `INDEX.md` document (`Tier 5` for `active/`, `Tier 6` for `archive/`). Never record tier metadata inside individual `*.rule.md` files or frontmatter.
3. Mirror `active/` rules to `.agents/rules/` for `directive`'s own workspace; when deploying to external project or course workspaces, select and adapt only domain-compatible rules (never copy software-only rules blindly into non-coding workspaces) and keep `archive/` rules out of active scaffolding.
4. Directive source rules and their direct `.agents/rules/` mirrors require `trigger: always_on` or `trigger: glob` with nonempty `globs:` patterns. Validate each file before comparing normalized bodies and declarations; this schema is not imposed on other harnesses. Customized deployments may differ from the library, while corresponding stores for the same selected configuration preserve their selected bodies and activation semantics.
