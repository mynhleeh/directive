# Applying reviewed decisions

System identifiers come from loaded adapters; current examples include `agents`, `claude`, `codex` and `vscode`. Here, `vscode` means the VS Code GitHub Copilot harness, not the deprecated Local harness. The inspect report lists each physical file once, including project skills in `.agents/skills/` shared by Antigravity and Codex. To migrate a complete skill, enumerate every selected file, including scripts, references and binary assets; retain its relative path. Run from the installed package or use its absolute script path.

Use external temporary storage for the decision file. Each entry describes one operation, its exact source and target, and their hashes from the same inspection. A JSON null hash means the file was absent. Replace symbolic hashes with inspected values and every evidence placeholder with the actual researched reference, selected client versions, and scope. The example is not evidence for any real mapping.

```json
{
  "systems": ["claude", "codex"],
  "changes": [{
    "source": ".claude/agents/reviewer.md",
    "targets": [{"path": ".codex/agents/reviewer.toml", "hash": null}],
    "source_hash": "<sha256>",
    "mapping_evidence": [{
      "target": ".codex/agents/reviewer.toml",
      "fields": ["*"],
      "status": "documentation-verified",
      "reference": "<specific official page or first-party schema/source/test>",
      "source_version": "<selected source client version>",
      "target_version": "<selected target client version>",
      "scope": "<selected workspace scope>"
    }]
  }]
}
```

- Prefer `targets`, an array of objects with `path` and inspected `hash`, for new fan-out decisions. The legacy `target` and `target_hash` form remains accepted for a single target. A change may also contain `fields`, `merged_fields`, `inputs`, `content`, `action` (`write` or `delete`), `confirm_delete`, `accepted_unmapped`, `reviewed_config_hashes`, and `supersedes`.
- Set `fields` to a nonempty subset of `name`, `description`, `developer_instructions` for an existing agent. For a new one transfer all three. A native filename may differ from its TOML name. For multiple sources feeding one file, inspect again after each accepted update to obtain the next target hash.
- To combine passages within a single agent field, set `merged_fields` to the exact approved text keyed by `description` or `developer_instructions`, list the selected `fields`, and include the paths and inspected hashes of additional contributing files in `inputs`. A stale contributor invalidates the decision.
- For rule ↔ root guidance, hook or command-policy transfers, apply the evidence gate to each mapping before preparing a decision; review alone does not verify behavior. Leave unverified mappings pending. `content` holds the complete reviewed destination text including existing custom sections. List each hook handler separately. Perform a syntax and behavior check appropriate to the chosen destination. Use an explicit path-to-path mapping when reading back portions of free-form instructions. Never execute project hooks merely to discover their contents.
- For a confirmed removal use the missing counterpart as source, set `action` to `delete`, include the current destination hash, and set `confirm_delete` to true. For a verified rename, create the new counterpart and review removal of the old one separately.
- Resolve restrictions with the user before including an affected agent. If the user explicitly accepts a documented difference, list its exact source keys in `accepted_unmapped`. For inherited project constraints, compare actual source and target settings (and effective session settings where available); only after review include the reported `reviewed_config_hashes`. These acknowledgements are scoped to the decision and do not confer permissions. Leave unresolved items pending.
- When the user explicitly requests command-policy translation, review both native meanings and the exact commands. The helper supports a literal `prefix_rule` subset in Codex and the `permissions` object in Claude project settings. Preserve unrelated settings. For other policy forms, report the unsupported construct.
- A changed input after an interrupted write requires inspection. The report includes the pending decision token. To replace that decision, provide fresh hashes for the same target plus `supersedes` with the reviewed token.
- `systems` scopes this run and initializes the selection on first use. Set `remember_systems` only when the user wants to change the repo default. A choice of source or preferred field is encoded solely in the current changes.
- Agent fan-out merges selected fields across the source and explicit targets. When the merged fields change the source, prepare its native output with the other peers and write it last. Pending state records its result hash separately as `source_result`; unchanged source bytes are preserved. Recovery accepts only the original source hash or that exact prepared result after the explicit targets match their prepared hashes. An input that is also a written peer may transition only from its inspected hash to its own prepared result hash.
- Writes update `.agent-harness-sync.json` per verified operation. Full-copy baselines and records for partial decisions are separate. Reuse the same decision file after interruption. A concurrent edit requires fresh inspection and a new decision. Legacy operations continue to use their own existing CLI and manifest.

## Adapter contract and evidence

Each bundled adapter exports `ADAPTER` with a unique nonempty `system_id` and implements `discover`, `resolve_path`, `normalize`, `render`, and `validate`. `ArtifactRef` records path, kind, and owners; `NormalizedArtifact` records kind, identity, fields, and payload. Discovery loads modules in deterministic name order and fails the whole discovery on an import error, missing `ADAPTER`, missing method, or duplicate identifier. Adapters can provide `review_context` for hash-bound inherited restrictions, `validate_in_workspace` for checks requiring workspace state, `validate_transfer` for source restrictions, and `semantic_value` to preserve legacy baseline semantics. The core invokes these checks for each relevant agent decision and rechecks before fan-out writes.

Classify each mapping as `documentation-verified`, `runtime-tested`, or `unverified`. Apply only supported documentation-verified or runtime-tested mappings. Leave unmapped or unverified fields pending and report them; do not guess or write them. An unavailable runtime is not evidence of activation.

## Caller-supplied mapping evidence

AI or the calling skill researches the selected clients and supplies `mapping_evidence` on each change. Each record names an exact `target`, a nonempty `fields` list, a `status`, and nonempty `reference`, `source_version`, `target_version`, and `scope` strings. Use `fields: ["*"]` only for an explicitly researched whole-artifact mapping. For partial agent changes, cover every selected field; fan-out requires evidence for each destination and for the source if merged fields change it.

The CLI checks this declaration and coverage. It does not fetch the reference, authenticate its claim, research mappings, or certify runtime activation. `documentation-verified` and `runtime-tested` are accepted declarations; missing, incomplete or `unverified` evidence leaves the affected operation pending without writing it. A verified whole-artifact declaration cannot override an explicitly unverified field. The caller remains responsible for the truth and applicability of the evidence.

The existing `target`/`target_hash` and `targets` forms and compatibility fields remain readable. An old decision without the required declaration must be researched and supplemented before it can write. Evidence does not waive deletion confirmation, hash checks, restriction review, or adapter validation. Independent decisions can still proceed; a fan-out group is prepared as a unit before its first write.

When an apply run has rejected decisions, the CLI returns a nonzero exit status, retains its diagnostic stderr, and emits a JSON report with `changed` paths and `pending` records identifying the source, destination and reason. A rejected fan-out group lists its destinations. Do not interpret a partial `changed` list as completion of the pending items.
