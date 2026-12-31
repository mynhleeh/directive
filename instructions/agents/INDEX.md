---
name: agents-index
description: "Catalog of reusable agent definitions under instructions/agents/. Read to choose an agent and find its full definition."
version: 2.3.0
tags: [agents, index, tiers, orchestration, capabilities]
metadata:
  author: "directive"
  scope: "Reusable agent definitions under instructions/agents/"
---

# Agents Index

Find an agent by purpose, then read its full definition. This catalog covers only definitions in `instructions/agents/`; the [repository README](../../README.md) defines source-trust tiers.

| Agent | Tier | Purpose |
| --- | --- | --- |
| [`cv-architect`](cv-architect/agent.md) | Tier 5 | Creates and revises evidence-based CV, resume, and technical portfolio content for a target role. |

The reusable definition is not deployed as this repository's default. File presence does not select an agent or prove runtime activation.

## Maintenance

1. List only agent definitions actually stored under `instructions/agents/`; keep their source-trust tiers here rather than inside definitions.
2. Select or adapt an agent only when it fits the target task. Check native workspace declarations and observed runtime behavior before claiming activation.
