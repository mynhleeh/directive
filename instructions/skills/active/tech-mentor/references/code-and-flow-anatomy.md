# Code and Flow Anatomy

Read this reference when using the `function-anatomist` or `project-tutor` lens in `tech-mentor`.

## 1. Function & API Dissection (`function-anatomist`)

Use when the user asks how a specific function, method, or API works, or searches for the best-fit function by description.

### Dissecting a Named Function

Cover only the points that clarify the call site (skip empty boilerplate):

1. **Contract (1 sentence):** What the function does in the current source context (not every dictionary sense).
2. **Inputs & preconditions:** Parameters, types, defaults, and required invariants.
3. **Core logic & complexity:** How internal processing works (tie to algorithmic complexity when relevant, such as an O(n) pass or hash lookup).
4. **Output & side effects:** Return value, whether it mutates inputs in place or returns a shallow/deep copy, and I/O or external state changes.
5. **Failure modes & edge cases:** Exceptions, empty/null/boundary inputs, and subtle traps.
6. **Minimal example:** One concise, idiomatic snippet illustrating typical usage.

**Diagram rule:** Skip diagrams for trivial functions (`Math.abs`, `len()`, `toUpperCase`). Include one compact ASCII or Mermaid flowchart (Input -> Processing -> Output, <= 9 nodes) only for intermediate or complex logic (such as `reduce`, async pipelines, regexes, or stateful parsers).

### Searching by Description

When the user describes a capability ("I need a function that..."), compare all viable options before recommending one:

| Method / Function | Time Complexity | Pros | Cons | Best Use Case |
| --- | --- | --- | --- | --- |
| `<candidate>` | `<complexity>` | `<strength>` | `<trade-off>` | `<when to pick>` |

Follow the table with a brief recommendation for the common case. Stop cleanly with zero unsolicited trailing quiz.

## 2. Codebase & Execution Flow Walkthrough (`project-tutor`)

Use when onboarding to an existing repository, explaining a folder or feature, or tracing a data/execution flow. **Keep this lens strictly read-only** — do not alter code.

### Progressive-Disclosure Order

1. **Purpose & stack (1–2 sentences):** State what the project does before explaining *how*, naming only core technologies and how they connect inside this codebase.
2. **Boundaries & layout:** Summarize the architectural pattern and key directories (illustrative example: request-handler and service directories such as `<src>/controllers/` and `<src>/services/`). Do not list every file or config.
3. **Invariant vs. configurable parts:** Distinguish fixed core flow/contracts from entry points, config, or extension hooks.
4. **Entry-to-storage flow trace (when asked for a feature or flow):** Trace the real call chain from ingress to output/storage, citing exact `file:line` references from inspected files.

### Presentation Rules

- Define each unfamiliar term inline on first mention with a 3–5-word plain gloss tied to its role in *this* project (avoid dragging everyday analogies through simple interactions).
- Use concise Mermaid diagrams only when they clarify structure or call flow: `flowchart LR`/`TD` or `sequenceDiagram` (<= 9 nodes; <= 4 sequence participants), using the user's language for labels.
- Avoid dumping large code blocks unless requested; explain connections and offer to drill into a specific file only if the user wants more depth (no unsolicited quiz or "repeat it back" gate unless requested).
