---
description: "Unified self-verification catalog for technical-doc-author: C4 diagram mapping, 10 universal standards (U1–U10, including section-level MECE), 4 conditional extensions (E1–E4) paired 1:1 with Pass/Fail gates, and 3 pre-export readiness checks."
version: "4.1.0"
---

# Engineering Documentation Standards & Quality Gates

Self-contained authoring standards and 1:1 Pass/Fail verification gates for `technical-doc-author` across all 8 engineering document archetypes (DOC-1 to DOC-8). Every rule uses deterministic, countable criteria so documents can be audited consistently across harnesses.

Workspace AI instruction files (`*.rule.md`, `agent.md`, `SKILL.md`, and catalog `INDEX.md`) are exempt from these 8-genre prose gates. When active workspace formatting rules define stricter physical Markdown rules, those rules govern final physical formatting.

## 1. C4 Abstraction & Diagram Mapping (DOC-1 to DOC-8)

| Archetype | Allowed C4 Level | Recommended Diagrams | Strict Abstraction Prohibition |
| --- | --- | --- | --- |
| DOC-1 (SRS / PRD) | Level 1 only | System Context, Goal Workflow | No Level 4 class diagrams, method signatures, or DB table ERDs |
| DOC-2 (SDD) | Level 1 to 3 | Container Topology, Sequence, Statechart, ERD, Data Pipeline | Never copy SRS prose; cite `REQ-`/`BR-` UIDs |
| DOC-3 (ADR) | Level 1 to 2 | Option Comparison, Container Delta | Never exceed 9 nodes when contrasting current vs. target topology |
| DOC-4 (RFC) | Level 1 to 2 | Proposed Topology, Migration Sequence, Rollout Flow | Include migration/deprecation paths; no decorative UI wireframes |
| DOC-5 (Tech Report) | Level 2 (Testbed) | Benchmark Harness Topology, Data Pipeline (`flowchart LR`) | Topology must match reported hardware/network parameters 1:1 |
| DOC-6 (Postmortem / RCA) | Not applicable | Fault Propagation Tree, Chronology Flow | Map strictly to observed UTC timestamps and systemic safeguards |
| DOC-7 (API Spec) | Level 2 to 3 | Protocol Handshake (`sequenceDiagram`), Resource Statechart | Show HTTP verbs, status codes, and contract boundaries explicitly |
| DOC-8 (Runbook / SOP) | Not applicable | Failover / Rollback Decision Flow (optional) | Keep strictly operational; no tutorial theory |

## 2. Universal Standards & Gates (All 8 Archetypes, U1–U10)

Every engineering document MUST satisfy all 10 universal standards below. Each standard is paired 1:1 with its Pass/Fail gate.

