# Subagent Fan-Out and Sandbox Containment Protocol

Load this reference when `total_clusters >= 4` (Wave 1 subagent fan-out), before Wave 3 `sandbox/` execution, or during Wave 4 Adversarial Critic review.

## 1. Conditional Subagent Fan-Out (Wave 1)

Use direct sequential cluster reads when `total_clusters < 4` or subagent dispatch is unavailable. Fan out to worker subagents when `total_clusters >= 4` and subagent dispatch is supported:

1. **Batch Sizing & Disjoint Scopes:** Assign strictly disjoint clusters (`1` cluster per worker, max `3-5` concurrent workers per batch). Never assign two workers to write the same `audits/<cluster_id>.md` or touch `state.json`/`findings.jsonl` concurrently.
2. **Coordinator-Owned State:** Workers operate **strictly read-only** and return condensed structured findings (severity, category, title, `file:line`, quoted evidence, confidence, recommendation) + concise Markdown audit notes to the coordinator. The coordinator spot-checks cited lines, writes `audits/<cluster_id>.md`, runs `log-subagent`, `log-finding`, `mark-cluster`, and `render`.
3. **Worker Prompt Template:**

```text
[Include AUTONOMOUS READ-ONLY MANDATE from autonomous-and-readonly-contract.md]
Assigned Cluster: <cluster_id>
Target Files (read actual contents via read-only file inspection; 0 filename guessing):
<file list from manifests/clusters.json>

Return a compact structured report (< 120 lines):
- Module role & key entry points (`path:line`)
- Verified facts (behavior, dependencies, invariants)
- Candidate findings: severity (critical/high/medium/low/info), category, title, exact `path:line`, verbatim evidence snippet, confidence (direct/derived/conjecture), concrete improvement.
Do NOT modify any files or call interactive user-question tools.
```

## 2. Layered Sandbox Containment (Wave 3)

Never run tests, linters, or prototypes directly in `<source_dir>`. Always isolate execution inside `<output_dir>/sandbox/`:

1. **Stage Clean Subset:** Run `burn_engine.py stage-sandbox --out <out> --all-code` (or `--paths ...`). Verify `sandbox/sandbox-manifest.json` excluded `.git/`, `.venv/`, `node_modules/`, `.env*`, and key files.
2. **Apply Isolation Env Vars:** Before invoking Python or `pytest` inside `<output_dir>/sandbox/`, set:
   - `PYTHONDONTWRITEBYTECODE=1`
   - `PYTHONPYCACHEPREFIX=<out>/sandbox/.cache/pycache`
   - `TMPDIR=<out>/sandbox/.cache/tmp` and `TEMP=<out>/sandbox/.cache/tmp`
   - `PYTHONPATH=<out>/sandbox/src:<out>/sandbox` (prepended before any environment paths!)
   - For `pytest`: pass `-o cache_dir=<out>/sandbox/.cache/pytest_cache` and execute with working directory `<out>/sandbox`.
3. **Editable-Install Shadow Check (Mandatory for Python):** Before trusting test output in Wave 3, inspect `<module>.__file__` via `python -B -c "import <pkg>; print(<pkg>.__file__)"` to confirm Python resolves `<output_dir>/sandbox/...` rather than `<source_dir>/...` via an editable `.pth` install in an existing `.venv`.
4. **Zero Network Install Fallback:** Never run live `pip install`, `npm install`, or hit external databases/APIs from `sandbox/`. If full test execution fails solely due to missing third-party packages or unavailable external services, extract pure-unit / mocked checks inside `sandbox/`, label affected proposals `[SANDBOX_STATIC_ONLY]`, and record exact exit codes/stdout.
5. **Patch Generation & Verification:** Generate unified `.patch` diffs programmatically via Python `difflib.unified_diff` or `git diff --no-index` against staged/sandbox copies matching original line endings (`CRLF`/`LF`) rather than hand-counting hunk headers. Verify clean applicability of every `.patch` in `proposals/patches/` on a fresh staged copy (`git apply --check`), and run `burn_engine.py verify-readonly --out <out>` immediately afterward.

## 3. Adversarial Critic Protocol (Wave 4 Pass 1)

Dispatch a fresh-context Critic subagent (or perform a separate read-only audit pass) on top proposals in `proposals/`:

1. Verify every cited `file:line` claim against `<source_dir>` via read-only inspection (`0` hallucinated symbols).
2. Challenge each proposal on `4` axes: hidden regression blast radius, unnecessary complexity/abstraction (`karpathy-guidelines` simplicity check), missing rollback/migration path, and unsupported performance/security claims.
3. Downgrade, revise, or prune weak proposals, log the Critic review via `log-subagent` + `render`, and append open human trade-offs to `reports/decisions-and-assumptions.md`.
