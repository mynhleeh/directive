---
name: workspaces-index
description: "Catalog of active workspace configurations (live-paired and single-store) and archived snapshots under workspaces/. Read to find a workspace and its README."
version: 1.4.0
tags: [workspaces, index, tiers, lifecycle, snapshots, bundles]
metadata:
  author: "directive"
  scope: "All cohesive active and archived workspace bundles under workspaces/"
---

# Workspaces Index

Find a workspace configuration here, then open its README for its purpose, components, and limits. These bundles contain domain- or project-specific agent setups, not standalone reusable agents or skills. The [repository README](../README.md) defines the source-trust tiers.

## Choose a Workspace

| State | Use | Tier | Workspaces |
| --- | --- | --- | --- |
| [`active/`](active/) | Live-paired mirrors and single-store standalone workspace configurations | Tier 5 | 4 |
| [`archive/`](archive/) | Historical snapshots for reference, not active deployment defaults | Tier 6 | 4 |

An active bundle is either `Live-paired` (a stored copy mirrored 1:1 with its matching live harness configuration on disk) or `Single-store` (a single canonical directory maintained directly inside `workspaces/active/` with no external live folder). Its files do not, by themselves, prove what a runtime has loaded or executed.

## Active Workspaces

| Workspace | Storage | Purpose |
| --- | --- | --- |
| [`academy`](active/academy/README.md) | `Single-store` | General study workspace and standalone starter configuration for creating independent subject-specific workspaces. |
| [`computer-network`](active/computer-network/README.md) | `Live-paired` | Supports Vietnamese deductive Computer Networks study, canonical English multiple-choice practice, and checked networking calculations. |
| [`second-brain`](active/second-brain/README.md) | `Live-paired` | Supports PARA file and Notion database administration through a workspace steward and its harness configuration. |
| [`watching-youtube`](active/watching-youtube/README.md) | `Live-paired` | Autonomous YouTube video and playlist inspection, 2-tier read-only subagent verification, resumable ADR task logs, Vietnamese triage digests, and local faster-whisper fallback for Antigravity and OpenCode. |

## Archived Workspaces

| Workspace | Preserved setup |
| --- | --- |
| [`database-prj`](archive/database-prj/README.md) | Database design and project-defense support for a MySQL construction project. |
| [`kinh-te-chinh-tri-mac-lenin`](archive/kinh-te-chinh-tri-mac-lenin/README.md) | Political Economy study and exam practice, including course tools and harness entry points. |
| [`operating-system`](archive/operating-system/README.md) | Operating Systems teaching, exam practice, and algorithm tools. |
| [`pfms-oop`](archive/pfms-oop/README.md) | Personal finance OOP project support, including two agents, project rules, and an SRS audit skill. |

## Maintenance Rules

1. Keep multi-component, domain- or project-specific configurations here. Each bundle has a `README.md`, a root `.agents/` tree, and any other harness configuration trees used by that workspace. Keep reusable standalone agents, rules, and skills in `instructions/`.
2. List recommended owned skill domains and external skill families in each workspace `README.md` instead of copying shared skill folders into the bundle.
3. Label every active bundle as `Live-paired` or `Single-store`. For each `Live-paired` tree, keep one stored copy paired with its live configuration, preserve each harness's own structure, and compare the pair after approved changes; do not flag a missing external live copy for `Single-store` entries.
4. When a project finishes, move its bundle to `archive/` and update this catalog. An archived bundle is a historical reference, not evidence of the current live setup.
5. Record source-trust tiers in this index: Tier 5 for active bundles and Tier 6 for archived bundles. Do not add tier metadata to individual agent or rule files.
