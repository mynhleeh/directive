---
name: directive
description: "Repository overview of standalone instruction resources, workspace configurations, reference material, lifecycle states, source-trust tiers, and maintenance."
version: 2.5.0
tags: [directive, overview, taxonomy, architecture, tiers, navigation]
metadata:
  author: "directive"
  scope: "Repository-wide high-level entry point"
---

# Directive

Directive organizes standalone reusable AI instructions, workspace configurations, and reference documents. This README defines the repository structure and its source-trust model. Each linked index catalogs the resources in its own category.

## Repository Structure

### Instructions

`instructions/` contains standalone resources reusable across any project or workspace. Its resource types serve different purposes:

| Type | Purpose | Catalog |
| --- | --- | --- |
| Agents | Reusable roles and responsibilities | [Agents Index](instructions/agents/INDEX.md) |
| Rules | Workspace constraints, applicability, and precedence | [Rules Index](instructions/rules/INDEX.md) |
| Skills | Task-specific workflows organized by domain and lifecycle state | [Skills Index](instructions/skills/INDEX.md) |

Agents, rules, and skills are standalone resources that can be selected or adapted for any project without cross-workspace coupling.

Use the indexes to locate a resource, then read its full definition. A catalog entry does not establish that an agent was selected, a rule was loaded, or a skill was executed.

### Workspaces

[Workspaces Index](workspaces/INDEX.md) catalogs configurations actually kept in Directive. The cross-course Academy starter is the retained Single-store bundle; domain- and project-specific configurations stay at their original workspaces instead of being mirrored here. When a user supplies a Markdown workspace-reference list with a request, select a relevant source and read its native entry documents and agent configuration there. The list is optional, not a repository registry or an instruction source. Without it, inspect the target workspace and Directive's shared library, then verify external references when needed.

### Knowledge

[Knowledge Index](knowledge/INDEX.md) catalogs papers, guides, and articles used for learning or evidence. Its entries identify the stored documents, their sources, update dates, intended uses, and individual source-trust tiers. Verify a claim against the relevant source rather than treating its catalog entry as the claim's evidence.

## Lifecycle States

Lifecycle directories describe maintenance status or provenance, not the strength of a source's evidence.

| Directory | Meaning | Use |
| --- | --- | --- |
| `active/` | Owned resources maintained for current use | Select when the resource fits the task and workspace. |
| `archive/` | Retired owned resources | Consult for historical context, not as active defaults. |
| `external/` | Third-party submodules or vendored resources | Check provenance and license before reuse. |

Categories without state subfolders may store current documents directly in the category directory. Their indexes describe the actual layout.

Academy is a Single-store canonical configuration inside `workspaces/active/`, without an external live copy. Workspace-specific sources outside Directive keep their own native layout and authority. Neither a stored bundle nor a reference-list entry proves what a runtime loaded or executed.

## Source-Trust Tiers

The six tiers classify sources by provenance and verification. They are independent of lifecycle state and workspace instruction precedence.

| Tier | Classification | Criteria and use |
| --- | --- | --- |
| Tier 1 | Normative standards and peer-reviewed literature | Statutory mandates, formal standards, peer-reviewed papers, and formal technical reports. Primary evidence for normative or empirical claims and formulas. |
| Tier 2 | Official specifications and canonical textbooks | First-party vendor or protocol documentation, officially supported skill suites, and canonical technical books. Primary evidence for platform behavior, APIs, and established methods. |
| Tier 3 | Vetted open source and curated guides | Open-source projects with substantial verification or adoption, vetted practitioner guides, and corroborated designs. Engineering or methodological baselines; verify licensing before reuse. |
| Tier 4 | Articles and niche community resources | Articles, case studies, referenced Q&A, and smaller third-party packages. Supporting context; corroborate against stronger sources before normative use. |
| Tier 5 | Owned and AI-authored working material | Instructions, drafts, conceptual models, scripts, and active project artifacts. Not independent proof of external facts; ground factual claims in stronger sources. |
| Tier 6 | Historical and unverified material | Retired artifacts, unverified captures, unranked personal posts, and LLM summaries. Historical or structural reference, not an active factual premise. |

A category may have a default tier, but an individual resource's verified classification takes precedence. Record individual tiers and caveats in the owning `INDEX.md`, not in the resource's frontmatter.

### Source Trust and Operational Authority

Source trust assesses evidence. Operational authority determines which instructions govern a task. An owned workspace rule may be binding for repository work while remaining Tier 5 as external evidence. Confirmed project mandates and requirements govern project-specific decisions; external standards provide evidence within that scope. Resolve a conflict or missing requirement from the applicable governing sources before proceeding.

## Maintenance

Update a category's index when adding, changing, or retiring a resource. Keep individual entries and classifications in those indexes rather than duplicating their catalogs here. A supplied workspace-reference list is a per-request locator: its `Use when`, `Source`, and `Status` columns help choose a source, but status and access must be checked there. `Source` may be an absolute local path, a relative link resolved against the original list file's directory, or a full URL; ask if the original directory is unknown. Do not copy or activate configuration based on the list alone.

Inspect an external resource's license and, for a submodule, its `.gitmodules` entry before copying or redistributing it. Remove or deinitialize a retired third-party dependency rather than moving it into the owned `archive/`. Keep shared skills as references in workspace bundle READMEs instead of duplicating their folders.

### Generated Skills Index

The [Skills Index](instructions/skills/INDEX.md) is generated by [generate_skill_index.py](scripts/generate_skill_index.py). After an approved change to its sources or generator, run:

```bash
python scripts/generate_skill_index.py --write
python scripts/generate_skill_index.py --check
python -m pytest -q
```

`pytest.ini` declares the default test paths. Install `pytest` in the repository environment with `python -m pip install "pytest>=9,<10"`. Workspace-specific configuration checks should be scoped to the workspace being changed and need not be kept as repository test files. A synchronized index confirms agreement with its source trees, not runtime activation.

### Markdown Validation

Validate edited owned Markdown files (excluding generated catalogs and intentional test fixtures) with [check_markdown.py](scripts/check_markdown.py) (default lint, `--report-spans`, `--check-invariant`, and `--check-parity`). Verify the generated [Skills Index](instructions/skills/INDEX.md) with `python scripts/generate_skill_index.py --check` rather than hand-editing or linting it for inline-code rules.

### Repository Instruction Sources

Selected canonical agent, rule, and runtime skill sources for this repository reside in `.agents/` (with project skills unified under `.agents/skills/`, and OpenCode project agent definitions in `.opencode/agents/`). The repository configuration ([opencode.jsonc](opencode.jsonc)) identifies the active rules supplied to its current runtime. Reading a source, loading an applicable rule, selecting a persona, and registering a native agent are separate operations.

The root OpenCode configuration sets `directive-architect` as the default agent for new sessions; existing sessions can retain their selected agent. Check the applicable configuration and observed behavior before describing a resource as active.

### Frontmatter Convention

Owned Markdown directives and skills use YAML frontmatter for identification and indexing:

```yaml
---
name: "Resource name"
description: "Capability scope and trigger conditions"
tags: [tag1, tag2, tag3]
---
```
