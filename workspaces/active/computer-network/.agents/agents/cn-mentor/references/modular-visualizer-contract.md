# Modular Visualizer Contract

Workspace-specific architecture, registration API, and verification standard for `<live-workspace>/visualizers/` (kept exclusively in the external course workspace, never inside the git-tracked configuration repository). Pair this contract with the installed `interactive-visualizer` skill's Paper Clarity palette, `file://` hygiene, and host non-spoil lock.

## 1. Directory Layout

```text
visualizers/
├── index.html                 # Single root Paper Clarity shell + unit switcher + static fallback <svg>
├── shared/
│   ├── core.css               # Shared tokens, responsive 1360px / 1299px / 700px grid, <aside> styles
│   └── core.js                # window.CNStudio registry, #unit= router, SVG DOMParser, render loop
├── chapters/
│   └── chXX/
│       └── pX-kX.js           # Self-registering classic deferred unit module (1 file per unit)
└── tests/
    ├── core.test.mjs            # Shell CSS/HTML layout invariants and window.CNStudio runtime tests
    ├── standalone-copy.test.mjs # Auto-discovered source-document locator guard across chapters and shell
    └── chXX-pX-kX.test.mjs      # Per-unit reducer, math, XML SVG validity, and hook-integrity tests
```

- All `<link>` and `<script defer src>` tags in `visualizers/index.html` MUST point strictly downward (`shared/...`, `chapters/...`).
- Keep 0 external `http://`/`https://`/`//` URLs or `@import`, 0 `<script type="module">`, 0 ES `import`/`export`, 0 `fetch()`, 0 `..` path traversal, 0 `.innerHTML`, and 0 `data-theme`/`prefers-color-scheme` hooks.

## 2. Shell and Inspector Contract

- **Validator-safe fallback:** `visualizers/index.html` declares `data-iv-archetype="explorer"` on `<main id="app-root">`, keeps 1 static `<div class="stage-panel" id="panel-shell-fallback">` wrapping `#svg-shell-fallback` (with at least 2 static `data-node` hooks, hidden once a unit activates), and static unit controls (`#unit-select`, `#btn-prev-unit`, `#btn-next-unit` with `data-iv-control`).
- **Dynamic chrome hosts:** `#iv-tabs`, `#iv-subbars`, and `#iv-stages` are cleared via `removeChild` and rebuilt via `createElement` + `textContent` + `setAttribute` on every unit activation.
- **Responsive teaching side panel (`<aside id="inspector">`):**
  - Desktop (>= 1300 px): `main { max-width: 1360px; }`, `.iv-body` grid `minmax(0, 1fr) 300px`, `.iv-stages { min-width: 0; }`.
  - Stacked (<= 1299 px): `main { max-width: 1120px; }`, single-column `.iv-body`, 2-column `.iv-note-sections` below the stage.
  - Mobile (<= 700 px): 1-column `.iv-note-sections`, `.iv-divider { display: none; }`, horizontal scroll inside `.stage-panel`.
  - Required inspector fields: `#note-title`, `#note-meta`, `#note-status` (hidden when `getStatusText(state)` returns `""`), `#note-concept` (**Concept**), `#note-visual` (**In the diagram**), `#note-insights-wrap` wrapping `#note-insights` (**Key insights**, hidden when `concept.insights` is empty so non-overview clicks stay compact on 1366 x 768 screens), and `#note-cue` (**Exam check**).

## 3. Unit Registration (`window.CNStudio`)

Each unit file `chapters/chXX/pX-kX.js` wraps its logic in a classic IIFE receiving `window` / `globalThis` and calls `CNStudio.registerUnit(unitSpec)` with these fields:

| Field | Required | Contract |
| --- | --- | --- |
| `id`, `chapter`, `chapterTitle`, `code`, `title` | Yes | Unique slug (for example, `c1-p1-k1`), numeric chapter, group label, display code (`C1 P1-K1`), and heading |
| `tabs` | Yes | Declarative `[{ id, label, subbars: [{ id, label, isVisible?, controls }] }]` descriptors (button controls use `label`, `attrs`, `action`, `isPressed`, optional `className`; dividers use `kind: divider`) |
| `panels` | Yes | Array `[{ id, svg }]` of strict XML-valid `<svg>` strings |
| `concepts` | Yes | Frozen map built with `CNStudio.mergeTeaching(raw, teaching, insights)` where each entry has `title`, `meta`, `cue`, `concept`, `visual`, `insights` (`string[]`), `active`, `related`, `fault`, `dimOthers` |
| `initialState` | Yes | Zero-argument function returning a fresh initial state object (with `tab` and `concept: null`) |
| `reduce(state, action)` | Yes | Pure immutable reducer handling `SET_TAB`, `TOGGLE_CONCEPT`, `CLEAR_CONCEPT`, and unit-specific actions; reset `concept` to `null` when switching tabs or sub-views |
| `getActivePanelId(state)` | Yes | Returns the single active `.stage-panel` ID |
| `getConcept(state)` | Yes | Returns the active frozen concept entry or the active panel overview fallback (preserving reference identity) |
| `subtitle` | No | Header subtitle string; falls back to "Click any diagram part or button to inspect · Esc or empty space resets" when omitted |
| `tabOrder` | No | Ordered tab IDs; falls back to `tabs` array order when omitted or empty |
| `getStatusText(state)` | No | Returns a live status string for `#note-status`, or `""` when inactive |
| `applyVisualState(stageRoot, domRefs, state, helpers)` | No | Updates unit-specific SVG overlays/classes/text strictly inside `stageRoot` using `domRefs.byId(id)` and `helpers.setVisible` |
| `api` | No | Optional frozen pure calculation/helper functions for direct `node:vm` testing without creating extra globals |

