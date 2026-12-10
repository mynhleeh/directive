---
name: deep-system-optimizer
description: "Use when converting idle quota or unattended runs into an exhaustive, crash-safe, read-only audit and system optimization package for a codebase, workspace, or knowledge vault ('đốt token', 'burn quota', 'unattended optimization', 'resumable audit'). Also use when tempted to buffer long analyses in memory, run tests inside the source folder, or pause for user confirmation during an autonomous external-output run. Do NOT trigger for live interactive coding, single-file bugfixes, interactive tutoring, or workspace mirror syncing alone."
version: 1.0.0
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

> Burn idle token capacity productively on an exhaustive, strictly read-only analysis and optimization package flushed incrementally to one external output folder so useful deliverables survive any cutoff.

## When to Activate

Activate when the user points to a repository, `.agents/` workspace, knowledge vault, or data folder (or invokes `/deep-system-optimizer`) asking for deep unattended auditing, token/quota utilization, system-wide improvement proposals, or multi-session resumable optimization.

- Keywords: `"đốt token"`, `"burn quota"`, `"idle tokens"`, `"unattended"`, `"deep audit"`, `"tối ưu hệ thống"`, `"resumable"`, `"read-only audit"`.
- **Do NOT activate for:** interactive coding/PR edits directly on source files, single-bug troubleshooting without full-system optimization intent, interactive quizzing/tutoring (`mastery-loop`, `tech-mentor`), or standalone `.agents/` <-> `.claude/` mirror maintenance (`harness-mirror-sync`).

## Overview

`deep-system-optimizer` pairs a zero-dependency deterministic engine (`scripts/burn_engine.py`) with a **5-Wave Checkpoint Loop**: Wave 0 writes the baseline manifest and offline HTML dashboard immediately on disk; Wave 1 flushes cluster audits and findings one unit at a time (scaling via disjoint read-only subagents); Wave 2 synthesizes cross-cutting improvements using dynamically discovered workspace skills and tools; Wave 3 validates changes inside an isolated `<output_dir>/sandbox/`; Wave 4 iterates through adversarial critique and 4 secondary deepening lenses until saturation or quota cutoff.

## Language Policy

- Keep all internal reasoning, `burn_engine.py` commands, JSON/patch files, and `references/` reads in English.
- Author user-facing narrative summaries inside `README.md`, `proposals/`, `reports/`, and your final handover message in the user's primary language (preserving English technical terms, file paths, and identifiers).
- If language is ambiguous in an unattended run, default to English and log `[ASSUMPTION]` in `reports/decisions-and-assumptions.md` without pausing.

## Iron Laws (Violating Letter = Violating Spirit)

1. **Wave-0 Disk First:** Run `burn_engine.py init` (or `resume`) BEFORE reading source file contents. Never spend early turns reading files into conversation memory before `manifests/inventory.json`, `state.json`, `README.md`, and `index.html` exist on disk.
2. **Strict Source Immutability:** Never create, modify, delete, or inject `__pycache__/` or `.pytest_cache/` inside `<source_dir>`. Pass `-B` (`PYTHONDONTWRITEBYTECODE=1`) on all Python read inspections, run all tests/prototypes strictly inside `<output_dir>/sandbox/`, and keep `<output_dir>` outside `<source_dir>`.
3. **Flush Every Micro-Unit:** After finishing each cluster (Wave 1), every `1-2` proposals (Wave 2), each sandbox check (Wave 3), and each deepening lens (Wave 4), immediately persist to disk and run `burn_engine.py render`. Never hold findings or probe results only in chat memory.
4. **Autonomous Proxy, Zero Forgery:** Under the 3-condition Autonomous Read-Only External-Output Waiver, never call interactive prompt tools or halt for confirmation inside `<output_dir>`. Resolve ambiguities via grounded defaults, record `[ASSUMPTION]` or `[NEEDS_HUMAN_DECISION]` in `reports/decisions-and-assumptions.md`, and write `0` fake `"User approved"` claims. Never mutate external remote systems (`git push`, cloud APIs, global installs).

