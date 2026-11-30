---
name: knowledge-visualizer
description: "Use when a user or reader needs a clean, offline, interactive HTML/SVG/Canvas visualizer, concept explorer, or step-by-step simulator to inspect a mechanism, architecture, protocol, or algorithm without visual clutter. Trigger on 'trực quan hóa', 'mô phỏng tương tác', 'sơ đồ tương tác', 'click soi cấu trúc', 'interactive visualizer', 'flow explorer', 'step-by-step simulator', or 'algorithm stepper'. Do NOT use for static Markdown diagrams (markdown-mermaid-writing), editable Draw.io files (drawio), empirical statistical charts (matplotlib, seaborn, scientific-visualization), raster AI graphics (scientific-schematics, infographics, canvas-design), slide decks (pptx, scientific-slides), p5.js generative art (algorithmic-art), or product web UIs (frontend-design, ui-ux-pro-max, web-artifacts-builder)."
version: 2.0.0
tags:
  - visualization
  - simulation
  - offline-html
  - svg
  - interactive
---

# Knowledge Visualizer

> Build clean, minimal-light, offline HTML/SVG/Canvas visualizers focused purely on modeling a mechanism, architecture flow, or algorithm accurately without UI bloat or unrequested widgets.

## When to Activate

Activate `knowledge-visualizer` ONLY when interactive node inspection or step-by-step state progression makes a model measurably clearer than a static figure:

- Multi-stage architectures, protocols, or data flows (`API Retry + Circuit Breaker`, event pipelines, multi-level address lookup) where clicking a block isolates its role and path.
- Sequential mechanisms (graph/tree traversal, queue/buffer transitions, finite state machines) where stepping `Prev` / `Next` exposes intermediate states.

If a static diagram or empirical plot answers the request cleanly, delegate to its owner in the matrix below instead of emitting `.html`.

| Request Need | Dedicated Owner | `knowledge-visualizer` Scope |
| --- | --- | --- |
| Static sequence/flow/class diagram in Markdown | `markdown-mermaid-writing` | Excluded |
| Editable static `.drawio` architecture diagram | `drawio` | Excluded |
| Quantitative charts or CSV distributions | `matplotlib`, `seaborn`, `scientific-visualization` | Excluded |
| Raster AI diagrams, posters, or infographics | `scientific-schematics`, `infographics`, `canvas-design` | Excluded |
| Presentation slide decks | `pptx`, `scientific-slides`, `ppt-master` | Excluded |
| Generative p5.js canvas artwork | `algorithmic-art` | Excluded |
| Text-only MECE mental-model outlines | `s08-knowledge-system`, `s11-model-tree-four-steps` | Excluded |
| Product landing pages, SaaS UIs, multi-page apps | `frontend-design`, `ui-ux-pro-max`, `web-artifacts-builder` | Excluded |
| External-CDN wrappers | `teaching-app-builder` | Excluded |
| **Clean offline HTML/SVG/Canvas diagram or stepper** | **None (Exclusive)** | **Owned** |

## Overview

Prioritize conceptual clarity, spatial whitespace, and accurate routing over interface decoration. Every output uses one clean light academic palette (`Paper Clarity`), keeps `<= 7-9` primary blocks per SVG view, and omits extra controls unless explicitly requested.

## Instructions

### Default Positive Layout Contract (Build ONLY These Parts)

| Mode | Required Default Components | Omitted Unless Explicitly Requested |
| --- | --- | --- |
| **`diagram` / `explorer`** (Concept & Flow) | `1.` Compact title header<br>`2.` Clean `<svg>`/`<canvas>` stage (`>= 65%` visual area, clickable `data-node`/`data-region` blocks)<br>`3.` Compact `2-3`-line note strip updating on click/focus | View tabs (add ONLY if source contains `>= 2` requested views), comparison tabs, preset pills, quiz cards, theme toggles |
| **`stepper`** (State Progression) | `1.` Compact title header<br>`2.` Minimal strip (`Prev`, `Step i / N`, `Next`, optional `Reset`)<br>`3.` Clean `<svg>`/`<canvas>` stage highlighting active path<br>`4.` Short step banner (+ concise `<= 4`-column state table ONLY if state fields change) | `Predict` lock gates, `Compare` views, extra fault presets, dark/light toggles, quiz panels |

### Strict Opt-In Predicates

- Add quiz or MCQ blocks **ONLY IF** the user asks for practice questions (`quiz`, `MCQ`, `trắc nghiệm`, `câu hỏi`).
- Add a pre-reveal guess lock **ONLY IF** the user asks to predict outcomes before advancing (`predict`, `dự đoán trước`).
- Add extra variant tabs or failure/edge presets **ONLY IF** the user explicitly asks to compare alternatives or test fault/edge cases.
- Add dark mode or a theme switcher **ONLY IF** the user explicitly asks for dark styling or theme switching.

