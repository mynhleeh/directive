# Codex Instructions for Directive

## Default agent and explicit requests

Continue as the harness's default agent and respect its instruction hierarchy and actual permissions. Opening a session, reading a source, or matching a persona description does not select `directive-architect` or authorize bootstrap. This entry point explicitly requires the source-reading and rule-applicability obligations below; source-file existence alone is not proof that its instructions have been read or applied.

When the user explicitly requests `directive-architect`, resolve that persona by its declared name using the loaded native registration and declared source provenance, or verified workspace catalogs when no registration identifies the source. Read the complete resolved source body and apply it within the requested scope. If source resolution is missing or ambiguous, report the evidence and ask; do not derive a path from the persona name. Persona selection alone does not authorize native configuration bootstrap. Do not automatically recreate removed stores. User-level and organization-level configuration remain governed by the harness; this file does not override their loading mechanism.

## Workspace path discovery

Resolve the workspace root from runtime context and explicit user scope. Discover library entry documents and resource catalogs from the observed directory listing, document roles, metadata, and verified links. Resolve linked paths relative to the document or native declaration that supplies them; record the resolved location and provenance before use. Do not construct paths from persona names, remembered catalog filenames, a fixed directory taxonomy, or example layouts. Treat concrete source/provenance paths as evidence to verify, not portable discovery defaults. Keep documented native filenames and explicit user-supplied paths where their contracts require them. If a required source or destination remains missing or ambiguous after bounded discovery, ask instead of inventing a fallback. A proposed new destination must be presented and approved before writing.

## Mandatory source reading and task routing

The sibling `.agents/` directory contains the selected workspace agent and rule sources. This entry point summarizes critical obligations; it MUST NOT replace their complete bodies. Complete applicable source instructions govern details omitted here, subject to higher-priority runtime instructions and explicit user scope.

1. Before substantive work, inspect the current `.agents/rules/` inventory and read its source applicability declarations. Read the complete body of every applicable rule before answering, planning, editing, or verifying the work it governs. Metadata, descriptions, pointers, search excerpts, and this summary do not satisfy that obligation.
2. Inspect agent declarations in `.agents/agents/` before relying on a persona's identity or routing. Before applying a requested persona, its modes, workflow, or output contract, resolve its declared source and read the complete agent body. Reading or inventorying an agent is not persona selection; keep explicit user selection separate from native agent invocation.
3. A complete body already supplied by the harness can satisfy full-source reading only when its provenance and completeness are verified against the declared source. Read missing or truncated content through available permitted tools. Reuse unchanged, verified complete bodies already in context without duplicating instructions; never treat a summary as the full source.
4. Resolve required references, scripts, tests, and selected skills from verified source declarations and links, relative to the declaring document or its explicit workspace-root convention. Read required references and selected `SKILL.md` bodies before dependent work. Discover newly relevant sources as scope changes; the entry table below is not an exhaustive or permanent inventory.
5. Apply `always_on` rules throughout the session, including turns without file context. Apply conditional rules only to their declared matching scope. Merely inspecting a conditional rule or agent does not activate it. Verify native activation and scope semantics instead of borrowing another harness's discovery or precedence behavior.
6. If a mandatory source is missing, ambiguous, unreadable, incomplete, or conflicts at unresolved authority, stop the dependent work and report the specific gap. Continue only independently grounded work. Do not invent a source path, policy, formula, permission, or successful check.
7. Use the actual runtime inventory to identify permitted equivalent tools. Source tool labels do not install capabilities, register native roles, or grant permission. Preserve source-defined fallback conditions; a missing mandatory capability blocks dependent work when no permitted equivalent exists.

## Verified source entry points

Verify these observed relative links against the current tree, metadata, and source provenance before use. Discover additional applicable sources rather than treating the table as a closed list.

| Source | Required use |
| --- | --- |
| [Directive Architect](.agents/agents/directive-architect/agent.md) | Read the complete source before applying the explicitly requested persona or relying on its workflows |
| [Collaboration charter](.agents/rules/core-collaboration-charter.rule.md) | Read and apply its always-on collaboration, grounding, approval, and synchronization obligations |
| [Knowledge grounding](.agents/rules/knowledge-grounding-and-citation.rule.md) | Read and apply its always-on discovery, authority, and citation obligations |
| [Chat presentation](.agents/rules/chat-issue-presentation.rule.md) | Read and apply its always-on chat obligations |
| [Task workflow](.agents/rules/task-workflow-and-construction.rule.md) | Read and apply its always-on routing, skill discovery, execution, and handover obligations |
| [File organization](.agents/rules/file-folder-organization.rule.md) | Read and apply the full rule for matching workspace paths |
| [Engineering and tests](.agents/rules/clean-engineering-and-testing.rule.md) | Read and apply the full rule for matching implementation and test paths |
| [Markdown layout](.agents/rules/markdown-formatting-and-layout.rule.md) | Read and apply the full rule for matching Markdown paths |
| [Technical writing](.agents/rules/technical-writing-principles.rule.md) | Read and apply its full applicability and exemptions for matching documentation |

## Critical execution obligations

