---
trigger: always_on
description: "Three-tier MECE isolation, zero library cross-references, generalization, one-way runtime dependencies, self-isolated bundles/, and mandatory checks for rules/, skills/, .agents/, .opencode/, and bundles/."
---

# Instruction Library Governance

Governs every edit to `rules/`, `skills/`, `.agents/`, `.opencode/agents/`, and `bundles/` at Priority 3 with core collaboration invariants.

## 1. Three-Tier Isolation & One-Way Dependency

- **Library tier (`rules/`, `skills/owned/`):** Every reusable `rule` and owned `skill` MUST be MECE, generalized across projects/domains/harnesses, and proportional (avoid verbose padding, duplicate clauses, or phrase-locked boilerplate), with 0 cross-references to other resources — including `description`, "Do NOT use for" clauses, delegation tables, examples, provenance, `R1`+ charter IDs, foreign authority tiers, and unrelated mode labels. Never add a peer link even if the target exists. Describe boundaries by work kind and defer by abstract role (e.g., applicable formatting rules). Intra-package `references/`, `scripts/`, `assets/` links and `INDEX.md` catalogs stay allowed. External sources under `skills/diagram-skills-package/` (and `skills/external/` if present) remain third-party read-only resources, not targets of owned-content governance checks.
- **Runtime tier (`.agents/`, `.opencode/agents/`):** Project skills unify under `.agents/skills/`, while `.opencode/agents/` holds OpenCode project agent definitions. Agents and rules may diverge from `rules/` and link peers or repo scripts while staying MECE. Copied library skills obey **one-way dependency**: runtime files may reference them, never the reverse.
- **Bundle tier (`bundles/`):** Each folder under `bundles/<name>/` is a self-contained, self-isolated package combining its own agent, specialized rules, and specialized skills. Internal links stay strictly inside `bundles/<name>/`; never point back to Directive, `rules/`, `skills/`, or sibling bundles.
- **Redirect rule:** When rejecting a library cross-reference in `rules/` or `skills/owned/`, state linking belongs in runtime stores (`.agents/`, `.opencode/agents/`), copied skills never point back (one-way dependency), and bundles under `bundles/` stay self-isolated.
- **Role split:** Rules own invariant standards; skills own workflows, routing, output contracts, and skill-intrinsic invariants. Never copy bodies across them.
- **Evidence boundary:** Use `.agents/skills/directive-testing/SKILL.md` for behavioral claims about changed Directive-owned resources. Require approved cases and observed evidence; static checks, source presence, and unsupported host traces do not establish runtime PASS.

## 2. Generalization & Allowlist

Strip unintended URLs, hardcoded library/workstation/mount/harness paths, bare folder lists, vendor/IDE names, project commands, and harness tool names (`read_file`, `run_command`, `invoke_subagent`, etc.) from `rules/` and `skills/owned/`. Keep only exceptions codified in `.agents/skills/directive-testing/tests/test_instruction_library_governance.py`.

## 3. Mandatory Verification

Never skip checks for "only Markdown" edits. After editing governed files, run and report:

1. `python -B .agents/skills/md-audit-rewrite/scripts/check_md.py <edited-non-generated-md-files>` (run `--check-links` as a separate command when links are added or changed; modes are mutually exclusive)
2. `python -B skills/scripts/generate_skill_index.py --check` (run `--write` first if skill metadata changed)
3. `python -m pytest -q` (governance plus all `pytest.ini` skill suites; run via `uv run --no-project --with pytest python -m pytest -q` if default `python` lacks `pytest`)
