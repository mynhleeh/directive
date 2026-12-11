---
name: directive
description: "High-level repository overview, intent-based directory taxonomy, lifecycle rules, canonical 6-tier source trust model, and maintenance tooling for the directive knowledge base. Read to orient across top-level modules before drilling into per-directory indexes."
version: 2.4.0
tags: [directive, overview, taxonomy, architecture, tiers, navigation]
metadata:
  author: "directive"
  scope: "Repository-wide high-level entry point"
---

# Directive

Structured Second Brain and Knowledge Base for AI commanding, built as a high-level entry map shared by human contributors and AI agents.

## Repository Architecture

Directories follow an intent-based taxonomy separating execution directives, learning material, and architectural designs.

### Intent-Based Taxonomy

| Intent Axis | Core Question | Resource Types |
| --- | --- | --- |
| [Instructions](instructions/) | Will an AI execute this directly? | Agents, prompts, rules (`*.rule.md`), scripts, skills (`SKILL.md`) |
| [Knowledge](knowledge/) | Will a reader consult this to learn or cite evidence? | Guides, tutorials, academic papers, articles |
| [Blueprints](blueprints/) | Is this a system design, blueprint, or mental model? | Architectures, agent designs, concepts, frameworks |

### Dynamic Lifecycle States

Folders containing multiple lifecycle states or provenances split into strict mutually exclusive subdirectories:

| State Folder | Provenance | Lifecycle Scope |
| --- | --- | --- |
| `active/` | Owned | Maintained resources in active use (default when no state subfolder exists) |
| `archive/` | Owned | Retired historical resources kept for reference only |
| `external/` | Third-party | Git submodules and vendored external packages |

Owned artifacts stay inside `active/` or `archive/`. Third-party artifacts stay inside `external/` and are deinitialized or removed rather than archived when retired.

### Workspace Layout

```text
directive/
├── README.md                         # High-level repository overview, taxonomy, and tier model
├── blueprints/                       # System designs and mental models
│   ├── architectures/                # System and agent architecture specs
│   └── concepts/                     # Mental models, taxonomies, and frameworks
├── instructions/                     # Direct AI execution artifacts
│   ├── agents/                       # Modular base agent personas
│   ├── prompts/                      # Standalone prompts
│   ├── rules/                        # Modular workspace governance rules (*.rule.md)
│   ├── scripts/                      # Skill index generation and maintenance utilities
│   ├── skills/                       # Reusable modular skills
│   └── workspaces/                   # Cohesive domain/project .agents/ bundles
└── knowledge/                        # Learning and evidence documents
    ├── articles/                     # Technical articles and case studies
    ├── guides/                       # Vendor docs, books, and practitioner guides
    └── papers/                       # Peer-reviewed papers and technical reports
```

### Zone Separation: Modular Bases vs. Workspace Bundles

- **Modular Bases (`instructions/agents/`, `instructions/rules/`, `instructions/skills/`):** Standalone, reusable base and reference building blocks (`MECE` by capability) plus single-item `archive/` entries. Select, extend, or adapt only what fits a target project rather than copying the full catalog blindly.
- **Workspace Bundles (`instructions/workspaces/`):** Complete, domain-coupled `.agents/` systems whose agents, adapted rules, and scripts depend on one another. Keep exactly one synchronized pair per deployed harness tree (`active/<name>/.agents/` <-> live `.agents/`, `active/<name>/.github/` <-> live `.github/`) and store completed project snapshots under `archive/` (`Tier 6`) with skill references in `README.md` instead of duplicating shared skills.

## Source Trust Tiers

Sources across the repository and external research share a single 6-tier epistemic trust scale based on verification rigor and provenance rather than folder status alone.

| Tier | Classification | Epistemic Criteria | Usage & Citation Policy |
| --- | --- | --- | --- |
| Tier 1 | Normative Standards & Peer-Reviewed Literature | Statutory mandates, formal standards (`ISO`, `IEEE`, `W3C`, `IETF RFC`, `NIST`), peer-reviewed academic papers, formal technical reports | Primary ground truth for empirical claims, formulas, and normative compliance |
| Tier 2 | Official Vendor Specs & Canonical Textbooks | Official primary vendor or protocol documentation, first-party vendor skill suites backed by official specs, canonical technical books from established publishers | Primary ground truth for platform behavior, APIs, and enduring methodology |
| Tier 3 | Vetted OSS & Curated Practitioner Guides | Community-vetted open-source repositories with test suites or broad adoption, vetted practitioner handbooks (`OWASP`, `Martin Fowler`), corroborated architectural designs | Valid engineering workflow and architectural baseline; verify license before reuse |
| Tier 4 | Articles & Niche Community Bundles | Technical articles, case studies, referenced Q&A, and smaller or single-author third-party packages lacking broad verification | Supporting context or candidate reference; corroborate against Tiers 1-3 before normative adoption |
| Tier 5 | AI-Authored & Working Workspace Assets | Self-authored or AI-synthesized instructions, drafts, conceptual models, automation scripts, and active project deliverables | Never standalone scientific or external proof; ground factual claims in Tiers 1-3 |
| Tier 6 | Historical Archives & Unverified Captures | Retired historical artifacts no longer maintained, leaked verbatim prompt captures without official verification, unranked personal blogs, LLM summaries | Historical trace or structural syntax example only; prohibited as factual premise or active guidance |

