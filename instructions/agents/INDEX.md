---
name: agents-index
description: "Catalog of maintained and archived agent definitions under instructions/agents/. Read to choose an agent and find its full definition."
version: 2.2.0
tags: [agents, index, tiers, lifecycle, orchestration, capabilities]
metadata:
  author: "directive"
  scope: "All active and archived agent definitions under instructions/agents/"
---

# Agents Index

Find an agent by what it does, then read its full definition before using or adapting it. This catalog covers only agents stored under `instructions/agents/`. The [repository README](../../README.md) defines source-trust tiers.

## Choose an Agent

| State | Use | Tier | Agents |
| --- | --- | --- | --- |
| [`active/`](active/) | Maintained definitions for matching tasks | Tier 5 | 1 |
| [`archive/`](archive/) | Retired definitions for historical reference | Tier 6 | 2 |

A definition's presence here does not select the agent or prove that a harness has loaded it.

## Maintained Agents

| Agent | Purpose |
| --- | --- |
| [`cv-architect`](active/cv-architect/agent.md) | Creates and revises evidence-based CV, resume, and technical portfolio content for a target role. |

This is a reusable definition, not an agent deployed as this repository's default.

## Archived Agents

| Agent | Historical purpose |
| --- | --- |
| [`academic-mentor`](archive/academic-mentor/agent.md) | Former monolithic IT/CS tutoring agent. Retired after decomposing its workflows into standalone `academy`-domain skills and the `workspaces/active/academy/` workspace configuration. |
| [`omni`](archive/omni/agent.md) | Former general-purpose agent for coordinating skills and complex tasks. Retained for reference, not active setup. |

## Setup References

The following skill families and rules are references for adapting these agents to a suitable workspace. They are not a runtime routing list. An agent must still discover applicable skills and follow the rules of its active workspace.

| Agent | Skill families | Rule references |
| --- | --- | --- |
| `cv-architect` | [`active/`](../skills/active/), `humanizer/`, `anthropics/`, `superpowers/`, `Auto-Empirical-Research-Skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md), [`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md), [`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md) |
| `academic-mentor` (archived) | [`active/`](../skills/active/), `superpowers/`, `scientific-agent-skills/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md), [`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md) |
| `omni` (archived) | [`active/`](../skills/active/), `superpowers/`, `andrej-karpathy/`, `humanizer/`, `anthropics/`, `diagram-skills-package/`, `scientific-agent-skills/`, `ui-ux-pro-max-skill/`, `reuseforge-standalone-bundle-v1.0.0/`, `orca/`, `ppt-master/`, `AI-Research-SKILLs/` | [`core-collaboration-charter`](../rules/active/core-collaboration-charter.rule.md), [`knowledge-grounding-and-citation`](../rules/active/knowledge-grounding-and-citation.rule.md), [`task-workflow-and-construction`](../rules/active/task-workflow-and-construction.rule.md), [`clean-engineering-and-testing`](../rules/active/clean-engineering-and-testing.rule.md), [`markdown-formatting-and-layout`](../rules/active/markdown-formatting-and-layout.rule.md), [`file-folder-organization`](../rules/active/file-folder-organization.rule.md), [`technical-writing-principles`](../rules/active/technical-writing-principles.rule.md) |

Archived references describe historical setups; they do not make them active choices.

## Maintenance Rules

1. List each agent under its matching `active/` or `archive/` state. Keep this catalog limited to definitions stored under `instructions/agents/`.
2. Record source-trust tiers here: Tier 5 for maintained agents and Tier 6 for archived agents. Do not add tier metadata to individual `agent.md` files.
3. Select or adapt a maintained agent only when it fits the target task. Do not use archived definitions as active setup defaults.
4. Treat skill families and rules above as setup references. Check the target workspace and runtime before choosing skills or claiming that an agent or rule is active.
