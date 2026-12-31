---
name: agent-workspaces
description: "Use when inspecting, designing, creating, updating, bootstrapping, or archiving agent configuration in the Directive repository or a named target workspace."
version: 2.1.0
tags: [directive, agents, rules, skills, workspace-lifecycle, archive]
---

# Directive Workspace Agent Lifecycle

## Purpose

Use this skill for lifecycle work on agent configurations. It is tailored to Directive's modular resource library, catalogs, native stores, and mirror conventions. Ordinary research belongs to `directive-research`; use both only when a lifecycle task also needs a separate research deliverable.

## Resource Model

Treat each resource according to its role:

| Resource | Directive role |
| --- | --- |
| Agents | Persona contracts and routing |
| Rules | Scoped governance with declared activation |
| Skills | Task workflows and domain procedures |
| References | Evidence and detailed lookup sources |
| Helpers | Deterministic validation or repeatable transformations |

Discover canonical sources and owning indexes from the repository entry documentation. Directive's standalone agent, rule, and skill library resides in `instructions/` (`agents/`, `rules/`, `skills/`, with flat `skills/active/` and `skills/archive/` categorized by `domain` inside `instructions/skills/INDEX.md`); domain- or project-specific workspace configurations live at root-level `workspaces/` (`active/` and `archive/`). Directive's own agent, rule, and runtime skill sources live under `.agents/` (with runtime skills unified in `.agents/skills/`, and OpenCode project agent definitions in `.opencode/agents/`). A catalog entry or file's presence does not prove runtime activation.

## Inspect and Design

1. Confirm whether the target is this Directive repository or another explicitly named workspace. Ask for a path if the target is unclear.
2. Inspect the target root, entry documents, native agent stores, resource inventories, any catalogs or mirrors, and dependency links. Read governing sources fully; do not impose Directive's layout or declarations on an external target.
3. Classify each candidate as canonical, mirror, shared reference, workspace-specific resource, or external source. Distinguish Live-paired active workspaces (paired 1:1 with an external live folder) from Single-store active workspaces (a single canonical directory inside `workspaces/active/` with no external live folder); do not flag a missing external live copy for Single-store entries. Preserve rule triggers and harness-specific declarations.
4. Apply **Prune-Before-Add** and **Anti-Bloat**: inspect existing configs first to subtract, merge, or archive redundant mirrors, dormant skill pools, overlapping rules, brittle phrase tests, and obsolete workspace configs before creating new components, and keep specs, rules, and docs proportional to real risk. Recommend the smallest set of agents, rules, skills, and helpers that cover distinct responsibilities, preferring composition through references and declared interfaces over duplicated instructions. When designing or modifying files under `instructions/`, `.agents/`, `.opencode/agents/`, or `workspaces/`, check isolation, role split, and generalization compliance against `.agents/rules/instruction-library-governance.rule.md`.
5. Present destination paths, source ownership, proposed resources, exact write/delete scope, verification, and unverified runtime behavior. Wait for approval before changing native configuration.

## Implement and Verify

1. Change only approved files and preserve unrelated work.
2. Keep target source read-only during inspection. Before writes, require approval for the exact target and change scope.
3. Preserve native frontmatter and activation semantics. Sync a corresponding mirror or stored active bundle only within approved write scope; if its pair is out of scope, report the observed difference and pending synchronization instead of claiming parity. Do not create a mirror where none exists.
4. Update an owning catalog only when it exists and is in the approved scope. Use its documented generator when available; otherwise follow its observed manual maintenance convention. Inspect the diff and stop if unrelated drift appears.
5. Verify applicable source/mirror or live/stored parity, links, catalog entries, path and trigger semantics, tests, and formatting. For edits to `instructions/`, `.agents/`, `.opencode/agents/`, or `workspaces/`, execute the mandatory verification commands defined in `.agents/rules/instruction-library-governance.rule.md`. Mark unavailable or out-of-scope checks as pending or not applicable. Report static declarations separately from behavior exercised in the native runtime; a file write does not prove activation.

## Bootstrap

Bootstrap only when explicitly requested for a named harness and target. Verify current official documentation for discovery paths, formats, permissions, and activation. Check declared tools against the observed runtime inventory. Do not create uncertain files or delete out-of-scope configuration. A successful write is not evidence that the harness loaded it.

## Archive

Keep target sources read-only while inspecting and classifying them. Identify the approved destination and classify skills as shared catalog resources, promotion candidates, or workspace-coupled resources. Reference shared skills rather than copying their folders; when promoting or archiving into `instructions/`, verify isolation and one-way dependency compliance against `.agents/rules/instruction-library-governance.rule.md` (and keep active library files free of references to archived slugs). Present the archive map, catalog changes, and live-copy retirement scope; wait for approval before copying, moving, registering, or deleting. Verify archived content and hashes or parity after approval.

## Coordination

Use agents to route work, rules to govern applicable behavior, skills to execute specialized workflows, references to ground claims, and helpers for deterministic checks. Read each selected resource before relying on it. Do not flatten these formats into a single prompt or silently promote one resource type into another. When work spans formats, maintain traceability between the approved decision, affected sources, mirrors, catalogs, and checks.

## Common Failures

- Treating a mirror as canonical: verify ownership before editing.
- Copying shared skills into a workspace bundle: record their source references.
- Treating a file or index entry as proof of activation: run a bounded native check or state that activation remains unverified.
- Combining unrelated resource changes: group by one approved decision and verify each group.
- Archiving before approval: provide the read-only map first.
