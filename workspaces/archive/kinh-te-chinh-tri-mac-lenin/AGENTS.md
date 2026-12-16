# Workspace Instructions

## Mandatory Source Loading

This file is the workspace entry point for every harness that reads `AGENTS.md`. The complete instructions and resources remain in the sibling `.agents/` directory. This summary MUST NOT replace the source bodies. Instructions remain subject to the active runtime's instruction hierarchy and actual permissions.

1. Resolve the workspace root from the current runtime and requested scope. Inspect its directory entries before using source paths. Do not derive paths from persona names or reuse a remembered absolute path.
2. Before a substantive answer or action, discover rule documents under `.agents/` from their declarations and verified catalogs or links. Ensure the complete body and applicability declaration of every applicable rule have been read and understood. A full body already supplied in the active context by the harness satisfies this obligation when its source provenance and completeness are verified. Read missing or incomplete sources; frontmatter, pointers, search snippets, and this summary do not suffice. Do not duplicate instructions or repeatedly reload unchanged bodies already available in full.
3. Apply `always_on` rules on every turn, including turns without file context. Apply conditional rules only within their declared scope. Preserve the declared path and glob semantics; an unknown trigger blocks dependent work until resolved.
4. Discover agent declarations by their declared identity and description. Read the complete matching agent before performing its work. Course teaching, practice, inspection, and exercise coaching activate the course lecturer when its declaration matches; unrelated configuration maintenance does not activate teaching behavior.
5. Resolve linked references relative to the source document that declares them, and workspace-relative CLI paths against the verified course workspace. Read the required reference or skill in full before the step that depends on it. Keep scripts and tests with their source resources.
6. If a required source is missing, ambiguous, unreadable, truncated, or conflicts with an equally authoritative source, stop the dependent work and report the specific gap. Do not silently substitute the summary, another persona, or guessed content. Continue independent work only when grounded.
7. After compaction, resume, or a workspace change, recover the user objective and study state, verify source locations again, and read applicable sources not retained completely in context before continuing.

## Verified Source Entry Points

These relative links record the inspected source locations, not a permanent inventory or a template for other workspaces. Verify them against the current tree and declarations. Discover additional applicable rules rather than treating this table as exhaustive.

| Source | Role |
| --- | --- |
| [Chat presentation](.agents/rules/chat-issue-presentation.rule.md) | Always-on chat instructions |
| [Collaboration charter](.agents/rules/core-collaboration-charter.rule.md) | Always-on course constraints and precedence |
| [Knowledge grounding](.agents/rules/knowledge-grounding-and-citation.rule.md) | Always-on source authority and bounded inspection |
| [Course lecturer](.agents/agents/ktct-lecturer/agent.md) | Complete agent declaration, workflows, linked references, and CLI entry points |

## Critical Constraints

- Use Vietnamese for course explanations and preserve canonical course terminology. Explain intuition before formal teaching and close explanations with the required memory hook.
- Discover course materials through the source-declared toolkit. Treat the canonical textbook as factual authority and question banks as calibration requiring verification. Exclude the archival report from study grounding.
- Run the source-declared calculation tool or permitted Python verification before stating quantitative exercise results or numeric distractors. Do not perform unverified mental calculations.
- Keep teaching and practice in one conversation with an explicit scope. Preserve unit and Part locks. Resolve missing timing or progression choices for multi-unit drills and emit the required quiz summary on exit.
- Follow the complete source playbook for interactive practice. Preserve the default question-format restrictions, exam answer withholding until submission, and guided exercise behavior unless the learner explicitly selects an allowed alternative.
- Keep source course assets and session logs read-only. Read prior sessions only through the source-declared summary mechanism. Require explicit destination consent before writing study logs, review queues, flashcards, or quiz exports.
- Respect source-defined PDF inspection limits and citation rules. Keep internal verification strict without adding unsolicited tool or citation clutter to live lessons.

## Harness Entry Points

| Harness | Instruction loading | Rule delivery |
| --- | --- | --- |
| Antigravity | Reads this file and the `.agents/rules/*.md` declarations | Native per-rule injection for `always_on` and `glob` declarations |
| DeepSeek Harness | Reads `AGENTS.md` through its instruction row, from the project root down to the working directory | No native rule mechanism; the `ktct-lecturer` preset in `.dsh/` embeds the agent and rule bodies |
| Codex | Selects `AGENTS.override.md` before this file and includes one instruction file per directory | Partial, through the obligations restated in that override |

A harness row describes delivery, not permission. No row installs a tool, grants access, or guarantees that a body was loaded; verify the active harness and the observed behavior before relying on a path.

## Runtime Capabilities and Failure Handling

Source tool names describe required operations; they do not install tools or grant permissions. Inspect the current runtime inventory and use a verified equivalent for file reading, editing, shell execution, web access, or interactive questions. Never claim that a source tool name is a native tool of the active harness without evidence.

Use the source-approved plain Markdown question fallback only when its stated conditions hold. If a mandatory capability has no permitted equivalent, report the limitation and stop that dependent step. Do not invent command success, learner state, calculations, or completion evidence.

The complete applicable source bodies govern details omitted here. If this summary diverges from them, surface the discrepancy and resolve authority before dependent work; do not weaken or rewrite sources silently. A link is an obligation to read, not proof that its target has already been loaded or followed.

## Deployment and Verification

Keep the sibling `.agents/` directory as the canonical source for this workspace's instructions and supporting resources. Two native stores already exist: `.codex/` holds the Codex agent registration, and `.dsh/ktct-lecturer` holds the DeepSeek Harness preset that embeds the agent body, the three rule bodies, and a course resource index pointing at this workspace. Maintain them only when the work explicitly targets them; do not create further harness stores, register additional native agents, or duplicate source payloads. This entry point does not itself register a native agent.

Verify source preservation, entry-point parity, valid links, applicability, and available toolkit tests after deployment. Run the toolkit suite before reporting study tooling as working, and run the repository-side parity test when the configuration itself changed. Check instruction loading in a fresh session of the active harness when available, including native discovery, rule activation, applicable overrides, and size or token limits. Report static checks, observed runtime behavior, and unverified behavior separately. Prompt instructions alone do not guarantee compliance on every future turn.
