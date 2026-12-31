# Docs, Rules, and Config Checklist

Use when reviewing documentation, operational policies, governance rules, reusable skills, configuration manifests, or generated catalogs.

## 1. Accuracy Against Living Sources

- Every stated path, count, version, flag, schema field, command, and behavior matches verified living files or observed command output.
- Static file presence or catalog entries are never presented as proof of runtime activation or compliance.
- Contradictions between paired artifacts (for example, a guide and its active config or test suite) are reported with exact locations.

## 2. Clear Boundaries and Non-Overlap

- Each rule, skill, config, or document owns a single cohesive responsibility without repeating invariant bodies across sibling files.
- Anti-bloat and prune-before-add check: verify obsolete clauses, redundant stores, and unnecessary ceremony are subtracted rather than layered onto active configs or rules.
- Scope, applicability, exclusions, and precedence boundaries are explicit enough that a reader knows when the resource applies and when it does not.
- Where a repository separates standalone reusable definitions from runtime wiring, verify that reusable files contain no forbidden peer links, internal codes, or host-specific terms.

## 3. Links, References, and Catalog Parity

- Every unfenced internal link resolves to an existing file and section anchor.
- Generated catalogs or indexes match their generator output rather than containing hand-edited drift.
- Declared mirrors and paired copies match byte-for-byte (or document approved divergences explicitly).
- Version numbers, counts, and allowlist entries are updated atomically across directly affected configs and tests.

## 4. Formatting, Encoding, and Line-Ending Hygiene

- Line endings (LF vs. CRLF) remain uniform within every touched file and match pre-existing file conventions (watch files without trailing newlines before appending lines).
- Headings, lists, tables, fenced code blocks, and inline code spans follow the repository's active formatting rules with no stray thematic breaks or trailing whitespace.
- Wording is clear, direct, and free of placeholder markers left unconfirmed in finalized artifacts.

## 5. Configuration and Governance Safety

- Edits stay strictly inside approved write scope and preserve unrelated user configuration or entries.
- Sensitive values, credentials, and private machine paths are never copied into shareable deliverables or templates.
- Required lint, index, parity, and test checks have fresh observed output after the final edit.
