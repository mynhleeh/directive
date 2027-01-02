---
name: directive
description: "Repository overview of standalone instruction resources, workspace configurations, reference material, source-trust tiers, and maintenance."
version: 2.5.0
tags: [directive, overview, taxonomy, architecture, tiers, navigation]
metadata:
  author: "directive"
  scope: "Repository-wide high-level entry point"
---

# Directive

Directive organizes standalone reusable AI instructions, workspace configurations, and reference documents. This README defines the repository structure and its source-trust model. Each linked index catalogs the resources in its own category.

## Repository Structure

| Category | Catalog | Purpose |
| --- | --- | --- |
| [Rules](rules/) | [Rules Index](rules/INDEX.md) | Standalone workspace constraints, applicability, and precedence reusable across projects. |
| [Skills](skills/) | [Skills Index](skills/INDEX.md) | Owned task workflows (`owned/`), local vendored skill packs (`diagram-skills-package/`, optional `external/`), and remote Git sources ([external-sources.json](skills/external-sources.json)). |
| [Bundles](bundles/) | [Bundles Index](bundles/INDEX.md) | Self-contained, self-isolated agent-configuration bundles packaging an agent, specialized rules, and specialized skills with zero back-links. |
| [Guides](guides/) | [Guides Index](guides/INDEX.md) | Direct external vendor and specification reference links alongside locally stored guides and syntheses with provenance, intended uses, and individual source-trust tiers. |

- When a user supplies a Markdown workspace-reference list with a request, treat it as an optional per-request locator (not a repository registry or instruction source) and read the selected source's native entry documents and configuration there; otherwise inspect the target workspace and Directive's shared library, then verify external references when needed.
- Workspace-specific sources outside Directive keep their own native layout and authority. A catalog entry, stored bundle, or reference-list entry does not establish what a runtime loaded or executed; read the full definition and verify claims against the relevant source.

## Source-Trust Tiers

The six tiers classify sources by provenance and verification, independently of workspace instruction precedence.

| Tier | Classification | Criteria and use |
| --- | --- | --- |
| 1 | Normative standards and peer-reviewed literature | Statutory mandates, formal standards, peer-reviewed papers, and formal technical reports. Primary evidence for normative or empirical claims and formulas. |
| 2 | Official specifications and canonical textbooks | First-party vendor or protocol documentation, officially supported skill suites, and canonical technical books. Primary evidence for platform behavior, APIs, and established methods. |
| 3 | Vetted open source and curated guides | Open-source projects with substantial verification or adoption, vetted practitioner guides, and corroborated designs. Engineering or methodological baselines. |
| 4 | Articles and niche community resources | Articles, case studies, referenced Q&A, and smaller third-party packages. Supporting context; corroborate against stronger sources before normative use. |
| 5 | Owned and AI-authored working material | Instructions, drafts, conceptual models, scripts, and active project artifacts. Not independent proof of external facts; ground factual claims in stronger sources. |
| 6 | Historical and unverified material | Unverified captures, unranked personal posts, and LLM summaries. Historical or structural reference, not a factual premise without verification. |

A category may have a default tier, but an individual resource's verified classification takes precedence. Record individual tiers and caveats in the owning `INDEX.md`, not in the resource's frontmatter.

### Source Trust and Operational Authority

Source trust assesses evidence. Operational authority determines which instructions govern a task. An owned workspace rule may be binding for repository work while remaining Tier 5 as external evidence. Confirmed project mandates and requirements govern project-specific decisions; external standards provide evidence within that scope. Resolve a conflict or missing requirement from the applicable governing sources before proceeding.

## Maintenance

Update a category's index when adding, changing, or removing a resource. Keep individual entries and classifications in those indexes rather than duplicating their catalogs here. A supplied workspace-reference list is a per-request locator: its `Use when`, `Source`, and `Status` columns help choose a source, but status and access must be checked there. `Source` may be an absolute local path, a relative link resolved against the original list file's directory, or a full URL; ask if the original directory is unknown. Do not copy or activate configuration based on the list alone.

