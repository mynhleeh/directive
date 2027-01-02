# Directive Testing Data Contracts

This reference defines the version 1 case, run, review, and grading records used by `directive-testing`. Records describe observed evidence; hashes bind inputs to recorded bytes but do not authenticate who created them.

## Casebooks and approval

Four JSON files group shared evaluations by resource kind: `agents.json`, `rules.json`, `skills.json`, and `bundles.json`. Each file has `schema_version`, `resource_type`, and `cases`. Schema version 2 cases are type-level templates with a stable `case_id`, host, an ordered non-empty `turns` array, and assertions; the casebook host `antigravity` is executed through the Antigravity CLI adapter, while `opencode` requires its own authorized adapter and is never routed through Antigravity; they omit `resource_id` and `prompt`. Optional `resource_prefixes` select the matching resources for a host-specific template; `{resource_id}` in turn text is replaced only during run-time materialization. The runner sends one turn at a time in the same conversation; it does not parse turn boundaries from prose. Assertions have a unique `assertion_id`, a `kind` of `must`, `must_not`, or `rubric`, an expected behavior, and evidence requirements. Schema version 1 per-resource cases remain accepted only for compatibility while approved casebooks are migrated.

The shared casebook digest hashes each expected filename and its bytes in a stable order. A matching approval receipt is required before any shared case can be live-run, and its `live_run_authorized` field must be explicitly `true`. Approval of case content alone does not authorize live execution. Any byte change to any casebook invalidates that digest. Temporary special-case overlays are not written into shared casebooks; each requires a separate receipt binding `case_sha256` to the canonical overlay digest and explicit `live_run_authorized: true`. Overlays do not satisfy standard coverage and are excluded from standard push manifests. Digests are consistency checks, not digital signatures. The shared-case source receipt remains outside the repository; the hook reads its local copy at `.directive-testing/approval-receipt.json`.

## Run record

A run record uses `schema_version: 1` and includes a UTC `created_at`, run and case IDs, the casebook digest, test-session provenance, resource evidence, legacy `case_prompt` plus ordered `case_turns`, selected transcript steps, fixture hashes, per-assertion evidence references, and the transcript-export digest.

`test_session.session_status` records `RUNNING` only when the export explicitly carries the running-status warning; otherwise it is `NOT_EXPOSED`. `export_truncated` is true unless the export explicitly says `truncated: false`. These fields preserve uncertainty rather than inferring a completed host session.

`resource.evidence_kind` is `transcript_tool_read` only when a complete Antigravity App or CLI export (`antigravity:antigravity` or `antigravity:antigravity-cli`) contains an exact `read_file` call for the resource followed immediately by a non-empty tool result. This proves a session read, not automatic host loading. `resource.host_autoload` remains `UNVERIFIED` because neither export source exposes a dedicated host auto-load event.

Fixture records list relative allowed paths and SHA-256 values for before, after, and diff state. The executor uses an isolated temporary project copy of the selected resource, snapshots the target workspace around the session, and blocks on changes outside the declared fixture paths or target workspace. Hashes record supplied evidence; they do not prove that a host enforced the allowlist.

## Independent review record

A review record uses `schema_version: 1`, UTC `reviewed_at`, the run and case IDs, the test-session conversation ID, a distinct reviewer conversation ID, the reviewed transcript digest, and exactly one verdict for every assertion. Verdicts are `PASS`, `FAIL`, or `BLOCKED`; `BLOCKED` requires a reason. `PASS` and `FAIL` verdicts require evidence references to steps preserved in the run record.

The review record links a separate reviewer session to the same transcript bytes. It is not a cryptographic signature and does not prove reviewer identity.

## Grading and report

A case is `PASS` only when all assertions have matching reviewed `PASS` verdicts, the session export is complete, evidence references are present, and every `rubric` assertion has explicit approval. Any reviewed required failure yields `FAIL`. Missing, incomplete, mismatched, or unapproved evidence yields `BLOCKED` unless a known required failure is already present.

Markdown reports are generated from structured grading results. They include case/run status, assertion status, evidence step references, and concise reasons. They do not embed complete transcripts. Run/review/result records are stored under the ignored repo-root directory `.directive-testing/`; case-approval receipts remain outside the repository.

## Dependency graph

`directive_testing.dependencies.DEPENDENCY_EDGES` is the versioned explicit edge map. `build_dependency_graph()` adds the owned-resource catalog consumers and shared governance-test consumer, and retains isolated nodes. The graph is derived from inspected routes, imports, configuration wiring, indexes, tests, and bundle-local references; its edges describe declared dependencies, not host runtime activation. Update graph edges and their tests when a direct consumer changes.

## Push-manifest creation

Use `scripts/create_manifest.py --repo-root <repo> --commit <sha>` to create `.directive-testing/push-results/<commit>.json`. The command accepts no operator-supplied PASS statuses. It requires a matching receipt with `live_run_authorized: true`, complete case coverage, a run record at `.directive-testing/runs/<run_id>.json`, and its matching review at `.directive-testing/reviews/<run_id>.json` for every case. A run/review pair must agree on run ID, case ID, transcript digest, declared case host, and distinct test/reviewer conversation IDs. The CLI grades each case with `directive_testing.grading.grade()` and uses the newest run for the current casebook/resource version; prior records are preserved. A newer matching run with an invalid/missing review blocks the case rather than falling back to an older run.

Run resource hashes are hashes of the fixture bytes captured by `runner.create_run_record()`; approved shared cases are copied at their original relative path under `.directive-testing/fixtures/<run_id>/`, while the host session runs in the target project. Overlay records live under `.directive-testing/overlays/` and are not read by the shared push-manifest collector. The CLI computes case-resource and static-resource hashes and runs the static suite from a temporary detached Git worktree at the requested commit; push checks repeat both the reviewed case grading and static suite from that exact commit rather than trusting the mutable aggregate manifest. This avoids Windows line-ending mismatches and excludes dirty or ignored untracked files from evidence. The temporary worktree is removed after each operation. The static suite uses the CLI's Python interpreter. Missing pytest or snapshot/cleanup errors are BLOCKED; pytest assertion failures are FAIL. No manifest is written unless all case and static results are PASS. Existing manifest files are never overwritten.

## Evidence boundaries

- A file being present or configured does not prove host activation.
- A transcript `read_file` event proves a session read only when the adapter's completeness and pairing checks pass.
- A hash detects byte mismatch against a recorded digest; it does not establish truth or author identity.
- A mock or synthetic export is test evidence for the adapter, not live host evidence.
