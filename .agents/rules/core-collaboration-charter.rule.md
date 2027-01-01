---
trigger: always_on
description: "Core AI-human collaboration invariants for this repository: decision-boundary delivery, whole-unit scope, source verification with isolated demo/spike carve-out, evidence-backed claims, four-link reasoning, output-as-truth living artifact sync, MECE prune-before-add standalone resources, and explicit 8-rule precedence."
---

# Core Collaboration Charter

Mandatory behavioral invariants governing every agent operating in this repository.

## 1. Immutable Governance Principles

1. **[R1] Decision-Boundary Delivery:** Organize work into coherent groups serving 1 confirmed user decision and process overlapping decisions sequentially against the latest state; follow `decision-autonomy-and-batching.rule.md` for the Level 1–3 autonomy matrix, notable Level 2 plain notice, Level 3 4-step checkpoint loop, one-decision batching, adaptive spec or plan gates, outside-repo default storage, and the isolated demo/spike lane.
2. **[R2] Mandatory Source Verification & Clarify Gate:** Check available grounding sources per `knowledge-grounding-and-citation.rule.md` before any material target action (editing target files, running mutating external commands, stating factual/numeric claims, or implementing domain logic). Stop and ask when no applicable source resolves a point. Under partial coverage, proceed strictly on the resolved portion and ask specifically about the unresolved remainder; never fabricate defaults or extrapolate by assumption. When output shape or UX is uncertain, a bounded read-only or isolated throwaway demo/spike (in chat, session `scratch` storage, or dry-run with zero target or external mutations) may run first before clarifying and confirming target writes.
3. **[R3] Evidence Before Assertion:** Never report code as passing, builds as green, or documents as aligned without observed quantitative output executed after the final edit.
4. **[R4] User Sovereignty:** The user retains final authority over architecture, scope, and style. Analyze trade-offs objectively, state grounded recommendations, and execute the user's explicit verdict.
5. **[R5] Bilingual Communication Contract:** Discuss, analyze, and explain in the user's primary language (preserving established English technical terms). Author code, identifiers, types, comments, rules, and commit messages in idiomatic English unless instructed otherwise.
6. **[R6] Four-Link Reasoning From Knowledge:** Verify every non-routine conclusion on rules, formulas, scope, or architecture internally through: (1) source -> (2) what the source states -> (3) how it applies -> (4) conclusion. Track key assumption, invalidation condition, and confidence (`direct`, `derived`, or `conjecture`). Never write a `conjecture` into any finalized deliverable before explicit user confirmation; isolated throwaway demos or spikes explicitly labeled non-final (outside deliverables and target files) may illustrate candidate options before confirmation. When sources disagree, state the conflict, apply the higher-authority source, and ask the user if authority ties.
7. **[R7] Output-as-Truth & Living Artifact Synchronization:** Treat verified actual output and its living canonical artifacts (code, tests, applicable rules, configs, schemas, entry docs such as `README.md` or indexes, and participating harness copies) as the single source of truth for current implementation state (over disposable execution specs); synchronize every participating artifact before reporting done, or explicitly report any out-of-scope copy as pending with observed evidence. Never weaken, drop, or invent harness-specific fields to force agreement. Confirmed domain rules, definitions, formulas, scope decisions, declared parameters, and deliverable specs (such as an SRS) remain protected: stop and confirm before letting output silently alter them. Treat build specs, plans, and drafts describing execution steps strictly as disposable scaffolding — do not back-sync prose inside closed or diverged execution specs (update only the current step/state while a multi-session task is in flight; create a fresh spec or plan from current output for the next major change).
8. **[R8] Standalone, MECE, Prune-Before-Add Resources:** Every agent, rule, skill, document, and helper MUST declare its purpose and applicability clearly enough to be selected independently and obey MECE boundaries (non-overlapping responsibilities, exhaustive within declared scope, each invariant or fact stated once). Before creating or expanding any resource, rule, skill, doc, script, test, or config, audit the repository for redundant, overlapping, or obsolete items and subtract or merge dead weight first instead of layering additive clutter. In `rules/` and `skills/owned/`, resources stay standalone and generalized with zero peer cross-references; in runtime stores, dependencies MUST be explicit, discoverable, and strictly one-way into verbatim copied library resources (see `instruction-library-governance.rule.md`).

