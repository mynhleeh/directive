---
name: kinh-te-chinh-tri-mac-lenin-workspace-archive
description: "Historical snapshot of the PTIT Political Economy study workspace configuration with its `.agents/` source tree, three adapted rules, references, scripts and tests, harness entry points, Codex registration, and DeepSeek Harness preset. Shared skills are referenced, not duplicated."
version: 3.2.0
tags: [workspace, archive, ktct-mac-lenin, ptit, ktct-lecturer, exam-hotspots, harness-entry-points]
---

# Archived Political Economy Study Workspace (`kinh-te-chinh-tri-mac-lenin`)

Historical snapshot of the PTIT Marxist-Leninist Political Economy course module (`02-modules/kinh-te-chinh-tri-mac-lenin`, period `ay2627-sem01`). The archived bundle preserves `.agents/` as its source tree, root entry points for Antigravity, DeepSeek Harness, and Codex, the independent `.codex/` registration, and the `.dsh/ktct-lecturer/` preset. The workspace index classifies archived bundles as Tier 6 historical references. The external operational workspace was not changed or revalidated during this harvest.

## Harness Layout

| Component | Purpose | Resolution |
| --- | --- | --- |
| `AGENTS.md` | Antigravity and DeepSeek Harness bridge and critical constraints | Verify native rule injection; read missing or incomplete applicable sources |
| `AGENTS.override.md` | Independent Codex bridge and critical constraints | Replaces the same-directory entry file in native discovery; reads applicable source bodies |
| `.agents/` | Complete agent, rules, references, scripts, and tests | Source-declared relative resource and CLI paths |
| `.codex/` | Independent Codex native agent registration | Declared role config and an exact copy of the canonical agent body; supporting resources stay in `.agents/` |
| `.dsh/ktct-lecturer/` | DeepSeek Harness preset bundle installing the `ktct-lecturer` persona | Embeds the agent body, the three rule bodies, and a live-root resource index; the live copy is the installed one |

The former Copilot tree is removed. The `.codex/` registration is deployed separately from the two entry files. Each entry file contains execution obligations and critical constraints; native discovery is documented below. The lecturer activates only for requests matching its declaration or explicit selection.

## Native Instruction Discovery

File selection and context injection are harness behavior. Explaining those mechanisms inside an entry file does not implement or enable them.

