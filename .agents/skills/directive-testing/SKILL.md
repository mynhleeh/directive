---
name: directive-testing
description: "Use when validating changes to Directive-owned agents, rules, skills, bundles, tests, or their direct consumers; require approved cases and observable evidence before reporting a resource as behaviorally verified."
version: 1.0.0
tags: [directive, testing, evidence, casebooks, runtime-verification]
---

# Directive Testing

Verify changes to Directive-owned resources with static checks and approved behavioral cases. Keep declared configuration, session observations, reviewer judgments, and host behavior separate; a source file or fluent answer alone never proves runtime activation.

## 1. Scope and Role

- Act as an independent tester for the changed resource and its direct consumers; do not edit the object under test while grading it.
- Include only Git-tracked resources in `.agents/`, `.opencode/`, `rules/`, `skills/owned/`, and `bundles/`. Keep third-party sources read-only.
- Use the existing dependency map and test suites where available. Select changed resources and direct consumers; do not expand every check to unrelated resources.
- Report static declarations separately from behavior observed in a host session.

## 2. Approval Gate

1. Discover the repository root, current tracked-resource inventory, and relevant casebook files.
2. Validate resource inventory and shared case structure using `directive_testing.casebook.discover_resources()` and `directive_testing.casebook.validate_casebooks()`.
3. Compute the shared-case digest with `directive_testing.casebook.casebook_digest()` and verify the supplied approval receipt with `directive_testing.casebook.approval_matches()`.
4. Do not run a behavioral case unless its exact current casebook content matches the user approval receipt and `live_run_authorized` is explicitly `true`. Missing, stale, or non-authorizing receipt is `BLOCKED`; do not infer consent from a prior run or a case label.
5. Schema v2 shared cases apply to every resource of their declared type at run time; `turns` are sent one at a time in order within the same conversation. Do not duplicate cases per resource. A special case is a temporary overlay: require a separate exact-case receipt with `live_run_authorized: true`, and exclude it from standard coverage and push manifests. Do not run either case type without its matching approval.

## 3. Static Verification

- Run the relevant existing repository checks and tests for the changed resource and direct consumers.
- Keep checks deterministic and scoped. Reuse existing checkers instead of duplicating their logic.
- For bundle checks, preserve the bundle's self-isolation boundary. For runtime/library links, preserve the declared one-way dependency direction.
- Record command results and resource content hashes in the run data. Static success does not count as a behavioral PASS.

## 4. Behavioral Evidence

- Use an isolated fixture with an explicit allowed-path list. Capture before, after, and diff hashes; never use a real target as a fixture.
- Use only an observed host session and permissions. Never bypass access controls to obtain a trace.
- For Antigravity App or CLI, a full, non-truncated export from `antigravity:antigravity` or `antigravity:antigravity-cli` with an exact `read_file` call and adjacent non-empty result proves only that the session read the resource. It does not prove host auto-loading; keep `host_autoload` as `UNVERIFIED`.
- Do not count synthetic exports, mocks, source inspection, or agent self-report as live host evidence.
- If the host cannot expose the needed resource-load or tool trace, mark the affected assertion `BLOCKED` with the missing evidence. Do not reinterpret lack of visibility as success or failure.

Preview a materialized case without opening a host session:

```powershell
uv run --no-project --with pytest python -B .agents/skills/directive-testing/scripts/run_cases.py --repo-root . --case-id <case-id> --resource-id <resource-id>
```

Add `--live` to execute; the CLI still requires the matching receipt and explicit live authorization. `--all --live` can start many conversations, and cases without an authorized adapter remain `BLOCKED` rather than being routed to another host. Run a one-off case only with `--overlay <case.json> --receipt <exact-overlay-receipt.json> --live`; overlay records are stored separately and never satisfy shared-suite coverage.

## 5. Run Record and Independent Review

- Build the minimal structured run record with `directive_testing.runner.create_run_record()`. Preserve only selected transcript steps and the transcript-export hash; do not embed a complete transcript by default.
- Ask a different conversation to review the test session's transcript and evidence. The reviewer conversation ID must differ from the test conversation ID.
- Build the review record with `directive_testing.runner.create_review_record()`. Require one verdict per assertion, references to logged steps for `PASS` and `FAIL`, and a reason for every `BLOCKED` verdict.
- Treat hashes as byte-consistency checks, not signatures or identity proof.

## 6. Grade and Report

- Grade each case with `grading.grade()` and render the result with `reporting.render()`.
- A case is `PASS` only when all required assertions have evidence-backed `PASS` verdicts, the export is complete, and every subjective rubric has explicit approval.
- Any required failed assertion yields `FAIL`. Missing, stale, incomplete, or unapproved evidence yields `BLOCKED` unless a known required failure is already present.
- Keep per-assertion status and evidence references. Do not invent an aggregate score or threshold.
- Do not claim a resource is fully verified while any required case is missing approval, unrun, or blocked.

## 7. Data Contract

Read [contracts.md](references/contracts.md) before creating or interpreting case, run, review, report, or push-manifest records. Store run/review/result records in the ignored repo-root directory `.directive-testing/`; keep case-approval receipts outside the repository and preserve existing data.

## 8. Create Push Manifest

After current case approvals and live-run authorization are valid, save each run as `.directive-testing/runs/<run_id>.json` and its independent review as `.directive-testing/reviews/<run_id>.json`. Then run:

```powershell
uv run --no-project --with pytest python -B .agents/skills/directive-testing/scripts/create_manifest.py --repo-root . --commit <full-commit-sha>
```

The command derives all case statuses from the records and runs the static pytest suite in a temporary detached Git worktree at the requested commit. The pre-push gate re-derives reviewed case results and reruns that static suite for the exact pushed commit instead of trusting the mutable aggregate manifest. It refuses missing, stale, blocked, mismatched, or unapproved evidence; it never accepts a hand-entered PASS. Do not edit or overwrite a push manifest manually.

After review and explicit activation for this clone, enable the versioned hook with:

```powershell
uv run --no-project --with pytest python -B .agents/skills/directive-testing/scripts/install_hook.py --repo-root .
```

This writes only the local `core.hooksPath` when unset or already `.githooks`; it refuses to replace another configured hook path.
