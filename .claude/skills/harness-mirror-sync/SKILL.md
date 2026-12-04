---
name: harness-mirror-sync
description: "Two-way .agents/ <-> .claude/ workspace synchronization and cross-harness frontmatter validation using a baseline hash manifest. Trigger whenever mirroring .agents/ and .claude/, resolving mirror conflicts, or validating agent, rule, and SKILL.md frontmatter across repositories. Do NOT trigger for designing new .agents/ workspace architectures or updating instructions/ catalogs."
version: 1.0.0
tags:
  - mirror
  - sync
  - agents
  - rules
  - skills
  - validation
compatibility: "Python 3.10+ standard library (.agents/ and .claude/ repositories)"
---

# Harness Mirror Sync

Deterministic, manifest-driven two-way synchronization and frontmatter validation between `.agents/` (Antigravity) and `.claude/` (Claude Code) in any repository.

## MECE Scope Boundary

- **Owns:** `.agents/` <-> `.claude/` file mirroring, frontmatter/tool schema translation, strict frontmatter validation (`--validate`), and the 3-tier schema documentation lookup below.
- **Does NOT Own:** Designing new `.agents/` personas/modes/rules (`directive-architect` owns workspace scaffolding) or maintaining `instructions/` repository indexes.

## Standard CLI Workflow (Offline & Zero Web Lookup)

Run `<SKILL_DIR>/scripts/sync_claude_mirror.py` directly from any directory inside the target repository (auto-discovers the nearest parent containing `.agents/` or `.claude/`, defaulting the manifest to `<repo_root>/.claude-mirror-manifest.json`):

```bash
python <SKILL_DIR>/scripts/sync_claude_mirror.py --validate
python <SKILL_DIR>/scripts/sync_claude_mirror.py --sync
python <SKILL_DIR>/scripts/sync_claude_mirror.py --check
```

- `--validate`: Read-only frontmatter and field check across `agents/`, `rules/`, and `skills/*/SKILL.md` (catches missing required keys, `name` vs folder mismatches, typo keys such as `tool:` or `triggers:`, invalid enum values, opposite-platform `model` or tool names, and disallowed rule triggers).
- `--sync`: Manifest-driven bidirectional sync (also supports `--prefer agents` or `--prefer claude` on two-sided conflicts).
- `--to-claude` / `--from-claude`: Force authoritative one-way sync when recovering from drift or rebuilding `.claude-mirror-manifest.json`.
- `--check`: Read-only verification of manifest hashes, zero orphans, strict agent/rule validation, and parsed canonical equivalence (use `--validate` for full `SKILL.md` frontmatter checks).
- `--root <dir>` / `--manifest <path>`: Optional overrides when running outside the target workspace or using a custom manifest path.

### Mandatory Invariants

1. **Always Run `--validate` After Authoring:** Validate every new or edited `agent.md`, rule `*.md`, or `SKILL.md` before finishing so frontmatter mistakes fail immediately rather than silently breaking runtime discovery.
2. **Two Rule Triggers Only:** Rules MUST use `trigger: always_on` (mapped to no frontmatter in `.claude/rules/`) or `trigger: glob` with non-empty `globs:` (mapped to `paths:` in `.claude/rules/`); `model_decision` and `manual` fail closed.
3. **Split-Ownership for Agents:** Only `name`, `description`, `11` App/CLI <-> Claude Code tool pairs, and tool-token body spans sync bidirectionally; platform-specific keys (`version`, `tags`, `mainAgent`, `subagent`, `model`, `effort`, `permissionMode`, `hooks`, `mcpServers`, `Skill`, `Glob`, `Grep`) remain pinned to their owning side.

## Mandatory 3-Tier Documentation Lookup

Do **not** perform web searches during routine `--sync`, `--check`, or `--validate` runs. Activate this 3-tier sequence strictly when modifying mapping tables, encountering unfamiliar frontmatter/tool fields, or resolving new harness behavior:

1. **Tier 1 — Local Reference & Specialized Official Pages:** Read [references/schema-and-tool-mapping.md](references/schema-and-tool-mapping.md) (plus local `knowledge/guides/` when inside `directive`) and consult the matching specialized official URLs listed there.
2. **Tier 2 — Master Documentation Indexes (`llms.txt`):** If Tier 1 leaves any ambiguity, fetch or search `https://code.claude.com/docs/llms.txt` and `https://antigravity.google/llms.txt`, following up to `2–3` cross-linked documentation pages to locate the exact authoritative specification.
3. **Tier 3 — Broader Official Grounding:** Expand to external web search only after Tiers 1–2 cannot resolve the edge case, always validating claims against official vendor documentation before changing script mappings.

## References

- [references/schema-and-tool-mapping.md](references/schema-and-tool-mapping.md) — Read when inspecting or updating frontmatter fields, valid enum values, the `11` bidirectional tool pairs, IDE/SDK reject guards, or official `code.claude.com` and `antigravity.google` URLs.
