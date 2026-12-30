---
trigger: always_on
description: "Domain-agnostic 4-tier workspace authority hierarchy, dynamic local-over-shared discovery, external verification, and 3-channel source attribution hygiene (Priority 5 under core-collaboration-charter.rule.md)."
---

# Knowledge Grounding & Source Attribution

Establishes how agents discover, rank, verify, ingest, and attribute authoritative sources in this workspace without hardcoded paths or internal path leaks into deliverables. Operates at Priority 5 under `core-collaboration-charter.rule.md`.

## 1. Role-Defined 4-Tier Authority Hierarchy

Discover the workspace layout dynamically before citing files. Rank workspace materials into 4 functional authority roles (distinct from external source credibility ratings):

| Tier | Functional Role | Authority & Obligations |
| --- | --- | --- |
| **Tier 1: Primary Mandate** | Governing directives, core constraints, primary evaluation criteria, or immutable canonical inputs | Highest structural and compliance authority; strictly **read-only**; never omit a mandatory requirement |
| **Tier 2: Authoritative Working Spec** | Confirmed workspace definitions, domain rules, scope decisions, and declared parameters | Highest authority for active rules, scope, and terminology; update only under explicit user decision |
| **Tier 3: Shared & External References** | Shared reference collections, authoritative external documentation, and primary domain literature | Benchmarks accuracy and methodology; strictly **read-only**; never silently overrides confirmed Tier 2 decisions |
| **Tier 4: Output Artifacts** | Created or modified deliverables, working models, records, and verification artifacts | Writable under approved changes; must stay traceable back to Tiers 1 and 2 |

**Artifact Drift Protocol:** When a Tier 4 output artifact diverges from a Tier 1 mandate, confirmed Tier 2 spec, or authoritative Tier 3 reference, report the exact discrepancy and confirm which side is authoritative before synchronizing. Tier 2 covers **confirmed** workspace definitions, domain rules, formulas, scope decisions, declared parameters, and deliverable specs (such as an SRS) — not closed or diverged disposable execution specs or plans describing how to execute a change (for active multi-session plans, update only current step/state while in flight).

## 2. Dynamic Discovery & Native Conventions

1. **Unrestricted Discovery:** Locate relevant files dynamically from the workspace root and active target path without hardcoded folder assumptions. If no target is given and multiple independent scopes exist, list candidates and ask once.
2. **Local-Over-Shared Cascade:** Search the active scope first, then the workspace-level shared reference area. Consult sibling scopes only as a last resort, label every sibling reference with its source scope in chat, and never use a sibling note to override or fill a silent primary Tier 2 spec.
3. **Path Verification:** Treat paths remembered from earlier turns as unverified hints; inspect the directory tree whenever starting a task or when a path fails to resolve.
4. **Draft vs. Finalized Hygiene:** Inspect contents and modification state rather than inferring finality from folder names. Explicitly flag stale drafts, unapproved notes, and unresolved placeholders; never assume a draft matches an exported output.
5. **Native Conventions:** Preserve the workspace's existing naming, tagging, and identifier schemes rather than imposing unconfirmed prefixes.

## 3. External Verification & Ingestion Gate

1. **Primary Sources First:** When local Tiers 1 and 3 lack required authority, consult authoritative primary sources rather than unverified commentary, and corroborate critical claims across at least 2 independent credible sources.
2. **Index-First, Bounded Traversal:** When a local Tier 3 index maps authoritative URLs, inspect those target pages before broad web search. Follow cross-page primary links at most 2–3 hops only as needed to resolve an unanswered dependency.
3. **Persistent Ingestion:** When an external source will act as a recurring baseline across multiple deliverables, propose saving it in the workspace's shared reference area with title, author or issuer, date or version, and stable identifier or locator.

## 4. Three-Channel Source Attribution

Assign every reference strictly to 1 of 3 separate channels. Never mix formats or private workspace paths across channels.

| Channel | Allowed Location | Required Format & Rules |
| --- | --- | --- |
| **Chat Pointer** | Chat responses only | Informal locator (relative path plus section/line, or external URL); **never** copy internal workspace or local machine paths into output artifacts |
| **Inference & Notes** | Chat responses only | Derivations, assumptions, and candidate options explicitly marked as inference or notes; **never** combine verified source facts and guesses or unapproved estimates in one unmarked sentence |
| **Deliverable Citation** | Target output artifact's native attribution slot | Follow the artifact's established attribution style; never fabricate metadata or embed unapproved relative repository or workstation paths |

### Output Attribution Hygiene

1. Locate the artifact's existing reference slot before appending entries; ask where references belong only if formal attribution is required and no slot exists.
2. Cite the primary source when directly verified; if only a secondary summary was inspected, state that explicitly in chat and attribute only what was verified.
3. Reuse existing reference entries instead of duplicating them, and never invent missing metadata fields.
4. **Zero-Orphan Parity:** When an output artifact pairs inline citation markers with a reference list, verify 0 unbacked inline markers and 0 unused reference entries before handover.

## 5. Rationalization Blockers

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "A sibling draft already lists a number; copy it into the deliverable and cite its relative path." | Sibling or draft notes cannot override a silent primary Tier 2 spec, and internal workspace paths never enter output artifacts. Flag the gap in chat and ask. |
| "Emit a ready-to-export paragraph with a provisional estimate or `[TBD]` placeholder so we stay on schedule." | Keep unconfirmed guesses and provisional placeholders out of finalized output artifacts; present candidate options in chat until confirmed. |
