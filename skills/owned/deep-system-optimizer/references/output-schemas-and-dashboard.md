# Output Schemas and Dashboard Contract

Load this reference when formatting `audits/`, `proposals/`, `reports/`, or debugging `burn_engine.py` JSONL/state structures.

## 1. CLI Quick Reference (`scripts/burn_engine.py`)

Run every command with `python -B <SKILL_DIR>/scripts/burn_engine.py <subcommand> ...`:

| Subcommand | Required Flags | Optional Flags | Output Effect |
| --- | --- | --- | --- |
| `init` | `--source <dir>` | `--out <dir>`, `--max-cluster-bytes`, `--max-file-bytes` | Creates external `<out>`, scans source, writes `manifests/`, `state.json`, `README.md`, `index.html` |
| `resume` | `--out <dir>` |  | Delta-checks `<source>`, reopens changed clusters, marks stale findings, prints pending queue |
| `log-event` | `--out`, `--wave`, `--kind`, `--message` | `--meta-json` | Appends 1 JSON line to `logs/events.jsonl` |
| `log-subagent` | `--out`, `--wave`, `--role`, `--scope`, `--status` | `--summary` | Appends 1 JSON line to `logs/subagents.jsonl` |
| `log-finding` | `--out`, `--cluster`, `--severity`, `--category`, `--title`, `--location`, `--evidence`, `--confidence` | `--recommendation` | Assigns `F-NNN`, appends to `findings/findings.jsonl`, updates `state.json` |
| `mark-cluster` | `--out`, `--cluster`, `--status` | `--notes` | Updates cluster status (`pending`/`in_progress`/`audited`/`skipped`) in `manifests/clusters.json` & `state.json` |
| `advance-deepening` | `--out`, `--lens` | `--status`, `--new-high-medium` | Advances Wave 4 pass counter and evaluates saturation |
| `stage-sandbox` | `--out`, plus exactly one of `--paths ...` or `--all-code` |  | Copies non-secret subset to `sandbox/` and creates `sandbox/.cache/*` |
| `verify-readonly` | `--out` |  | Checks file paths, sizes, SHA-256, and cache dirs; exits 1 on mutation |
| `render` | `--out` |  | Atomically rebuilds `README.md` and offline `index.html` from all disk files |

## 2. File Content Templates Inside `<output_dir>`

### `audits/<cluster_id>.md`

```markdown
# Cluster <cluster_id>: <label>

- **Files Read:** `<path1>`, `<path2>`
- **Purpose & Entry Points:** [Observed module responsibilities with `path:line`]
- **Dependencies & State:** [Inbound/outbound links, shared mutable state, external tools]
- **Findings Logged:** `F-001`, `F-002` (or `None`)
```

### `proposals/P-NNN-<slug>.md`

```markdown
# P-NNN: <Concise Optimization Title>

- **Priority:** `P0 | P1 | P2 | P3` | **Effort:** `Small | Medium | Large` | **Confidence:** `direct | derived | conjecture`
- **Targets:** `<rel_path_1>`, `<rel_path_2>`
- **Related Findings:** `F-001`
- **Verification Status:** `[SANDBOX_VERIFIED]` | `[SANDBOX_STATIC_ONLY]` | `[DESIGN_ONLY]`

## Problem and Root Cause
[Line-grounded flaw or bottleneck]

## Proposed Change and Trade-Offs
[Concrete architecture/code/workflow improvement + >= 2 trade-offs + rollback path]

## Verification Evidence
[Exact sandbox command, before/after metrics, or patch check output]
```

### `reports/action-queue.md` and `reports/decisions-and-assumptions.md`

- `reports/action-queue.md`: Group items into Quick Wins (Low Risk / High Impact), Core Improvements, and Strategic Refactors, linking each row to `proposals/P-NNN-*.md`, `proposals/patches/*.patch`, and `artifacts/*`.
- `reports/decisions-and-assumptions.md`: List every `[ASSUMPTION]` (what default was tested/chosen + invalidation condition) and `[NEEDS_HUMAN_DECISION]` (clear A/B options + trade-offs so the user decides quickly when reviewing).
