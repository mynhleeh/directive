---
name: agent-harness-sync
description: Use when synchronizing project agents, skills, rules or hooks between coding-agent harnesses such as Antigravity, Claude Code, Codex or VS Code Copilot, converting native Codex subagents, comparing divergent copies, or resolving mirror conflicts.
---
# Agent harness sync

Start with the user's selected systems, artifacts and destinations. Identify each client version and workspace scope before choosing mappings. Distinguish the main chat persona from a callable subagent. A repository may have only one system or share physical files across systems. For a request explicitly limited to the existing mirror, first verify every selected mapping as described below. Run the compatible `python scripts/sync_claude_mirror.py` with the requested legacy flags only if it can safely exclude all unverified mappings; otherwise leave them pending and report them. For interactive selection or any Codex or VS Code GitHub Copilot route use the workflow below. Script paths are relative to this installed skill.

The core has no closed harness list. Each supported harness has an adapter in `scripts/adapters/`, discovered in deterministic order by `load_adapters()`. Add a harness with an adapter and verified mappings, without changing core orchestration. A harness without an adapter stays in research and review mode; do not write its configuration automatically.

## Inspect and compare

Run `python scripts/sync_harness.py inspect --root <repo>` (Python 3.11+). Read the relevant files and their project requirements. For candidate paths rerun with a repeated `--history <repo-relative-path>` for each file. Include modification time with timezone, relevant commits, working-tree changes and missing history in the evidence. Copying or checkout can move a timestamp. A shallow clone, untracked files and uncommitted work limit what Git can establish.

Compare each copy with its own last successful hash. For partial decisions consult the partial records. Evaluate semantic equivalence, including formatting-only changes. A hash alone cannot establish which fields changed independently. Find the prior content in Git or other verified evidence before attributing an addition or deletion. When a baseline is missing, inspect every participating system, identify absent ones and compare the available content. Keep existing baselines when adding another harness.

For each disputed item present its path and field, additions, omissions, contradictions and unverified claims. Cite the repository requirement, actual file, relevant diff, test result or vendor reference that bears on correctness. Recommend a source or a field-level merge and explain confidence and missing evidence. A newer version missing a required check can contribute a valid description while another version supplies the tested check. The user decides. Honor an existing per-run preference only for its selected systems, fields and destinations. A pending choice leaves the item and its baseline untouched.

## Apply the agreed scope

Read [the decision format](references/decisions.md) before preparing a write, including multi-target fan-out and interruption recovery. Assemble exact input hashes from inspection and attach the researched `mapping_evidence` for every selected mapping using the decision format. Explain paths to create, merge or delete. In a project with custom instructions, hooks or command policies, show the actual merged text. Only include those components the user selected. Confirm deletions and ambiguous renames. Hold an agent whose restrictions cannot be enforced at its destination and proceed with other approved items. Do not translate project behavior rules into command permissions.

Preserve harness-specific and destination-owned fields even when that leaves copies unequal. Never overwrite an independent file to reach agreement. Leave any conflict or mapping without verified evidence pending, keep its prior baseline, and report it with the evidence that decided the other items.

Render each selected destination independently in its native format. Synchronize only within the current session; do not install a watcher or hook. Run `python scripts/sync_harness.py apply --root <repo> --decisions <file.json>` with the user's decisions, then inspect again. Verify selected fields, bundled resources, paths, hook syntax and handler behavior. Distinguish runtime invocation from file validation. For a new repo supply its chosen participating systems; future runs can narrow scope. Keep one-run preferences out of project settings.

## Mapping sources

Use [schema and tool mapping](references/schema-and-tool-mapping.md) for the selected mappings, including unfamiliar fields. Follow the specialized vendor documentation for the source and target. Inside directive consult its local documentation indexes, including `knowledge/guides/codex-docs-index.md`. Elsewhere use the official indexes. Record the specific page and any client/version conditions beside a new mapping. Classify each mapping as `documentation-verified`, `runtime-tested`, or `unverified`. Only documentation-verified or runtime-tested mappings may be applied automatically; retain and report unverified fields without guessing. Continue with independent confirmed items. Research the official sources for the selected mappings and record client version and workspace scope. If official documentation is unavailable, use verifiable first-party schema, source code or tests and record the source, version or scope, and confidence. Do not treat a format or unit test as proof of runtime activation.
