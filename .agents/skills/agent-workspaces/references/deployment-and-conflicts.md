# Deployment, Conflict Resolution, and Harness Mapping

Load this reference when applying a bundle from `bundles/<name>/` to a target folder, composing 2+ bundles in one workspace, updating a previously deployed folder, or deploying to a different agent harness.

## 1. Dry-Run File Map (Before Writing)

Present a compact preview of every planned file action before mutating the target:

| Action | Target Path | Source / Origin | Notes |
| --- | --- | --- | --- |
| Create / Copy / Merge / Rename / Skip / Prune | Exact target-relative path | Bundle file or existing target file | License check, scope adjustment, or conflict resolution |

Also list:

- Approved shared or third-party skill copies (confirming license and attribution files travel with them) vs. host-provided prerequisites listed by bare name and role.
- Any explicitly requested exception permitting an external target to reference its source repository.
- Any target-side files to keep untouched (personal data, state JSON, unrelated configs).

## 2. Seven-Axis Conflict Checklist

Inspect every existing target config and incoming bundle across all 7 axes before proposing writes:

| Axis | What to Check | Typical Resolution |
| --- | --- | --- |
| 1. Rule priority & precedence | Two rules asserting different authority rankings or contradictory mandates (for example, study slides vs. project SRS as Tier 1) | Preserve one shared precedence table or scope each rule to its agent/context |
| 2. Activation scope | Multiple `always_on` rules firing across unrelated roles (for example, Quiet Study Chat clashing with code review inline citations) | Narrow domain rules to `glob`, model-decision, or explicit role/context scope |
| 3. Harness tools & permissions | Declared `tools:` lists or body instructions referencing tool names absent in the target harness | Map to the target harness's native tool identifiers or replace prose names with generic capability wording |
| 4. Companion & exclusion lists | One agent forbidding a skill that another role relies on, or same-name skills requiring different behavior per role | Discuss whether to keep shared, split by role, or rename with a user-agreed prefix |
| 5. Name, slug & state collisions | Same-name agent slugs, rule filenames, skill slugs, script paths, or JSON state paths | Merge shared invariants cleanly once, or split/rename with user agreement |
| 6. Storage, `.gitignore` & tests | Personal outputs, tracker state, `__pycache__/`, or test paths colliding with repo hygiene or existing test runners | Keep personal/state files outside shared bundle repos; update target `.gitignore` or test config only if approved |
| 7. Re-deployment / upgrade drift | Target already holds a modified copy of an earlier bundle version | Diff line-by-line (never blind-overwrite local customizations) and cherry-pick approved updates |

## 3. Conflict Dialogue Format

Never silently overwrite existing configs or impose a hardcoded auto-merge or auto-prefix scheme. Present concrete differences in a compact table and resolve one unrelated decision at a time:

| Resource | Existing Target | Incoming Bundle | Conflict Type | Options |
| --- | --- | --- | --- | --- |
| Exact file or skill name | Current behavior/scope | Incoming behavior/scope | Axis 1–7 above | Keep shared / Merge / Split / Rename / Drop / Defer |

## 4. Target Harness Mapping

Do not assume every target uses `.agents/` verbatim. Confirm the target harness's current official docs before mapping:

- **`.agents/`-native harnesses:** Copy `.agents/agents/<name>/agent.md`, `.agents/rules/*.rule.md`, and `.agents/skills/<skill>/` directly, adjusting `tools:` and activation triggers as needed.
- **OpenCode-style harnesses:** Map agent definitions to `.opencode/agents/<name>.md` (preserving `mode:` and native frontmatter), keep unified skills under `.agents/skills/`, and wire active rule files inside `opencode.jsonc` `instructions` without silently dropping existing entries.
- **Single-file instruction harnesses (for example, `AGENTS.md`):** Consolidate only approved active invariants concisely without duplicating entire skill bodies or dropping role distinctions.

## 5. Post-Deployment Isolation & Hygiene Checks

After approved writes to an external target:

1. Scan all created/modified text files (including scripts, HTML, JSON, YAML, TOML, Markdown, and `.txt`) for unintended outbound pointers, `file://` URIs, or references back to the source repository, `rules/`, `skills/owned/`, `skills/diagram-skills-package/`, `skills/external/`, or sibling bundles.
2. Check the target directory tree for symlinks or junctions pointing outside the target root.
3. Confirm every copied third-party skill retains its license and attribution notices.
4. Confirm zero personal notes, credentials, cache directories (`__pycache__/`), or unapproved state files entered reusable bundle folders or the deployed target's shared configuration directory.
5. State explicitly which runtime activation checks remain unverified if the target harness was not executed.
