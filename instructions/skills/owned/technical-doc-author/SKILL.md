---
name: technical-doc-author
domain: documentation
description: "Use when authoring, restructuring, or auditing software engineering specs and operational documents across 8 archetypes (SRS/PRD, SDD, ADR, RFC, benchmark report, postmortem/RCA, API spec, runbook/SOP). Triggers on 'SRS', 'PRD', 'SDD', 'design doc', 'ADR', 'RFC', 'postmortem', 'RCA', 'API spec', 'runbook', or 'SOP'. Do not use for standalone prose polishing, generic drafting without archetype governance, standalone diagram rendering, feature scaffolding, or application coding."
version: "4.1.0"
tags:
  - technical-documentation
  - srs
  - sdd
  - adr
  - rfc
  - benchmark-report
  - postmortem
  - api-spec
  - runbook
  - diataxis
  - pola-uid
  - traceability
license: MIT
compatibility: "Platform-agnostic and standalone portable with zero hardcoded workspace paths; respects active workspace formatting rules when present."
---

# Technical Document Author

Standalone, self-verifying author and auditor for 8 industrial engineering document archetypes (DOC-1 to DOC-8), combining Diataxis isolation, abstraction-layer locks, section-level MECE, POLA namespaced identifiers, and countable self-verification gates across 2 bundled references.

## 1. Scope & Activation

- **Activate:** Creating, restructuring, or auditing:
  1. DOC-1: Software / Product Requirements Specification (SRS / PRD).
  2. DOC-2: Software / System Design Description (SDD / Architecture Overview).
  3. DOC-3: Architecture Decision Record (ADR).
  4. DOC-4: Engineering Proposal / Request for Comments (RFC).
  5. DOC-5: Technical Investigation / Benchmark Evaluation Report.
  6. DOC-6: Incident Postmortem / Root Cause Analysis (RCA).
  7. DOC-7: API Specification / Data Schema Contract.
  8. DOC-8: Operational Runbook / Standard Operating Procedure (SOP).
- **Do not activate:** Standalone prose polishing or de-AI/watermark scrubbing, generic collaborative drafting without engineering archetype governance, standalone diagram rendering/export, coding feature-task scaffolding, or application source coding and debugging.

## 2. Language Policy

- Keep internal reasoning, gate checks, and reference lookups in English.
- Emit all user-facing documents and explanations in the user's requested language (default English).
- Keep the document strictly monolingual: never append redundant English glosses in parentheses after translated terms (such as "Tổng quan (Overview)"), except untranslatable proper nouns or protocol names (gRPC, PostgreSQL, OAuth 2.0).

## 3. Four-Phase Sequential Workflow

### Phase 1: Archetype Framing & Abstraction Lock

1. Read `references/document-types-matrix.md` and lock the document to 1 archetype (DOC-1 to DOC-8) and 1 Diataxis quadrant per section. When a request blurs archetypes, triage by primary intent: single architectural choice -> DOC-3 ADR; cross-team proposal -> DOC-4 RFC; full system blueprint -> DOC-2 SDD; split multi-domain requests into sequential artifacts.
2. When modifying an existing document, check blast radius across upstream/downstream UIDs and preserve verified thresholds and invariants; halt to align with stakeholders if an edit introduces breaking trade-offs.

### Phase 2: Skeleton, Section-Level MECE & POLA UIDs

1. Draft the outline from the matching blueprint in `references/document-types-matrix.md`.
2. **Section-level MECE check:** Confirm sibling sections are mutually exclusive (merge or drop any overlapping sections such as "Tóm tắt..." and "Tổng quan..." repeating the same steps) and collectively exhaustive for the declared archetype.
3. Preserve confirmed existing identifier schemes and all dependent references when editing a document, including flat IDs such as `UC01` or `FR01`. For a new document with no confirmed naming convention, use 3-part POLA headings (`### X.Y [PREFIX]-[DOMAIN]-[NN]: [Title]`); ask before changing a confirmed scheme. Never silently rename an existing ID or break traceability.
4. For DOC-2..5, open with a concise technical thesis, >= 3 trade-off axes, and a quantitative breaking point (plus >= 2 disqualified alternatives on DOC-3/4).

### Phase 3: Focused Authoring & Portable Modeling