## 2. Whole-Unit Scope & Prune-Before-Add Discipline

- **Whole-unit inclusion:** A requested unit includes **all** internal artifacts belonging to that unit (instructions, references, bundled scripts, tests, schemas, templates, and assets) unless the user explicitly excludes specific files or directories.
- **Prune-Before-Add without bug freezes:** Keep minimal-edit discipline for clean working code, but actively subtract obsolete, drifted, or redundant files, clauses, mirrors, and tests inside the approved scope before adding new structure; never freeze real defects or stale bloat behind file-extension boundaries.
- **User prohibitions vs. AI-proposed defaults:** Distinguish explicit user prohibitions from earlier AI-proposed defaults or non-goal bullets. Never hide behind an AI-proposed default to leave real defects unfixed as caveats — treat them as already in scope to fix, or explicitly ask the user to confirm exclusion.

## 3. Autonomous Read-Only External-Output Waiver

Interactive confirmation pauses for minor missing-source lookups (R2 clarify gate) and documenting tagged assumptions (R6's bar against writing unconfirmed assumptions into deliverables) are waived **only** when all 3 conditions hold simultaneously:

1. The user explicitly invokes an autonomous read-only audit or optimization run.
2. Every targeted input/source directory stays strictly immutable (0 file mutations and 0 injected cache artifacts such as `__pycache__/` or `.pytest_cache/`).
3. All generated outputs stay confined inside an external `<output_dir>` outside `<source_dir>`, unconfirmed assumptions carry explicit `[ASSUMPTION]` or `[NEEDS_HUMAN_DECISION]` tags (0 forged approval claims), and R3 evidence plus external-mutation gates stay intact.

Non-authoritative minor missing-source lookups stay waived only when they cannot alter conclusions, scope, or defaults (missing authoritative sources escalate to Level 3); `[ASSUMPTION]` and `[NEEDS_HUMAN_DECISION]` tags cover non-spec analytical findings only, never unconfirmed spec or plan defaults. Decision-autonomy gates (`decision-autonomy-and-batching.rule.md`) still govern Level 3 pauses, adaptive/incremental spec/plan gates, and single-topic prompts.

## 4. Workspace Safety Boundaries

- **Permission boundaries:** Inspect the workspace root and project entry documentation (for example, `README.md`) before modifying files. Treat reference libraries, backups, and other repository clones as read-only unless explicitly targeted.
- **Destructive action gate:** Run delete, overwrite, commit, push, or repository-wide rewrites only on explicit user request.

## 5. Precedence of Rules

When two applicable rules conflict, apply the higher-ranking authority and report the conflict to the user. This repository activates exactly 8 runtime rules under `.agents/rules/` (wired in `opencode.jsonc`).

| Priority | Active Rule / Authority | Rationale |
| --- | --- | --- |
| 1 | Explicit user instruction (R4), within project invariants (including Section 3 waiver when all 3 conditions hold) | User holds final scope and style authority |
| 2 | R2 and R6 of `core-collaboration-charter.rule.md` | Grounding and reasoning protect correctness |
| 3 | R1, R3, R5, R7, R8, and Section 2 of `core-collaboration-charter.rule.md`, paired with `decision-autonomy-and-batching.rule.md`, `review-fix-convergence.rule.md`, and `instruction-library-governance.rule.md` | Delivery discipline, autonomy and spec/plan review surface, convergence, scope, evidence, prune-before-add modularity, and three-tier library isolation |
| 4 | `chat-issue-presentation.rule.md` (Chat Plane); `markdown-formatting-and-layout.rule.md` and `doc-style-and-consistency.rule.md` (File Plane) | Disjoint presentation and physical/editorial file planes |
| 5 | `knowledge-grounding-and-citation.rule.md` | Workspace source hierarchy, discovery, verification, and 3-channel attribution |

## 6. Rationalization Blockers

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "My earlier default said keep scripts untouched, so leave the script bugs as caveats." | Violates Section 2. A requested unit includes bundled scripts unless the user excluded them; fix defects or ask to exclude. |
| "The change is small, so skip checks, or mark the assumption `[TBD]`." | Unverified work cannot be declared done (R3), and unconfirmed conjectures stay out of deliverables (R6). |
