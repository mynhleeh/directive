# Knowledge Visualizer Architecture Reference

Clean single-theme tokens, SVG clarity rules, `file://`-safe packaging rules, and minimal skeletons for interactive diagrams and steppers.

## 1. Single Light Palette (`Paper Clarity`)

Keep typography and colors minimal so diagrams remain easy to read and never compete with dense UI chrome.

- Rely exclusively on OS system fonts (`system-ui`, `ui-monospace`) and inline `<svg>` primitives (`0` web font or CSS/icon CDNs).
- Use one clean light palette across all outputs. Never generate dark/light theme toggles, gradients, glassmorphism, or glow filters unless the user explicitly asks for dark mode.

| Token | Value | Semantic Role |
| --- | --- | --- |
| `--bg-canvas` | `#f8fafc` | Page background |
| `--bg-surface` | `#ffffff` | Diagram card & note container |
| `--bg-tint` | `#f1f5f9` | Hover & subtle block fill |
| `--border` | `#cbd5e1` | Card & node borders |
| `--text` | `#0f172a` | Primary headings & diagram labels |
| `--muted` | `#475569` | Secondary captions |
| `--wire` | `#94a3b8` | Inactive connector strokes |
| `--accent` | `#0284c7` | Active node / active flow highlight (max `1` primary accent) |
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

1. **Viewport & Block Budget:** Give the `<svg>` stage at least `65%` of visual weight. Limit each visible diagram to `<= 7-9` primary blocks (`>= 12px` text). If a system has more sub-stages, group coarse phases or split them into separate requested tabs rather than shrinking fonts.
2. **Concise Inside-Diagram Data:** Keep lookup tables or queue previews inside SVG compact (`2-4` illustrative rows max). Put longer attribute descriptions into the click-to-inspect note strip rather than cramming full tables between wires.
3. **Orthogonal Non-Crossing Wires:** Route paths along dedicated horizontal/vertical corridors (`M x1 y1 L x2 y2`) with `>= 18-24px` spacing from block edges and text labels. Anchor arrowheads cleanly on outer borders so markers never overlap inside labels.
4. **Multi-SVG Visibility Safety:** Always wrap switchable `<svg>` elements inside `<div class="stage-panel">` containers and toggle both wrapper `hidden` attribute and `style.display`, paired with `[hidden] { display: none !important; }` in CSS (`SVGSVGElement.hidden` alone can fail to hide in some browsers).

## 3. Archetype 1: Concept / Flow Explorer (Default for Diagrams & Models)

Use when the reader needs to inspect components, data transforms, or multi-stage architecture flows without time-stepped mutation.

### Minimal Skeleton

- Include **only**: compact header -> optional view tabs (ONLY if multiple source views were requested) -> single clean `<svg>` stage -> `1` compact click-to-inspect note bar (`2-3` concise lines).

```html
<main data-kv-archetype="diagram">
  <header class="kv-head">
    <h1>Service Request Pipeline</h1>
    <p class="kv-sub">Click any block to inspect its input, rule, and output.</p>
  </header>
  <section class="kv-card">
    <div class="stage-panel" id="panel-main">
      <svg viewBox="0 0 760 220" xmlns="http://www.w3.org/2000/svg">
        <g data-node="gateway" tabindex="0" role="button" aria-label="API Gateway"></g>
        <g data-node="limiter" tabindex="0" role="button" aria-label="Rate Limiter"></g>
        <g data-node="worker" tabindex="0" role="button" aria-label="Upstream Worker"></g>
      </svg>
    </div>
    <div class="kv-note" id="inspector" aria-live="polite">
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
2. Emit **only** `Prev` (`data-kv-control="prev"`), step counter (`Step i / N`), `Next` (`data-kv-control="next"`), and optional `Reset` (`data-kv-control="reset"`).
3. Include a compact state table (`<= 4` columns) only when tracking changing registers, queues, or buffer entries directly clarifies the step transition.

```html
<main data-kv-archetype="stepper">
  <header class="kv-head">
    <h1>Retry + Circuit Breaker Transitions</h1>
  </header>
  <div class="kv-controls">
    <button type="button" id="btn-prev" data-kv-control="prev">Prev</button>
    <span id="step-counter">Step 1 / 4</span>
    <button type="button" id="btn-next" data-kv-control="next">Next</button>
  </div>
  <section class="kv-card">
    <svg id="stage" viewBox="0 0 760 240" xmlns="http://www.w3.org/2000/svg"></svg>
    <p class="kv-note" id="step-summary"></p>
  </section>
</main>
```

## 5. Opt-In Extensions (Add ONLY When Explicitly Requested)

Default outputs MUST omit all extensions below unless matching prompt criteria appear verbatim or unmistakably in the user's request:

| Extension | Observable Prompt Trigger | Minimal Implementation Rule |
| --- | --- | --- |
| **Prediction Lock** | User asks for prediction check before seeing next step (`predict`, `dự đoán trước`) | Add `data-kv-control="predict"` checkbox + inline hypothesis choice before advancing `Next` |
| **Quiz / Practice Panel** | User explicitly asks for quiz questions (`quiz`, `MCQ`, `trắc nghiệm`, `câu hỏi`) | Add a clean compact question block below or in a dedicated tab; never invent questions unprompted |
| **Variant / Edge Presets** | User asks to compare variants or test failure/edge scenarios (`so sánh`, `edge case`, `fault case`) | Add minimal preset selector pills reusing the exact same `<svg>` stage |
| **Theme Switcher** | User explicitly asks for dark mode or light/dark switching | Add `[data-theme="dark"]` tokens only when asked |

## 6. Packaging & `file://` CORS Rules

Browsers apply null-origin CORS blocks when local `.html` files are opened directly over `file://`:

| Packaging | When to Select | File Layout | Script & Data Loading |
| --- | --- | --- | --- |
| `single` (Default) | Self-contained diagram or stepper | `<scope>/references/<slug>.html` | Inline `<style>`, inline `<script>`, embedded JS literals |
| `modular` (Optional) | Large multi-file bundle split by user/project | `<scope>/references/<slug>/index.html`, `styles.css`, `app.js` | `<link rel="stylesheet" href="styles.css">` + classic `<script defer src="...">` via `window.KVApp` |

- Never use `<script type="module">`, ES `import`/`export`, `fetch()`, `XMLHttpRequest`, or `..` parent traversal.
- Wrap optional `localStorage` calls inside `try { ... } catch (_) {}`.