## 4. Strict XML SVG and Highlighting Rules

1. **XML well-formedness:** `core.js` parses each `panel.svg` via `new DOMParser().parseFromString(svg, "image/svg+xml")` and throws on `parsererror`, a non-`svg` root, or a root missing the `http://www.w3.org/2000/svg` namespace. Include `xmlns="http://www.w3.org/2000/svg"`, write `hidden=""` instead of bare HTML5 `hidden`, and use XML-only entities (`&amp;`, `&lt;`, `&gt;`, `&quot;`, `&apos;`).
2. **Mandatory SVG DOM hooks:** `core.js` binds interactivity and highlighting strictly through these 3 classes/attributes (do not emit bare `<svg>` or `data-node`-only groups without them):
   - Every panel root `<svg>` MUST carry `class="iv-svg"`.
   - Every clickable diagram target MUST carry `class="iv-hit"`, `data-concept="<key>"`, `tabindex="0"`, and `role="button"`.
   - Every highlightable node, region, badge, or wire MUST carry `class="iv-el"` and an `id` matching `CONCEPTS[*].active`, `related`, or `fault`.
3. **SVG visibility:** Always use `CNStudio.setVisible(el, show)` (toggling both `hidden` attribute and `style.display`) paired with `[hidden] { display: none !important; }`; never assign `.hidden =` on SVG elements.
4. **Selection and contrast:** Set `dimOthers: false` on toggle-driven comparison concepts so sibling lanes stay legible; keep `dimOthers: true` on individual node clicks. Use `fault` (not `active`) for error-state elements, and rely on `:not(.is-err-soft)` / `:not(.is-err)` in `core.css` so fault badges remain red.
5. **Stage isolation:** Unit modules MUST NOT read or mutate `document` directly outside `stageRoot` / `domRefs.byId(id)`.
6. **Self-contained standalone copy:** Keep all user-visible strings (`title`, `subtitle`, tab/subbar/control labels, `concepts` fields, SVG `<text>`, `aria-label`, `getStatusText`, and `api` display notes) free of slide numbers, Q&A/instructor/printed-key labels, and textbook or author section pointers while preserving all real facts, formal standards (such as ISO/IEC 11801), and named course exercises (for example, "Exercise 1A", marked "Sample answer (no single fixed key)" when open-ended). Label contrasts by semantic role (Exam rule/scope vs. Broader view, Strict view vs. Broad view, Exam scope vs. ISO/IEC 11801, Simplified view vs. Exact structure, Top-axis ticks vs. Exact physics). Keep internal IDs/keys (such as `ex1a-home`), unit `code`, and `chapterTitle` unchanged.

## 5. Per-Unit Build and Verification Checklist

Lock the shared shell once; for each subsequent unit (`C<n> P<p>-K<k>`):

1. Present a 1-turn **Unit Blueprint** (panels, interactive controls, Key Concepts, Key Insights, and exam traps) and pause for confirmation. Skip multi-turn brainstorming/plan ceremony unless changing `visualizers/shared/` or requested explicitly.
2. Verify numeric values and traces via `scripts/cn_toolkit.py calc` or Python first.
3. Write failing tests in `visualizers/tests/chXX-pX-kX.test.mjs` (reducer, math, declarative controls, strict XML parse via Expat/Python + 0 bare `hidden`, mandatory `.iv-svg` / `.iv-hit[data-concept]` / `.iv-el` hooks, 0 dangling `data-concept` or `active`/`related`/`fault` IDs, `concepts` copy and overview `insights`, 0 `.innerHTML`, `index.html` script registration), confirm RED, implement `visualizers/chapters/chXX/pX-kX.js`, register `<script defer src="chapters/chXX/pX-kX.js"></script>` in `visualizers/index.html`, confirm `visualizers/tests/standalone-copy.test.mjs` passes (0 leaked source-document locators), and confirm GREEN.
4. Run and report fresh post-edit output:
   - `node --test visualizers/tests/*.test.mjs` (0 failures, including `standalone-copy.test.mjs`, which auto-checks every registered unit under `chapters/`)
   - `node --check visualizers/shared/core.js` and `node --check visualizers/chapters/chXX/pX-kX.js` (exit 0)
   - `python .agents/skills/interactive-visualizer/scripts/validate_visualizer.py visualizers/index.html --mode explorer --packaging modular --json` (`"passed": true`, `errors: []`, `warnings: []`)
   - Headless Chrome CDP check on `file://` (`#unit=<id>`) at 1440 x 900, 1366 x 768, 1200 x 760, and 390 x 844 (0 console errors, strictly 1 visible `.stage-panel`, `#note-insights-wrap` / `#note-status` toggle checks, screenshot inspection, scratch cleaned afterward).
