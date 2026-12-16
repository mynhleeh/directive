# Interactive Visualizer Architecture Reference

Clean single-theme tokens, SVG clarity rules, `file://`-safe packaging rules, and minimal skeletons for interactive diagrams, steppers, and unified concept/system maps. Use `data-iv-*` attributes on new outputs (`validate_visualizer.py` retains backward compatibility with `data-kv-*`).

## 1. Single Light Palette (`Paper Clarity`)

Keep typography and colors minimal so diagrams remain easy to read and never compete with dense UI chrome.

- Rely exclusively on OS system fonts (`system-ui`, `ui-monospace`) and inline `<svg>` primitives (`0` web font or CSS/icon CDNs).
- Use one clean light palette across all outputs. Never generate dark/light theme toggles, gradients, glassmorphism, or glow filters unless the user explicitly asks for dark mode.

| Token | Value | Semantic Role |
| --- | --- | --- |
| `--bg-canvas` | `#f8fafc` | Page background |
| `--bg-surface` | `#ffffff` | Diagram card & note container |
| `--bg-tint` | `#f1f5f9` | Hover & subtle block/group fill |
| `--border` | `#cbd5e1` | Card, group & node borders |
| `--text` | `#0f172a` | Primary headings & diagram labels |
| `--muted` | `#475569` | Secondary captions & metadata |
| `--wire` | `#94a3b8` | Inactive connector strokes |
| `--accent` | `#0284c7` | Active node / active flow / incident cross-link highlight (max `1` primary accent) |
| `--err` | `#dc2626` | Fault, timeout, or invalid transition branch (use only when failure branches exist) |

```css
:root {
  --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-mono: ui-monospace, "Cascadia Code", Consolas, monospace;
  --bg-canvas: #f8fafc;
  --bg-surface: #ffffff;
  --bg-tint: #f1f5f9;
  --border: #cbd5e1;
  --text: #0f172a;
  --muted: #475569;
  --wire: #94a3b8;
  --accent: #0284c7;
  --err: #dc2626;
}

[hidden] { display: none !important; }
```

## 2. SVG Clarity & Wire Accuracy Contract

Treat legibility and accurate routing as first-class constraints:

1. **Viewport & Block Budget:** Give the `<svg>` stage at least `65%` of visual weight. For `diagram`, `explorer`, and `stepper` modes, limit each visible diagram to `<= 7-9` primary blocks (`>= 12px` text). For larger interconnected graphs (`>= 10` nodes across multiple groups), use **Archetype 3 (`map`)** on `1` unified pan/zoom plane with collapsible groups instead of shrinking fonts or splitting into isolated tabs.
2. **Concise Inside-Diagram Data:** Keep lookup tables or queue previews inside SVG compact (`2-4` illustrative rows max). Put longer attribute descriptions into the click-to-inspect note strip rather than cramming full tables between wires.
3. **Orthogonal Non-Crossing Wires:** Route paths along dedicated horizontal/vertical corridors (`M x1 y1 L x2 y2`) with `>= 18-24px` spacing from block edges and text labels. Anchor arrowheads cleanly on outer borders so markers never overlap inside labels.
4. **Multi-SVG Visibility Safety:** Always wrap switchable `<svg>` elements inside `<div class="stage-panel">` containers and toggle both wrapper `hidden` attribute and `style.display`, paired with `[hidden] { display: none !important; }` in CSS (`SVGSVGElement.hidden` alone can fail to hide in some browsers).

## 3. Archetype 1: Concept / Flow Explorer (Default for Diagrams & Models)

Use when the reader needs to inspect components, data transforms, or multi-stage architecture flows without time-stepped mutation.

### Minimal Skeleton

- Include **only**: compact header -> optional view tabs (ONLY if multiple source views were requested) -> single clean `<svg>` stage -> `1` compact click-to-inspect note bar (`2-3` concise lines).

