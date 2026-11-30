from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from validate_visualizer import validate_visualizer


VALID_SINGLE_STEPPER_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>State Flow Stepper</title>
  <style>
    body { background: #f8fafc; color: #0f172a; font-family: system-ui, sans-serif; }
  </style>
</head>
<body>
  <main data-kv-archetype="stepper">
    <div class="controls">
      <button type="button" id="btn-prev" data-kv-control="prev">Prev</button>
      <span id="step-counter">Step 1 / 4</span>
      <button type="button" id="btn-next" data-kv-control="next">Next</button>
    </div>
    <svg viewBox="0 0 400 160" xmlns="http://www.w3.org/2000/svg">
      <rect x="10" y="10" width="80" height="40" />
    </svg>
    <p id="step-note">Request enters validation gate.</p>
  </main>
  <script>
    const steps = ["ingest", "validate", "dispatch", "commit"];
    for (let i = 0; i < steps.length; i += 1) {
      if (steps[i]) {
        // valid deterministic state transition
      }
    }
  </script>
</body>
</html>
"""


def _write_modular_explorer(root: Path, *, css_text: str = "body { background: #f8fafc; color: #0f172a; }", js_text: str = "") -> Path:
    (root / "styles.css").write_text(css_text, encoding="utf-8")
    script_body = js_text or (
        "document.querySelectorAll('[data-region]').forEach((el) => {\n"
        "  el.addEventListener('click', () => {\n"
        "    document.getElementById('inspector').textContent = el.dataset.region;\n"
        "  });\n"
        "});\n"
    )
    (root / "engine.js").write_text(script_body, encoding="utf-8")
    html_path = root / "index.html"
    html_path.write_text(
        """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>API Pipeline Explorer</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <div class="modes">
    <button type="button" data-mode="normal" class="active">Normal Path</button>
    <button type="button" data-mode="fallback">Fallback Path</button>
  </div>
  <svg viewBox="0 0 300 150" xmlns="http://www.w3.org/2000/svg">
    <rect id="part-a" data-region="gateway" x="10" y="10" width="90" height="40" tabindex="0" />
    <rect id="part-b" data-region="breaker" x="120" y="10" width="90" height="40" tabindex="0" />
  </svg>
  <aside id="inspector">Select a node to inspect.</aside>
  <script defer src="engine.js"></script>
</body>
</html>
""",
        encoding="utf-8",
    )
    return html_path


def test_valid_single_stepper_passes(tmp_path: Path) -> None:
    html_file = tmp_path / "stepper.html"
    html_file.write_text(VALID_SINGLE_STEPPER_HTML, encoding="utf-8")

    result = validate_visualizer(html_file, mode="auto", packaging="auto")

    assert result["passed"] is True
    assert result["errors"] == []
    assert result["detected_mode"] == "stepper"
    assert result["detected_packaging"] == "single"
    assert result["metrics"]["svg_count"] == 1
    assert result["metrics"]["has_step_controls"] is True
    assert result["metrics"]["has_reset_control"] is False
    assert result["metrics"]["has_predict_control"] is False


def test_minimal_click_diagram_without_mode_tabs_passes(tmp_path: Path) -> None:
    html_file = tmp_path / "flow-diagram.html"
    html_file.write_text(
        """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <style>body { background: #f8fafc; color: #0f172a; }</style>
</head>
<body>
  <main data-kv-archetype="diagram">
    <svg viewBox="0 0 320 140" xmlns="http://www.w3.org/2000/svg">
      <rect data-node="ingress" x="10" y="20" width="90" height="40" tabindex="0" />
      <rect data-node="worker" x="140" y="20" width="90" height="40" tabindex="0" />
    </svg>
    <p id="node-note">Click any stage to inspect its role.</p>
  </main>
  <script>
    document.querySelectorAll('[data-node]').forEach((node) => {
      node.addEventListener('click', () => {
        document.getElementById('node-note').textContent = node.dataset.node;
      });
    });
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )

    auto_res = validate_visualizer(html_file, mode="auto")
    diag_res = validate_visualizer(html_file, mode="diagram")

    assert auto_res["passed"] is True
    assert auto_res["detected_mode"] == "diagram"
    assert diag_res["passed"] is True
    assert diag_res["errors"] == []


def test_opt_in_stepper_with_predict_and_reset_still_passes(tmp_path: Path) -> None:
    opt_in_html = VALID_SINGLE_STEPPER_HTML.replace(
        '<button type="button" id="btn-next" data-kv-control="next">Next</button>',
        '<button type="button" id="btn-next" data-kv-control="next">Next</button>\n'
        '      <button type="button" id="btn-reset" data-kv-control="reset">Reset</button>\n'
        '      <label><input type="checkbox" id="predict-toggle" data-kv-control="predict"> Predict Mode</label>',
    )
    html_file = tmp_path / "opt-in-stepper.html"
    html_file.write_text(opt_in_html, encoding="utf-8")

    result = validate_visualizer(html_file, mode="stepper")

    assert result["passed"] is True
    assert result["metrics"]["has_reset_control"] is True
    assert result["metrics"]["has_predict_control"] is True


def test_valid_modular_explorer_passes(tmp_path: Path) -> None:
    html_file = _write_modular_explorer(tmp_path)

    result = validate_visualizer(html_file, mode="explorer", packaging="modular")

    assert result["passed"] is True
    assert result["errors"] == []
    assert result["detected_mode"] == "explorer"
    assert result["detected_packaging"] == "modular"
    assert len(result["checked_files"]) == 3
    assert result["metrics"]["has_explorer_controls"] is True


@pytest.mark.parametrize(
    ("patch_target", "snippet"),
    [
        (
            "html",
            '<script src="https://cdn.bootcdn.net/ajax/libs/echarts/5.4.3/echarts.min.js"></script>',
        ),
        (
            "html",
            '<link rel="stylesheet" href="https://cdn.tailwindcss.com">',
        ),
        (
            "html",
            '<link rel="preconnect" href="https://fonts.googleapis.com">',
        ),
        (
            "html",
            '<script src="//unpkg.com/vue@3/dist/vue.global.js"></script>',
        ),
        (
            "css",
            '@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap");\nbody { color: #111; }',
        ),
    ],
)
def test_rejects_external_cdn_assets(tmp_path: Path, patch_target: str, snippet: str) -> None:
    if patch_target == "css":
        html_file = _write_modular_explorer(tmp_path, css_text=snippet)
        result = validate_visualizer(html_file)
    else:
        html_file = tmp_path / "cdn.html"
        html_file.write_text(
            VALID_SINGLE_STEPPER_HTML.replace("</head>", f"  {snippet}\n</head>"),
            encoding="utf-8",
        )
        result = validate_visualizer(html_file)

    assert result["passed"] is False
    assert any("cdn" in err.lower() or "external" in err.lower() for err in result["errors"])


def test_rejects_es_module_cors_trap(tmp_path: Path) -> None:
    html_file = tmp_path / "esm.html"
    html_file.write_text(
        VALID_SINGLE_STEPPER_HTML.replace("<script>", '<script type="module">'),
        encoding="utf-8",
    )

    result = validate_visualizer(html_file)

    assert result["passed"] is False
    assert any("module" in err.lower() for err in result["errors"])


def test_rejects_local_fetch_in_inline_and_modular_js(tmp_path: Path) -> None:
    inline_html = tmp_path / "inline-fetch.html"
    injected = VALID_SINGLE_STEPPER_HTML.replace(
        'const steps = ["ingest", "validate", "dispatch", "commit"];',
        'const steps = ["ingest"]; fetch("./data.json").then((r) => r.json());',
    )
    assert 'fetch("./data.json")' in injected
    inline_html.write_text(injected, encoding="utf-8")
    inline_res = validate_visualizer(inline_html)
    assert inline_res["passed"] is False
    assert any("fetch" in err.lower() for err in inline_res["errors"])

    mod_dir = tmp_path / "mod"
    mod_dir.mkdir()
    mod_html = _write_modular_explorer(
        mod_dir,
        js_text='window.fetch("payload.json");',
    )
    mod_res = validate_visualizer(mod_html)
    assert mod_res["passed"] is False
    assert any("fetch" in err.lower() for err in mod_res["errors"])


def test_rejects_missing_local_asset_and_path_traversal(tmp_path: Path) -> None:
    nested = tmp_path / "lab"
    nested.mkdir()
    (nested / "styles.css").write_text("body { margin: 0; }", encoding="utf-8")
    (tmp_path / "escape.js").write_text("console.log('outside');", encoding="utf-8")

    missing_html = nested / "missing.html"
    missing_html.write_text(
        """<!DOCTYPE html>
<html><head><link rel="stylesheet" href="styles.css"></head>
<body>
  <svg viewBox="0 0 100 100"><rect x="0" y="0" width="10" height="10"/></svg>
  <button data-mode="a">A</button><button data-mode="b">B</button>
  <script defer src="engine.js"></script>
</body></html>
""",
        encoding="utf-8",
    )
    missing_res = validate_visualizer(missing_html, mode="explorer", packaging="modular")
    assert missing_res["passed"] is False
    assert any("engine.js" in err for err in missing_res["errors"])

    traversal_html = nested / "traversal.html"
    traversal_html.write_text(
        """<!DOCTYPE html>
<html><head><link rel="stylesheet" href="styles.css"></head>
<body>
  <svg viewBox="0 0 100 100"><rect x="0" y="0" width="10" height="10"/></svg>
  <button data-mode="a">A</button><button data-mode="b">B</button>
  <script defer src="../escape.js"></script>
</body></html>
""",
        encoding="utf-8",
    )
    traversal_res = validate_visualizer(traversal_html, mode="explorer", packaging="modular")
    assert traversal_res["passed"] is False
    assert any("traversal" in err.lower() or "outside" in err.lower() for err in traversal_res["errors"])


def test_rejects_static_missing_controls_packaging_mismatch_and_unclosed_script(tmp_path: Path) -> None:
    static_html = tmp_path / "static.html"
    static_html.write_text(
        """<!DOCTYPE html>
<html><head><style>body{}</style></head>
<body><h1>Notes</h1><p>Just static prose.</p><script>const ok = true;</script></body></html>
""",
        encoding="utf-8",
    )
    static_res = validate_visualizer(static_html)
    assert static_res["passed"] is False
    assert any("svg" in err.lower() or "canvas" in err.lower() for err in static_res["errors"])

    no_step_nav_html = tmp_path / "no-step-nav.html"
    no_step_nav_html.write_text(
        VALID_SINGLE_STEPPER_HTML.replace(
            '<button type="button" id="btn-prev" data-kv-control="prev">Prev</button>', ""
        ).replace(
            '<button type="button" id="btn-next" data-kv-control="next">Next</button>', ""
        ),
        encoding="utf-8",
    )
    no_step_nav_res = validate_visualizer(no_step_nav_html, mode="stepper")
    assert no_step_nav_res["passed"] is False
    assert any("step navigation" in err.lower() for err in no_step_nav_res["errors"])

    weak_explorer_html = tmp_path / "weak-explorer.html"
    weak_explorer_html.write_text(
        """<!DOCTYPE html>
<html><head><style>body{}</style></head>
<body>
  <svg viewBox="0 0 100 100"><rect x="0" y="0" width="20" height="20"/></svg>
  <button type="button">Static Button</button>
  <script>const x = 1;</script>
</body></html>
""",
        encoding="utf-8",
    )
    weak_explorer_res = validate_visualizer(weak_explorer_html, mode="explorer")
    assert weak_explorer_res["passed"] is False
    assert any("explorer" in err.lower() or "diagram" in err.lower() for err in weak_explorer_res["errors"])

    single_file_html = tmp_path / "single-check.html"
    single_file_html.write_text(VALID_SINGLE_STEPPER_HTML, encoding="utf-8")
    bad_modular_res = validate_visualizer(single_file_html, packaging="modular")
    assert bad_modular_res["passed"] is False
    assert any("modular" in err.lower() for err in bad_modular_res["errors"])

    mod_dir = tmp_path / "mod_single_mismatch"
    mod_dir.mkdir()
    mod_html = _write_modular_explorer(mod_dir)
    bad_single_res = validate_visualizer(mod_html, packaging="single")
    assert bad_single_res["passed"] is False
    assert any("single" in err.lower() for err in bad_single_res["errors"])

    unclosed_html = tmp_path / "unclosed.html"
    unclosed_html.write_text(
        VALID_SINGLE_STEPPER_HTML.replace("</script>", ""),
        encoding="utf-8",
    )
    unclosed_res = validate_visualizer(unclosed_html)
    assert unclosed_res["passed"] is False
    assert any("script" in err.lower() and "unclosed" in err.lower() for err in unclosed_res["errors"])


def test_explorer_with_long_prose_buttons_auto_detects_explorer(tmp_path: Path) -> None:
    html_file = tmp_path / "pipeline-nodes.html"
    html_file.write_text(
        """<!DOCTYPE html>
<html lang="vi">
<head><style>body { background: #f8fafc; color: #0f172a; }</style></head>
<body>
  <svg viewBox="0 0 200 100" xmlns="http://www.w3.org/2000/svg">
    <circle data-region="ingress" cx="50" cy="50" r="30" tabindex="0" />
    <rect data-region="breaker" x="110" y="30" width="40" height="40" tabindex="0" />
  </svg>
  <button type="button" data-mode="overview">Tổng quan</button>
  <button type="button">Vì bộ ngắt mạch mở khi tỷ lệ lỗi vượt ngưỡng liên tiếp trong cửa sổ.</button>
  <script>document.querySelectorAll('[data-region]').forEach(() => {});</script>
</body>
</html>
""",
        encoding="utf-8",
    )

    result = validate_visualizer(html_file, mode="auto")

    assert result["passed"] is True
    assert result["detected_mode"] == "explorer"
    assert result["metrics"]["has_step_controls"] is False


def test_warns_on_unprotected_multi_svg_hidden_and_theme_toggle(tmp_path: Path) -> None:
    html_file = tmp_path / "warn-cases.html"
    html_file.write_text(
        """<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="utf-8">
  <style>body { background: #ffffff; color: #0f172a; }</style>
</head>
<body>
  <svg id="svg-a" viewBox="0 0 200 100"><rect data-node="a" x="5" y="5" width="40" height="40" tabindex="0" /></svg>
  <svg id="svg-b" viewBox="0 0 200 100"><rect data-node="b" x="5" y="5" width="40" height="40" tabindex="0" /></svg>
  <script>
    document.getElementById('svg-b').hidden = true;
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )

    result = validate_visualizer(html_file, mode="diagram")

    assert result["passed"] is True
    assert any("[hidden]" in warn for warn in result["warnings"])
    assert any("data-theme" in warn for warn in result["warnings"])


def test_cli_exit_codes_and_json_output(tmp_path: Path) -> None:
    validator_script = SCRIPTS_DIR / "validate_visualizer.py"

    good_html = tmp_path / "good.html"
    good_html.write_text(VALID_SINGLE_STEPPER_HTML, encoding="utf-8")
    good_proc = subprocess.run(
        [sys.executable, str(validator_script), str(good_html), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert good_proc.returncode == 0
    good_payload = json.loads(good_proc.stdout)
    assert good_payload["passed"] is True

    bad_html = tmp_path / "bad.html"
    bad_html.write_text("<html><body>No doctype or stage</body></html>", encoding="utf-8")
    bad_proc = subprocess.run(
        [sys.executable, str(validator_script), str(bad_html), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_proc.returncode == 1
    bad_payload = json.loads(bad_proc.stdout)
    assert bad_payload["passed"] is False
    assert len(bad_payload["errors"]) >= 1

    missing_proc = subprocess.run(
        [sys.executable, str(validator_script), str(tmp_path / "missing.html"), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert missing_proc.returncode == 2

    bad_arg_proc = subprocess.run(
        [sys.executable, str(validator_script), str(good_html), "--mode", "bogus"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_arg_proc.returncode == 2
