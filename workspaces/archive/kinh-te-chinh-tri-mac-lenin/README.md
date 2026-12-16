---
name: kinh-te-chinh-tri-mac-lenin-workspace-archive
description: "Archived setup for the PTIT Political Economy study workspace."
version: 3.2.0
tags: [workspace, archive, ktct-mac-lenin, ptit, ktct-lecturer, exam-hotspots, harness-entry-points]
---

# Archived Political Economy Study Workspace (`kinh-te-chinh-tri-mac-lenin`)

This archive holds the setup for the PTIT Marxist-Leninist Political Economy course module (`02-modules/kinh-te-chinh-tri-mac-lenin`, period `ay2627-sem01`). It is a historical reference (Tier 6). The live course workspace was not changed or checked during archiving.

## Purpose and scope

This bundle preserves the workspace instructions, agent setup, scripts, tests, and harness entry points. Shared skills are referenced, not copied.

## Configuration

| Resource | Purpose |
| --- | --- |
| `AGENTS.md` | Entry instructions for Antigravity and DeepSeek Harness |
| `AGENTS.override.md` | Separate Codex entry instructions |
| `.agents/` | Agent, rules, references, scripts, and tests |
| `.codex/` | Codex agent registration |
| `.dsh/ktct-lecturer/` | DeepSeek Harness preset for the `ktct-lecturer` agent |

The Copilot configuration was removed. The course lecturer runs only when selected or when a request matches its declared trigger.

### Harness behavior

Each harness loads instructions in its own way. A Markdown link does not load a file automatically, and finding an agent or rule does not activate it.

| Harness | How it loads instructions | Documented limits or notes |
| --- | --- | --- |
| Codex | Uses `AGENTS.override.md` instead of `AGENTS.md` in the same folder and builds instructions from the project root to the working folder | Project instruction limit defaults to 32 KiB; settings may change it. [Instruction guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Antigravity | Loads `AGENTS.md` and applicable `.agents/rules/*.md` files | 24,000 bytes per rule and a 20,000-token total for global and always-on rules. Large rules may be cut or reduced to descriptions and links. [Rules and limits](https://antigravity.google/docs/rules/) |
| DeepSeek Harness | Reads `AGENTS.md` and finds skills under `.agents/skills/` | It has no native rule system. The preset includes the rules. Its instruction limit is 131,072 bytes; the default is 65,536. |

These limits describe documented behavior, not proof that instructions were loaded. Runtime checks must also look for overrides, truncation, and missing content.

### Agent and preset

| Part | What it does | Important detail |
| --- | --- | --- |
| Codex agent | Registers `ktct-lecturer` through `.codex/config.toml` and `.codex/agents/ktct-lecturer.toml` | The agent body matches `.agents/agents/ktct-lecturer/agent.md`. [Codex agent guide](https://learn.chatgpt.com/docs/agent-configuration/subagents) |
| DeepSeek preset | Loads `ktct-lecturer` through `.dsh/ktct-lecturer/cordis.patch.yml` | Embeds the agent, three rules, two playbooks, a toolkit guide, a question check, and a course resource index. |
| Generated instruction text | Builds a 96,063-character prefix for the DeepSeek preset | The preset has no separate agent or rule files. |

The Codex config uses a relative `config_file` path. It sets no model, permission, provider, MCP, or instruction-budget overrides. Registering the agent does not select it for every conversation. The parent runtime supplies tools and permissions. See the [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference).

The preset’s question-format check was added after a study session produced a fill-in-the-blank question, even though the rules required single-select or multi-select questions. The format lock and a four-part check run before each question is sent.

The toolkit guide is generated from help output for 13 commands. It checks the JSON output of read-only commands and records known issues. The generator does not run commands that write files.

To update the preset:

1. Edit the source files in `.agents/`.
2. Regenerate the preset.
3. Do not edit generated text by hand.

The bundle recorded an external live copy and a profile-wide DeepSeek Harness `link:` installation. Repository tests checked read-only parity for selected files. The external profile registration and runtime loading were not checked.

### Course setup

| Part | Role or content |
| --- | --- |
| `ktct-lecturer` | Adapts `academic-mentor` for Political Economy study |
| `LEARN` | Explains course topics |
| `PRACTICE & INSPECT` | Supports question drills and review |
| `GUIDE` | Guides the learner through course tasks |
| Three adapted rules | Cover collaboration, source grounding, and chat presentation |
| Coursebook | 263-page factual source for course content |
| Syllabus map | Lists six chapters; Chapter 6 has 14 units |
| Question banks | Support practice and are checked against the coursebook |
| Review queue | Optional cross-session review record |

The rules also keep course logs read-only, exclude `project.gdoc`, use four question banks checked against the coursebook, and require calculations to use a tool rather than mental arithmetic.

The lecturer supports these study workflows:

- **One-session study and drills:** Uses `mastery-loop v1.4.0`, a pre-send check, and unit and part locks.
- **Question-bank practice:** Searches `mcqs/nqc/*.md`, `465.pdf`, `689.pdf`, and `1-6.pdf`. The toolkit can filter by unit and balance the selection.
- **Review and error drills:** Ranks review hotspots by box bonus, error count, chapter question count, and unit coverage. Cross-session error drills use an optional `review-queue.json`.

The toolkit at `.agents/agents/ktct-lecturer/scripts/ktct_toolkit.py` supports course discovery, status logs, question banks, review hotspots, error drills, search, page checks, calculations, and quiz exports. Its Pytest tests are in `.agents/agents/ktct-lecturer/tests/`.

At runtime, the course folder supplies the coursebook, slides, question banks, chapter logs, and optional review-queue and flashcard files. These files are outside this repository and remain read-only during use.

## Shared skills

Skills stay in the shared catalog. The archive contains no duplicate skill folders.

| Source group | Catalog path | Skills |
| --- | --- | --- |
| `active` | `instructions/skills/active/` | `mastery-loop`, `knowledge-visualizer`, `md2latex-ptit` |
| `anthropics` | `instructions/skills/external/anthropics/` | `pdf`, `xlsx` |
| `deeptutor-eduhub` | `instructions/skills/external/deeptutor-eduhub/` | `doc-drill`, `quiz-generator`, `flashcard-deck`, `deep-flashcard-generator` |
| `scientific-agent-skills` | `instructions/skills/external/scientific-agent-skills/` | `scientific-schematics`, `markdown-mermaid-writing` |

The agent’s skill rules take priority. Conflicting trackers and skills outside the course scope are not used.

### Archive limits

The archive includes the workspace entry files, `.agents/`, `.codex/`, and `.dsh/ktct-lecturer/`. Cache files were excluded. The live course workspace and runtime loading were not checked during archiving.