| ID | Standard & Mechanical Rules | Pass/Fail Gate |
| --- | --- | --- |
| **U1** | **Diataxis Isolation & Zero Textbook:** Align every section to 1 declared Diataxis quadrant (no theory essays in Runbooks or API specs; no error dumps in tutorials). Omit methodology lectures (such as Miller's or Conway's law). | 100% single-quadrant alignment; 0 textbook preambles |
| **U2** | **Section-Level MECE & Zero Fractal Repetition:** Sibling sections MUST be mutually exclusive (no overlapping sections repeating the same steps or facts, such as both "Summary" and "Overview" repeating validation steps) and collectively exhaustive within the declared archetype scope. State each fact once in its canonical section; never recap it across intro, body, and closing. | 0 overlapping sibling sections; 0 duplicated specification blocks |
| **U3** | **Single-Language Purity:** Keep headings and prose strictly monolingual in the requested language. Forbid redundant parenthetical English echoes after translated terms (for example, write "Tổng quan", never "Tổng quan (Overview)"). Exceptions: dedicated bilingual glossary columns and untranslatable proper nouns or protocols (gRPC, PostgreSQL, OAuth 2.0, Kafka, Docker). | 0 redundant parenthetical translation echoes |
| **U4** | **Anti-AI Prose & Vocabulary Filter:** Use active voice and direct RFC 2119 keywords ("MUST"/"BẮT BUỘC", "MUST NOT", "SHOULD", "OPTIONAL") without defining RFC 2119. Forbid sentence-break em-dashes (`—`) or double hyphens (`--`) outside code, quotes, or italicized verbatim titles. Forbid fake contrasts ("Not only X, but also Y", "Không chỉ... mà còn..."), forced three-adjective triplets ("fast, robust, seamless"), and mechanical bold-prefix bullet walls (`- **Label:** Sentence.` repeated — use tables, numbered steps, or prose). Omit repeating parent keywords in sub-table headers. Enforce the 3 local vocabulary tiers below. | 0 em-dash/`--` breaks, 0 fake contrasts, 0 forced triplets, 0 mechanical bold-prefix walls, 0 Vocabulary Tier 1–2 hits, Vocabulary Tier 3 <= 2 per 500 words |
| **U5** | **Table Math, Fence & Callout Safety:** Place 0 bare pipes inside LaTeX math in table cells (use `\lvert`, `\rvert`, `\lVert`, `\rVert`, `\mid`); escape literal pipes in table cells as `\|` (never `&#124;`). Put 0 spaces after opening fence backticks; use 4+ outer backticks when wrapping a document containing 3-backtick blocks; leave 0 raw escape literals (`\n\n`, `\r\n`, `\t`). Write raw `&`, `<`, `>` in headings (no HTML entities breaking TOC anchors). Use standard GFM callouts (`> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]`) never nested or consecutive. Use compact 3-hyphen table delimiters, 0 body `---` thematic breaks, and 0 decorative emojis in technical headings or lists. | 0 bare math pipes, HTML entities, spaced fences, raw escapes, nested/consecutive callouts, body `---`, or decorative heading emojis |
| **U6** | **Technical Thesis & Proportional Rigor:** Open DOC-2, DOC-3, DOC-4, and DOC-5 with a concise thesis naming the chosen design, target optimization goal, workload envelope, and explicit limits. Reserve formal predicate logic and algebraic proofs for genuinely complex domains (cryptography, distributed consensus, formal verification); express routine business rules as plain assertions or numeric tables. | Explicit thesis on DOC-2..5; 0 decorative formal logic on routine rules |
| **U7** | **Self-Containment & Isolated References:** Satisfy the declared abstraction scope without lazy body deferrals ("refer to Document X for schema"). Isolate formal external citations inside `## References` only when requested. | 0 lazy external-doc deferrals in specification body prose |
| **U8** | **Neutral Third-Person Voice:** Use concrete technical subjects ("The system", "The service", "The operator", "Hệ thống") and imperative verbs in DOC-8 Runbooks. Forbid first/second-person pronouns ("we", "us", "our", "I", "you", "chúng tôi", "chúng ta", "tôi", "bạn", "quý vị") and subjective praise ("fantastic", "superior", "convenient", "tuyệt vời", "ưu việt", "hoàn hảo"). | 0 first/second-person pronouns; 0 subjective praise adjectives |
| **U9** | **Static Context Inheritance & Direct Entry:** Subsections inherit parent context automatically. Open every subsection directly with its entity, specification, constraint, or table (0 throat-clearing preambles or parent-goal recaps). | 0 parent-context recap sentences in child subsections |
| **U10** | **Impact Analysis & Anti-Regression (Edits):** Before editing an existing document, trace upstream and downstream UID dependencies and preserve verified numerical thresholds, invariants, and accepted SLA/SLO targets. Halt to align with stakeholders before introducing breaking trade-offs. | 0 silent standard regressions or broken UID links |

### Local Vocabulary Filter Tiers (U4)

Three lexical filter tiers govern generated prose (local style categories, unrelated to document rankings):

- **Vocabulary Tier 1 (0 occurrences):** "delve", "tapestry", "landscape" (metaphorical), "pivotal", "foster", "robust" (vague), "leverage" (verb), "seamless", "groundbreaking", "game-changer", "bức tranh tổng thể", "đòn bẩy", "toàn diện và sâu sắc", "trực quan sinh động", "chìa khóa vàng".
- **Vocabulary Tier 2 (0 occurrences — banned filler phrases):** "như chúng ta đã biết", "để đảm bảo tính toàn diện", "dưới đây là nội dung chi tiết", "tóm lại hệ thống sẽ mang lại", "đóng vai trò then chốt", "là giải pháp tối ưu hàng đầu", "as we all know", "in order to ensure comprehensiveness", "below are the detailed contents".
- **Vocabulary Tier 3 (<= 2 per 500 words — abstract connectors):** "nhằm mục đích", "qua đó", "từ đó", "thông qua việc", "notably", "furthermore".

## 3. Conditional Extension Standards & Gates (E1–E4)

Apply each extension whenever its tagged archetypes or elements are present:

