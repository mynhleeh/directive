---
name: grounding-source-finder
domain: workflow
description: "Use when a design choice, business rule, policy, formula, or methodological decision lacks coverage in local files and needs external standards, canonical books, or vetted specifications before proceeding. Triggers on 'find a source', 'need a reference', 'cơ sở lý thuyết', or 'tìm chuẩn cho quyết định'. Do not use for academic paper lookups, DOIs, preprints, systematic literature reviews, or reading existing local workspace files."
version: "2.0.1"
tags:
  - grounding
  - standards
  - business-rules
  - architecture
  - decision-support
  - source-vetting
  - cross-domain
license: MIT
compatibility: "Platform-agnostic and standalone portable with zero hardcoded workspace paths; requires web search or fetch for live link verification."
---

# Grounding Source Finder

Finds and vets external standards, canonical books, and industry specifications to ground unverified decisions, rules, and designs across any domain before finalizing or saving them locally.

## 1. Scope & Activation

- **Activate:** A design choice, business rule, policy, formula, or methodological decision is absent from local files and needs external standards, canonical texts, or vetted specifications ("find a source", "need a reference", "cơ sở lý thuyết", "tìm chuẩn cho quyết định").
- **Do not activate:** Academic paper searches, DOIs/PMIDs/preprints, citation graphs, systematic literature reviews, or reading existing local workspace files directly.

## 2. Language Policy

Keep internal instructions and checks in English. Respond in the user's writing language while preserving established English technical terms.

## 3. Workflow

1. **Discover local & shared scope dynamically:** Inspect the active local project tree first, then shared workspace documentation or reference collections discovered from the workspace root (never assume hardcoded folder names). If covered locally, cite that path and stop.
2. **Generalize to problem class:** Restate the narrow question as a domain-neutral problem class before searching, and print it inside **Working Notes** so misframing is caught early.
3. **Search >= 2 Tier 1–3 surfaces:** Query at least 2 independent external credibility surfaces below and corroborate critical claims across >= 2 sources.
4. **Verify every URL live:** Open or fetch each candidate link during this session to confirm it resolves the problem class. Never cite from memory or search snippets alone. Mark paywalled items and prefer comparable open-access equivalents.
5. **Stop at Confirmation Gate:** Emit the Output Contract block and wait for explicit user approval before writing deliverables or saving references to any destination path.

### Problem-Class Generalization Examples (Illustrative)

| Narrow User Ask | Generalized Problem Class |
| --- | --- |
| "Prorate mid-cycle upgrades and round currency minor units" | Mid-cycle subscription proration and exact minor-unit rounding |
| "Approve refunds above 500 currency units with audit logs" | Dual-control authorization (segregation of duties) and tamper-evident audit logging |
| "Set SLA timeouts for urgent vs. normal support tickets" | Multi-tier service-level queue prioritization and escalation thresholds |

## 4. External Source Credibility Tiers

Ranks external source credibility only (distinct from internal workspace document-role rankings):

| Tier | Credibility Class | Examples | Usage Rule |
| --- | --- | --- | --- |
| **Tier 1** | Standards and regulatory bodies | ISO, IEEE, W3C, IETF RFC, NIST, COSO, IFRS/GAAP, statutory agencies | Primary external reference |
| **Tier 2** | Canonical publishers and domain texts | Established engineering publishers and standard domain handbooks | Primary external reference |
| **Tier 3** | Vetted industry and maintainer specs | OWASP, official framework and protocol docs, recognized engineering bodies | Valid when corroborated |
| **Tier 4** | Unranked blogs, Q&A, AI summaries | Personal blogs, unlinked Q&A threads, LLM explainers | Supporting only; never standalone |

Require current editions (<= 3 years or active standard) for security, compliance, protocols, and APIs; accept enduring texts (10+ years) for invariant theory, algorithms, and accounting principles.

## 5. Output Contract

Emit 1 block in the user's language containing only live-verified URLs. If live search/fetch is unavailable or skipped, or no source qualifies, state "No verified Tier 1–3 external source found" and ask whether to run live verification, broaden the problem class, or record an explicit assumption:

```markdown
## Working Notes

- Concrete question: [restate ask]
- Generalized problem class: [domain-neutral class]
- Local and shared scope checked: [discovered paths -> not covered]
- Search surfaces used: [>= 2 Tier 1–3 external credibility surfaces, or "None — live search not run"]

## Candidate Sources

| # | Title | Author / Body | Year | Tier | Link | Problem-Class Coverage |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | ... | ... | ... | Tier 1..3 | [verified URL + access note] | ... |

## Recommendation

[Synthesis across >= 2 verified sources in 1–2 sentences noting trade-offs, or next-step option when no source is verified.]

## Next Step

Awaiting confirmation before registering [title, author/body, year, URL] into [<confirmed-target-path>].
```

## 6. Discipline Guardrails

**Violating the letter of these rules violates their spirit.**

| Excuse / Pressure | Mandatory Rule |
| --- | --- |
| "Sprint ends in 20 minutes; cite 1 popular blog from memory and save it now." | Urgency never bypasses live vetting, credibility rules, or confirmation. Reject standalone Tier 4 blogs, cite 0 unverified links from memory, and write 0 files until confirmed. |
| "I know the standard citation from memory; skip opening the URL." | Memory fabricates editions and links. Verify every URL live in this session. |
| "Search literally for the user's exact feature wording." | Narrow wording misses standards and textbooks. Generalize to the problem class first. |
| "Skip local checks because the workspace lacks a specific default folder." | Discover local and shared documentation folders dynamically from the workspace root. |
