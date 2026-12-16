---
name: workspaces-index
description: "Catalog of active workspace configurations and archived snapshots under instructions/workspaces/. Read to find a workspace and its README."
version: 1.2.0
tags: [workspaces, index, tiers, lifecycle, snapshots, bundles]
metadata:
  author: "directive"
  scope: "All cohesive active and archived workspace bundles under instructions/workspaces/"
---

# Workspaces Index

Find a workspace configuration here, then open its README for its purpose, components, and limits. These bundles contain project-specific agent setups, not standalone reusable agents or skills. The [repository README](../../README.md) defines the source-trust tiers.

## Choose a Workspace

| State | Use | Tier | Workspaces |
| --- | --- | --- | --- |
| [`active/`](active/) | Configurations maintained for their matching live workspaces | Tier 5 | 2 |
| [`archive/`](archive/) | Historical snapshots for reference, not active deployment defaults | Tier 6 | 4 |

An active bundle is a stored copy of its matching live harness configuration. Its files do not, by themselves, prove what a runtime has loaded or executed.

## Active Workspaces

| Workspace | Purpose |
| --- | --- |
| [`computer-network`](active/computer-network/README.md) | Supports beginner-friendly Computer Networks study, English multiple-choice practice, and checked networking calculations. |
| [`second-brain`](active/second-brain/README.md) | Supports PARA file and Notion database administration through a workspace steward and its harness configuration. |

## Archived Workspaces

| Workspace | Preserved setup |
| --- | --- |
| [`database-prj`](archive/database-prj/README.md) | Database design and project-defense support for a MySQL construction project. |
| [`kinh-te-chinh-tri-mac-lenin`](archive/kinh-te-chinh-tri-mac-lenin/README.md) | Political Economy study and exam practice, including course tools and harness entry points. |
| [`operating-system`](archive/operating-system/README.md) | Operating Systems teaching, exam practice, and algorithm tools. |
| [`pfms-oop`](archive/pfms-oop/README.md) | Personal finance OOP project support, including two agents, project rules, and an SRS audit skill. |

## Maintenance Rules

1. Keep multi-component, project-specific configurations here. Each bundle has a `README.md`, a root `.agents/` tree, and any other harness configuration trees used by that workspace. Keep reusable standalone agents, rules, and skills in their respective shared catalogs.
2. Keep only project-specific skills in a bundle. List shared or third-party skills in its README instead of copying their folders.
3. For each active harness tree, keep one stored copy paired with its live configuration. Preserve each harness's own structure and compare the pair after approved changes; do not create a third copy.
4. When a project finishes, move its bundle to `archive/` and update this catalog. An archived bundle is a historical reference, not evidence of the current live setup.
5. Record source-trust tiers in this index: Tier 5 for active bundles and Tier 6 for archived bundles. Do not add tier metadata to individual agent or rule files.
