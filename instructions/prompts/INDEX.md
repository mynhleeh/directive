---
name: prompts-index
description: "Index, capabilities catalog, and trust classification for prompt collections and captures under instructions/prompts/ (active, archive, external). Read to discover available system prompts and external references."
version: 1.2.0
tags: [prompts, index, tiers, system-prompts, personas, instructions]
metadata:
  author: "directive"
  scope: "All prompt collections under instructions/prompts/"
---

# Prompts Index

Catalog and source-trust classification for prompt collections under `instructions/prompts/`. Canonical definitions of the 6-tier trust scale live in [README.md](../../README.md).

## Lifecycle State & Source Trust Overview

| Lifecycle State | Focus & Provenance | Tier | Count | Notes |
| --- | --- | --- | --- | --- |
| [`active/`](active/) | In-house prompt packages | `Tier 5` | 0 packages | Reserved; no prompts are currently maintained |
| [`archive/`](archive/) | Retired in-house prompts kept for historical reference | `Tier 6` | 5 entries | Two standalone prompts and three packages |
| [`external/`](external/) | Third-party prompt captures and leak repositories | `Tier 6` | 2 submodules | Unverified captures; structural syntax examples only |

## Prompt Catalog by State

### Active Prompts

No active prompt packages.

### Archived Prompts

| Prompt | Domain | Tier | Description |
| --- | --- | --- | --- |
| [`dsa`](archive/dsa.md) | Data Structures & Algorithms | `Tier 6` | Retired problem-solving prompt for competitive programming and data structure practice |
| [`n8n`](archive/n8n.md) | Workflow Automation | `Tier 6` | Retired workflow automation prompt for node-based orchestration and API triggers |
| [`autonomous-software-engineer`](archive/autonomous-software-engineer/instruction.md) | Software Engineering | `Tier 6` | Retired autonomous software engineer prompt |
| [`deep-reasoning-researcher`](archive/deep-reasoning-researcher/instruction.md) | Deep Research | `Tier 6` | Retired deep reasoning researcher prompt |
| [`psychological-counselor`](archive/psychological-counselor/instruction.md) | Psychological Counseling | `Tier 6` | Retired multi-file counseling prompt package; not active clinical guidance |

### External Prompt Registries

| Repository | Origin | Tier | Purpose |
| --- | --- | --- | --- |
| [`system-prompts-and-models-of-ai-tools`](external/system-prompts-and-models-of-ai-tools/) | Git Submodule | `Tier 6` | Community collection of AI tool system prompts and model configuration guides |
| [`system_prompts_leaks`](external/system_prompts_leaks/) | Git Submodule | `Tier 6` | Large-scale repository of extracted commercial system prompts across major AI providers |

## Maintenance Rules

1. Register each new prompt package in `Prompt Catalog by State` under its corresponding lifecycle state table.
2. Manage source tiers exclusively within this `INDEX.md` document. Never record tier metadata inside individual prompt files or frontmatter.
3. Treat `external/` prompt captures strictly as structural syntax examples; prohibited as active factual authority or official vendor documentation.
