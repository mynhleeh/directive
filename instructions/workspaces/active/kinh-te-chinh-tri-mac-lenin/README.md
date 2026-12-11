---
name: kinh-te-chinh-tri-mac-lenin-workspace
description: "Active PTIT Political Economy (Kinh te chinh tri Mac - Lenin) study workspace bundle mirroring the live source tree: `.agents/` (ktct-lecturer agent v2.9.0, one continuous session with an explicit User Scope, mastery-loop v1.4.0 Timing × Progression routing, 6-chapter local P<part>-K<n> syllabus map, continuous-weight hotspots ordering, multi-bank mcq-bank, error-bank and opt-in Leitner review-queue, side-summary, econ-calc, and 3 adapted rules) with root `AGENTS.md` and `AGENTS.override.md` entry points for Antigravity and Codex plus independent `.codex/` native agent registration; the Copilot configuration is retired."
version: 3.0.0
tags: [workspace, ktct-mac-lenin, ptit, ktct-lecturer, exam-hotspots, harness-entry-points, active]
---

# Political Economy Study Workspace (`kinh-te-chinh-tri-mac-lenin`)

Git-tracked mirror of the PTIT Marxist-Leninist Political Economy course module (`02-modules/kinh-te-chinh-tri-mac-lenin`, period `ay2627-sem01`). The live workspace and this bundle each retain `.agents/` as the source tree and synchronized root entry points: `AGENTS.md` for Antigravity and `AGENTS.override.md` for Codex. Each location also has the same independent `.codex/` native agent registration. Shared skill packages remain on the host and are not copied into this bundle.

## Harness Layout

| Component | Purpose | Resolution |
| --- | --- | --- |
| `AGENTS.md` | Antigravity bridge and critical constraints | Verify native rule injection; read missing or incomplete applicable sources |
| `AGENTS.override.md` | Independent Codex bridge and critical constraints | Replaces the same-directory entry file in native discovery; reads applicable source bodies |
| `.agents/` | Complete agent, rules, references, scripts, and tests | Source-declared relative resource and CLI paths |
| `.codex/` | Independent Codex native agent registration | Declared role config and an exact copy of the canonical agent body; supporting resources stay in `.agents/` |

The former Copilot tree is removed. The `.codex/` registration is deployed separately from the two entry files. Each entry file contains execution obligations and critical constraints; native discovery is documented below. The lecturer activates only for requests matching its declaration or explicit selection.

## Native Instruction Discovery

File selection and context injection are harness behavior. Explaining those mechanisms inside an entry file does not implement or enable them.