Remove a third-party dependency when explicitly approved rather than treating it as an owned resource. Keep every bundle under `bundles/` self-contained and self-isolated with zero links or pointers back to Directive, `rules/`, `skills/`, or sibling bundles so it can be copied out and modified standalone; do not point external target workspaces back to Directive unless explicitly requested (install only approved needed skills into the target's native store while preserving third-party license and attribution notices, or list bare skill names and roles only as host-provided prerequisites). When applying a bundle onto an existing target or combining multiple bundles, discuss overlapping agents, rules, and skills with the user before writing.

### Remote Skill Sources

Remote skill repositories (tracking upstream HEAD) are declared in [external-sources.json](skills/external-sources.json) and managed on demand by [skills_sync.py](skills/scripts/skills_sync.py) (with focused modules under `skills/scripts/skills_sync_lib/`):

```bash
python skills/scripts/skills_sync.py catalog
python skills/scripts/skills_sync.py search <query>
python skills/scripts/skills_sync.py install <source/skill-path | source>
```

`catalog` writes a gitignored searchable cache to `.cache/external-catalog.json` via sparse `SKILL.md` fetch of upstream HEAD (honoring optional positive-integer `skill_depth`, default 1, for nested multi-level skill trees); `install` fetches upstream HEAD into `.agents/skills/` (using the leaf directory name for nested paths) without overwriting existing directories unless `--force` is passed (use `--dry-run` to preview), and updates `.cache/external-catalog.json` with the installed `commit` SHA and refreshed source metadata when upstream HEAD or source settings (`skill_root`, `skill_depth`, `install_exclude`) differ from or are absent in the cache.

### Generated Skills Index

The [Skills Index](skills/INDEX.md) is generated by [generate_skill_index.py](skills/scripts/generate_skill_index.py). After an approved change to its sources or generator, run:

```bash
python skills/scripts/generate_skill_index.py --write
python skills/scripts/generate_skill_index.py --check
python -m pytest -q
```

`pytest.ini` declares the default test paths. Install `pytest` in the repository environment with `python -m pip install "pytest>=9,<10"`. Target-specific configuration checks should be scoped to the target being changed and need not be kept as repository test files. A synchronized index confirms agreement with its source trees, not runtime activation.

### Markdown Validation

Validate edited owned Markdown files (excluding generated catalogs and intentional test fixtures) with [check_md.py](.agents/skills/md-audit-rewrite/scripts/check_md.py). Its modes (default lint, `--check-links`, `--report-spans`, `--check-invariant`, and `--check-parity`) are mutually exclusive, so invoke each needed mode as a separate command. For branch diffs, use [check_changed_markdown.py](.agents/skills/md-audit-rewrite/scripts/check_changed_markdown.py) with `[--check-links]` (separate invocation), a full base commit SHA, and `HEAD`. Verify the generated [Skills Index](skills/INDEX.md) with `python skills/scripts/generate_skill_index.py --check` rather than hand-editing or linting it for inline-code rules, and run `python -m pytest -q` locally for all configured suites.

### Repository Instruction Sources

Selected canonical agent, rule, and runtime skill sources for this repository reside in `.agents/` (with project skills unified under `.agents/skills/`, and OpenCode project agent definitions in `.opencode/agents/`). The repository configuration ([opencode.jsonc](opencode.jsonc)) identifies the active rules supplied to its current runtime. Reading a source, loading an applicable rule, selecting a persona, and registering a native agent are separate operations. Use the `directive-testing` runtime skill to verify changed owned resources with approved cases and observed evidence; file presence alone does not establish runtime activation. Preview materialized cases with [run_cases.py](.agents/skills/directive-testing/scripts/run_cases.py), and pass `--live` only when the matching receipt explicitly authorizes execution. After authorized live runs and independent reviews, create a commit-bound local push manifest with [create_manifest.py](.agents/skills/directive-testing/scripts/create_manifest.py); it derives case PASS states from stored run/review records and refuses hand-entered verdicts. Before an in-scope push, the hook re-derives reviewed case results and reruns the static suite for the exact pushed commit instead of trusting the mutable aggregate manifest. The local hook installer is documented in the `directive-testing` skill and does not replace a user-configured hooks path.

The root OpenCode configuration sets `directive-architect` (`mode: primary`) as the default agent for new sessions; existing sessions can retain their selected agent. `doc-editor` (`mode: all`) handles Markdown authoring, formatting, editorial rewrites, and peer-family sync under a relaxed-MECE boundary with `directive-architect`. Check the applicable configuration and observed behavior before describing a resource as active.

### Frontmatter Convention

Owned Markdown directives and skills use YAML frontmatter for identification and indexing:

```yaml
---
name: "Resource name"
description: "Capability scope and trigger conditions"
tags: [tag1, tag2, tag3]
---
```