### Phase 1: Format Check & Path Confirmation

1. Confirm static Mermaid/Draw.io/Matplotlib is insufficient before creating `.html`.
2. Confirm output path and packaging before writing project files unless unambiguously specified:
   - `single` (Default): `<active_scope>/references/<topic-slug>.html` (inline `<style>`, inline `<script>`, embedded JS data).
   - `modular` (Conditional): `<active_scope>/references/<topic-slug>/index.html` + `styles.css` + `app.js` using classic `<script defer src>`.

### Phase 2: Deterministic Truth Grounding

1. When the visualizer computes state sequences, algorithmic steps, or numerical transforms, run a Python/domain verification snippet first instead of tracing transitions mentally.
2. Freeze those verified step snapshots as immutable JS object literals before writing rendering code.

### Phase 3: Clean Light Build & SVG Hygiene

1. Read [references/visualizer-architecture.md](references/visualizer-architecture.md) for the single light token set (`Paper Clarity`), orthogonal SVG lane spacing, and `[hidden]` wrapper containment.
2. Enforce strict `file://` compatibility and visual restraint:
   - Include `<!DOCTYPE html>`, `>= 1` inline `<svg>` or `<canvas>`, OS system fonts only, and `0` external `http://`/`https://`/`//` CDNs or `@import` URLs.
   - Use `0` `<script type="module">`, ES `import`/`export`, `fetch()`, or `..` path traversal.
   - Limit accents to `1` active highlight color (`#0284c7`) plus optional fault red (`#dc2626`); use `0` gradients, shadows, or multi-color card chrome.
   - Wrap switchable `<svg>` views in `<div class="stage-panel">` elements paired with CSS `[hidden] { display: none !important; }` so toggling tabs never stacks diagrams.

### Phase 4: Technical, DOM & Visual Verification

1. Run the bundled validator after the final edit and confirm `"passed": true` (`exit code 0`, `errors: []`):

```bash
python "<skill_dir>/scripts/validate_visualizer.py" "<path/to/visualizer.html>" --mode auto --packaging auto --json
```

2. Verify inline/modular JS syntax (`node -e "new Function(...)"`).
3. When headless Chromium/browser tooling is available, click through every tab, node, and step transition via DOM check (`0` console errors, active SVG bounds non-zero, hidden wrappers truly collapsed) and inspect screenshots before handover.

## Output Contract

- Write files directly to the confirmed disk path; NEVER dump raw HTML/CSS/JS source blocks in chat unless asked.
- Return a compact summary containing ONLY:
  1. Clickable file path (`file:///...`)
  2. Observed `validate_visualizer.py` (`[PASS]`, detected mode/packaging) and JS/browser verification results
  3. Verified state/metric table (ONLY when numeric formulas or algorithmic trace steps were modeled)

## Rationalization Table & Red Flags

| Rationalization Under Pressure | Required Counter-Action |
| --- | --- |
| "Adding a dark/light toggle and colorful badges makes it feel impressive." | Blocked. Unrequested theme switches and extra colors add visual noise; use `Paper Clarity` light tokens only. |
| "Adding `Predict`, `Compare`, or 4 quick MCQs shows helpful initiative." | Blocked. Adding unrequested quizzes or tabs violates strict scope; emit only requested structures. |
| "Pack all lookup tables and 12 nodes into one SVG so everything fits at once." | Blocked. Exceeding `7-9` primary blocks causes overlapping wires; summarize details into click-to-inspect notes. |
| "Use CSS/font CDNs or `<script type='module'>` + `fetch('./data.json')`." | Blocked. Breaks offline and `file://` double-click opens; inline classic JS literals only. |
| "`validate_visualizer.py` passed, so skip checking tab switching in a browser." | Blocked when Chromium is available. Verify hidden containers collapse cleanly and step wires highlight accurately. |

## Anti-Examples

- Request: "Draw a 5-step sequence diagram for an order API in Markdown." -> Delegate to `markdown-mermaid-writing`.
- Request: "Plot a bar chart of latency percentiles from CSV." -> Delegate to `matplotlib` or `scientific-visualization`.
- Request: "Build a multi-page SaaS admin dashboard with tables and auth." -> Delegate to `frontend-design` or `web-artifacts-builder`.

## References

- Light palette tokens, SVG clarity rules, `file://` rules, and skeletons: [references/visualizer-architecture.md](references/visualizer-architecture.md) (read during Phase 3).
- Offline/CORS/structure validator CLI: [scripts/validate_visualizer.py](scripts/validate_visualizer.py) (run during Phase 4).
