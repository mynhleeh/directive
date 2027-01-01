---
trigger: always_on
description: "Cross-cutting documentation invariants: zero fabrication, read-before-edit grounding, protected file boundaries, format-only versus editorial separation, approval discipline, evidence before claims, and English/Vietnamese language hygiene."
---

# Doc Integrity & Grounding

Cross-cutting invariants governing documentation authoring, auditing, and synchronization. When composed with other repository rules, preserve higher-authority domain rules and explicit user instructions.

## 1. Zero Fabrication & Grounding

1. **Zero Fabrication:** Never invent metrics, thresholds, dates, counts, file paths, URLs, CLI commands, flags, config keys, status claims, or undocumented rules. If a required fact is missing, stop and flag the gap outside finalized document text rather than inserting guesses or `[TBD]` placeholders.
2. **Read Before Edit:** Inspect the target repository's directory layout, entry documents, and every source file referenced before drafting, citing, or rewriting. Treat remembered paths and unverified summaries as hints, not evidence.
3. **Authority & Conflicts:** Follow the repository's highest-authority verified sources (code, tests, schemas, confirmed specs, and primary docs). When sources conflict, report the exact discrepancy and ask which side governs before synchronizing text.
4. **Separate Facts From Notes:** Keep verified observations distinct from assumptions or suggestions in chat. Never record an unconfirmed option or assumption as established fact inside a deliverable.
5. **No Hidden Link Fabrication:** Verify every relative link and referenced path exists in the target workspace before saving it; report broken pre-existing targets instead of silently dropping or guessing replacements.

## 2. File Safety & Edit-Mode Boundaries

1. **Protected Files:** Classify files before any bulk sweep. Treat third-party/vendor docs, reference archives, backups, and intentional test fixtures as read-only unless explicitly targeted. Never hand-edit deterministically generated catalogs or exports; report or run their generator instead.
2. **Format-Only vs Editorial Separation:** Keep mechanical formatting cleanup (`format-only`) strictly separate from wording or structural rewrites (`editorial-rewrite`). Never alter meaning, drop requirements, rename IDs, or remove caveats during formatting cleanup.
3. **Untouched File Discipline:** Do not modify unrelated files solely to make them match style preferences; edit only files inside the approved target scope.
4. **Destructive Action Gate:** Never delete, rename, overwrite unrelated sections, commit, or push without explicit user instruction.

## 3. Approval & Verification Discipline

1. **Confirm Before Batch Writes:** Present the exact file list, edit mode, protected exclusions, and (for family sync) the proposed unified schema before performing multi-file rewrites, meaning-changing edits, or schema changes.
2. **One Topic & Same-Turn Prompt:** Ask about 1 unresolved topic per turn unless the user asks to bundle multiple items. Whenever telling the user to choose, confirm, or approve, deliver the actual question in the same turn before ending the turn.
3. **No Silent Consent:** Treat a choice as confirmed only when the user directly answers that question; silence or comments on another topic do not approve defaults.
4. **Evidence Before Assertion:** Never claim documents pass validation, links resolve, or parity holds without running checks after the final edit and reporting observed output. Report static files separately from exercised runtime behavior.

## 4. Bilingual Language Contract (`en` / `vi`)

1. **Match Language:** Write chat responses in the user's primary language (English or Vietnamese). Emit each document in the requested or established language of that document family.
2. **Monolingual Per Document:** Keep each document cleanly in 1 primary language by default; avoid redundant reverse translations in parentheses (such as "Tổng quan (Overview)"). Retain untranslatable proper nouns, product/protocol names, code identifiers, and CLI tokens verbatim.
3. **Code & Governance Files:** Author scripts, code comments, identifiers, frontmatter keys, and reusable rules in idiomatic English unless the user explicitly specifies otherwise.
