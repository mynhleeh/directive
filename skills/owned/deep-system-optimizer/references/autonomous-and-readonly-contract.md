# Autonomous Execution and Read-Only Source Contract

Load this reference at Wave 0 before inspecting `<source_dir>` or dispatching any subagent or companion skill.

## 1. Two-Zone Security Boundary

| Zone | Scope | Allowed Actions | Strictly Prohibited |
| --- | --- | --- | --- |
| Zone 1 (`<source_dir>`) | Target folder being audited | Read-only file inspection, read-only regex/text search, SHA-256 hashing | Creating, editing, deleting, renaming files; `git add`/`commit`/`init`; running `python` without `-B`; running `pytest`/linters/builds inside `<source_dir>` |
| Zone 2 (`<output_dir>`) | Single external output folder | Unlimited `burn_engine.py` checkpoints, audit notes, proposals, `.patch` files, scripts, HTML/Markdown artifacts, sandbox testing | Resolving equal to or inside `<source_dir>`; forging "User approved" records; dumping raw unredacted secrets from `.env` or key files |

### Mandatory Cache Prevention Inside `<source_dir>`

Running Python or test runners directly inside `<source_dir>` creates `__pycache__/` or `.pytest_cache/` and breaks read-only guarantees.

1. Pass `-B` and set `PYTHONDONTWRITEBYTECODE=1` on every read-only inspection command.
2. Execute tests, linters, formatters, and prototypes **only** inside `<output_dir>/sandbox/` after running `stage-sandbox`.
3. Never write `.env`, `*.pem`, `*.key`, or credential values verbatim into `audits/`, `findings/`, `proposals/`, or `README.md`; redact secret values as `<REDACTED_SECRET>`.

## 2. Three-Condition Autonomous Precondition (No User Impersonation)

Explicit invocation of `deep-system-optimizer` authorizes unattended execution without interactive pauses when all 3 conditions hold simultaneously:

1. The user explicitly requested an autonomous read-only audit or optimization run.
2. `<source_dir>` remains strictly immutable (0 file edits, 0 generated caches, verified by `burn_engine.py verify-readonly`).
3. All generated files live inside external `<output_dir>`, and unresolved policy or architecture choices are explicitly labeled `[ASSUMPTION]` (provisional default chosen to proceed) or `[NEEDS_HUMAN_DECISION]` inside `reports/decisions-and-assumptions.md`.

**Never impersonate the user:** Do not record "User approved" or fake sign-offs. Present competing alternatives when trade-offs are balanced, pick a transparent provisional default for `sandbox/` validation, and surface the decision cleanly in `reports/decisions-and-assumptions.md`.

### External Side-Effect Guardrail

Do **not** mutate external services or host state (no `git push`, no cloud deployments, no remote database or external workspace writes, no global `pip`/`npm` installs). Write ready-to-review commands, migration plans, or patch scripts into `proposals/` instead.

## 3. Mandatory Preamble for Delegated Subagents and Companion Skills

Prepend these 4 rules verbatim to every subagent brief or companion-skill invocation during a run:

```text
AUTONOMOUS READ-ONLY MANDATE:
1. Treat <source_dir> as strictly immutable (0 edits, 0 writes, 0 __pycache__/.pytest_cache).
2. Write deliverables ONLY inside <output_dir> (or return structured findings to the coordinator).
3. Do NOT ask interactive questions or pause for confirmation. Resolve ambiguities via grounded defaults tagged [ASSUMPTION] or [NEEDS_HUMAN_DECISION].
4. Never perform external mutations (no git commit/push, no global package installs, no remote API writes).
```
