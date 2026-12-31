# Spec and Plan Checklist

Use when reviewing execution design specs, implementation plans, task breakdowns, or verification plans before execution begins.

## 1. Human Reviewability (Target Review Language)

- The opening presents context, goal, in/out scope, confirmed vs. open decisions, primary risks, verification path, and an explicit approval boundary in short, scannable blocks in the target project's review language.
- Opening prose avoids dense inline-code clutter, long repeated directory chains, and task-by-task recaps; grouped short links lead to exact file maps or owning sections.
- Each paragraph or bullet conveys one clear idea without chaining unrelated clauses together.

## 2. Two-Way Traceability

- **Front-to-detail trace:** every in-scope item, confirmed decision, and builder call listed in the opening maps to an owning design section or implementation task (catch silently dropped items).
- **Detail-to-front trace:** every stakeholder-level choice, scope change, or constraint introduced in technical detail appears in the opening as confirmed or open (escalate hidden decisions as Bucket 2 `needs_decision`).

## 3. Exact Coordinates, Interfaces, and Scope

- File maps and task file blocks name exact repository-relative paths, actions (create, modify, copy, delete, regenerate), and unchanged files explicitly guarded.
- Consumed and produced interfaces (signatures, names, schemas, frontmatter keys, placeholders) match verbatim across neighboring tasks.
- Scope avoids unrequested churn, speculative abstractions, or unrelated pre-existing dead-code sweeps.
- **Prune-Before-Add:** Check whether redundant docs, skill copies, stale locks/worktrees, or overlapping rules can be subtracted or merged before introducing new artifacts.
- **Anti-Bloat sizing:** Keep length and ceremony proportional to decision risk with 0 padded recaps, duplicate prose across spec/plan/rules, or phrase-locking test specs.

## 4. Decision Boundaries and Edge Cases

- Unconfirmed defaults are never marked decided; unresolved trade-offs pause for human choice instead of relying on silent assumptions.
- Uncovered input classes or failure modes implied by the spec (empty inputs, encoding or EOL mismatches, missing optional copies, partial states, concurrency, boundary counts) are listed and mapped to owning tests.
- Builder-settled minor calls are explicitly labeled as proposals for glance review, never disguised as user approvals.

## 5. Verification Path and Artifact Hygiene

- Every task ends with an independently checkable deliverable, concrete test assertion or verification command, and explicit expected output.
- Disposable execution specs or plans distinguish themselves from canonical living documentation and confirmed domain rules.
- Static verification checks are distinguished honestly from live runtime activation or behavioral verification.
- Example links or path placeholders inside documentation templates stay wrapped in fenced code blocks:

```markdown
Example link inside a fenced block: [label](target.md)
```
