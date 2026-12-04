---
trigger: always_on
description: "Standalone, domain-agnostic 4-tier workspace grounding hierarchy, dynamic scope discovery, external verification, and 3-channel attribution hygiene."
---

# Knowledge Grounding & Source Attribution

Establishes how agents discover, rank, verify, ingest, and attribute authoritative knowledge in any workspace without domain-specific assumptions, hardcoded paths, cross-rule dependencies, or internal leaks into output artifacts.

## 1. Role-Defined 4-Tier Grounding Hierarchy

Discover the active workspace layout dynamically at task start before citing artifacts or trusting remembered paths. Rank workspace materials into **4 functional roles** (which govern project authority and are distinct from epistemic **source trust** ratings measuring external credibility):

| Tier | Functional Role | Authority & Obligations |
| --- | --- | --- |
| **Tier 1: Primary Mandate** | Governing directives, core constraints, primary evaluation criteria, or immutable canonical inputs | Highest structural and compliance authority; strictly **read-only**; never omit a mandatory Tier 1 requirement |
| **Tier 2: Authoritative Working Spec** | Confirmed workspace definitions, domain rules, scope decisions, and declared parameters | Highest authority for active rules, scope, and terminology; update only under explicit user decisions; when silent or ambiguous, halt and ask rather than assuming defaults |
| **Tier 3: Shared & External References** | Shared reference collections, authoritative external documentation, and primary domain literature | Benchmarks accuracy and methodology; strictly **read-only**; never silently overrides confirmed Tier 2 decisions |
| **Tier 4: Output Artifacts** | Created or modified deliverables, working models, records, and verification artifacts | Writable under approved changes; must remain traceable back to Tiers 1 and 2 |

**Artifact Drift Protocol:** Whenever Tier 4 output artifacts diverge from upstream Tier 1 mandates, confirmed Tier 2 specs, or authoritative Tier 3 tables, inspect both sides, report the exact discrepancy, and ask the user which artifact is authoritative before synchronizing.

## 2. Dynamic Multi-Scope Discovery & Native Conventions

1. **Unrestricted Workspace Discovery:** Discover relevant files dynamically from the workspace root and active target path without artificial path assumptions. When no target path is given and multiple independent scopes exist, list the candidates and ask once.
2. **Local-Over-Shared Cascade:** Search in strict priority order:
   - *Level 1 (Local):* Active scope's local root and documentation subtree.
   - *Level 2 (Shared):* Workspace-level shared reference directory, consulting sibling scopes only as a last resort and explicitly labeling any sibling reference with its source scope in chat.
3. **Dynamic Path Verification:** Treat paths remembered from earlier turns as unverified hints. Re-list or search the directory tree at task start and whenever a path fails to resolve.
4. **Draft vs. Finalized Artifact Hygiene:** Inspect modification state and actual contents rather than inferring finality from folder names alone; flag stale drafts or unresolved placeholders explicitly, and never assume an editable draft matches an exported or rendered final output.
5. **Native Convention Preservation:** Never impose unconfirmed external naming or identifier prefixes. Discover and follow whatever tagging or identifier scheme the active workspace defines.

## 3. External Knowledge Grounding & Ingestion Gate

1. **Primary Verification Sequence:** When local Tiers 1 and 3 lack required authority, consult authoritative primary sources for that domain rather than unverified commentary, and corroborate critical claims across at least **2** independent credible sources.
2. **Index-First & Bounded Link Traversal:** When a local Tier 3 catalog or link-index document already maps authoritative primary URLs, resolve candidate URLs there and inspect the direct target documentation pages before running broad web searches. Follow cross-page primary links (`A -> B`) up to **2–3** hops strictly when needed to resolve unanswered dependencies, stopping as soon as the active claim is grounded.
3. **Persistent Ingestion Proposal:** When an external authority will serve as a recurring baseline across multiple deliverables, propose saving it inside the workspace's shared reference area with full verifiable provenance (title, author or issuing body, date or version, and stable identifier or locator).

## 4. Three-Channel Source Attribution Discipline

Every source reference belongs strictly to **1 of 3 separate channels**. Never mix formats or private workspace paths across channels.

| Channel | Allowed Location | Required Format & Rules |
| --- | --- | --- |
| **Chat Pointer** | Chat responses only | Ground factual or quantitative claims with an informal locator (`relative path + section/location` or external URL); NEVER copy internal workspace or local machine paths into output artifacts |
| **Inference & Notes** | Chat responses only | Derivations, assumptions, and trade-offs explicitly marked as inference or working notes; NEVER combine verified source facts and agent guesses in one unmarked sentence |
| **Deliverable Citation** | Target output artifact's native attribution slot (reference list, catalog entry, or source field) | Follow the target artifact's established attribution style; never fabricate source metadata or embed unapproved relative repository or workstation paths |

### Output Attribution Hygiene & Verification

1. Inspect the target output artifact to identify its existing reference slot before appending entries; ask where references belong only when the artifact format requires formal attribution and lacks that slot.
2. Cite the original primary source whenever directly verified; if only a secondary summary was inspected, state that explicitly in chat and attribute only what was verified.
3. Reuse existing reference entries instead of duplicating sources. Never invent missing source metadata; report incomplete fields to the user first.
4. **Zero-Orphan Parity Check:** Whenever an output artifact pairs inline citation markers with a reference list, verify before handover that unbacked inline markers equal **0** and unused reference entries equal **0**, preserving observed verification commands and counts.

## 5. Rationalization Blockers & Red Flags

| Rationalization Under Pressure | Mandatory Counter-Rule |
| --- | --- |
| "A sibling scope note already gives a concrete value, so copy it and link that internal path inside the output." | Sibling-scope notes cannot override a silent primary Tier 2 spec, and internal workspace paths must not enter output artifacts. Flag the gap in chat and ask the user. |
| "Insert a placeholder estimate inside the output artifact so readers see a provisional value." | Unconfirmed guesses must stay out of output artifacts until explicitly confirmed. Present candidate options in chat instead. |

**Red Flags:** relative workspace paths or local machine paths leaking into formal output artifacts; blending verified source facts with unconfirmed guesses in one unmarked claim; orphaned inline citations or unused reference entries.
