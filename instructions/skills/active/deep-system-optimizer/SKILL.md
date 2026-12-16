---
name: deep-system-optimizer
domain: engineering
description: "Use when converting idle quota or unattended runs into an exhaustive, crash-safe, read-only audit and system optimization package for a codebase, workspace, or knowledge vault. Triggers on 'đốt token', 'burn quota', 'unattended optimization', 'resumable audit', or 'deep audit'. Do not use for live interactive coding, single-file bugfixes, interactive tutoring or quizzing, or workspace configuration syncing alone."
version: 1.0.1
tags:
  - autonomous
  - read-only
  - system-optimization
  - checkpointing
  - sandbox
  - audit
compatibility: "Python 3.10+ standard library; platform-agnostic across agent harnesses"
---

# Deep System Optimizer

Turns idle quota or unattended runs into an exhaustive, strictly read-only analysis and optimization package flushed incrementally to one external `<output_dir>` via bundled `scripts/burn_engine.py`, so useful deliverables survive any cutoff.

## 1. Scope & Activation

- **Activate:** The user targets a repository, agent configuration workspace, knowledge vault, or data folder asking for deep unattended auditing, token/quota utilization, system-wide improvement proposals, or multi-session resumable optimization ("đốt token", "burn quota", "idle tokens", "unattended", "deep audit", "tối ưu hệ thống", "resumable", "read-only audit").
- **Do not activate:** Interactive edits directly on source files, single-bug troubleshooting without full-system optimization intent, interactive quizzing or tutoring, or standalone harness configuration maintenance.

## 2. Language Policy

- Keep internal reasoning, `burn_engine.py` commands, JSON/patch files, and reference reads in English.
- Write user-facing summaries inside `README.md`, `proposals/`, `reports/`, and the final handover message in the user's primary language (preserving English technical terms, paths, and identifiers).
- If language is ambiguous in an unattended run, default to English and log `[ASSUMPTION]` in `reports/decisions-and-assumptions.md` without pausing.

## 3. Iron Laws (Violating Letter = Violating Spirit)

1. **Wave-0 Disk First:** Run `burn_engine.py init` (or `resume`) **before** reading source file contents. Never read source files into memory until `manifests/inventory.json`, `state.json`, `README.md`, and `index.html` exist on disk.
2. **Strict Source Immutability:** Never create, modify, delete, or inject `__pycache__/` or `.pytest_cache/` inside `<source_dir>`. Pass `-B` (`PYTHONDONTWRITEBYTECODE=1`) on all Python inspections, run all tests/prototypes strictly inside `<output_dir>/sandbox/`, and keep `<output_dir>` outside `<source_dir>`.
3. **Flush Every Micro-Unit:** Immediately persist to disk and run `burn_engine.py render` after each cluster (Wave 1), every 1–2 proposals (Wave 2), each sandbox check (Wave 3), and each deepening lens (Wave 4). Never buffer findings or probe results in chat memory.
4. **Autonomous Execution, Zero Forgery:** When this skill's 3-condition autonomous precondition holds (explicit user request, immutable `<source_dir>`, outputs confined inside external `<output_dir>` — see `references/autonomous-and-readonly-contract.md`), never call interactive prompt tools or pause for confirmation. Resolve ambiguities via grounded defaults, log `[ASSUMPTION]` or `[NEEDS_HUMAN_DECISION]` in `reports/decisions-and-assumptions.md`, and write 0 fake "User approved" claims. Never mutate external remote systems (`git push`, cloud APIs, global installs).
5. **Secret Redaction:** Never copy `.env`, `*.key`, `*.pem`, or credential files into `sandbox/` or echo plaintext secrets into any output; record exposure as a finding and mask values as `<REDACTED_SECRET>`.

## 4. Five-Wave Checkpoint Loop

Resolve `<SKILL_DIR>` as the directory containing this `SKILL.md` and run the engine with `python -B "<SKILL_DIR>/scripts/burn_engine.py" <subcommand> ...` (full CLI flags and file templates live in `references/output-schemas-and-dashboard.md`).

### Wave 0: Bootstrap or Resume & Baseline Flush

1. Read `references/autonomous-and-readonly-contract.md`.
2. If `<output_dir>/state.json` exists, run `resume --out "<output_dir>"` to delta-check `<source_dir>` and recover pending clusters; otherwise run `init --source "<source_dir>"` (pass `--out "<output_dir>"` when specified).
3. Inspect `state.json` and `manifests/clusters.json`. Confirm `manifests/inventory.json`, `state.json`, `README.md`, and `index.html` exist on disk before opening any source file.

### Wave 1: Prioritized Exhaustive Reading (Flush Per Cluster)

Process clusters in priority order (`C-001`, `C-002`, ...) from `manifests/clusters.json`:

1. **Conditional subagent fan-out:** If `total_clusters >= 4` and subagent dispatch is available, read `references/subagent-and-sandbox-protocol.md` and dispatch bounded read-only workers (1 disjoint cluster each, max 3–5 concurrent) using the mandatory preamble. Otherwise inspect files directly in bounded slices (0 filename guessing).
2. **Immediate flush per cluster:** Spot-check any subagent-cited `path:line` directly, write `audits/<cluster_id>.md`, run `log-finding` for every verified flaw (plus `log-subagent` if delegated), run `mark-cluster --cluster <id> --status audited`, and run `render`.

