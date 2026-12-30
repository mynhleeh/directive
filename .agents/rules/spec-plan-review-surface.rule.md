---
trigger: always_on
description: "Directive-only review opening for execution design specs and implementation plans; excludes other document types and preserves the existing approval and formatting owners."
---

# Spec-Plan Review Surface

**Priority 3:** This Directive-local rule is always loaded, but applies only while authoring or reviewing execution design specs and implementation plans, including those stored outside the repository. It applies to these execution documents only, not SRS, API specifications, or handover documents. Registration alone does not prove that either host applied the rule.

## 1. Human Review Opening

- Put a Vietnamese review opening before the English technical detail. Preserve literal paths, identifiers, and mandatory plan field labels in their original form.
- Ground the opening in verified context: the current state, what prompted the work, why the change matters, and its practical effect. Use one or two concrete task anchors (such as an affected file and a known omission); do not invent history or pad it with a task-by-task recap.
- Show the goal, exact in/out scope, confirmed and open stakeholder decisions, primary risks, verification path, and links or explicit pointers to the owning sections or Tasks.
- Aim for 250–350 words in the opening as a soft budget. If the decisions cannot fit without hiding scope or risks, split the decision review into coherent sequential units rather than silently shortening the contract.
- State the approval boundary in a separate “Bạn đang duyệt” line. Approval is approval of the listed decisions only; it never authorizes an unlisted choice in the detail.

## 2. Document Shape and Trace

- For implementation plans, keep the mandatory header in this exact order: Goal -> Architecture -> Tech Stack -> Spec -> Global Constraints -> Review Focus. Put “Bạn đang duyệt” after `Review Focus` and before `Tasks`; never add a competing cover before the required header. For execution design specs, put the opening before the detailed design without imposing the plan header.
- Check front-to-detail trace: every in-scope item and confirmed choice in the opening has an owning design section or plan Task. Catch a dropped `.agents/` item even when the opening lists it.
- Check detail-to-front trace: every stakeholder-level choice or scope item introduced in detail appears in the opening as confirmed or open. If it does not, stop and ask before approval or implementation; a small internal builder choice is not a new stakeholder decision.
- Prefer concise text. Add a small Mermaid or ASCII diagram only when it clarifies a real relationship or sequence. Never auto-create interactive HTML; do not present an unmeasured token or time saving as evidence.

This rule owns only the review surface and two-way trace. Existing decision gates govern when to plan and when to ask; existing Markdown standards govern physical layout. Static wiring or an illustrative sample is not evidence of host runtime compliance.