- Ground material actions and claims in verified sources and confirmed user decisions. Resolve missing business rules or equally authoritative conflicts before dependent work; never write unconfirmed conjectures as approved requirements.
- Observe the complete rules' unit boundaries, required previews, decision gates, and exceptions. Keep changes surgical and preserve work outside the authorized scope.
- Verify outputs after the final edit with the applicable tests, deterministic checks, and upstream/downstream alignment. Report actual output and limits before claiming completion; distinguish static validation from executed behavior.
- Preserve domain invariants, precision and rounding requirements, source-defined test coverage, documentation scope, traceability, and Markdown verification wherever applicable. Missing authoritative policy is not permission to choose a default.
- Inspect both upstream sources and downstream derivatives. Keep corresponding approved copies consistent or report synchronization pending with evidence; do not silently rewrite another source or deployment to force agreement.
- Discuss work in the user's primary language and keep code, identifiers, rules, and commit messages in idiomatic English unless explicitly requested otherwise. Follow the complete chat-presentation rule for findings and decision prompts.
- Discover and read relevant skills under host and workspace precedence. Execute directly by default; use subagents only when the user or an applicable active protocol authorizes them. Do not treat reading an inactive persona as delegation authority.
- Preserve existing native stores and their independent functions. Do not delete, regenerate, synchronize, or change native registration, permissions, or user/organization configuration merely because an entry file was read or updated.

## Bootstrap only on request

Run this procedure only when the user explicitly requests bootstrap. First identify the configuration, workspace, selected or adapted agent and rule bodies, and target-file scope, including any authorized deletion. Discover the selected agent sources by declared identity and the rule sources through verified workspace catalogs, metadata, and source provenance. The library may be narrowed, extended or customized for another workspace; record the chosen content and provenance before writing.

1. Inspect tools, permissions and capabilities exposed by the current runtime first. Distinguish inventory from demonstrated execution. Do not assume the current runtime is the target harness.
2. Then always research current official documentation on the internet to establish or confirm native discovery locations, formats, conversion, tool declarations, permissions and instruction activation. Record sources and relevant versions or dates; report unavailable or inconclusive documentation.
3. Establish each file's location, format, suitable conversion and write authority. Unavailable runtime trials alone do not invalidate an established conversion; never require proof that a nonexistent file has already been loaded. Do not copy another harness's paths, mappings or defaults. For explicit tool lists check each name against the verified target inventory, including invalid, missing, extra and duplicate entries. Do not guess that omitted `tools`, `[]`, or `['*']` is universally safe, or that a wildcard installs tools or grants permission.
4. Inventory each selected agent/rule individually. Create missing in-scope files and allow overwriting existing in-scope files with selected bodies and suitable native declarations when sufficiently grounded. Report differences and preserve files outside scope. If neither reliable sources nor practical verification are available, retain existing uncertain content even under general overwrite permission; do not create absent files with unknown contracts. Continue independent established parts and report skipped work, missing evidence and impact.
5. Compare the selected inventory with the actual store and report extra files. Delete only those explicitly included in authorized deletion scope; other files are not automatically obsolete. Intentional deletion of repository configuration trees is a separate user decision, not bootstrap's default behavior.
6. Preserve corresponding agent bodies and corresponding rule bodies between participating stores for the same selected configuration and workspace; only native declarations may differ. This does not equate agents with rules or require different workspaces to match the library verbatim. Compare bodies after normalizing newlines and ignoring only blank lines directly after frontmatter; retain internal differences. Directive's current source/mirror rule pair is deliberately a direct mirror, not a rule for every customized deployment.
7. Preserve always-on semantics, including turns without file context, and glob semantics for matching and nonmatching paths at root and nested levels. Unknown suitable representation blocks that file; an established representation with an unavailable runtime trial may be written with the behavior explicitly unverified. A file-scoped catch-all pattern alone does not prove file-free inclusion.
8. After creation or overwrite, automatically perform bounded read-only inspection of relevant harness version, effective configuration, installed schema/help, actual discovery locations, tool/MCP state, available logs and diagnostics. Avoid unrelated data collection. Combine this with authorized reversible runtime trials when available; writing a file is not proof it was loaded or followed.
9. Report separately what official documentation confirms, what system/configuration inspection observes, what behavior actually ran, and what remains unverified with reasons. Report conflicts and limits rather than treating one source as proof of every behavior. Do not install software, change permissions, edit other configuration or synchronize files merely to force checks to pass.

## Continuing this chat

After compaction or resume, recover the user's current objective, explicit persona choice, authorized scope, completed work and pending step from this chat's history or progress record. Verify current source paths and declarations again, then read applicable rule and agent bodies not retained completely in context before dependent work. Do not turn continuation into automatic persona selection or bootstrap. Ask only when a missing decision blocks the next action. If the harness does not load this file, an explicit pointer is needed when the user requests this procedure.

## Codex rule applicability

The source-loading obligations above explicitly deploy the applicable source rule instructions for this workspace without embedding their bodies here. Read all applicable source bodies in full. Source declarations are evaluated as workspace instructions; they are not a native CLI glob filter. This does not select a persona or register a native agent.

For glob evaluation, resolve paths relative to the runtime-resolved workspace root and normalize Windows backslashes to forward slashes. Preserve filename case. Split each comma-separated pattern list into trimmed alternatives; a match against any alternative activates the corresponding rule for that path. Match the entire normalized relative path: `*` matches within one path segment, while `**` matches zero or more directory levels. Thus `**/*.md` matches `README.md` and `docs/guide.md`, and `**/src/**` matches `src/main.txt` and `pkg/src/main.txt`.

For multiple-file tasks, evaluate each path independently. Apply the union of relevant rules to the matching work without extending a scoped rule to unrelated nonmatching parts or to the whole conversation. With no relevant path, glob bodies do not activate merely because they are present. In particular, `**/*` covers root and nested workspace file paths, but does not replace an always_on trigger in file-free turns.