| ID | Applies To | Standard & Mechanical Rules | Pass/Fail Gate |
| --- | --- | --- | --- |
| **E1** | DOC-1, DOC-2, DOC-6, DOC-7 | **Abstraction Layer Purity:** DOC-1 (WHAT) contains 0 OOD patterns, class/method calls, exception classes, or physical SQL table DDL — translate user-supplied code into technology-agnostic business rules and error codes. Logical models (LOGIC) stay vendor-neutral. DOC-2 (HOW) cites upstream `REQ-`/`BR-` UIDs instead of copying SRS narrative prose. DOC-6 contains 0 personal blame ("operator error", "human mistake"). DOC-7 types every field with nullability, bounds, and standardized errors (RFC 7807 or gRPC codes). | 0 downstream code/DDL keywords in DOC-1; 0 copied SRS prose in DOC-2; 0 blame terms in DOC-6; 100% typed fields in DOC-7 |
| **E2** | All docs with traceable entities | **Identifier continuity:** Preserve confirmed existing ID schemes and dependent references (including `UC01` and `FR01`) when editing; ask before changing them. For a new document without a confirmed convention, format traceable headings as `### X.Y [PREFIX]-[DOMAIN]-[NN]: [Title]` using prefixes from `references/document-types-matrix.md` (`ADR-[NNNN]` and `RFC-[NNNN]` permitted on H1). | 0 silently renamed confirmed IDs; 0 orphan references; 100% namespaced headings when the default applies |
| **E3** | Any doc with diagrams or behavioral models | **Tiered Visuals, Goal Naming & Parity:** Hard **<= 9 nodes** per diagram — subgraphs, swimlanes, and nested containers do **not** exempt a diagram from this cap. Split > 9 nodes into **View Tier 1 (Context / Macro, <= 9 nodes)** and **View Tier 2 (Subsystem / Micro, <= 9 nodes)**. Author maintained diagrams in native Mermaid fenced blocks (`flowchart TD`, `sequenceDiagram`, `stateDiagram-v2`, `erDiagram`) only for real structural, state, or failure complexity (0 menu-clone charts). Name behavioral units `<Active Verb> + <Direct Object>`; forbid "Manage X" / "Quản lý X" CRUD catch-all bundles and UI micro-steps ("Click Save"). Use `<<include>>` only for unconditional mandatory sub-goals and `<<extend>>` only for optional conditional hooks (never mutually exclusive branches). Never force artificial 1:1 structural-to-behavioral symmetry. Keep 100% cross-modal parity (0 phantom nodes lacking body text). Place a **Component Contract Table** immediately after every architecture or pipeline diagram (`Node / Component \| Technology / Protocol \| Operational Responsibility \| Primary Failure Mode`). | Every diagram <= 9 nodes (including subgraphs); 0 "Manage..." / "Quản lý..." bundles; 0 phantom nodes; Component Contract Table after every architecture/pipeline diagram |
| **E4** | DOC-1..8 (as tagged) | **Quantitative Evidence, Trade-Offs, Traceability & Runbook Safety:** Replace qualitative adjectives ("fast", "scalable", "reliable", "nhanh", "mượt mà", "bảo mật cao", "tối ưu") with verified numeric thresholds and tolerances. **Never fabricate** unprovided benchmark metrics, P99 SLAs, or incident timestamps — halt for blocking baselines (DOC-5, DOC-6) or flag unconfirmed targets strictly **outside** the emitted deliverable for stakeholder ratification. DOC-2..5 require >= 3 trade-off axes and a quantitative Breaking Point (DOC-3/4 also require >= 2 disqualified alternatives and negative consequences). DOC-5 requires reproducible environment specs, P50/P95/P99 percentiles, and variance. DOC-6 requires exact UTC timeline, 5-Whys fault chain, and remediation items with owner, priority, target date, and ticket UID. DOC-8 pairs every executable command with a **stdout/stderr verification check**, an **explicit rollback** for every destructive action, and an escalation path. Maintain 100% closed bidirectional traceability (Goal <-> BR <-> FR/UC <-> Test; Hypothesis <-> Setup <-> Data <-> Finding <-> Rec; Alert <-> Timeline <-> 5-Whys <-> Action). | 0 qualitative-only NFRs; 0 fabricated baselines; 0 orphan UIDs; DOC-2..5 trade-offs + breaking point; DOC-8 stdout/stderr check + rollback |

### Component Contract Table Template (E3)

| Node / Component | Technology / Protocol | Operational Responsibility | Primary Failure Mode |
| --- | --- | --- | --- |
| Ingress Gateway | Envoy / TLS 1.3 | Rate limiting (`REQ-NET-01`), token offload | `HTTP 503` on upstream pool exhaustion |
| Ledger Service | gRPC / HTTP/2 | Idempotent settlement (`FR-WAL-02`) | Backpressure rejection at queue saturation |

## 4. Three Pre-Export Readiness Checks

Before finalizing any formal report or deliverable for Word, PDF, or HTML export, verify all 3 checks equal 0 defects:

1. **Zero Leftover Placeholders:** Scan the entire document for unfilled markers (`TODO`, `TBD`, media placeholders, or internal export reminders).
2. **Zero Workstation Paths:** Confirm 0 developer machine drive paths, home-directory paths, or internal chat-channel pointers appear inside final submitted report prose. (This governs final submitted deliverables only and never restricts active workspace links or DOC-8 runtime filesystem commands.)
3. **Media Existence & Visual Uniqueness:** Verify 100% of referenced figures and screenshots exist at their target paths and no image is accidentally duplicated across distinct test cases, rules, or sections.
