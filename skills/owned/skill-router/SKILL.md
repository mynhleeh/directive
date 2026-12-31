---
name: skill-router
domain: workflow
version: 1.1.0
tags: [workflow, routing, skill-selection, discovery]
description: "Use when selecting the minimal matching skills for a user prompt from the skills actually available in the active workspace. Scans live skill listings, catalogs, and directories dynamically, ranks candidates by intent, sub-phase, and exclusions, resolves conflicts against active workspace rules, loads 0–3 core skills per sub-phase, and announces routing only on gaps, conflicts, or explicit request. Do not use to replace active workspace rules or execute work before reading selected skills."
---

# Skill Router

Dynamically analyzes all skills actually available in the active workspace, selects the smallest compatible set matching the user's goal and current sub-phase, suppresses conflicting upstream directives against active workspace rules, loads selected skills, and surfaces a routing line only when there is a gap, conflict, or explicit request.

## 1. Workflow

### Step 1: Discover the Live Skill Pool

1. Inspect every skill source visible in the current environment: the active skill listing, workspace skill catalogs or indexes (when present), and local skill directories.
2. Read names, domains, tags, and trigger descriptions only during discovery. Avoid loading full bodies of unrelated skills.
3. Never rely on remembered, assumed, or hardcoded skill lists. When a catalog lists a skill whose local runtime copy is absent or excluded from context budget, verify whether its declared source file is readable; report the gap plainly rather than assuming it is active.
4. When a workspace exposes no matching skill definitions, proceed under active workspace rules alone (noting the gap briefly only when it matters, per Step 5).

### Step 2: Analyze Prompt Intent and Sub-Phase

1. Identify four dimensions of the request:
   - Primary goal and work kind (for example: explanation or study, single-fact lookup, localized edit, design or planning, debugging, implementation, documentation or configuration, read-only review, history slicing, or specialized domain work).
   - Current active sub-phase (explore or diagnose, author or build, verify or review, or package).
   - Mutation scope (strictly read-only versus modifying files or external state).
   - Risk and cost difference across plausible interpretations.
2. If the prompt is genuinely ambiguous between two intents with materially different cost, risk, or write scope (for example, explaining a policy versus editing it, or a quick check versus a multi-file refactor), pause and ask one concise clarifying question before loading edit workflows. Use the environment's structured questioning capability when available, or plain prose otherwise.
3. For multi-phase work, route only the current active sub-phase. Re-run Steps 1–5 cleanly at each phase transition instead of pre-loading skills for future phases.

### Step 3: Filter, Rank, and Select 0–3 Core Skills

1. Match each candidate's positive trigger clauses (such as `Use when`, domain, and task keywords) against the analyzed intent and sub-phase.
2. Enforce negative boundaries (such as `Do not use for` and explicit exclusions). Drop any candidate whose exclusions match the prompt (for example, keep read-only critiques out of edit-and-repair workflows, and keep conceptual study out of software build pipelines).
3. Select the minimal non-overlapping set:
   - Pick 1 primary craft or domain skill matching the core deliverable first.
   - Add at most 1–2 complementary skills only when each covers a distinct sub-phase need with no overlapping responsibility.
   - Select 0 skills for trivial lookups, clear localized edits, or simple subtractions where workflow wrappers add more bloat than value.
4. Apply complexity braking: avoid bundling broad always-invoke meta-dispatchers, multi-agent harnesses, or formal planning pipelines alongside targeted work unless genuine ambiguity or multi-phase risk justifies their overhead, and prefer subtracting or simplifying before adding new components.
5. When the user explicitly names skills in the prompt, include compatible requested skills for the active sub-phase even if that exceeds the default 3-skill cap (deferring future-phase skills until transition), and list redundant or rule-conflicting ones as skipped without lecturing.

### Step 4: Suppress Clauses Conflicting With Active Rules

Active workspace rules always take precedence over delegated skill instructions. Do not copy rule bodies here; while applying any selected skill, actively suppress clauses that conflict with active workspace rules or user intent:

- Over-broad invocation mandates demanding a skill on negligible probability rather than genuine trigger fit.
- Unilateral decision overrides that tell the agent to decide unresolved conflicts without stopping to ask.
- Directives permitting objective minor defects inside approved scope to be deferred, parked, or excluded from fixes.
- Rigid single-pass review limits that forbid scoped re-verification after repairs.
- Mandatory full-document-before-build gates, heavyweight multi-stage wrappers, or fixed in-repository draft paths when a simpler direct edit or outside-repository draft suffices.

Preserve each selected skill's compatible strengths (reproduction discipline, test-first habits, evidence-before-claims checks, structured checklists, domain rubrics, or clear explanation formats).

### Step 5: Read Selected Skills in Full (Announce Only on Exception or Request)

1. Do not emit a routine routing header when skill selection is straightforward (routine Step 4 suppression of conflicting clauses inside a loaded skill also stays silent unless requested). Emit one compact line **only** when (a) a needed or explicitly requested skill is missing, unreadable, or dropped because of a rule conflict or phase mismatch, (b) no local skills apply and that gap matters, or (c) the user explicitly asks to see the route or requests verbose output (for example: `verbose`, `show route`, or asking why a skill was selected):
   - English: `Route: <intent / sub-phase> · Load: <selected skills (default 0–3) or none> · Skip: <notable excluded skills or suppressed clauses>`
   - Vietnamese: `Tuyến: <mục tiêu / pha> · Nạp: <skill đã chọn (mặc định 0–3) hoặc không> · Bỏ qua: <skill loại trừ hoặc điều khoản xung đột>`
   - Adapt labels naturally to the user's primary language. Keep the line concise rather than dumping every rejected catalog entry.
2. Read each selected skill file completely (plus only the reference files needed for the active step) before executing its instructions. If a cataloged skill lacks a local runtime copy but is readable from its declared canonical library location, read it there and note the missing local copy in one short line.
3. Never claim a skill is active or applied based only on its catalog description or filename.

## 2. Common Failure Modes

| Failure Mode | Correction |
| --- | --- |
| Pre-loading 4–6 skills for multiple future phases | Load 0–3 skills for the active sub-phase only and re-route at each transition |
| Choosing skills by familiar name instead of live descriptions | Scan live triggers, domains, and `Do not use for` exclusions on every routing pass |
| Loading heavy build or planning workflows for study or trivial edits | Allow 0 skills or 1 domain skill when process overhead outweighs value |
| Obeying a selected skill clause that contradicts active workspace rules | Suppress the conflicting clause and defer to active workspace rules |
| Treating a catalog entry or budget-excluded item as already loaded | Verify file readability, read the selected file in full, or report the gap plainly |
| Asking multiple bundled questions on ambiguous prompts | Pause with one concise clarifying question covering only the blocking ambiguity |
