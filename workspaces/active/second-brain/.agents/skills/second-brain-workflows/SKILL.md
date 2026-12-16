---
name: second-brain-workflows
description: "Step-by-step procedures for changing the second-brain vault (G:\\My Drive) and its Notion databases. Trigger when the user asks to add, finish, archive, sync, or register a module, resource, action, semester, or repository, or asks for a read-only vault check. Do NOT trigger for editing note content, solving coursework/domain tasks, renaming files by the naming rule alone, or questions about what a key or value means (read vault-docs/vault-schema.md instead)."
version: 1.1.0
tags: [second-brain, vault, notion, workflow]
---

# Second Brain Workflows

## When to Activate

- Keywords: add module, add resource, add action, finish action, archive semester, add semester, add repository, sync `repos.csv`, check vault, `repos.csv`, `modules.db`, `actions.db`, `resources.db`, `groups.db`.
- Do NOT activate for: writing note content, solving subject-matter tasks, or looking up key names and value sets.

## Overview

The vault holds files; Notion holds notes and `status` ([ADR 14](../../../vault-docs/decisions/14-vault_holds_files_notion_holds_status.md)). Every procedure below follows one order: **Notion first, then the vault**. The README `status` (and matching `modules.db` row in `04-resources/repos.csv`) is a copy of the Notion value.

Definitions live elsewhere; read them before the first step that needs them:

- Frontmatter keys, value sets, naming, `repos.csv` columns: `vault-docs/vault-schema.md`.
- Notion properties, relations, formulas: `vault-docs/notion-structure.md`.
- Naming, version/compound dots, archive exemptions, ADR 10 hygiene: `.agents/rules/file-folder-organization.rule.md` and `vault-docs/naming-rules.md`.
- Folder note template: `vault-docs/templates/folder-readme.md`.

## Instructions

### Rules for every procedure

1. **Notion First with `notionApi` MCP:** Query the canonical `5` Second Brain databases (`areas.db`, `groups.db`, `modules.db`, `resources.db`, `actions.db`) via `API-query-data-source` (`data_source_id`; paginate `has_more` via `start_cursor`, or verify/re-discover IDs via `API-post-search` with `filter: {"property": "object", "value": "data_source"}` if needed), create via `API-post-page`, and update via `API-patch-page` (never target inline Notion DBs such as `reflection.db` unless explicitly requested). Preview every Notion and Vault mutation for user confirmation before executing. If `notionApi` is disconnected or fails, halt Vault status writes, emit the exact manual Notion steps, and continue with Vault changes only after user confirmation (never use `ADR 09` or urgency to bypass Notion-first).
2. **Zero Scripts in Drive:** Write no check scripts (`.py`, `.ps1`, `.sh`) and no temporary files in the vault ([ADR 10](../../../vault-docs/decisions/10-read_only_checks.md)).
3. **File Hygiene & Existing Tolerances:** Never create `.lnk`, `desktop.ini`, or OS junk anywhere across the vault (`ADR 10`); direct files at `<item>/` roots and deeply nested subfolders are valid, while existing `.lnk`, `desktop.ini`, and legacy filenames stay untouched (`ADR 18`).
4. **Honest Reporting:** Finish by telling the user which area dashboard to open and which table should list the item. Dataview tables render only in Obsidian; never claim to have verified Dataview rendering.

### Add a module

1. In Notion `modules.db`, add a row with `name` (singular, lowercase `kebab-case`) and set `status` (`status` property), `area-primary`, `period`, and `scope` (`API-post-page`).
2. Create `02-modules/<name>/`.
3. Create `README.md` from `vault-docs/templates/folder-readme.md` if the module should appear in an area dashboard (optional; `02-modules/` has no fixed layout per `ADR 17`). Set `name` (equal to folder name), `type: module`, `area`, and `status` copied from Notion; set `period` and `scope` if they apply.

### Add a resource

1. In Notion `resources.db`, add a row (`API-post-page`) and set `status` (`select`: `using`), `module`, and `area-direct`. Resources are not joined to Notion by `name` (`ADR 09`).
2. Create `04-resources/<name>/`.
3. Create `README.md` from `vault-docs/templates/folder-readme.md`. Set `name`, `type: resource`, `area`, and `status` copied from Notion. Set `module` to a wikilink of the module's README if applicable; leave empty otherwise.
4. Place resource files inside the folder obeying `.agents/rules/file-folder-organization.rule.md` on newly created, renamed, or moved items; leave existing tolerated legacy filenames untouched unless the user asks to rename them (`ADR 18`).

### Add an action

1. In Notion `actions.db`, add a row (`API-post-page`) and set `type` (`project`, `task`, or `event`), `status` (`status` property), `date`, `module-direct`, and `area-direct`.
2. If the action has files, create `01-actions-cloud/<name>/` (no fixed layout required; add `README.md` from `vault-docs/templates/folder-readme.md` with `type: action` only if it should appear in an area dashboard).

