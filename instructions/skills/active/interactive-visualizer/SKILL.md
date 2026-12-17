---
name: interactive-visualizer
domain: visualization
description: "Use when a user needs an offline interactive HTML/SVG/Canvas visualizer, concept explorer, step-by-step simulator, or pan/zoom system map for architecture, algorithms, protocols, research, or coursework. Triggers on 'trực quan hóa', 'mô phỏng tương tác', 'sơ đồ tương tác', 'interactive visualizer', 'interactive map', 'pan/zoom graph', or 'algorithm stepper'. Do not use for static diagrams, charts, slide decks, raster AI art, text outlines, or product web UIs."
version: 3.1.0
tags:
  - visualization
  - simulation
  - concept-map
  - offline-html
  - svg
  - interactive
---

# Interactive Visualizer

Builds clean, minimal-light (Paper Clarity), offline HTML/SVG/Canvas visualizers using `data-iv-*` attributes (`validate_visualizer.py` also accepts legacy `data-kv-*`) focused strictly on modeling a mechanism, flow, algorithm, or interconnected multi-group map without UI bloat or unrequested widgets.

## 1. Scope & Activation

Activate **only** when interactive node inspection, step-by-step state progression, or unified pan/zoom graph navigation makes a model measurably clearer than a static figure:

- **`diagram` / `explorer`:** Multi-stage architectures, protocols, or data flows (<= 7–9 primary blocks) where clicking a block isolates its role and path.
- **`stepper`:** Sequential mechanisms (traversals, queues, finite state machines) where **Prev** / **Next** exposes intermediate states.
- **`map`:** Larger interconnected multi-group systems, dependency graphs, or concept maps (>= 10 nodes across multiple groups) where 1 unified pan/zoom plane with collapsible groups (<= 7–9 visible top-level groups when collapsed) preserves continuity better than isolated tabs.

**Do not activate for** (use a dedicated work-kind workflow or static format instead of `.html`):

- Static Markdown flow, sequence, or class diagrams (such as static Mermaid diagrams).
- Editable static diagram files, empirical statistical charts or CSV plots, or raster AI graphics/posters.
- Presentation slide decks, generative canvas artwork, or text-only structured concept outlines.
- Product landing pages, multi-page SaaS web apps, or external-CDN wrappers.

## 2. Content Boundaries (Non-Spoil & Self-Contained Copy)

- **Host Non-Spoil Lock:** When invoked inside an active step-by-step guided tutoring session, practice quiz, or withheld-key mock exam, omit unrevealed final answers, hidden grading keys, and locked future steps from inspector text, step banners, tooltips, and embedded JS literals until the host allows reveal.
- **Self-Contained Copy:** Unless the user explicitly asks for source citations, write all visible copy (titles, subtitles, labels, SVG text, `aria-label`, and inspector notes) so the visualizer stands on its own without internal source-document locators such as slide or page numbers, book or section pointers, embedded Q&A box labels, printed-key notes, or speaker remarks. When folding in clarifications or comparing simplified conventions against formal standards or exact mechanics, keep every real fact, label each side by semantic role rather than source document, and retain official standard names (such as ISO/IEC, IEEE, or RFC identifiers).

## 3. Default Layout Contract & Opt-In Predicates

Build **only** the default components listed below (details and HTML skeletons in `references/visualizer-architecture.md`):

| Mode | Required Default Components | Omitted Unless Explicitly Requested |
| --- | --- | --- |
| **`diagram` / `explorer`** | Compact header; clean `<svg>`/`<canvas>` stage (>= 65% area, clickable `data-node`/`data-region`); compact 2–3-line note strip | View tabs (only if >= 2 views requested), comparison tabs, preset pills, quiz cards, theme toggles |
| **`stepper`** | Compact header; minimal strip (**Prev**, Step i / N, **Next**, optional **Reset**); `<svg>`/`<canvas>` stage; short step banner (+ <= 4-column state table only if state fields change) | Predict lock gates, compare views, fault presets, theme toggles, quiz panels |
| **`map`** | Compact header; toolbar (**Zoom In**, **Zoom Out**, **Fit**, **Expand All**, **Collapse All** with `data-iv-control="zoom-in\|zoom-out\|fit\|expand\|collapse"`, optional group-jump buttons); **1** unified `<svg>`/`<canvas>` pan/zoom plane (>= 65% area) with collapsible groups (`data-group`), nodes (`data-node`), and edges (`data-edge`) with incident cross-link highlighting; compact inspector panel | Isolated per-chapter or per-domain tabs (these break cross-group continuity), quiz cards, theme toggles, analytics dashboards |

**Strict opt-in predicates:** Add each extension **only** when the user explicitly requests it (never unprompted):

