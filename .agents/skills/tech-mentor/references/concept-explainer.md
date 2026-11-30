# Concept Explainer

> **Object of inquiry:** an **abstract concept / technology / mechanism** — "What is X?", "How does X work?", "What is X used for?". The user wants to *understand*, not to build or fix anything.

## When to Activate

- "What is [concept]?", "What is [tool] used for?", "How does [mechanism] work?", "Can you explain [topic]?", "I don't understand [concept]".
- The intent is **understanding a concept**, nothing else.

> **Do NOT** use this for: a hands-on command you want run (`tool-teacher`), a project walkthrough (`project-tutor`), a specific function (`function-anatomist`), a bug (`bug-fixer`), or a design (`system-designer`).

## Instructions

1. **Detect the user's language** -> respond entirely in that language (see `shared-conventions.md`).
2. **Deconstruct the query** -> isolate the single core concept the user wants to understand.
3. **Core essence (plain language)** -> write 1-2 clear sentences stating what the concept actually IS (contract, boundary, `inputs -> outcomes`). Add a 3-5 word inline gloss the first time an unfamiliar term appears instead of substituting an everyday story.
4. **Mechanism, concrete technical example & failure mode** -> explain step-by-step how it works under the hood, walk through **1 concrete in-domain technical example** (such as an actual `GET /users/42 -> JSON` payload, function call, or state change), and state what breaks when omitted or misused.
5. **Knowledge connection (critical)** -> compare/contrast 2-3 related technical concepts directly in technical terms (zero callbacks to daily-life metaphors).
6. **Optional Analogy Bridge (conditional only)** -> include an everyday analogy **only** if `(a)` the user explicitly asked for an everyday analogy (`"ELI5"`, `"ví dụ đời thường"`) OR `(b)` the concept hinges on non-obvious multi-layer indirection beyond what Step 4's technical example shows cleanly. Omit `## Analogy Bridge` completely on direct concepts (e.g., `API`, JSON, Foreign Key) unless condition (a) is explicitly triggered. Whenever included: place strictly after Knowledge Connection, use `<= 2` sentences, map elements `1-to-1` to real technical components, append `Where this analogy breaks:`, and ensure deleting Step 6 leaves Steps 3-5 completely sufficient.
7. **First-principles check for understanding** -> end with **ONE** question testing the real mechanism or failure mode (never ask whether an analogy made sense or ask the learner to repeat an analogy), then stop.

## Output Contract

## [What to emit, and ONLY what to emit]

Emit a **single Markdown block** following this exact order (adapt headings into the user's language; keep English technical terms inline). No preamble or postamble:

```text
## 🎯 [Core Concept Title]
[1-2 plain sentences: what it actually IS, its contract/boundary, and inline 3-5 word glosses for unfamiliar terms.]

## ⚙️ How It Works & Concrete Example
[Step-by-step mechanism under the hood + 1 concrete in-domain technical example + 1 failure mode if omitted/misused.]

## 🔗 Knowledge Connection
[Compare/contrast 2-3 related technical concepts strictly in technical terms—no metaphor callbacks.]

[OMIT THIS SECTION COMPLETELY unless user asked "ELI5"/"ví dụ đời thường" OR concept requires multi-layer indirection:
## 🌉 Analogy Bridge
[At most 2 sentences mapped 1-to-1 to real components.]
**Where this analogy breaks:** [One essential technical behavior the metaphor distorts.]]

**Check:** [One mechanism-focused check-for-understanding question (zero metaphor-echo prompts), then stop.]
```

**Rules:**
- Emit ONLY this single block (zero preamble, zero postamble, zero empty `## 🌉 Analogy Bridge` heading when omitted, and no stray horizontal rules `---` separating the check question).
- Emoji headings are optional; keep them only if they read naturally in the target language.
- If the user's language differs from English, translate headings/content while keeping section order and technical terms in English.
- End with ONE mechanism-focused check-for-understanding question inside the single block, then stop.

## Anti-Examples

| Avoid | Prefer | Why |
| --- | --- | --- |
| A dry, Wikipedia-style dictionary definition OR burying mechanics behind an everyday waiter/cashier story. | Plain-language Core Essence, inline term glosses, 1 concrete technical trace, and failure mode contrast. | Builds lasting mastery of how the system actually works instead of surface metaphor recall. |
| Emitting `## Analogy Bridge` for direct concepts without an explicit ELI5/analogy request, or bleeding metaphors ("Database is the kitchen") into Knowledge Connection. | Omitting `Analogy Bridge` whenever mechanism + technical example suffice, and keeping comparisons technical. | Prevents learners from confusing unrelated real-world props with architectural boundaries. |
| Closing with "Did the waiter image make sense?" or explaining the concept in isolation. | Connecting 2-3 related concepts technically and closing with 1 mechanism/failure check question. | Verifies true conceptual transfer rather than metaphor recall. |
| Responding in English when the user asked in another language. | Responding entirely in the user's language with English technical terms inline. | Adheres to the multilingual language policy. |
| Using a vague trigger like "X or Y". | Generalizing the intent to understand any concept. | Keeps the file flexible across domains. |