| Harness | Native discovery | Documented limits | Primary source |
| --- | --- | --- | --- |
| Codex | Selects `AGENTS.override.md` before `AGENTS.md` and includes at most one instruction file per directory. Builds the project instruction chain from the project root to the working directory. The override therefore carries the workspace obligations independently; the sibling entry file is not automatically combined with it. | Combined project-document limit defaults to 32 KiB; the effective configuration may differ. | [Instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Antigravity | Discovers `AGENTS.md` and valid `.agents/rules/*.md` declarations independently and combines applicable rules. `AGENTS.override.md` is not a documented native rule entry point; its existence alone does not require importing it. | 24,000 bytes per rule file and a 20,000-token aggregate budget for global and always-on rules. Oversized files can be truncated; budget pressure can demote bodies to descriptions and pointers. | [Rules and limits](https://antigravity.google/docs/rules/) |
| DeepSeek Harness | Reads `AGENTS.md` through its instruction row, from the project root down to the working directory, and exposes skills discovered under `.agents/skills/`. No native rule mechanism exists, so rule delivery depends on the entry file and on the `ktct-lecturer` preset that embeds the rule bodies. | The preset row sets a 131,072-byte instruction-chain limit; the default is 65,536. Adapter loading is a harness behavior, not a source guarantee. | Installed `@deepseek-ai/dsh` `0.2.2-rc.5` package source |

Native discovery and workspace source precedence are separate. Source precedence operates within the active runtime hierarchy. Ordinary Markdown links do not establish automatic inclusion, and source frontmatter is not a native Codex activation filter. Inspecting a conditional rule or discovering a persona does not itself activate it.

The entry files retain the obligation to use verified complete source bodies already in context, read missing or incomplete bodies before dependent work, and stop when a mandatory source cannot be resolved. Runtime verification must distinguish documented behavior from observed loading, including applicable overrides, effective limits, and possible truncation or pointer-only context.

## Native Agent Registration

[The project config](.codex/config.toml) registers the role through a relative `config_file` path. [The native agent declaration](.codex/agents/ktct-lecturer.toml) carries the source-declared `name`, `description`, and unchanged Markdown body as `developer_instructions`. The canonical source remains [the agent in `.agents/`](.agents/agents/ktct-lecturer/agent.md); metadata fields without a native counterpart remain in that source.

Relative reference links are interpreted from the canonical source document after the entry file's mandatory source-loading step. Script paths keep their source-declared workspace-root convention. References, scripts, tests, and shared skills are not duplicated into `.codex/`.

Native registration and primary-session source loading provide distinct invocation paths. Registering a role does not automatically select it for every conversation or change the source trigger conditions. Permissions and tools come from the parent runtime; source tool labels are not copied into an unsupported native `tools` field, and missing mandatory capabilities must be reported before dependent work.

The config sets no model, permission, provider, MCP, or instruction-budget overrides. Directive's larger project-document budget is not needed for these entry files. The registration shape follows the [official Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference) and [custom agent schema](https://learn.chatgpt.com/docs/agent-configuration/subagents).

## DeepSeek Harness Preset

[The bundle](.dsh/ktct-lecturer/cordis.patch.yml) declares the preset `ktct-lecturer`. DeepSeek Harness has no per-file agent declaration and no rule mechanism, so its persona row carries prose only. The generator composes a 96,063-character prefix from the workspace sources, in this order: a format lock, the agent body, the three rule bodies, both reference playbooks, a generated toolkit contract, a pre-send gate, and a course resource index naming the live workspace root. Frontmatter is stripped from every embedded body. The rows after the persona copy the union of the shipped standard and Creator presets, minus the PTC executor.

The format lock and the pre-send gate are the two blocks that answer a real failure: a study session ignored the `Single-select MCQ` / `Multi-select MCQ` lock and issued a fill-in-blank question at turn 19, even though the rule was present in the prefix. The lock puts the rule first, and the gate turns it into four checks executed immediately before every `ask_user_question` call.

The toolkit contract is generated, not written: the generator captures `--help` for all 13 subcommands, probes the JSON shape of the read-only ones, and records the known traps. It never runs a command that writes files. The two reference playbooks are embedded in full so the practice rules survive without a file read, while the toolkit, tests, and course assets stay in place and are reached by relative path from the live root.

At the time of capture, the active bundle documented an external operational copy and a profile-wide `link:` installation of the DeepSeek Harness preset. Repository tests performed read-only parity checks for the root entry file, DeepSeek preset files, and toolkit source against the external workspace. Live profile registration and runtime loading were not checked.

The embedded bodies are generated output. Source edits happen in `.agents/` and the patch is regenerated, because a hand edit would silently drift from the files Antigravity and Codex still read.

## Context & System Coupling

- **Core Persona (`.agents/agents/ktct-lecturer/`):** Specializes `academic-mentor`'s symmetric 3-mode structure (`LEARN`, `PRACTICE & INSPECT`, `GUIDE` with forced-`GUIDED` default) for 2021 Bo GD&DT Political Economy theory, Chapter 2â€“3 quantitative economics, **One-Session Study & Drill** (`mastery-loop v1.4.0` with `Pre-Send Tool Gate`, `Full Scope`/`Single-Unit Lock`/`Part Lock`, Timing Ã— Progression routing, and `## Tá»•ng káº¿t phiÃªn quiz` closures), **Multi-Bank Calibration** (`mcqs/nqc/*.md`, `465.pdf`, `689.pdf`, `1-6.pdf` via `--unit` + `--balanced`), **Continuous-Weight `Review Mode`** (`hotspots` ranked by box bonus, error count, chapter MCQ density, and unit coverage), and **Cross-Session `Error-Drill Mode`** (`error-bank` + opt-in `review-queue.json` graduating at `box == 3`, `streak >= 3`, `>= 2` distinct sessions).
- **Adapted Rules (`.agents/rules/`):** Inherits and adapts `core-collaboration-charter`, `knowledge-grounding-and-citation`, and `chat-issue-presentation` around `coursebook/coursebook.pdf` (263p, 1:1 parity) supremacy, canonical 6-chapter `syllabus-map.md` (Ch. `6` = `14` units), read-only `side-summary` and `error-bank` ingestion, `project.gdoc` exclusion, auto-accessible `4`-bank `mcqs/` calibration (`coursebook`-verified), opt-in `review-queue.json`, and `Zero Mental Math` in teaching and drills alike.
- **Deterministic Tooling (`.agents/agents/ktct-lecturer/scripts/`):** Provides `ktct_toolkit.py` (`discover`, `log-status`, `side-summary`, `mcq-bank`, `nqc-bank`, `hotspots`, `error-bank`, `review-queue {init,due,record}`, `search`, `pages`, `render-pages`, `econ-calc`, `export-quiz`) with paired `pytest` suites in `.agents/agents/ktct-lecturer/tests/`. The standalone PyMuPDF checks are `test_ktct_discovery.py` and `test_ktct_mcq_bank.py` in that directory.
- **External Course Assets (Read-Only at Runtime):** `coursebook/coursebook.pdf`, `coursebook/coursebook.md`, `coursebook/imgs/`, `mcqs/nqc/*.md`, `mcqs/465.pdf`, `mcqs/689.pdf`, `mcqs/1-6.pdf`, canonical `knowledge-logs/chapter<X>.md` logs, opt-in `knowledge-logs/review-queue.json`, and opt-in `docs/study-queue.tsv` flashcard exports live in the course folder outside `directive/`.

## Used Skills

Skill packages stay in the shared catalog and are resolved dynamically under the `ktct-lecturer` agent's host precedence. These catalog matches are references only; no skill directories are duplicated in this archive.

| Source Group | Catalog Path | Skills Referenced |
| --- | --- | --- |
| `active` | `instructions/skills/active/` | `mastery-loop`, `knowledge-visualizer`, `md2latex-ptit` |
| `anthropics` | `instructions/skills/external/anthropics/` | `pdf`, `xlsx` |
| `deeptutor-eduhub` | `instructions/skills/external/deeptutor-eduhub/` | `doc-drill`, `quiz-generator`, `flashcard-deck`, `deep-flashcard-generator` |
| `scientific-agent-skills` | `instructions/skills/external/scientific-agent-skills/` | `scientific-schematics`, `markdown-mermaid-writing` |

Conflicting external trackers and off-domain skills are suppressed by the agent's own skill-orchestration rules.

## Snapshot Contents and Limits

The archived snapshot retains the workspace entry files, `.agents/` source tree, `.codex/` registration, and `.dsh/ktct-lecturer/` preset observed in the library bundle. Cache directories were excluded. No comparison against the external operational workspace or runtime loading check was performed as part of this archival snapshot.