```html
<main data-iv-archetype="diagram">
  <header class="iv-head">
    <h1>Service Request Pipeline</h1>
    <p class="iv-sub">Click any block to inspect its input, rule, and output.</p>
  </header>
  <section class="iv-card">
    <div class="stage-panel" id="panel-main">
      <svg viewBox="0 0 760 220" xmlns="http://www.w3.org/2000/svg">
        <g data-node="gateway" tabindex="0" role="button" aria-label="API Gateway"></g>
        <g data-node="limiter" tabindex="0" role="button" aria-label="Rate Limiter"></g>
        <g data-node="worker" tabindex="0" role="button" aria-label="Upstream Worker"></g>
      </svg>
    </div>
    <div class="iv-note" id="inspector" aria-live="polite">
      <strong id="note-title">Overview</strong>
      <p id="note-body">Select a node on the diagram to trace its transformation.</p>
    </div>
  </section>
</main>
```

Bind both `click` and `Enter`/`Space` keydown on `[data-node]` so mouse and keyboard navigation toggle `.is-active` on the selected node + connected wires and update `#note-title` / `#note-body`.

## 4. Archetype 2: Mechanism Stepper (State Changes Over Time)

Use only when step-by-step progression (`Prev` / `Next`) reveals intermediate state transitions that a static flow view cannot make clear.

### Minimal Control Strip & Pure Step Data

1. Separate deterministic calculation from DOM rendering: build an immutable `STEPS` array (`[{ id, title, activeNodes, activeWires, faultNodes, summary, stateRows }]`) verified beforehand by script.
2. Emit **only** `Prev` (`data-iv-control="prev"`), step counter (`Step i / N`), `Next` (`data-iv-control="next"`), and optional `Reset` (`data-iv-control="reset"`).
3. Include a compact state table (`<= 4` columns) only when tracking changing registers, queues, or buffer entries directly clarifies the step transition.

```html
<main data-iv-archetype="stepper">
  <header class="iv-head">
    <h1>Retry + Circuit Breaker Transitions</h1>
  </header>
  <div class="iv-controls">
    <button type="button" id="btn-prev" data-iv-control="prev">Prev</button>
    <span id="step-counter">Step 1 / 4</span>
    <button type="button" id="btn-next" data-iv-control="next">Next</button>
  </div>
  <section class="iv-card">
    <svg id="stage" viewBox="0 0 760 240" xmlns="http://www.w3.org/2000/svg"></svg>
    <p class="iv-note" id="step-summary"></p>
  </section>
</main>
```

## 5. Archetype 3: Unified Concept / System Graph (`map`)

Use when modeling a large multi-group system, dependency graph, research synthesis, or full-course concept map (`>= 10` nodes spanning multiple interconnected clusters) where isolated tabs break cross-group continuity.

### Anti-Spiderweb & Continuity Rules

1. **Single Unified Plane:** Render every group, node, and cross-link inside **one** `<svg>` (or `<canvas>`) wrapped in a transformable `#viewport` layer (`translate(tx, ty) scale(k)`). Never split chapters or modules into separate hidden tabs.
2. **Collapsible Groups:** Keep every group toggleable on click (and via `Expand All` / `Collapse All`). When total nodes are large (`>= 25`), start groups collapsed to compact cluster pills showing node counts (for `~12-24` nodes, expanded by default with clean lane spacing is fine). When a group collapses, hide its child nodes and reroute or summarize any incident cross-links onto the group header anchor so links remain visible without dangling lines.
3. **Cross-Link Highlighting & Dimming:** Draw cross-group edges (`data-edge`) with a subtle dashed stroke (`--wire`, default `opacity: 0.35`). When the user selects a node or group, highlight **only** its incident edges in `--accent` (`#0284c7`, `opacity: 1`, `stroke-width: 2`) and dim unrelated edges (`opacity: 0.12-0.18`) and unrelated nodes (`opacity: 0.45`). Clicking empty canvas or pressing `Escape` clears the selection.
4. **Legibility & Camera Controls:** Keep node labels `>= 12px` at default zoom (`k = 1`). Support mouse-wheel zoom around the cursor (clamped, e.g., `0.35-2.5`), pointer-drag pan on the stage background, `Zoom In`, `Zoom Out`, `Fit` (recompute scale/offset to frame visible bounds), and optional compact **camera-jump buttons** for top-level groups that center and frame the chosen group cleanly.
5. **Respect Host Non-Spoil Locks:** Never hide unrevealed exam answers or locked solutions inside node `summary`/`details` payloads during active `GUIDED`/`PRACTICE` sessions.