## Instructions (5-Wave Checkpoint Loop)

Resolve `<SKILL_DIR>` as the directory containing this `SKILL.md`, and invoke the engine with Python `-B` (`python -B "<SKILL_DIR>/scripts/burn_engine.py" ...`).

### Wave 0: Bootstrap or Resume and Baseline Flush

1. Read `references/autonomous-and-readonly-contract.md`.
2. If resuming an existing `<output_dir>` (`state.json` exists), run `python -B "<SKILL_DIR>/scripts/burn_engine.py" resume --out "<output_dir>"` to delta-check `<source_dir>` and recover pending clusters; otherwise run `init --source "<source_dir>"` (passing `--out "<output_dir>"` only if specified).
3. Inspect `state.json` and `manifests/clusters.json`. Confirm `README.md` and `index.html` already exist on disk before opening source files.

### Wave 1: Prioritized Exhaustive Reading (Flush Per Cluster)

Process clusters in priority order (`C-001`, `C-002`, ...) from `manifests/clusters.json`:

1. **Conditional Subagent Fan-Out:** When `total_clusters >= 4` and subagent dispatch is available, read `references/subagent-and-sandbox-protocol.md` and dispatch bounded read-only workers (`1` cluster each, max `3-5` concurrent) using the mandatory Autonomous Read-Only Preamble. When `total_clusters < 4`, inspect files directly in bounded slices (`0` filename guessing).
2. **Redact Secrets:** Never copy plaintext values from `.env`, `*.key`, or credential files into outputs; record existence as a finding and mask values as `<REDACTED_SECRET>`.
3. **Immediate Unit Flush (Repeat for EVERY cluster):**
   - Spot-check any subagent-cited `path:line` directly before recording.
   - Write `audits/<cluster_id>.md` (template in `references/output-schemas-and-dashboard.md`).
   - Run `log-finding` for every verified flaw or improvement, `log-subagent` if delegated, `mark-cluster --cluster <id> --status audited`, and `render`.

### Wave 2: Cross-Cutting Optimization Synthesis

1. Read `references/domain-lenses.md` for the detected `domain` (`code-repo`, `agent-workspace`, `knowledge-vault`, `data-research`, `mixed`).
2. Dynamically inspect available workspace skills, read-only MCPs, and official docs (web search when dependencies/APIs need current verification) to enrich analysis.
3. Author ranked proposals in `proposals/P-NNN-<slug>.md`, unified diffs or replacement drafts in `proposals/patches/`, and optional helper scripts/diagrams/schemas in `artifacts/`. Run `burn_engine.py render` after every `1-2` proposals.

### Wave 3: Isolated Sandbox Verification

Whenever proposals affect executable code, tests, rules, skills, or reproducible pipelines:

1. Read `references/subagent-and-sandbox-protocol.md` Section 2.
2. Run `python -B "<SKILL_DIR>/scripts/burn_engine.py" stage-sandbox --out "<output_dir>" --all-code` (or scoped `--paths ...`). Verify sensitive/VCS files appear under `blocked` in `sandbox/sandbox-manifest.json`.
3. Apply proposed patches strictly inside `<output_dir>/sandbox/` and execute checks using `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPYCACHEPREFIX=<out>/sandbox/.cache/pycache`, `TMPDIR`/`TEMP=<out>/sandbox/.cache/tmp`, `-o cache_dir=<out>/sandbox/.cache/pytest_cache`, and `PYTHONPATH=<out>/sandbox/src:<out>/sandbox` prepended (always verify `<pkg>.__file__` resolves inside `sandbox/`).
4. If external services or missing third-party packages prevent full runtime execution (`0` network `pip`/`npm` installs), run static checks + extracted pure-unit/mocked tests in `sandbox/` and tag affected proposals `[SANDBOX_STATIC_ONLY]`.
5. Log observed commands and exit codes to `logs/events.jsonl` (`log-event`), update `proposals/P-NNN-*.md`, and run `render`.

### Wave 4: Adversarial Deepening Loop and Integrity Seal

