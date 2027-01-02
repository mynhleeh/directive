---
name: guides-index
description: "Catalog of direct external vendor and specification links alongside locally stored documents under guides/. Read to find a reference, its source, and its source-trust tier."
version: 3.0.0
tags: [guides, index, tiers, docs, references, citations]
metadata:
  author: "directive"
  scope: "Direct external reference links and locally stored documents under guides/"
---

# Guides Index

Find a reference and check its source before relying on it. This catalog indexes direct external reference links to live vendor and specification docs (without local static mirrors) alongside locally stored documents under `guides/`. The [repository README](../README.md) defines source-trust tiers.

Guides default to Tier 3; verified official vendor documents, specifications, and canonical textbooks are individually classified as Tier 2. Individual entry tiers below take precedence over folder defaults.

## Document Catalog

| Document | Tier | Source & updated | Use |
| --- | --- | --- | --- |
| [The Complete Guide to Building Skills for Claude](the-complete-guide-to-building-skill-for-claude.pdf) | 2 | Local vendor PDF (Anthropic) - *updated 2026-08-26* | Official guide to creating skills. |
| [Agent Skills Specification & Docs](https://github.com/agentskills/agentskills) | 2 | Live upstream repo & [agentskills.io](https://agentskills.io) (LF Projects; Apache-2.0 / CC-BY-4.0) | Open format specification, skill-authoring guides, and client-integration architecture. |
| [Claude Code Docs Index (llms.txt)](https://code.claude.com/docs/llms.txt) | 2 | Live vendor index (Anthropic) | Discover direct Claude Code documentation pages. |
| [VS Code Docs Index (llms.txt)](https://code.visualstudio.com/llms.txt) | 2 | Live vendor index (Microsoft) | Discover VS Code documentation, including agent configuration. |
| [Codex Docs Index (llms.txt)](https://learn.chatgpt.com/docs/llms.txt) | 2 | Live vendor index (OpenAI) | Discover Codex and ChatGPT documentation pages. |
| [Google Antigravity Docs Index (llms.txt)](https://antigravity.google/llms.txt) | 2 | Live vendor index (Google) | Discover direct Antigravity documentation pages. |
| [Claude Code Tools Reference](https://code.claude.com/docs/en/tools-reference.md) | 2 | Live vendor reference (Anthropic) | Look up Claude Code built-in tools and permission rules. |
| [Antigravity Tools & CLI Reference](antigravity-tools-reference.md) | 5 | Local synthesis from [Antigravity SDK Tools](https://antigravity.google/docs/sdk/tools) pages - *updated 2026-12-03* | Consult a local synthesis; check the linked official pages for current behavior. |

### Agent Skills Overview

Agent Skills is governed as a Series of LF Projects, LLC (commit `83021e2`, dated 2026-11-04; Apache-2.0 for specification and code, CC-BY-4.0 for non-specification docs); only the format specification is normative, and the bundled reference library is a non-production demonstration.

| Area | Source | Core Value |
| --- | --- | --- |
| Format specification | [specification.mdx](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx) | Sole normative source defining the portable skill directory layout, 6 frontmatter fields and limits, 3-tier progressive disclosure (metadata, instructions, on-demand resources), and 1-level-deep relative file references. |
| Client integration | [adding-skills-support.mdx](https://github.com/agentskills/agentskills/blob/main/docs/client-implementation/adding-skills-support.mdx) | End-to-end 5-step harness architecture covering cross-client discovery conventions, repository trust checks, lenient YAML parsing for unquoted colons, and protecting loaded skills across context compaction. |
| Skill authoring | [best-practices.mdx](https://github.com/agentskills/agentskills/blob/main/docs/skill-creation/best-practices.mdx) | Authoring discipline for keeping instructions focused on agent gaps, matching specificity to task fragility, favoring concrete defaults over option menus, and documenting real gotchas. |
| Agentic scripts | [using-scripts.mdx](https://github.com/agentskills/agentskills/blob/main/docs/skill-creation/using-scripts.mdx) | Guidelines for self-contained, non-interactive CLI scripts with clear help usage, actionable error messages, and structured parseable output. |
| Trigger optimization | [optimizing-descriptions.mdx](https://github.com/agentskills/agentskills/blob/main/docs/skill-creation/optimizing-descriptions.mdx) | Harness-neutral method for writing triggerable descriptions, designing realistic positive and negative queries, and preventing overfitting with train/validation splits. |
| Skill evaluation | [evaluating-skills.mdx](https://github.com/agentskills/agentskills/blob/main/docs/skill-creation/evaluating-skills.mdx) | Structured workflow for designing test cases, running evaluations, writing assertions, grading outputs, and iterating on skill quality. |

## Maintenance

1. Link live authoritative web sources (such as vendor index files, raw Markdown docs, or upstream specification repositories) directly in the Document Catalog instead of mirroring static web snapshots locally.
2. Store local files under `guides/` only when no equivalent live Markdown source exists (such as vendor PDFs) or when a local synthesis is maintained; record verified tier, source or local provenance, updated date (`YYYY-MM-DD`), and a short use note.
3. Record each resource's source-trust tier here, not in the document or its frontmatter; check individual entries rather than inferring a tier from the folder default alone.
4. Update or remove catalog entries when local files or upstream links change; retain a retired local document only when historical provenance is needed.
