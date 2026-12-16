---
name: knowledge-index
description: "Catalog of learning and reference documents under knowledge/. Read to find a document, its source, and its source-trust tier."
version: 1.9.0
tags: [knowledge, index, tiers, papers, guides, articles, citations]
metadata:
  author: "directive"
  scope: "All learning and evidence documents under knowledge/"
---

# Knowledge Index

Find a reference document and check its source before relying on it. This catalog covers only documents stored under `knowledge/`. The [repository README](../README.md) defines source-trust tiers.

## Choose a Category

| Category | Contains | Default tier | Check before using |
| --- | --- | --- | --- |
| [`papers/`](papers/) | Peer-reviewed papers and formal technical reports | Tier 1 | Classify preprints and non-peer-reviewed whitepapers individually as Tier 3 or Tier 4. |
| [`guides/`](guides/) | Vendor documentation, books, and practitioner guides | Tier 3 | Classify verified official vendor documents and canonical textbooks individually as Tier 2. |
| [`articles/`](articles/) | Technical articles, blog posts, and case studies | Tier 4 | Classify unverified opinion or summary material individually as Tier 6. |

A category's default tier does not override the tier recorded for an individual document below.

## Document Catalog

### Papers

No documents yet. The folder contains only `.gitkeep`.

### Guides

| Document | Tier | Source & updated | Use |
| --- | --- | --- | --- |
| [The Complete Guide to Building Skills for Claude](guides/the-complete-guide-to-building-skill-for-claude.pdf) | Tier 2 | Local vendor PDF (Anthropic) - *updated 2026-08-26* | Official guide to creating skills. |
| [Claude Code Docs Index (llms.txt)](guides/claude-code-docs-index.md) | Tier 2 | [`code.claude.com/docs/llms.txt`](https://code.claude.com/docs/llms.txt) - *updated 2026-12-03* | Find direct Claude Code documentation pages. |
| [VS Code Docs Index (llms.txt)](guides/vs-code-docs-index.md) | Tier 2 | [`code.visualstudio.com/llms.txt`](https://code.visualstudio.com/llms.txt) - *updated 2026-12-11* | Find VS Code documentation, including agent configuration. |
| [Codex Docs Index (llms.txt)](guides/codex-docs-index.md) | Tier 2 | [`learn.chatgpt.com/docs/llms.txt`](https://learn.chatgpt.com/docs/llms.txt) - *updated 2026-12-10* | Find Codex and ChatGPT documentation pages. |
| [Google Antigravity Docs Index (llms.txt)](guides/antigravity-docs-index.md) | Tier 2 | [`antigravity.google/llms.txt`](https://antigravity.google/llms.txt) - *updated 2026-12-03* | Find direct Antigravity documentation pages. |
| [Claude Code Tools Reference](guides/claude-code-tools-reference.md) | Tier 2 | [`code.claude.com/docs/en/tools-reference.md`](https://code.claude.com/docs/en/tools-reference.md) - *updated 2026-12-03* | Look up Claude Code tools and permissions. |
| [Antigravity Tools & CLI Reference](guides/antigravity-tools-reference.md) | Tier 5 | Synthesized from official [`antigravity.google/docs`](https://antigravity.google/docs/sdk/tools) pages - *updated 2026-12-03* | Consult a local synthesis; check the linked official pages for current behavior. |

### Articles

No documents yet. The folder contains only `.gitkeep`.

## Maintenance Rules

1. Add each stored document under its category heading with its verified tier, source link or local provenance, updated date (`YYYY-MM-DD`), and a short use note.
2. Record each document's source-trust tier here, not in the document or its frontmatter. Check the individual entry rather than assigning a tier from its folder alone.
3. Keep a retired or superseded document only when its historical provenance is needed. Update or remove its catalog entry when its stored file changes.
