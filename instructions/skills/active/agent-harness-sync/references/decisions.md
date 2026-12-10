# Applying reviewed decisions

The three system identifiers are `agents`, `claude` and `codex`. The inspect report lists each physical file once, including project skills in `.agents/skills/` shared by Antigravity and Codex. To migrate a complete skill, enumerate every selected file, including scripts, references and binary assets; retain its relative path. Run from the installed package or use its absolute script path.

Use external temporary storage for the decision file. Each entry describes one operation, its exact source and target, and their hashes from the same inspection. A JSON null hash means the file was absent. Replace symbolic hashes in this example with the inspected values.

```json
{
  "systems": ["claude", "codex"],
  "changes": [{
    "source": ".claude/agents/reviewer.md",
    "target": ".codex/agents/reviewer.toml",
    "source_hash": "<sha256>",
    "target_hash": null
  }]
}
```

- Set `fields` to a nonempty subset of `name`, `description`, `developer_instructions` for an existing agent. For a new one transfer all three. A native filename may differ from its TOML name. For multiple sources feeding one file, inspect again after each accepted update to obtain the next target hash.
- To combine passages within a single agent field, set `merged_fields` to the exact approved text keyed by `description` or `developer_instructions`, list the selected `fields`, and include the paths and inspected hashes of additional contributing files in `inputs`. A stale contributor invalidates the decision.
- For rule ↔ root guidance, hook or command-policy transfers, `content` holds the complete reviewed destination text including existing custom sections. List each hook handler separately. Perform a syntax and behavior check appropriate to the chosen destination. Use an explicit path-to-path mapping when reading back portions of free-form instructions. Never execute project hooks merely to discover their contents.
- For a confirmed removal use the missing counterpart as source, set `action` to `delete`, include the current destination hash, and set `confirm_delete` to true. For a verified rename, create the new counterpart and review removal of the old one separately.
- Resolve restrictions with the user before including an affected agent. If the user explicitly accepts a documented difference, list its exact source keys in `accepted_unmapped`. For inherited project constraints, compare actual source and target settings (and effective session settings where available); only after review include the reported `reviewed_config_hashes`. These acknowledgements are scoped to the decision and do not confer permissions. Leave unresolved items pending.
- When the user explicitly requests command-policy translation, review both native meanings and the exact commands. The helper supports a literal `prefix_rule` subset in Codex and the `permissions` object in Claude project settings. Preserve unrelated settings. For other policy forms, report the unsupported construct.
- A changed input after an interrupted write requires inspection. The report includes the pending decision token. To replace that decision, provide fresh hashes for the same target plus `supersedes` with the reviewed token.
- `systems` scopes this run and initializes the selection on first use. Set `remember_systems` only when the user wants to change the repo default. A choice of source or preferred field is encoded solely in the current changes.
- Writes update `.agent-harness-sync.json` per verified operation. Full-copy baselines and records for partial decisions are separate. Reuse the same decision file after interruption. A concurrent edit requires fresh inspection and a new decision. Legacy operations continue to use their own existing CLI and manifest.