### Finish an action

1. In Notion `actions.db`, set `status` to `done` or `dropped` (`API-patch-page`).
2. Copy the value to `README.md` if the action has one.
3. Delete only temporary files inside the action folder if explicitly confirmed; keep top-level `<name>/` and internal files unchanged by default (`ADR 16` / `vault-schema.md`).
4. Move the folder flatly to `99-archive/<name>/` (reorganize internal files inside `99-archive/<name>/` only if the user explicitly asks).

### Archive the modules of a semester

1. Query Notion `modules.db` (`API-query-data-source`) for the target semester `period` and set `status` to `done` on each target module row (`API-patch-page`).
2. Copy `status: done` to `README.md` of each matching folder in `02-modules/`, and update any `type: module` row in `04-resources/repos.csv` whose `name` matches a `modules.db` row (leave repositories with no Notion row `repos.csv`-owned).
3. Move each finished module folder flatly to `99-archive/<name>/`, keeping its folder name and internal contents unchanged by default (reorganize inside `99-archive/<name>/` only if the user explicitly asks).
4. Run the read-only `module names` check below.

### Add a semester

1. In Notion `groups.db`, query existing `period` rows (`API-query-data-source`). If the academic year has no row, add `ayYYYY` with `kind = period` and `area = academic` (`API-post-page`).
2. Add `ayYYYY-semNN` with `kind = period`, `parent` = the academic year row, and `area = academic`.
3. Reference the new `ayYYYY-semNN` value in `period` of Notion `modules.db`, vault `README.md`, and `04-resources/repos.csv`, and in `groups` of Notion `actions.db` or `resources.db` when not inherited from a module (`period-effective` is read-only).

### Add a repository without a note

1. Check Notion `modules.db` (`API-query-data-source`) if `type: module`: if a matching Notion row exists, ensure Notion metadata is authoritative; otherwise `04-resources/repos.csv` owns all fields (`ADR 13`).
2. Open `04-resources/repos.csv` and append one `;`-delimited row with exact `8` columns `name;url;status;type;area;module;period;scope` as defined in `vault-docs/vault-schema.md`.

### Check the vault (read-only)

Run only the checks the user names. Report findings; change nothing (`0` scripts created).

- **frontmatter**: required keys (`name`, `status`, `type`, `area`), present keys in exact `7`-key order (`name`, `status`, `type`, `area`, `period`, `scope`, `module`), lowercase keys/values, and allowed enum sets per `type`.
- **folders**: PARA folder names and newly created/renamed/moved targets per `.agents/rules/file-folder-organization.rule.md` (leave tolerated legacy names and `99-archive/<item>/` internals untouched; report legacy deviations as info only when asked).
- **module names**: compare `modules.db` (`API-query-data-source`) against `02-modules/` + `99-archive/` (`type: module`) and `type: module` rows in `04-resources/repos.csv`. Only the same module written differently across sides is an error; an item on one side only is normal ([ADR 09](../../../vault-docs/decisions/09-one_sided_items_allowed.md)).

## Output Contract

State, in order: the Notion step done or handed to the user (with page/data-source IDs), each vault path or `repos.csv` row created/updated/moved, and the dashboard the user should open. For a check, list each finding as `path: problem`, or state that `0` errors were found.

## Anti-Examples

| Avoid | Prefer | Why |
| --- | --- | --- |
| Writing `status` in `README.md` or `repos.csv` before Notion | Update Notion `modules.db`/`actions.db`/`resources.db` first, then copy | Notion owns `status` for Notion-tracked items (`ADR 14`) |
| Re-using `ADR 09` to skip Notion when MCP errors | Halt Vault status write and hand off Notion step | `ADR 09` allows historical one-sided items, not bypassing `ADR 14` |
| Matching a resource to Notion by `name` | Leave resources unmatched by `name` | Resource names repeat across modules (`ADR 09`) |
| Auto-restructuring files inside `99-archive/<item>/` | Keep folder name and internal contents unchanged unless asked | Preserves links and user control (`vault-schema.md`) |
| Saying the dashboard lists the item | Tell the user which dashboard to open | Dataview renders only inside Obsidian |
| Creating a check script in Drive | Run the read-only check inline | `ADR 10` |

## Common Issues

- A module appears in no dashboard table: its `README.md` lacks `scope` or `period`, or `area` is not a wikilink to an area dashboard.
- Notion and `README.md` (or matching `repos.csv` row) disagree on `status`: Notion is authoritative; copy Notion's value after confirming.

## References

- `vault-docs/vault-schema.md`: read before writing any frontmatter or `repos.csv` row.
- `vault-docs/notion-structure.md`: read before setting any Notion property or relation.
- `.agents/rules/file-folder-organization.rule.md` & `vault-docs/naming-rules.md`: read before naming, moving, or auditing folders/files.
