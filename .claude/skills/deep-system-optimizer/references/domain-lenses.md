# Domain Audit and Optimization Lenses

Load this reference in Wave 2 (and Wave 4 secondary passes) matching the `domain` detected in `state.json`.

## 1. Domain-Specific Diagnostic and Optimization Lenses

| Domain (`state.json`) | Primary Audit Targets | High-Leverage Optimizations | Verification Methods in `sandbox/` |
| --- | --- | --- | --- |
| `code-repo` | Entry points, API boundaries, error/null/empty handling, concurrency/state leaks, SQL/I-O N+1 bottlenecks, dead code, missing edge tests, secret hygiene | Targeted refactors, LRU/bounded state, input validation, test matrix expansion, dependency/config cleanup, unified `.patch` diffs | `pytest` / unit tests, `python -B` benchmarks, syntax/lint checks, `git apply --check` on patches |
| `agent-workspace` | Agent personas, mode overlap, rule precedence conflicts, trigger `description` quality, duplicate skills/references, broken relative links, mirror parity | Mode consolidation, rule tightening, SDO frontmatter fixes, deduplicated shared scripts, missing validation tests | Frontmatter validators (`harness-mirror-sync --validate` if present), index checks, Markdown layout checks |
| `knowledge-vault` | Orphan notes, broken wikilinks/relative links, duplicate concepts, inconsistent tags/frontmatter, missing synthesis MOCs, stale drafts | Normalized taxonomy proposals, link-repair scripts in `artifacts/`, MOC/index drafts in `proposals/`, consistency rules | Python link/frontmatter link-integrity scripts run read-only or inside `sandbox/` |
| `data-research` | Data leakage across splits, unpinned seeds/versions, silent NaN drops, non-vectorized loops, missing schema checks, hard-coded absolute paths | Reproducible pipeline configs, leakage-safe split guards, vectorized helpers, validation assertions | Small synthetic-fixture runs inside `sandbox/` (`0` large dataset copies) |
| `mixed` | Combine matching rows above per top-level subsystem | Align shared manifests, scripts, docs, and cross-component contracts | Apply subsystem-appropriate checks inside `sandbox/` |

## 2. Dynamic Capability Discovery (Wave 2 Escalation)

Before drafting Wave 2 proposals, scan available runtime tools, companion skills, MCPs, and read-only web documentation:

1. **Companion Skills:** Inspect available skill descriptions dynamically in the active harness (for example: behavioral coding simplification heuristics, scientific/critical-thinking rigor checks, skill-contract validators, technical-doc structure rules, or specialized visualization builders). Invoke or follow matching guidance under the Section 3 Autonomous Preamble in `references/autonomous-and-readonly-contract.md`, keeping host read-only invariants intact.
2. **External Grounding:** When `<source_dir>` depends on fast-moving frameworks, deprecated APIs, or security-sensitive libraries, use read-only web search (`official docs / live web search`) to verify current best practices before recommending upgrades. Log verified URLs inside the corresponding `proposals/<id>.md` file.
3. **Custom Output Artifacts (`artifacts/`):** When an optimization becomes markedly clearer via a standalone helper script (e.g., broken-link fixer, benchmark harness, Mermaid/D2 architecture map, or JSON schema validator), generate it directly inside `<output_dir>/artifacts/` and link it from `proposals/<id>.md` and `reports/action-queue.md`.

## 3. Wave 4 Secondary Deepening Lenses

Cycle sequentially through these `4` lenses after Pass 1 (`100%` coverage + Critic + Sandbox closure), logging each pass via `burn_engine.py advance-deepening`:

1. **`cross-module-architecture`:** Trace cross-cluster imports, shared mutable state, circular dependencies, interface mismatches, and duplicated logic across modules.
2. **`security-and-failure-modes`:** Audit input validation, path traversal, injection, secret exposure, timeout/retry gaps, resource exhaustion, and partial-failure cleanup.
3. **`simplification-and-efficiency`:** Cut over-engineered abstractions, dead paths, redundant work, hot-loop O(N^2) bottlenecks, and noisy documentation bloat.
4. **`deep-test-and-tooling`:** Synthesize regression tests, property/edge fixtures, reproducible benchmark harnesses, and ready-to-run automation scripts inside `sandbox/` and `artifacts/`.
