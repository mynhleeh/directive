from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
import sys
from typing import Any

VALID_MODES = frozenset({"auto", "diagram", "explorer", "stepper", "map"})
VALID_PACKAGINGS = frozenset({"auto", "single", "modular"})

_HTML_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)
_CRITICAL_BALANCED_TAGS = ("script", "style", "svg", "canvas")
_EXTERNAL_URL_ATTRS: dict[str, tuple[str, ...]] = {
    "script": ("src",),
    "link": ("href",),
    "img": ("src",),
    "iframe": ("src",),
    "source": ("src",),
    "video": ("src", "poster"),
    "audio": ("src",),
    "embed": ("src",),
    "object": ("data",),
}
_EXPLORER_ATTRS = frozenset(
    {
        "data-region",
        "data-part",
        "data-component",
        "data-node",
        "data-group",
        "data-edge",
        "data-block",
        "data-stage",
        "data-step",
        "data-state",
        "data-item",
        "data-zone",
        "data-target",
        "data-topic",
        "data-layer",
        "data-mode",
        "data-preset",
        "data-view",
        "data-tab",
        "data-kv-control",
        "data-iv-control",
        "aria-controls",
        "onclick",
        "tabindex",
    }
)
_EXTERNAL_URL_RE = re.compile(r"^(?:https?:)?//", re.IGNORECASE)
_CSS_COMMENT_RE = re.compile(r"/\*[\s\S]*?\*/")
_CSS_EXTERNAL_RE = re.compile(
    r"""(?:@import\s+(?:url\s*\(\s*)?|url\s*\(\s*)["']?\s*(?:https?:)?//""",
    re.IGNORECASE,
)
_JS_TOKEN_RE = re.compile(
    r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`|/\*[\s\S]*?\*/|//[^\n]*)'
)
_JS_FETCH_RE = re.compile(r"(?<![.\w$])(?:window\.|globalThis\.)?fetch\s*\(")

_STEP_NAV_TOKENS = frozenset(
    {
        "prev",
        "previous",
        "next",
        "back",
        "forward",
        "step",
        "stepback",
        "stepforward",
        "play",
        "pause",
        "tiếp",
        "trước",
        "lùi",
        "sau",
        "bước",
        "chạy",
    }
)
_RESET_TOKENS = frozenset({"reset", "restart", "clear"})
_RESET_PHRASES = ("đặt lại", "làm lại")
_PREDICT_TOKENS = frozenset({"predict", "guess", "reveal"})
_PREDICT_PHRASES = ("dự đoán", "predict", "reveal answer", "hiển thị đáp án", "gợi ý")
_MAP_VIEWPORT_KEYS = frozenset({"zoom", "zoom-in", "zoom-out", "fit", "pan"})
_MAP_FOLD_KEYS = frozenset({"expand", "collapse"})
_MAP_VIEWPORT_TOKENS = frozenset({"zoom", "zoomin", "zoomout", "pan"})
_MAP_VIEWPORT_EXACT = frozenset({"fit"})
_MAP_VIEWPORT_PHRASES = (
    "zoom in",
    "zoom out",
    "zoom fit",
    "zoom to fit",
    "fit to view",
    "fit view",
    "fit to screen",
    "fit screen",
    "phóng to",
    "thu nhỏ",
    "vừa khung",
    "khớp khung",
)
_MAP_FOLD_TOKENS = frozenset({"expand", "collapse"})
_MAP_FOLD_PHRASES = ("expand all", "collapse all", "mở rộng", "thu gọn")
_DIAGRAM_NODE_ATTRS = frozenset({"data-node", "data-region", "data-part", "data-component", "data-block", "data-edge"})
_NON_STAGE_SVG_ANCESTORS = frozenset({"button", "a", "label", "svg"})


class _VisualizerHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.open_stack: list[str] = []
        self.svg_count = 0
        self.stage_svg_count = 0
        self.canvas_count = 0
        self.inline_styles: list[str] = []
        self.inline_scripts: list[str] = []
        self.script_tags: list[dict[str, Any]] = []
        self.link_tags: list[dict[str, str]] = []
        self.external_asset_urls: list[tuple[str, str, str]] = []
        self.kv_archetype: str | None = None
        self.button_count = 0
        self.input_count = 0
        self.select_count = 0
        self.control_attr_labels: list[str] = []
        self.control_text_labels: list[str] = []
        self.kv_controls: set[str] = set()
        self.explorer_hook_count = 0
        self.unclosed_tags: list[str] = []

        self._capture_stack: list[tuple[str, list[str]]] = []
        self._active_raw_tag: str | None = None
        self._active_raw_attrs: dict[str, str] = {}
        self._active_raw_chunks: list[str] = []
        self._in_label = False
        self._label_chunks: list[str] = []
        self._label_has_input = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): ("" if v is None else v) for k, v in attrs}
        attr_keys = {k.lower() for k, _ in attrs}

        if tag_l not in _HTML_VOID_TAGS:
            self.open_stack.append(tag_l)

        self._inspect_element(tag_l, attr_map, attr_keys, is_self_closing=False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): ("" if v is None else v) for k, v in attrs}
        attr_keys = {k.lower() for k, _ in attrs}
        self._inspect_element(tag_l, attr_map, attr_keys, is_self_closing=True)

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()

        if self._active_raw_tag == tag_l:
            content = "".join(self._active_raw_chunks)
            if tag_l == "style" and content.strip():
                self.inline_styles.append(content)
            elif tag_l == "script" and not self._active_raw_attrs.get("src", "").strip():
                if content.strip():
                    self.inline_scripts.append(content)
            self._active_raw_tag = None
            self._active_raw_attrs = {}
            self._active_raw_chunks = []

        if self._capture_stack and self._capture_stack[-1][0] == tag_l:
            _, chunks = self._capture_stack.pop()
            text = " ".join("".join(chunks).split())
            if text:
                self.control_text_labels.append(text)

        if tag_l == "label" and self._in_label:
            if self._label_has_input:
                label_text = " ".join("".join(self._label_chunks).split())
                if label_text:
                    self.control_text_labels.append(label_text)
            self._in_label = False
            self._label_chunks = []
            self._label_has_input = False

        for idx in range(len(self.open_stack) - 1, -1, -1):
            if self.open_stack[idx] == tag_l:
                del self.open_stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        if self._active_raw_tag is not None:
            self._active_raw_chunks.append(data)
            return
        for _, chunks in self._capture_stack:
            chunks.append(data)
        if self._in_label:
            self._label_chunks.append(data)

    def close(self) -> None:
        super().close()
        self.unclosed_tags = [tag for tag in _CRITICAL_BALANCED_TAGS if tag in self.open_stack]

    def _inspect_element(
        self,
        tag_l: str,
        attr_map: dict[str, str],
        attr_keys: set[str],
        *,
        is_self_closing: bool,
    ) -> None:
        if tag_l == "svg":
            self.svg_count += 1
            ancestors = set(self.open_stack if is_self_closing else self.open_stack[:-1])
            if attr_map.get("aria-hidden", "").strip().lower() != "true" and not (ancestors & _NON_STAGE_SVG_ANCESTORS):
                self.stage_svg_count += 1
        elif tag_l == "canvas":
            self.canvas_count += 1

        for arch_attr in ("data-iv-archetype", "data-kv-archetype"):
            if arch_attr in attr_map and not self.kv_archetype:
                val = attr_map[arch_attr].strip().lower()
                if val in {"stepper", "explorer", "diagram", "map"}:
                    self.kv_archetype = val
                    break

        for attr_name in _EXTERNAL_URL_ATTRS.get(tag_l, ()):
            if attr_name in attr_map and attr_map[attr_name].strip():
                self.external_asset_urls.append((tag_l, attr_name, attr_map[attr_name].strip()))

        if tag_l == "script":
            self.script_tags.append(
                {
                    "src": attr_map.get("src"),
                    "has_src": "src" in attr_keys,
                    "type": attr_map.get("type", ""),
                }
            )
            if not is_self_closing:
                self._active_raw_tag = "script"
                self._active_raw_attrs = attr_map
                self._active_raw_chunks = []
        elif tag_l == "style" and not is_self_closing:
            self._active_raw_tag = "style"
            self._active_raw_attrs = attr_map
            self._active_raw_chunks = []
        elif tag_l == "link":
            self.link_tags.append(
                {
                    "rel": attr_map.get("rel", ""),
                    "href": attr_map.get("href", ""),
                }
            )

        if tag_l == "label" and not is_self_closing:
            self._in_label = True
            self._label_chunks = []
            self._label_has_input = False

        if tag_l == "button":
            self.button_count += 1
            self._record_control_attrs(attr_map)
            if not is_self_closing:
                self._capture_stack.append(("button", []))
        elif tag_l == "input":
            self.input_count += 1
            self._record_control_attrs(attr_map)
            if self._in_label:
                self._label_has_input = True
        elif tag_l == "select":
            self.select_count += 1
            self._record_control_attrs(attr_map)
        elif attr_map.get("role", "").lower() in {"button", "tab", "switch"}:
            has_explicit_ctrl = bool(attr_keys & {"data-iv-control", "data-kv-control"})
            in_svg_node = bool(attr_keys & _DIAGRAM_NODE_ATTRS) and ("svg" in self.open_stack)
            if has_explicit_ctrl or not in_svg_node:
                self._record_control_attrs(attr_map)
                if not is_self_closing:
                    self._capture_stack.append((tag_l, []))

        if self._is_explorer_hook(tag_l, attr_map, attr_keys):
            self.explorer_hook_count += 1

    def _record_control_attrs(self, attr_map: dict[str, str]) -> None:
        for ctrl_attr in ("data-iv-control", "data-kv-control"):
            ctrl_val = attr_map.get(ctrl_attr, "").strip().lower()
            if ctrl_val:
                self.kv_controls.add(ctrl_val)
        pieces = [
            attr_map.get(key, "")
            for key in (
                "id",
                "name",
                "aria-label",
                "title",
                "value",
                "data-iv-control",
                "data-kv-control",
                "data-predict",
                "data-mode",
                "data-preset",
            )
            if attr_map.get(key)
        ]
        if pieces:
            self.control_attr_labels.append(" ".join(pieces))

    @staticmethod
    def _is_explorer_hook(tag_l: str, attr_map: dict[str, str], attr_keys: set[str]) -> bool:
        if attr_keys & _EXPLORER_ATTRS:
            return True
        if attr_map.get("role", "").lower() in {"tab", "switch"}:
            return True
        if tag_l in {"input", "select"} and attr_map.get("type", "").lower() in {"radio", "checkbox", "range"}:
            return True
        return False


def _strip_js_comments_and_strings(js_source: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        token = match.group(0)
        if token.startswith(("//", "/*")):
            return " "
        return '""'

    return _JS_TOKEN_RE.sub(_replace, js_source)


def _resolve_local_asset(raw_ref: str, html_dir: Path, tag: str) -> tuple[Path | None, str | None]:
    cleaned = raw_ref.split("#", 1)[0].split("?", 1)[0].strip()
    if not cleaned:
        return None, f"Empty local asset reference in <{tag}>."

    if cleaned.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", cleaned):
        return None, f"Absolute path outside visualizer bundle blocked in <{tag}>: {raw_ref}"

    posix_parts = PurePosixPath(cleaned.replace("\\", "/")).parts
    if ".." in posix_parts:
        return None, f"Path traversal outside visualizer bundle blocked in <{tag}>: {raw_ref}"

    candidate = (html_dir / cleaned).resolve()
    if not candidate.is_relative_to(html_dir):
        return None, f"Resolved path escapes visualizer directory in <{tag}>: {raw_ref}"

    if not candidate.is_file():
        return None, f"Missing referenced local <{tag}> file: {raw_ref}"

    return candidate, None


def _tokenize_labels(attr_labels: list[str], text_labels: list[str]) -> tuple[set[str], str]:
    concise_texts = [label for label in text_labels if len(label.split()) <= 5]
    combined = [*attr_labels, *concise_texts]
    joined = " ".join(combined).lower()
    tokens = set(re.findall(r"[^\W_]+", joined, flags=re.UNICODE))
    phrase_surface = " ".join([*attr_labels, *[t for t in text_labels if len(t.split()) <= 8]]).lower()
    return tokens, phrase_surface


def validate_visualizer(
    html_path: str | Path,
    mode: str = "auto",
    packaging: str = "auto",
) -> dict[str, Any]:
    """Validate an HTML interactive visualizer against offline, CORS, and structure contracts."""
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported mode '{mode}'. Expected one of {sorted(VALID_MODES)}.")
    if packaging not in VALID_PACKAGINGS:
        raise ValueError(f"Unsupported packaging '{packaging}'. Expected one of {sorted(VALID_PACKAGINGS)}.")

    target = Path(html_path)
    if not target.exists() or not target.is_file():
        raise FileNotFoundError(f"Visualizer HTML file not found: {html_path}")

    resolved_html = target.resolve()
    html_dir = resolved_html.parent
    checked_files: list[str] = [str(resolved_html)]
    errors: list[str] = []
    warnings: list[str] = []

    try:
        raw_html = resolved_html.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return {
            "passed": False,
            "path": str(resolved_html),
            "mode": mode,
            "detected_mode": None,
            "packaging": packaging,
            "detected_packaging": "single",
            "checked_files": checked_files,
            "metrics": {},
            "errors": [f"HTML file is not valid UTF-8: {exc}"],
            "warnings": warnings,
        }

    if not re.match(r"^\ufeff?\s*<!doctype\s+html\b", raw_html, re.IGNORECASE):
        errors.append("Missing <!DOCTYPE html> declaration at top of document.")

    parser = _VisualizerHTMLParser()
    parser.feed(raw_html)
    parser.close()

    for unclosed_tag in parser.unclosed_tags:
        errors.append(f"Unclosed <{unclosed_tag}> tag detected.")

    for tag_name, attr_name, url in parser.external_asset_urls:
        if _EXTERNAL_URL_RE.match(url):
            errors.append(f"External CDN/network asset blocked in <{tag_name} {attr_name}>: {url}")

    for style_block in parser.inline_styles:
        stripped_css = _CSS_COMMENT_RE.sub(" ", style_block)
        if _CSS_EXTERNAL_RE.search(stripped_css):
            errors.append("External CDN @import or url() blocked in inline <style>.")

    js_sources: list[tuple[str, str]] = [
        (f"{resolved_html.name} (inline <script>)", block) for block in parser.inline_scripts
    ]
    css_texts: list[str] = list(parser.inline_styles)
    attempted_local_scripts: list[str] = []
    attempted_local_stylesheets: list[str] = []
    local_scripts: list[str] = []
    local_stylesheets: list[str] = []

    for script_tag in parser.script_tags:
        if script_tag["type"].strip().lower() == "module":
            errors.append('ES module <script type="module"> is forbidden because it triggers CORS failures on file://.')
        if script_tag["has_src"]:
            src = (script_tag["src"] or "").strip()
            if not src:
                errors.append("Empty src attribute in <script> tag.")
                continue
            if _EXTERNAL_URL_RE.match(src) or src.lower().startswith("data:"):
                continue
            attempted_local_scripts.append(src)
            asset_path, asset_err = _resolve_local_asset(src, html_dir, "script")
            if asset_err:
                errors.append(asset_err)
            elif asset_path is not None:
                local_scripts.append(src)
                checked_files.append(str(asset_path))
                try:
                    js_sources.append((src, asset_path.read_text(encoding="utf-8")))
                except UnicodeDecodeError as exc:
                    errors.append(f"Referenced local script '{src}' is not valid UTF-8: {exc}")

    for link_tag in parser.link_tags:
        rel_tokens = set(link_tag["rel"].lower().split())
        href = link_tag["href"].strip()
        if not href or href.startswith("#") or href.lower().startswith("data:"):
            continue
        if _EXTERNAL_URL_RE.match(href):
            continue
        if "stylesheet" in rel_tokens or href.lower().endswith(".css"):
            attempted_local_stylesheets.append(href)
            asset_path, asset_err = _resolve_local_asset(href, html_dir, "link")
            if asset_err:
                errors.append(asset_err)
            elif asset_path is not None:
                local_stylesheets.append(href)
                checked_files.append(str(asset_path))
                try:
                    css_text = asset_path.read_text(encoding="utf-8")
                    css_texts.append(css_text)
                    if _CSS_EXTERNAL_RE.search(_CSS_COMMENT_RE.sub(" ", css_text)):
                        errors.append(f"External CDN @import or url() blocked in stylesheet '{href}'.")
                except UnicodeDecodeError as exc:
                    errors.append(f"Referenced local stylesheet '{href}' is not valid UTF-8: {exc}")

    for js_label, js_text in js_sources:
        sanitized_js = _strip_js_comments_and_strings(js_text)
        if _JS_FETCH_RE.search(sanitized_js):
            errors.append(
                f"Local or network fetch() call detected in {js_label}; inline data/scripts are required for file:// safety."
            )

    has_attempted_local_assets = bool(attempted_local_scripts or attempted_local_stylesheets)
    detected_packaging = "modular" if has_attempted_local_assets else "single"

    if packaging == "single":
        if has_attempted_local_assets:
            errors.append("Single-file packaging forbids external local stylesheet or script references.")
        if not parser.inline_styles:
            errors.append("Single-file packaging requires inline <style> styling.")
        if not parser.inline_scripts:
            errors.append("Single-file packaging requires inline <script> interactivity logic.")
    elif packaging == "modular":
        if not has_attempted_local_assets:
            errors.append("Modular packaging requires at least one external local stylesheet or classic <script src> asset.")
    elif detected_packaging == "single":
        if not parser.inline_styles:
            errors.append("Single-file visualizer requires inline <style> styling.")
        if not parser.inline_scripts:
            errors.append("Single-file visualizer requires inline <script> interactivity logic.")

    if parser.svg_count + parser.canvas_count < 1:
        errors.append("Missing visual stage: at least one <svg> or <canvas> element is required.")

    tokens, joined_labels = _tokenize_labels(parser.control_attr_labels, parser.control_text_labels)
    exact_labels = {label.strip().lower() for label in parser.control_text_labels if label.strip()}
    has_step_nav = bool(tokens & _STEP_NAV_TOKENS) or bool(parser.kv_controls & {"prev", "next", "play", "pause", "step"})
    has_reset = bool(tokens & _RESET_TOKENS) or ("reset" in parser.kv_controls) or any(
        phrase in joined_labels for phrase in _RESET_PHRASES
    )
    has_predict = bool(tokens & _PREDICT_TOKENS) or ("predict" in parser.kv_controls) or any(
        phrase in joined_labels for phrase in _PREDICT_PHRASES
    )
    has_explorer_controls = parser.explorer_hook_count >= 2 and bool(js_sources)
    has_map_viewport = (
        bool(tokens & _MAP_VIEWPORT_TOKENS)
        or bool(exact_labels & _MAP_VIEWPORT_EXACT)
        or bool(parser.kv_controls & _MAP_VIEWPORT_KEYS)
        or any(phrase in joined_labels for phrase in _MAP_VIEWPORT_PHRASES)
    )
    has_map_fold = (
        bool(tokens & _MAP_FOLD_TOKENS)
        or bool(parser.kv_controls & _MAP_FOLD_KEYS)
        or any(phrase in joined_labels for phrase in _MAP_FOLD_PHRASES)
    )
    has_map_controls = has_map_viewport and has_map_fold
    stage_plane_count = parser.stage_svg_count + parser.canvas_count

    if mode == "auto":
        if parser.kv_archetype:
            detected_mode: str | None = parser.kv_archetype
        elif has_map_controls and bool(js_sources):
            detected_mode = "map"
        elif has_step_nav:
            detected_mode = "stepper"
        elif has_explorer_controls:
            detected_mode = "explorer"
        else:
            detected_mode = None
    else:
        detected_mode = mode

    if detected_mode == "stepper":
        if not has_step_nav:
            errors.append("Stepper mode requires explicit step navigation controls (Prev/Next/Play/Step).")
        if not js_sources:
            errors.append("Stepper mode requires JavaScript state logic.")
    elif detected_mode == "map":
        if not has_map_viewport:
            errors.append("Map mode requires explicit viewport navigation controls (zoom/pan/fit).")
        if not has_map_fold:
            errors.append("Map mode requires explicit group expand/collapse controls (expand/collapse).")
        if not js_sources:
            errors.append("Map mode requires JavaScript state logic.")
        if stage_plane_count != 1:
            errors.append(
                f"Map mode requires exactly 1 unified <svg> or <canvas> stage plane (found {stage_plane_count}); avoid isolated tabbed stage panels or mixing SVG and canvas stages."
            )
    elif detected_mode in {"explorer", "diagram"}:
        if not has_explorer_controls:
            errors.append(
                "Explorer/diagram mode requires >= 2 selectable diagram node, region, layer, or view controls plus JS state logic."
            )
    else:
        errors.append(
            "No valid interactive stepper (step controls + JS), map (zoom/pan/fit/expand controls + >= 2 hooks + JS), or diagram/explorer (>= 2 interactive node/region/view hooks + JS) controls detected."
        )

    combined_css = "\n".join(css_texts)
    combined_js = "\n".join(js_text for _, js_text in js_sources)
    if (
        parser.svg_count >= 2
        and re.search(r"\.hidden\s*=", combined_js)
        and not re.search(r"\[hidden\]\s*\{[^}]*display\s*:\s*none", combined_css, re.IGNORECASE)
    ):
        warnings.append(
            "Multiple <svg> elements with '.hidden =' assignments lack a CSS '[hidden] { display: none !important; }' rule; wrap SVGs or add [hidden] CSS so hidden diagrams do not stack."
        )
    if re.search(r"\bdata-theme\b", raw_html, re.IGNORECASE) or re.search(
        r"prefers-color-scheme", combined_css, re.IGNORECASE
    ):
        warnings.append(
            "Theme-switcher hook detected ('data-theme' / 'prefers-color-scheme'); default visualizers should use a single light palette unless explicitly requested."
        )

    return {
        "passed": len(errors) == 0,
        "path": str(resolved_html),
        "mode": mode,
        "detected_mode": detected_mode,
        "packaging": packaging,
        "detected_packaging": detected_packaging,
        "checked_files": checked_files,
        "metrics": {
            "svg_count": parser.svg_count,
            "stage_svg_count": parser.stage_svg_count,
            "canvas_count": parser.canvas_count,
            "inline_style_count": len(parser.inline_styles),
            "inline_script_count": len(parser.inline_scripts),
            "local_stylesheets": local_stylesheets,
            "local_scripts": local_scripts,
            "button_count": parser.button_count,
            "input_count": parser.input_count,
            "select_count": parser.select_count,
            "explorer_hook_count": parser.explorer_hook_count,
            "has_step_controls": has_step_nav,
            "has_reset_control": has_reset,
            "has_predict_control": has_predict,
            "has_explorer_controls": has_explorer_controls,
            "has_map_controls": has_map_controls,
            "has_map_viewport": has_map_viewport,
            "has_map_fold": has_map_fold,
        },
        "errors": errors,
        "warnings": warnings,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate offline interactive-visualizer HTML/SVG/Canvas labs for zero-CDN and file:// CORS safety."
    )
    parser.add_argument("html_path", help="Path to the HTML visualizer entry file.")
    parser.add_argument(
        "--mode",
        choices=sorted(VALID_MODES),
        default="auto",
        help="Target visualizer archetype (default: auto).",
    )
    parser.add_argument(
        "--packaging",
        choices=sorted(VALID_PACKAGINGS),
        default="auto",
        help="Expected packaging mode (default: auto).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    try:
        report = validate_visualizer(args.html_path, mode=args.mode, packaging=args.packaging)
    except (FileNotFoundError, ValueError) as exc:
        if args.json:
            print(json.dumps({"passed": False, "errors": [str(exc)]}, ensure_ascii=False, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if report["passed"] else "FAIL"
        print(
            f"[{status}] {report['path']} | mode={report['detected_mode']} | packaging={report['detected_packaging']} | files={len(report['checked_files'])}"
        )
        for err in report["errors"]:
            print(f"  - ERROR: {err}")
        for warn in report["warnings"]:
            print(f"  - WARN: {warn}")

    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