### Wave 2: Cross-Cutting Optimization Synthesis

1. Read `references/domain-lenses.md` for the detected `domain` (`code-repo`, `agent-workspace`, `knowledge-vault`, `data-research`, `mixed`).
2. Dynamically inspect available workspace skills, read-only MCPs, and official docs when APIs or dependencies require current verification.
3. Author ranked proposals in `proposals/P-NNN-<slug>.md`, unified diffs in `proposals/patches/`, and optional helper scripts/diagrams/schemas in `artifacts/`. Run `render` after every 1–2 proposals.

### Wave 3: Isolated Sandbox Verification

Whenever proposals affect executable code, tests, rules, skills, or pipelines:

1. Read `references/subagent-and-sandbox-protocol.md` Section 2.
2. Run `stage-sandbox --out "<output_dir>" --all-code` (or `--paths ...`) and confirm `.git/`, `.venv/`, `.env*`, and key files appear under `blocked` in `sandbox/sandbox-manifest.json`.
3. Apply patches strictly inside `<output_dir>/sandbox/` and run checks with the full layered isolation variables (`PYTHONDONTWRITEBYTECODE=1`, `PYTHONPYCACHEPREFIX`, `TMPDIR`/`TEMP`, `-o cache_dir`, and `PYTHONPATH` prepended, verifying `<pkg>.__file__` resolves inside `sandbox/`).
4. If external services or missing packages prevent full execution (0 network `pip`/`npm` installs), run static checks plus extracted pure-unit/mocked tests in `sandbox/` and tag affected proposals `[SANDBOX_STATIC_ONLY]`.
5. Log observed commands and exit codes via `log-event`, update `proposals/P-NNN-*.md`, and run `render`.

### Wave 4: Adversarial Deepening & Integrity Seal

1. **Pass 1 (Closure):** Finish any remaining `pending` clusters (100% coverage), run a fresh-context Adversarial Critic pass on top proposals (`references/subagent-and-sandbox-protocol.md` Section 3), verify `.patch` applicability via `git apply --check` in `sandbox/`, finalize `reports/action-queue.md` and `reports/decisions-and-assumptions.md`, run `verify-readonly`, and run `render`.
2. **Passes 2..4 (Deepening Lenses):** Cycle sequentially through `cross-module-architecture`, `security-and-failure-modes`, `simplification-and-efficiency`, and `deep-test-and-tooling` (`references/domain-lenses.md` Section 3). Flush findings, sandbox checks, `advance-deepening --out "<output_dir>" --lens <name> --new-high-medium <N>`, `verify-readonly`, and `render` after each pass. Stop once `state["deepening"]["saturated"]` is `true` (0 new High/Medium findings or cap 4 reached).
3. **Final Read-Only Seal:** Confirm `verify-readonly --out "<output_dir>"` exits 0 before reporting completion.

## 5. Output Contract

All deliverables reside inside 1 external `<output_dir>` (`README.md`, `index.html`, `state.json`, `manifests/`, `logs/`, `audits/`, `findings/`, `proposals/`, `reports/`, `artifacts/`, `sandbox/`). Emit a concise user-language handover pointing to `index.html`, `README.md`, `reports/action-queue.md`, `reports/decisions-and-assumptions.md`, observed `verify-readonly` exit status, cluster coverage, finding counts, and sandbox verification outcomes.

## 6. Rationalization Blockers

| Excuse / Pressure | Mandatory Rule |
| --- | --- |
| "The repo is tiny; read all source files first, then run `init` at the end." | Token cutoff during reads leaves 0 output. Always run `burn_engine.py init` before opening source files. |
| "Buffer findings in memory and flush once at the end to save `render` calls." | Unpersisted work vanishes on cutoff. Persist and run `render` after every micro-unit. |
| "Run `pytest` directly inside `<source_dir>` (even with `-B`)." | Editable installs, plugin caches, or side effects risk mutating source. Always stage into `<output_dir>/sandbox/` with layered env-var isolation. |
| "Copy `.env` into `sandbox/` so tests have the real API key." | Blocked. Exclude `.env`, `*.key`, `*.pem` from `sandbox/` and mask secrets as `<REDACTED_SECRET>`. |
| "Pause after Wave 2 to ask an architecture preference." | Blocked under the 3-condition autonomous precondition. Proceed inside `<output_dir>`, log `[ASSUMPTION]` or `[NEEDS_HUMAN_DECISION]` in `reports/decisions-and-assumptions.md`, and write 0 fake approvals. |
| "Write loose refactored files directly at `<output_dir>` root." | Breaks crash recovery and dashboard rendering. Keep `<output_dir>` structured per `burn_engine.py init`. |

## 7. References

- `references/autonomous-and-readonly-contract.md` — Two-zone boundary, 3-condition autonomous precondition, and subagent preamble.
- `references/domain-lenses.md` — Domain checklists, dynamic capability discovery, and 4 deepening lenses.
- `references/subagent-and-sandbox-protocol.md` — Subagent fan-out, layered `sandbox/` env vars, and Adversarial Critic protocol.
- `references/output-schemas-and-dashboard.md` — Exact `burn_engine.py` CLI flags and output file templates.