### Minimal Skeleton

```html
<main data-iv-archetype="map">
  <header class="iv-head">
    <h1>Unified System Architecture Map</h1>
    <p class="iv-sub">Drag to pan, scroll to zoom, click a group to toggle, or select a node to trace cross-links.</p>
  </header>
  <div class="iv-toolbar">
    <button type="button" data-iv-control="zoom-in">Zoom In</button>
    <button type="button" data-iv-control="zoom-out">Zoom Out</button>
    <button type="button" data-iv-control="fit">Fit</button>
    <button type="button" data-iv-control="expand">Expand All</button>
    <button type="button" data-iv-control="collapse">Collapse All</button>
    <span class="iv-jumps" id="group-jumps" aria-label="Jump to group"></span>
  </div>
  <section class="iv-map-layout">
    <div class="iv-stage-wrap">
      <svg id="map-stage" viewBox="0 0 1200 720" xmlns="http://www.w3.org/2000/svg">
        <g id="viewport">
          <g id="layer-edges"></g>
          <g id="layer-groups"></g>
        </g>
      </svg>
    </div>
    <aside class="iv-inspector" id="inspector" aria-live="polite">
      <strong id="inspector-title">Overview</strong>
      <p id="inspector-group"></p>
      <p id="inspector-body">Select any node to inspect its role and connected dependencies.</p>
      <ul id="inspector-links"></ul>
    </aside>
  </section>
</main>
```

Tag rendered SVG cluster containers with `data-group="<id>"`, interactive nodes with `data-node="<id>"` (`tabindex="0"`, `role="button"`), and edges with `data-edge="<id>"` (plus `data-source`, `data-target`, and `data-kind="intra|cross"`).

## 6. Opt-In Extensions (Add ONLY When Explicitly Requested)

Default outputs MUST omit all extensions below unless matching prompt criteria appear verbatim or unmistakably in the user's request:

| Extension | Observable Prompt Trigger | Minimal Implementation Rule |
| --- | --- | --- |
| **Prediction Lock** | User asks for prediction check before seeing next step (`predict`, `dự đoán trước`) | Add `data-iv-control="predict"` checkbox + inline hypothesis choice before advancing `Next` |
| **Quiz / Practice Panel** | User explicitly asks for quiz questions (`quiz`, `MCQ`, `trắc nghiệm`, `câu hỏi`) | Add a clean compact question block below or in a dedicated tab; never invent questions unprompted |
| **Variant / Edge Presets** | User asks to compare variants or test failure/edge scenarios (`so sánh`, `edge case`, `fault case`) | Add minimal preset selector pills reusing the exact same `<svg>` stage |
| **Theme Switcher** | User explicitly asks for dark mode or light/dark switching | Add `[data-theme="dark"]` tokens only when asked |

## 7. Packaging & `file://` CORS Rules

Browsers apply null-origin CORS blocks when local `.html` files are opened directly over `file://`:

| Packaging | When to Select | File Layout | Script & Data Loading |
| --- | --- | --- | --- |
| `single` (Default) | Self-contained diagram, stepper, or map | `<scope>/references/<slug>.html` | Inline `<style>`, inline `<script>`, embedded JS literals |
| `modular` (Optional) | Large multi-file bundle split by user/project | `<scope>/references/<slug>/index.html`, `styles.css`, `app.js` | `<link rel="stylesheet" href="styles.css">` + classic `<script defer src="...">` via `window.IVApp` |

- Never use `<script type="module">`, ES `import`/`export`, `fetch()`, `XMLHttpRequest`, or `..` parent traversal.
- Wrap optional `localStorage` calls inside `try { ... } catch (_) {}`.
