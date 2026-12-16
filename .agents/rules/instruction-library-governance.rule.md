---
trigger: always_on
description: "Repository-specific governance for instructions/, .agents/, .opencode/, and workspaces/: two-tier MECE isolation, zero library cross-references, generalization, one-way runtime dependencies, and mandatory verification checks."
---

# Instruction Library Governance

Governs every edit to `instructions/`, `.agents/`, `.opencode/`, and `workspaces/` at Priority 3 (alongside core collaboration invariants).

## 1. Two-Tier Isolation & One-Way Dependency

- **Library tier (`instructions/`):** Every active `agent`, `rule`, and `skill` MUST be MECE, generalized across projects, domains, and harnesses, and contain 0 cross-references to any other `agent`, `rule`, or `skill` (in `active/`, `archive/`, or `external/`) — including YAML `description`, "Do NOT use for" parentheticals, delegation tables, inline examples, provenance lines, foreign charter IDs (`R1`+), foreign workspace-authority tier references, and unrelated mode labels. Never add a peer link inside `instructions/` even after verifying the target exists. Describe boundaries by work kind and defer by abstract role (for example, active workspace formatting rules). Intra-package `references/`, `scripts/`, `assets/` links and catalog `INDEX.md` files stay allowed.
- **Runtime tier (`.agents/`, `.opencode/`, `workspaces/`):** Agents and rules may diverge from `instructions/` and link each other or repository scripts while staying MECE. Copied library skills obey strictly **one-way dependency**: runtime agents and rules may reference a copied skill, never the reverse.
- **Redirect rule:** Whenever rejecting a requested cross-reference inside `instructions/`, explicitly state where linking belongs instead — runtime stores (`.agents/`, `.opencode/`, `workspaces/`) — and that copied library skills never point back (one-way dependency).
- **Role split:** Rules own invariant right/wrong standards; skills own workflows, routing, output contracts, and skill-intrinsic operational invariants. Never copy a rule's table or body into a skill, or vice versa.

## 2. Generalization & Allowlist

Strip unintended URLs, workstation/mount/harness paths, bare candidate-folder lists, vendor/IDE names, project-specific commands, and harness tool names (`read_file`, `write_file`, `edit_file`, `run_command`) from `instructions/`. Keep only intentional exceptions codified in `scripts/tests/test_instruction_library_governance.py`.

## 3. Mandatory Verification

Never skip checks because an edit is "only Markdown." After editing governed files, run and report:

1. `python -B scripts/check_markdown.py <edited-non-generated-md-files>`
2. `python -B scripts/generate_skill_index.py --check` (run with `--write` first if skill metadata changed)
3. `python -m pytest -q` (includes `scripts/tests/test_instruction_library_governance.py`)
4. `python -B -m pytest -p no:cacheprovider instructions/skills/active/conversation-export/tests instructions/skills/active/deep-system-optimizer/tests instructions/skills/active/md2latex-ptit/tests -q`