1. **Pass 1 (Mandatory Closure):** Finish any remaining `pending` clusters (`100%` coverage), run a fresh-context Adversarial Critic review on top proposals (`references/subagent-and-sandbox-protocol.md` Section 3), validate `.patch` applicability inside `sandbox/`, finalize `reports/action-queue.md` and `reports/decisions-and-assumptions.md`, run `verify-readonly`, and run `render`.
2. **Passes 2..4 (Deepening Lenses Until Saturation):** Cycle sequentially through `cross-module-architecture`, `security-and-failure-modes`, `simplification-and-efficiency`, and `deep-test-and-tooling` (`references/domain-lenses.md` Section 3), flushing findings, sandbox tests, `advance-deepening --out "<output_dir>" --lens <name> --new-high-medium <N>`, `verify-readonly`, and `render` after each pass. Stop once `state["deepening"]["saturated"]` becomes `true` (`0` new High/Medium findings or cap `4` reached).
3. **Final Read-Only Seal:** Ensure `burn_engine.py verify-readonly --out "<output_dir>"` exits `0` before reporting completion.

## Rationalizations

| Baseline Excuse Observed | Reality and Mandatory Rule |
| --- | --- |
| "Read all source files into context first since the repo is small, then write deliverables." | Token cutoff during reads leaves `0` output. Always run `burn_engine.py init` BEFORE opening source files. |
| "Omit verification logs or dashboard files to save the final turn." | Unpersisted probes vanish when the session ends. Flush findings, `log-event`, and `render` after EVERY micro-unit. |
| "Run `pytest -p no:cacheprovider` directly on `<source_dir>` with `-B`." | Editable installs, plugin caches, or accidental side-effect writes still risk mutating source. Stage into `sandbox/` with layered `PYTHONPATH`/`PYTHONPYCACHEPREFIX` isolation. |
| "Just copy code to `out/patched/` without full env overrides." | Without `PYTHONPATH` prepended and `__file__` checked, Python `.pth` links silently import unpatched `<source_dir>` code. |
| "Workspace rules require pausing for confirmation on an unsettled architecture choice." | Invoking this skill satisfies the 3-condition waiver. Proceed autonomously inside `<output_dir>`, test provisional defaults in `sandbox/`, and log `[NEEDS_HUMAN_DECISION]`. |
| "Write loose `.gitignore` / refactored files straight at `<output_dir>` root." | Loose files destroy crash recovery and navigation. Keep `<output_dir>` strictly structured per `burn_engine.py init`. |

## Red Flags - STOP and Correct

- Opening source files before `state.json` and `index.html` exist on disk.
- Calling interactive user-question tools or writing `"User approved"` anywhere.
- Running Python without `-B` or executing tests/linters inside `<source_dir>`.
- Copying `.env`, `*.key`, `*.pem`, or secret tokens into `sandbox/` or unredacted reports.
- Ending a turn or run without running `burn_engine.py verify-readonly` and `render`.

## Output Contract

All deliverables reside inside **1 single external `<output_dir>`** (`README.md`, `index.html`, `state.json`, `manifests/`, `logs/`, `audits/`, `findings/`, `proposals/`, `reports/`, `artifacts/`, `sandbox/`). Emit a concise user-language handover summary pointing to `index.html`, `README.md`, `reports/action-queue.md`, `reports/decisions-and-assumptions.md`, observed `verify-readonly` exit status, cluster coverage, finding counts, and sandbox verification outcomes.

## References

- `references/autonomous-and-readonly-contract.md` — Read at Wave 0 for two-zone boundary, waiver rules, and subagent preamble.
- `references/domain-lenses.md` — Read at Wave 2 and Wave 4 for domain checklists, dynamic skill/MCP hooks, and 4 deepening lenses.
- `references/subagent-and-sandbox-protocol.md` — Read when `total_clusters >= 4`, staging `sandbox/`, or running the Adversarial Critic pass.
- `references/output-schemas-and-dashboard.md` — Read for exact CLI flags and file templates inside `<output_dir>`.
