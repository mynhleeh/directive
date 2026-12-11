---
name: knowledge-index
description: "Index and tier registry for curated learning and evidence documents under knowledge/ (papers, guides, articles). Read to resolve document tiers, evaluation rules, and current catalog entries."
version: 1.9.0
tags: [knowledge, index, tiers, papers, guides, articles, citations]
metadata:
  author: "directive"
  scope: "All learning and evidence documents under knowledge/"
---

# Knowledge Index

Catalog and source-trust classification for reference documents under `knowledge/`. Canonical definitions of the 6-tier trust scale live in [README.md](../README.md).

## Subfolder Tier Defaults

| Category | Scope | Default Tier | Provenance & Catalog Policy |
| --- | --- | --- | --- |
| [`papers/`](papers/) | Peer-reviewed academic papers and formal technical reports | Tier 1 | Preprints and non-peer-reviewed whitepapers are classified under Tier 3 or Tier 4 in Document Catalog |
| [`guides/`](guides/) | Vendor documentation, canonical books, and practitioner guides | Tier 3 | Official vendor documentation and canonical textbooks are classified under Tier 2 in Document Catalog |
| [`articles/`](articles/) | Technical articles, engineering blog posts, and case studies | Tier 4 | Unverified opinion pieces and summary notes are classified under Tier 6 in Document Catalog |

## Document Catalog

| Document | Category | Tier | Source | Updated | Notes |
| --- | --- | --- | --- | --- | --- |
| [The Complete Guide to Building Skills for Claude](guides/the-complete-guide-to-building-skill-for-claude.pdf) | `guides/` | Tier 2 | Local vendor PDF (Anthropic) | `2026-08-26` | Official Anthropic skill-authoring methodology guide |
| [Claude Code Docs Index (llms.txt)](guides/claude-code-docs-index.md) | `guides/` | Tier 2 | [`code.claude.com/docs/llms.txt`](https://code.claude.com/docs/llms.txt) | `2026-12-03` | Master `.md` link directory; resolve direct pages and follow bounded cross-links when researching |
| [VS Code Docs Index (llms.txt)](guides/vs-code-docs-index.md) | `guides/` | Tier 2 | [`code.visualstudio.com/llms.txt`](https://code.visualstudio.com/llms.txt) | `2026-12-11` | Official VS Code documentation link directory, including agent configuration and customization |
| [Codex Docs Index (llms.txt)](guides/codex-docs-index.md) | `guides/` | Tier 2 | [`learn.chatgpt.com/docs/llms.txt`](https://learn.chatgpt.com/docs/llms.txt) | `2026-12-10` | OpenAI documentation for Codex and ChatGPT, including configuration, tools, and integrations |
| [Google Antigravity Docs Index (llms.txt)](guides/antigravity-docs-index.md) | `guides/` | Tier 2 | [`antigravity.google/llms.txt`](https://antigravity.google/llms.txt) | `2026-12-03` | Master link directory; resolve doc URLs and follow bounded cross-links when researching |
| [Claude Code Tools Reference](guides/claude-code-tools-reference.md) | `guides/` | Tier 2 | [`code.claude.com/docs/en/tools-reference.md`](https://code.claude.com/docs/en/tools-reference.md) | `2026-12-03` | Official complete reference of Claude Code built-in tools, permission rules, and per-tool behavior |
| [Antigravity Tools & CLI Reference](guides/antigravity-tools-reference.md) | `guides/` | Tier 5 | Synthesized from official [`antigravity.google/docs`](https://antigravity.google/docs/sdk/tools) pages | `2026-12-03` | Comprehensive synthesis of Antigravity SDK `BuiltinTools`, App/CLI runtime tools, IDE/legacy aliases, browser, permissions, hooks, sandbox, CLI flags, and slash commands |

`papers/` and `articles/` currently contain no documents beyond `.gitkeep` placeholders.

## Maintenance Rules

1. Register each new document in `Document Catalog` with its subfolder, verified Tier, primary `Source` link (or local provenance), `Updated` date (`YYYY-MM-DD`), and concise scope note.
2. Manage source tiers exclusively within `Document Catalog` in this file. Never record tier metadata inside individual document files or frontmatter.
3. Keep retired or superseded knowledge files only if historically needed; otherwise remove obsolete drafts cleanly.