Exact tier assignments and catalog inventories are managed exclusively in each parent module's `INDEX.md` document (never inside individual file contents or frontmatter).

### Operational Role vs Source Tier

1. Epistemic reliability (`Source Trust Tier`) is independent from workspace obligation (`Operational Role`): vetted third-party sources (`Tier 2-4`) outrank AI-authored internal assets (`Tier 5`) in technical evidence, whereas owned rules and agent specifications remain binding as `Workspace Governance` during repository tasks.
2. Within software or academic project deliveries, project-specific mandates and approved requirements take precedence on domain rules over external standards, while standards draw from `Source Trust Tiers 1-3`.

### Source Governance

1. License verification: inspect each external source's local `LICENSE` file and `.gitmodules` entry before copying or redistributing content.
2. External retirement: remove vendored directories or run `git submodule deinit` for retired external dependencies instead of moving them into `archive/`.
3. Catalog placement: document individual items, tiers, and caveats inside each module's dedicated index file rather than expanding this root file.

## Tooling & Metadata Convention

### Scaffolding & Index Maintenance

Target native agent configurations are designed, adapted, deployed, and harvested back into `instructions/workspaces/` by [directive-architect](.agents/agents/directive-architect/agent.md), external repositories under `external/` are managed via standard `git submodule` commands, and [instructions/skills/INDEX.md](instructions/skills/INDEX.md) is kept synchronized via [generate_skill_index.py](instructions/scripts/generate_skill_index.py):

```bash
python instructions/scripts/generate_skill_index.py --write
python instructions/scripts/generate_skill_index.py --check
python -m pytest -q
```

`pytest.ini` scopes the default test run to `instructions/scripts/tests` and the registered Political Economy workspace tests, skipping vendored `external/` trees. Install test dependencies with `python -m pip install -r instructions/scripts/requirements-test.txt` in the repository virtual environment. Rule validation uses PyYAML to parse each source and mirror before comparing bodies.

The repository keeps the canonical selected agent and rule sources in `.agents/`. `AGENTS.md` provides shared workspace obligations for harnesses that support it; `AGENTS.override.md` carries the Codex obligations independently and requires complete applicable source reading. The main agent remains the harness default unless the user explicitly selects a persona. Reading an agent source, applying workspace rules, and invoking a registered native agent are distinct operations.

### Instruction Entry Points & Native Registration

| Component | Function | Source relationship |
| --- | --- | --- |
| `.agents/` | Canonical workspace agent and rule sources, with shared skill access | Supplies complete source bodies; entry files direct source loading, while native registrations remain separate |
| `AGENTS.md` | Shared execution obligations, source loading, and request-only bootstrap | Resolves complete applicable sources in the sibling `.agents/` tree |
| `AGENTS.override.md` | Codex execution obligations and source-scoped rule evaluation | Uses the same sources without embedding full rule bodies |
| `.codex/` | Independent project-local Codex configuration and native agent registration | Preserves its existing configuration and corresponding native agent body; entry edits do not regenerate or remove it |

Codex selects the override before `AGENTS.md` in the same directory and includes at most one file there. Its documented combined project-document budget defaults to 32 KiB; this repository's retained project configuration currently sets `project_doc_max_bytes = 131072`. A short entry file reduces initial instruction size, but links do not prove that source bodies were loaded. See [Codex instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md).

The retained `.codex/` registration exposes `directive-architect` through Codex's native agent mechanism. It serves a separate invocation path from primary-session persona selection and source loading. Native registration, model/tool capabilities, and permissions follow the actual harness; Markdown source reading does not register a native role. See [Codex custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents).

Other harnesses keep their own discovery, activation, precedence, and size limits. For example, Antigravity documents cumulative entry/rule loading, a 24,000-byte per-rule limit, and a 20,000-token global/always-on budget that can demote bodies to pointers. Its behavior must not be inferred from Codex overrides. See [Antigravity rules](https://antigravity.google/docs/rules/). Verify complete applicable bodies before dependent work, including any source omitted or truncated by native loading.

### Frontmatter Convention

Owned markdown directives and skills include a YAML frontmatter header for both human readability and automated indexing:

```yaml
---
name: "Resource name"
description: "Capability scope and trigger conditions"
tags: [tag1, tag2, tag3]
---
```