- Quiz/MCQ panel: requested via "quiz", "MCQ", "trắc nghiệm", or "câu hỏi".
- Pre-reveal prediction lock: requested via "predict" or "dự đoán trước".
- Variant tabs or failure/edge presets: user explicitly asks to compare alternatives or test fault cases.
- Dark mode / theme switcher: user explicitly asks for dark styling or theme switching (Paper Clarity light remains the default).

## 4. Four-Phase Build Workflow

### Phase 1: Format Check & Path Confirmation

1. Confirm a static diagram (such as static Mermaid) or statistical plot is insufficient before creating `.html`.
2. Confirm output path, packaging (`single` vs. `modular`), and offline `file://` compatibility (0 external CDNs, 0 ES modules/`fetch`) before writing project files unless already specified:
   - `single` (default): `<output-dir>/<topic-slug>.html` (inline `<style>`, inline `<script>`, embedded JS data).
   - `modular` (conditional): `<output-dir>/<topic-slug>/index.html` + `styles.css` + `app.js` with classic `<script defer src>`.

### Phase 2: Deterministic Truth Grounding

When modeling state sequences, algorithmic steps, or numeric transforms, run a Python/domain verification snippet first instead of tracing mentally, then freeze verified snapshots as immutable JS literals.

### Phase 3: Clean Light Build & `file://` Hygiene

Read [references/visualizer-architecture.md](references/visualizer-architecture.md) for Paper Clarity tokens, orthogonal lane spacing, `[hidden]` wrapper containment, and the `map` skeleton. Enforce:

- `<!DOCTYPE html>`, >= 1 inline `<svg>` or `<canvas>`, OS system fonts only, and 0 external `http://`/`https://`/`//` CDNs or `@import` URLs.
- 0 `<script type="module">`, ES `import`/`export`, `fetch()`, `XMLHttpRequest`, or `..` path traversal.
- At most 1 active accent (`#0284c7`) plus optional fault red (`#dc2626`); 0 gradients, shadows, or multi-color card chrome.
- Wrap switchable `<svg>` views in `<div class="stage-panel">` with `[hidden] { display: none !important; }`.
- In `map` mode, render all groups and cross-links on **1** unified `<svg>` or `<canvas>` (`stage_svg_count + canvas_count == 1`, excluding small inline icons inside buttons/links/labels or `aria-hidden="true"`) with >= 12px labels at default zoom, pointer-drag pan, wheel/button zoom, **Fit**, collapsible groups, and incident edge highlighting.

### Phase 4: Technical, DOM & Visual Verification

1. Run the bundled validator after the final edit and require `"passed": true` (exit 0, `errors: []`):

```bash
python "<SKILL_DIR>/scripts/validate_visualizer.py" "<path/to/visualizer.html>" --mode auto --packaging auto --json
```

   Pass `--mode map` explicitly when verifying a unified map.
2. Check JS syntax (`node -e "new Function(...)"`) when Node.js is installed.
3. When headless browser tooling is available, exercise tabs, nodes, group toggles, zoom/fit, or step transitions (0 console errors, non-zero active SVG bounds, hidden wrappers collapsed) and inspect screenshots.

## 5. Output Contract

Write files directly to the confirmed path; never dump raw HTML/CSS/JS source in chat unless asked. Return only:

1. Clickable file path (`file:///...`).
2. Observed `validate_visualizer.py` (`[PASS]`, detected mode/packaging) and JS/browser check results.
3. Verified state/metric table (only when numeric formulas or algorithmic traces were modeled).

## 6. Rationalization Blockers

| Excuse / Pressure | Mandatory Rule |
| --- | --- |
| "Add an unrequested dark/light toggle or 4 quick MCQs to look impressive." | Blocked unless the user explicitly requested them (Section 3 opt-in predicates); Paper Clarity light is the default. |
| "Pack 18 nodes into a static `diagram` SVG, or split a 20-node cross-linked map into 4 isolated tabs." | Blocked. Keep `diagram`/`explorer`/`stepper` to <= 7–9 blocks; use `map` mode on 1 unified pan/zoom plane with collapsible groups. |
| "Draw a simple 5-step sequence diagram in Markdown as `.html`." | Use a static Markdown diagram instead; emit `.html` only when interactivity adds clarity. |
| "Use CSS/font CDNs or `<script type='module'>` + `fetch('./data.json')`." | Blocked. Breaks offline and `file://` opens; inline classic JS literals only. |
| "`validate_visualizer.py` passed, so skip browser DOM checks." | Blocked when headless browser tooling is available. |

## 7. References

- [references/visualizer-architecture.md](references/visualizer-architecture.md) — Paper Clarity tokens, SVG clarity rules, skeletons (`diagram`, `stepper`, `map`), and `file://` rules.
- [scripts/validate_visualizer.py](scripts/validate_visualizer.py) — Offline/CORS/structure validator CLI.