| Harness | Native discovery | Documented limits | Primary source |
| --- | --- | --- | --- |
| Codex | Selects `AGENTS.override.md` before `AGENTS.md` and includes at most one instruction file per directory. Builds the project instruction chain from the project root to the working directory. The override therefore carries the workspace obligations independently; the sibling entry file is not automatically combined with it. | Combined project-document limit defaults to 32 KiB; the effective configuration may differ. | [Instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Antigravity | Discovers `AGENTS.md` and valid `.agents/rules/*.md` declarations independently and combines applicable rules. `AGENTS.override.md` is not a documented native rule entry point; its existence alone does not require importing it. | 24,000 bytes per rule file and a 20,000-token aggregate budget for global and always-on rules. Oversized files can be truncated; budget pressure can demote bodies to descriptions and pointers. | [Rules and limits](https://antigravity.google/docs/rules/) |

Native discovery and workspace source precedence are separate. Source precedence operates within the active runtime hierarchy. Ordinary Markdown links do not establish automatic inclusion, and source frontmatter is not a native Codex activation filter. Inspecting a conditional rule or discovering a persona does not itself activate it.

The entry files retain the obligation to use verified complete source bodies already in context, read missing or incomplete bodies before dependent work, and stop when a mandatory source cannot be resolved. Runtime verification must distinguish documented behavior from observed loading, including applicable overrides, effective limits, and possible truncation or pointer-only context.

## Native Agent Registration

[The project config](.codex/config.toml) registers the role through a relative `config_file` path. [The native agent declaration](.codex/agents/ktct-lecturer.toml) carries the source-declared `name`, `description`, and unchanged Markdown body as `developer_instructions`. The canonical source remains [the agent in `.agents/`](.agents/agents/ktct-lecturer/agent.md); metadata fields without a native counterpart remain in that source.

Relative reference links are interpreted from the canonical source document after the entry file's mandatory source-loading step. Script paths keep their source-declared workspace-root convention. References, scripts, tests, and shared skills are not duplicated into `.codex/`.

Native registration and primary-session source loading provide distinct invocation paths. Registering a role does not automatically select it for every conversation or change the source trigger conditions. Permissions and tools come from the parent runtime; source tool labels are not copied into an unsupported native `tools` field, and missing mandatory capabilities must be reported before dependent work.

The config sets no model, permission, provider, MCP, or instruction-budget overrides. Directive's larger project-document budget is not needed for these entry files. The registration shape follows the [official Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference) and [custom agent schema](https://learn.chatgpt.com/docs/agent-configuration/subagents).

## Context & System Coupling

- **Core Persona (`.agents/agents/ktct-lecturer/`):** Specializes `academic-mentor`'s symmetric 3-mode structure (`LEARN`, `PRACTICE & INSPECT`, `GUIDE` with forced-`GUIDED` default) for 2021 Bo GD&DT Political Economy theory, Chapter 2–3 quantitative economics, **One-Session Study & Drill** (`mastery-loop v1.4.0` with `Pre-Send Tool Gate`, `Full Scope`/`Single-Unit Lock`/`Part Lock`, Timing × Progression routing, and `## Tổng kết phiên quiz` closures), **Multi-Bank Calibration** (`mcqs/nqc/*.md`, `465.pdf`, `689.pdf`, `1-6.pdf` via `--unit` + `--balanced`), **Continuous-Weight `Review Mode`** (`hotspots` ranked by box bonus, error count, chapter MCQ density, and unit coverage), and **Cross-Session `Error-Drill Mode`** (`error-bank` + opt-in `review-queue.json` graduating at `box == 3`, `streak >= 3`, `>= 2` distinct sessions).
- **Adapted Rules (`.agents/rules/`):** Inherits and adapts `core-collaboration-charter`, `knowledge-grounding-and-citation`, and `chat-issue-presentation` around `coursebook/coursebook.pdf` (263p, 1:1 parity) supremacy, canonical 6-chapter `syllabus-map.md` (Ch. `6` = `14` units), read-only `side-summary` and `error-bank` ingestion, `project.gdoc` exclusion, auto-accessible `4`-bank `mcqs/` calibration (`coursebook`-verified), opt-in `review-queue.json`, and `Zero Mental Math` in teaching and drills alike.
- **Deterministic Tooling (`.agents/agents/ktct-lecturer/scripts/`):** Provides `ktct_toolkit.py` (`discover`, `log-status`, `side-summary`, `mcq-bank`, `nqc-bank`, `hotspots`, `error-bank`, `review-queue {init,due,record}`, `search`, `pages`, `render-pages`, `econ-calc`, `export-quiz`) with paired `pytest` suites in `.agents/agents/ktct-lecturer/tests/`. The standalone PyMuPDF checks are `test_ktct_discovery.py` and `test_ktct_mcq_bank.py` in that directory.
- **External Course Assets (Read-Only at Runtime):** `coursebook/coursebook.pdf`, `coursebook/coursebook.md`, `coursebook/imgs/`, `mcqs/nqc/*.md`, `mcqs/465.pdf`, `mcqs/689.pdf`, `mcqs/1-6.pdf`, canonical `knowledge-logs/chapter<X>.md` logs, opt-in `knowledge-logs/review-queue.json`, and opt-in `docs/study-queue.tsv` flashcard exports live in the course folder outside `directive/`.

## Used Skills

Skill packages stay in the shared catalog and are resolved dynamically under the `ktct-lecturer` agent's host precedence. Families used here:

| Skill Family | Catalog Path | Role in This Workspace |
| --- | --- | --- |
| Workspace pedagogy family | `instructions/skills/active/` | Interactive teaching, visual explanation, and LaTeX export |
| Document family | `instructions/skills/external/anthropics/` | PDF and spreadsheet reading and generation |
| Practice family | `instructions/skills/external/deeptutor-eduhub/` | Flashcard decks and drill generation |
| Diagram family | `instructions/skills/external/scientific-agent-skills/` | Diagrams and Mermaid-style visuals |

Conflicting external trackers and off-domain skills are suppressed by the agent's own skill-orchestration rules.

## Sync and Drift

Compare the 31 non-cache agent and rule files byte for byte with the live `.agents/` counterpart and compare each root entry file with its same-named live counterpart. Verify shared loading obligations and critical constraints across the two entry types while allowing harness labels and harness-specific verification instructions to differ. Compare the `.codex/` files with their same-named live counterparts, parse both TOML layers, and compare the native instruction body to the canonical source after newline normalization and ignoring only blank lines immediately after frontmatter. Preserve the live skill installation and the source bodies with their existing relative paths. Validate links, run the existing toolkit tests, and report runtime loading separately from static checks.