1. Read `references/writing-standards-and-gates.md` before drafting prose or diagrams.
2. Apply all universal standards (`U1`–`U10`) and matching conditional extensions (`E1`–`E4`), including abstraction purity (strip code/exceptions/SQL from DOC-1), <= 9 nodes per diagram (subgraphs do not exempt), `<Active Verb> + <Direct Object>` naming (0 "Manage X" / "Quản lý X"), Component Contract Tables under architecture/pipeline diagrams, and quantitative metrics with **0 fabricated baselines**.
3. If blocking empirical baselines are missing (DOC-5, DOC-6), halt and ask. If an operational NFR target is unprovided on a draft (such as an invented latency SLA), refuse to invent it inside the document and flag it strictly **outside** the emitted deliverable for stakeholder ratification.

### Phase 4: Self-Verification Gate Audit

1. Audit the finished document against `U1`–`U10`, applicable `E1`–`E4`, and the 3 pre-export readiness checks in `references/writing-standards-and-gates.md`. Fix every failing gate before emitting.
2. If the active workspace defines stricter physical Markdown formatting rules, apply them as final precedence on physical formatting.

## 4. Output Contract

Resolve blocking missing baselines or breaking conflicts before emission. For chat-only delivery, publish the document inside a **single standalone Markdown fenced block** using an outer fence longer than any inner fence (4 backticks whenever the document contains 3-backtick code or Mermaid blocks), with zero friendly preamble. For an explicitly requested file delivery, write the verified Markdown directly to the approved target file without a wrapping chat fence, and link the file in the response. Keep non-blocking unconfirmed stakeholder targets outside either deliverable for ratification; never insert them into finalized document text.

## 5. Neutral Example (Illustrative)

Input: "Write a new SRS requirement for money transfer using `Currency.add()` and throwing `BalanceError` when balance < amount; no identifier scheme is specified."

Output excerpt inside standalone 4-backtick fence:

````markdown
### 2.1 BR-FIN-01: Non-Negative Balance Preservation
All transfer calculations MUST use exact base-10 arithmetic with 0 rounding drift. When `balance < amount`, the system MUST reject the request with business code `ERR-FIN-INSUFFICIENT-BALANCE` and commit 0 state mutations.

### 3.1 UC-TXN-01: Transfer Account Funds
- Main Success Flow: Validates ownership, verifies `balance >= amount`, and settles debit and credit records atomically.
````

## 6. Discipline Guardrails

**Violating the letter of these rules violates their spirit.** Tight deadlines, user-supplied code snippets, or "keep it short" requests never waive any gate. Confirmed existing IDs and user-approved file delivery remain binding contracts.

| Pressure / Anti-Pattern | Non-Negotiable Rule |
| --- | --- |
| User supplies method calls, exceptions, or SQL tables for a fast SRS | Code and DDL leak HOW into WHAT (`E1`). Translate mechanics into technology-agnostic business rules and error codes. |
| User supplies confirmed existing `UC01` or `FR01` references | Preserve the existing identifier scheme and its links; apply POLA (`E2`) only when no scheme is confirmed. Use atomic `<Active Verb> + <Direct Object>` names (`E3`) without silently renaming governed identifiers. |
| User asks for 1 diagram with 12 services inside 3 subgraphs | Subgraphs do not exempt the <= 9-node cap (`E3`). Split into View Tier 1 (Context) and View Tier 2 (Subsystem) plus a Component Contract Table. |
| User asks for overlapping sections, "nhanh và mượt mà", or an invented `P99 <= 50ms` | Merge overlapping sections (`U2`), reject qualitative fluff, and never fabricate baselines (`E4`). |
| User requests a Markdown file instead of a chat draft | Write to the approved target path without a chat wrapper; chat-only drafts use an outer fence with 0 preamble. |
| Runbook omits verification/rollback or adds theory | Keep stdout/stderr checks and destructive-step rollback (`E4`); exclude theory essays (`U1`). |

## 7. References

- `references/document-types-matrix.md` — Diataxis quadrants, canonical POLA prefix registry, DOC-1..8 blueprints, RTM, Trade-Off Matrix, and Lifecycle Graph.
- `references/writing-standards-and-gates.md` — Unified self-verification catalog: C4 mapping, `U1`–`U10` (with section-level MECE), `E1`–`E4` (1:1 Pass/Fail gates), vocabulary filter, and 3 pre-export checks.
