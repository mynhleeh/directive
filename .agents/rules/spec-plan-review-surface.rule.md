---
trigger: always_on
description: "Directive-only readable review surface for execution design specs and implementation plans: short blocks, concise links, exact execution coordinates, and two-way approval trace."
---

# Spec-Plan Review Surface

**Priority 3:** This Directive-local rule is always loaded, but applies only while authoring or reviewing execution design specs and implementation plans, including those stored outside the repository. It applies to these execution documents only, not SRS, API specifications, or handover documents. Registration alone does not prove that either host applied the rule.

## 1. Human Review Opening

- Put a Vietnamese review opening before the English technical detail. Preserve mandatory plan field labels and exact technical identifiers; preserve full file coordinates in link targets and execution detail, not repeated in review prose.
- Ground the opening in verified context: the current state, what prompted the work, why the change matters, and its practical effect. Use one or two concrete task anchors; do not invent history or pad it with a task-by-task recap, session IDs, or a statistical inventory.
- Show the goal, exact in/out scope, confirmed and open stakeholder decisions, primary risks, and verification path in separate short blocks. Link scope groups to the exact file map or owning Tasks; grouping never permits omitting a target or scope boundary.
- Use the shortest opening that preserves those review obligations. There is no word-count target or minimum; never pad to reach one. If the decision set is still too large, split the decision review into coherent units rather than hiding scope, risks, or unresolved choices.
- State the approval boundary in a separate “Bạn đang duyệt” line. Approval is approval of the listed decisions only; it never authorizes an unlisted choice in the detail.

## 2. Scannable Structure for Both Document Types

- For implementation plans, keep the mandatory header in this exact order: Goal -> Architecture -> Tech Stack -> Spec -> Global Constraints -> Review Focus. Put “Bạn đang duyệt” after `Review Focus` and before `Tasks`; never add a competing cover before the required header.
- Write the plan header's explanatory prose in Vietnamese: it IS the review opening. Do not put an English technical preamble first or append a second Vietnamese summary. Preserve mandatory worker instructions and put English task detail after the approval boundary.
- Keep Goal to one sentence and Architecture to two or three sentences about the approach, not a compressed policy catalog. Put scope and stakeholder decisions under Global Constraints, risks/checks under Review Focus, and execution mechanics in Tasks.
- For execution design specs, use the same scannable hierarchy: short sections for context/goal, approach, scope, decisions, and risks/checks before the detailed design. Do not impose the plan's mandatory field labels on a spec or recreate a wall of text as bold-label paragraphs.
- Throughout both documents, keep one idea per paragraph or bullet and one action per execution step. In the opening, use short single-topic paragraphs or short peer bullets; split long inventories instead of chaining clauses with semicolons. Source line wrapping alone does not reduce rendered density.
- Give each scope item or decision one explanatory home in the opening; elsewhere use a short pointer instead of repeating it. Describe scope by affected resource or outcome, not a Task-by-Task execution recap. Links to Tasks provide trace, not a second task list.
- Keep review prose focused on practical effects and stakeholder decisions. Move line-number inventories, version transitions, test identifiers, command listings, and byte-level mechanics to the owning technical section unless the exact value is itself a decision being reviewed.
- Preserve required task Files, Interfaces, test assertions, commands, and expected results in the technical detail. Improve their structure rather than deleting execution requirements to make the opening shorter.

## 3. File References and Inline Code

- Use clickable links with short, unambiguous labels in review prose, including the plan's Spec field. Use a basename or descriptive document name; add the store or role when names collide, such as runtime rule versus library rule.
- Keep exact destinations intact. Do not display absolute workstation paths or repeated directory chains in the opening; use document-relative links where they resolve correctly, or the destination's supported file-link form.
- Keep exact repository-relative paths in the detailed file map and mandatory task Files blocks. Do not replace them with ellipses, ambiguous basenames, or aliases that an implementer must guess.
- Reduce inline-code density by moving unnecessary technical tokens out of review prose, not by stripping formatting from required literals. Ordinary prose, human-facing labels, and link descriptions do not need backticks; literal machine tokens that remain follow the Markdown formatting rule.
- Short labels must not conceal scope. A grouped link must lead to the exact file inventory or owning section, and distinct stores must remain distinguishable without reading a full path.

## 4. Trace and Readability Verification

- Check front-to-detail trace: every in-scope item and confirmed choice in the opening has an owning design section or plan Task. Catch a dropped `.agents/` item even when the opening lists it.
- Check detail-to-front trace: every stakeholder-level choice or scope item introduced in detail appears in the opening as confirmed or open. If it does not, stop and ask before approval or implementation; a small internal builder choice is not a new stakeholder decision.
- Review the actual document opening, not just this rule's wording: reject dense multi-topic blocks, long visible paths, unnecessary inline-code runs, and a duplicate review summary. Check links and scope/decision coverage after moving detail.
- For presentation changes, compare a bounded consuming-agent document probe against the reported failure case before and after the change. Keep historical originals read-only; label generated probes non-final and report observed failures separately from declaration tests.
- Prefer concise text. Add a small Mermaid or ASCII diagram only when it clarifies a real relationship or sequence. Never auto-create interactive HTML; do not present an unmeasured token or time saving as evidence.

This rule owns the spec/plan reading hierarchy and two-way trace, not generic Markdown syntax. Existing decision gates govern when to plan and when to ask; existing Markdown standards govern physical layout. Static wiring, phrase assertions, or one successful probe do not prove host runtime compliance or user-perceived readability.
