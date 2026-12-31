---
name: directive-research
description: "Use when researching, comparing, auditing, or synthesizing Directive workspace agents, rules, skills, references, or external framework documentation."
version: 2.0.0
tags: [directive, research, synthesis, discovery, citation]
---

# Directive Research

Use when researching, comparing, auditing, or synthesizing this Directive workspace's agents, rules, skills, prompts, references, or external framework documentation.

## Purpose

Find and explain the authoritative Directive resources for a question. This skill is specific to this repository: its catalogs, source/mirror layout, and governance rules are part of the research context. It is independently usable; workspace-configuration lifecycle work belongs to `agent-workspaces` when the user requests that work.

## Workflow

1. **Resolve the question and scope.** Identify whether the request concerns local Directive policy, external/current framework facts, or both. Read the repository entry documentation and relevant owning indexes before searching. Follow indexed links and resolve paths from their declaring files.
2. **Discover resource types together.** Search the relevant agent, rule, skill, reference, and workspace catalogs. Select by purpose, trigger, metadata, and links, not familiar filenames alone. Avoid broad scans when an index narrows the scope.
3. **Establish source roles.** For local policy, prefer the canonical source and verify its declared mirrors. Treat `.agents/` as the canonical repository agent/rule store, `instructions/` as the standalone reusable library (`agents/`, `rules/`, `skills/`, indexed by domain and lifecycle state in `instructions/skills/INDEX.md`), and root-level `workspaces/` (`active/` with Live-paired and Single-store bundles, plus `archive/`) as the workspace store. Directive-local skills unify under `.agents/skills/` (while OpenCode project agent definitions reside in `.opencode/agents/`). Do not mistake a mirror or catalog entry for a separately authoritative source.
4. **Read before relying.** Read the complete selected source and any governing linked material. Preserve rule trigger semantics and host precedence. If a required source is absent or conflicting, stop dependent conclusions and report the specific gap.
5. **Research external behavior when needed.** Use current primary documentation for platform behavior and indexed primary links first. Corroborate material external claims with independent authoritative sources. Keep historical captures and internal drafts distinct from current external evidence.
6. **Synthesize with provenance.** Separate what a source states from inference. Compare conflicts, applicability, and limitations. Cite local claims with repository path and section; cite external facts with verified URLs. Keep assumptions explicit and out of deliverables unless approved.
7. **Choose effort proportionally.** Handle bounded research directly. Use a separate lifecycle workflow only when the user asks to inspect or change a target agent configuration; do not turn ordinary research into a lifecycle task.
8. **Report the boundary.** Distinguish repository declarations, external documentation, and runtime behavior actually exercised. State coverage limits and do not claim activation from file presence.

## Composition with Directive Resources

Treat agents as role and routing declarations, rules as scoped governing constraints, skills as task workflows, and references as evidence or detailed lookup material. Combine them only when the request crosses their scopes. Cite and reuse the owning resource instead of copying its contents into a new document. For edits, preserve source-to-mirror relationships and use the owning catalog's documented maintenance procedure.

## Common Failure Modes

| Failure | Correction |
| --- | --- |
| Treating a mirror as the canonical policy | Verify ownership and compare the declared mirror before citing it |
| Choosing a resource from its name alone | Check purpose, trigger, metadata, and linked context |
| Treating a catalog description as the full rule | Read the complete selected source |
| Mixing internal policy with current platform behavior | Attribute local and external claims separately |
| Calling a configured skill active without runtime evidence | Report static configuration and executed behavior separately |
| Copying a whole agent, rule, or skill into a synthesis | Link the appropriate resource and explain only the relevant finding |
