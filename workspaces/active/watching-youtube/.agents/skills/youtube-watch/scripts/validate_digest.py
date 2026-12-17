"""Standalone deterministic validator for exported YouTube Markdown digests."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import sys

import yaml

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from video_common import parse_iso_datetime, parse_video_id, split_frontmatter  # noqa: E402

REQUIRED_FRONTMATTER_KEYS: tuple[str, ...] = (
    "video_id",
    "title",
    "channel",
    "url",
    "duration",
    "language",
    "transcript_source",
    "status",
    "verdict",
    "generated_at",
)

REQUIRED_HEADINGS: tuple[str, ...] = (
    "## 1. Phán quyết nhanh (Đáng xem hay đọc thay?)",
    "## 2. Bản chất video trong 60 giây",
    "## 3. Insight & bài học cốt lõi",
    "## 4. Nội dung tổng hợp theo chương / mạch chính",
    "## 5. Đoạn nên mở xem trực tiếp (nếu không xem hết)",
    "## 6. Giới hạn & điểm chưa kiểm chứng",
    "## 7. Tài liệu & liên kết trích từ mô tả",
)

_REQUIRED_HEADINGS_SET = frozenset(REQUIRED_HEADINGS)
_VALID_TRANSCRIPT_SOURCES = frozenset({"manual", "auto-generated", "faster-whisper", "none"})
_VALID_STATUSES = frozenset({"complete", "partial", "incomplete"})
_VALID_VERDICTS = frozenset({"WATCH", "READ_ONLY", "SKIP", "INCOMPLETE"})

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_DURATION_RE = re.compile(r"^\d{2,}:\d{2}:\d{2}$")
_COVER_TARGET_RE = re.compile(r"^assets/cover\.(?:jpe?g|png|webp)$", re.I)
_FM_KEY_LINE_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:")
_FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
_THEMATIC_RE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
_PLACEHOLDER_RE = re.compile(r"\[TBD\]|\[TODO\]|\bTODO:|<(?:slug|video_id|id|sec|file|URL)>")
_ENTITY_RE = re.compile(r"&(?:[a-zA-Z]+|#\d+|#x[0-9a-fA-F]+);")
_ARROW_RE = re.compile(r"[\u2190-\u2195\u21d0-\u21d5\u2794]")
_IMAGE_LINK_RE = re.compile(r"!\[([^\]]*)\]\(([^)\n]*)\)")
_TIMESTAMP_LINK_RE = re.compile(r"\[((?:\d{2,}:)?\d{2}:\d{2})\]\(([^)\s]+)\)")
_TIMESTAMP_PARAM_RE = re.compile(r"(?:\?|&)t=(\d+)s?\b")
_TABLE_DELIM_ROW_RE = re.compile(r"^\s*\|(?:\s*:?-+:?\s*\|)+\s*$")

ValidationIssue = dict[str, object]


def _issue(severity: str, line: int | None, code: str, message: str) -> ValidationIssue:
    return {"severity": severity, "line": line, "code": code, "message": message}


def _is_escaped(line: str, idx: int) -> bool:
    slashes = 0
    while idx - 1 - slashes >= 0 and line[idx - 1 - slashes] == "\\":
        slashes += 1
    return slashes % 2 == 1


def _find_closing_ticks(line: str, pos: int, count: int) -> int:
    length = len(line)
    while pos < length:
        if line[pos] == "`":
            end = pos
            while end < length and line[end] == "`":
                end += 1
            if end - pos == count:
                return pos
            pos = end
        else:
            pos += 1
    return -1


def _strip_inline_code_spans(line: str, placeholder: str = "\x01") -> str:
    """Replace CommonMark inline backtick code spans with a safe placeholder."""
    parts: list[str] = []
    cursor = 0
    idx = 0
    length = len(line)

    while idx < length:
        if line[idx] != "`" or _is_escaped(line, idx):
            idx += 1
            continue
        end = idx
        while end < length and line[end] == "`":
            end += 1
        close = _find_closing_ticks(line, end, end - idx)
        if close != -1:
            parts.append(line[cursor:idx])
            parts.append(placeholder)
            cursor = close + (end - idx)
            idx = cursor
        else:
            idx = end

    if cursor == 0:
        return line
    parts.append(line[cursor:])
    return "".join(parts)


def _split_lf_lines(norm_text: str) -> list[str]:
    if not norm_text:
        return []
    lines = norm_text.split("\n")
    if norm_text.endswith("\n") and lines and lines[-1] == "":
        lines = lines[:-1]
    return lines


def _find_frontmatter_end(lines: list[str]) -> tuple[int, dict[str, int]]:
    """Return (body_start_index, key_to_line_map) matching split_frontmatter delimiters."""
    if not lines or lines[0] != "---":
        return 0, {}
    key_lines: dict[str, int] = {}
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            return idx + 1, key_lines
        match = _FM_KEY_LINE_RE.match(lines[idx])
        if match and match.group(1) not in key_lines:
            key_lines[match.group(1)] = idx + 1
    return 0, {}


def _validate_frontmatter(
    norm_text: str,
    key_lines: dict[str, int],
    errors: list[ValidationIssue],
) -> str | None:
    """Parse and validate YAML frontmatter; return valid 11-char video_id or None."""
    try:
        meta, _ = split_frontmatter(norm_text)
    except (yaml.YAMLError, ValueError) as exc:
        errors.append(_issue("error", 1, "INVALID_FRONTMATTER", f"Invalid YAML frontmatter: {exc}"))
        return None

    str_values: dict[str, str] = {}
    for key in REQUIRED_FRONTMATTER_KEYS:
        lno = key_lines.get(key, 1)
        if key not in meta:
            errors.append(_issue("error", 1, "MISSING_FRONTMATTER_KEY", f"Missing frontmatter key '{key}'"))
            continue
        val = meta[key]
        if not isinstance(val, str):
            errors.append(
                _issue(
                    "error",
                    lno,
                    "INVALID_FRONTMATTER_TYPE",
                    f"Frontmatter key '{key}' must be a non-empty string, got {type(val).__name__}",
                )
            )
            continue
        if not val.strip():
            errors.append(
                _issue("error", lno, "EMPTY_FRONTMATTER_VALUE", f"Frontmatter key '{key}' must not be empty")
            )
            continue
        str_values[key] = val

    video_id_val = str_values.get("video_id")
    valid_video_id: str | None = None
    if video_id_val is not None:
        if _VIDEO_ID_RE.fullmatch(video_id_val):
            valid_video_id = video_id_val
        else:
            errors.append(
                _issue(
                    "error",
                    key_lines.get("video_id", 1),
                    "INVALID_VIDEO_ID",
                    f"Frontmatter 'video_id' must be an 11-character YouTube ID, got {video_id_val!r}",
                )
            )

    transcript_source = str_values.get("transcript_source")
    if transcript_source is not None and transcript_source not in _VALID_TRANSCRIPT_SOURCES:
        errors.append(
            _issue(
                "error",
                key_lines.get("transcript_source", 1),
                "INVALID_TRANSCRIPT_SOURCE",
                f"Invalid transcript_source {transcript_source!r}",
            )
        )

    status = str_values.get("status")
    if status is not None and status not in _VALID_STATUSES:
        errors.append(
            _issue("error", key_lines.get("status", 1), "INVALID_STATUS", f"Invalid status {status!r}")
        )

    verdict = str_values.get("verdict")
    if verdict is not None and verdict not in _VALID_VERDICTS:
        errors.append(
            _issue("error", key_lines.get("verdict", 1), "INVALID_VERDICT", f"Invalid verdict {verdict!r}")
        )

    duration = str_values.get("duration")
    if duration is not None:
        duration_ok = bool(_DURATION_RE.fullmatch(duration)) or (
            status == "incomplete" and duration == "unknown"
        )
        if not duration_ok:
            errors.append(
                _issue(
                    "error",
                    key_lines.get("duration", 1),
                    "INVALID_DURATION",
                    f"Invalid duration {duration!r} for status {status!r}",
                )
            )

    generated_at = str_values.get("generated_at")
    if generated_at is not None:
        try:
            parse_iso_datetime(generated_at)
        except ValueError:
            errors.append(
                _issue(
                    "error",
                    key_lines.get("generated_at", 1),
                    "INVALID_GENERATED_AT",
                    (
                        "Invalid generated_at datetime (expected ISO-8601 with timezone offset, "
                        f"YYYY-MM-DDTHH:MM:SS±HH:MM or Z): {generated_at!r}"
                    ),
                )
            )

    if transcript_source == "none" and status == "complete":
        errors.append(
            _issue(
                "error",
                key_lines.get("status", 1),
                "INCONSISTENT_STATUS",
                "status cannot be 'complete' when transcript_source is 'none'",
            )
        )

    if status == "incomplete" and verdict is not None and verdict != "INCOMPLETE":
        errors.append(
            _issue(
                "error",
                key_lines.get("verdict", 1),
                "INCONSISTENT_VERDICT",
                "verdict must be 'INCOMPLETE' when status is 'incomplete'",
            )
        )

    return valid_video_id


def _validate_table_run(table_rows: list[tuple[int, str]], errors: list[ValidationIssue]) -> None:
    expected_cols: int | None = None
    for lno, raw_row in table_rows:
        stripped = _strip_inline_code_spans(raw_row, "\x01")
        parts = re.split(r"(?<!\\)\|", stripped)
        if len(parts) < 3 or parts[-1].strip() != "":
            errors.append(
                _issue("error", lno, "TABLE_MISSING_CLOSING_PIPE", "Table row must end with an unescaped pipe '|'")
            )
            continue

        inner_cells = parts[1:-1]
        col_count = len(inner_cells)
        if expected_cols is None:
            expected_cols = col_count
        elif col_count != expected_cols:
            errors.append(
                _issue(
                    "error",
                    lno,
                    "TABLE_COLUMN_MISMATCH",
                    f"Table row has {col_count} columns, expected {expected_cols}",
                )
            )

        for cell in inner_cells:
            if not cell.strip():
                if cell != "  ":
                    errors.append(
                        _issue(
                            "error",
                            lno,
                            "TABLE_CELL_PADDING",
                            "Empty table cell must contain exactly two spaces ('|  |')",
                        )
                    )
                    break
            elif not (
                cell.startswith(" ")
                and not cell.startswith("  ")
                and cell.endswith(" ")
                and not cell.endswith("  ")
            ):
                errors.append(
                    _issue(
                        "error",
                        lno,
                        "TABLE_CELL_PADDING",
                        "Table cell must use single-space padding ('| val |')",
                    )
                )
                break


def _check_headings_and_sections(
    h2_entries: list[tuple[int, str]],
    lines: list[str],
    errors: list[ValidationIssue],
) -> None:
    found_texts = [text for _, text in h2_entries]
    missing = [heading for heading in REQUIRED_HEADINGS if heading not in found_texts]
    for heading in missing:
        errors.append(_issue("error", None, "MISSING_HEADING", f"Missing required H2 heading: {heading}"))

    unexpected = [(idx + 1, text) for idx, text in h2_entries if text not in _REQUIRED_HEADINGS_SET]
    for lno, text in unexpected:
        errors.append(_issue("error", lno, "UNEXPECTED_HEADING", f"Unexpected H2 heading: {text}"))

    if not missing and not unexpected and found_texts != list(REQUIRED_HEADINGS):
        for pos, (idx, text) in enumerate(h2_entries):
            expected = REQUIRED_HEADINGS[pos] if pos < len(REQUIRED_HEADINGS) else None
            if text != expected:
                errors.append(
                    _issue(
                        "error",
                        idx + 1,
                        "HEADING_ORDER",
                        f"H2 headings must match required order; expected {expected!r}, got {text!r}",
                    )
                )
                break

    for pos, (h2_idx, h2_text) in enumerate(h2_entries):
        next_idx = h2_entries[pos + 1][0] if pos + 1 < len(h2_entries) else len(lines)
        section_lines = lines[h2_idx + 1 : next_idx]
        if not any(ln.strip() for ln in section_lines):
            errors.append(
                _issue("error", h2_idx + 1, "EMPTY_SECTION", f"Section body must not be empty: {h2_text}")
            )


def _has_unsafe_asset_path(target: str) -> str | None:
    if not target:
        return "Empty image link target"
    if "\\" in target:
        return f"Backslashes are not allowed in image path: {target!r}"
    if target.startswith("/"):
        return f"Absolute leading '/' is not allowed in image path: {target!r}"
    if re.match(r"^[A-Za-z]:", target):
        return f"Drive-letter path is not allowed in image path: {target!r}"
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", target):
        return f"External image URL is not allowed: {target!r}"
    if ".." in target.split("/"):
        return f"Parent directory traversal ('..') is not allowed in image path: {target!r}"
    return None


def _validate_image_link(
    target_raw: str,
    lno: int,
    valid_video_id: str | None,
    resolved_assets_root: Path,
    referenced_files: set[Path],
    errors: list[ValidationIssue],
    flagged_symlink_rels: set[str] | None = None,
) -> None:
    target = target_raw.strip()
    unsafe_msg = _has_unsafe_asset_path(target)
    if unsafe_msg is not None:
        errors.append(_issue("error", lno, "INVALID_IMAGE_PATH", unsafe_msg))
        return

    if valid_video_id is None:
        return

    expected_prefix = "assets/"
    if not target.startswith(expected_prefix):
        errors.append(
            _issue(
                "error",
                lno,
                "INVALID_IMAGE_PREFIX",
                f"Image path {target!r} must start with {expected_prefix!r}",
            )
        )
        return

    rel_name = target[len(expected_prefix) :]
    if not rel_name or "/" in rel_name:
        errors.append(
            _issue(
                "error",
                lno,
                "INVALID_IMAGE_PATH",
                f"Image path must point directly to a file under {expected_prefix!r}: {target!r}",
            )
        )
        return

    asset_file = resolved_assets_root / rel_name
    root_is_sym = resolved_assets_root.is_symlink()
    file_is_sym = asset_file.is_symlink()
    if root_is_sym or file_is_sym:
        if flagged_symlink_rels is not None and file_is_sym:
            flagged_symlink_rels.add(rel_name)
        errors.append(
            _issue("error", lno, "INVALID_IMAGE_PATH", f"Referenced asset path must not be a symlink: {target!r}")
        )
        return
    if not asset_file.is_file():
        errors.append(
            _issue("error", lno, "MISSING_ASSET", f"Referenced asset file does not exist: {target!r}")
        )
        return

    referenced_files.add(asset_file.resolve())


def _validate_timestamp_link(
    label: str,
    url: str,
    lno: int,
    valid_video_id: str | None,
    duration_seconds: float | None,
    errors: list[ValidationIssue],
) -> None:
    try:
        link_video_id = parse_video_id(url)
    except ValueError as exc:
        errors.append(
            _issue("error", lno, "INVALID_TIMESTAMP_URL", f"Invalid timestamp URL {url!r}: {exc}")
        )
        return

    if valid_video_id is not None and link_video_id != valid_video_id:
        errors.append(
            _issue(
                "error",
                lno,
                "TIMESTAMP_VIDEO_MISMATCH",
                f"Timestamp link targets {link_video_id!r}, expected {valid_video_id!r}",
            )
        )

    param_match = _TIMESTAMP_PARAM_RE.search(url)
    if not param_match:
        errors.append(
            _issue("error", lno, "MISSING_TIMESTAMP_PARAM", f"Timestamp URL missing t=<sec>: {url!r}")
        )
        return

    seconds = int(param_match.group(1))
    if duration_seconds is not None and seconds > duration_seconds + 5:
        errors.append(
            _issue(
                "error",
                lno,
                "TIMESTAMP_OUT_OF_RANGE",
                f"Timestamp [{label}] ({seconds}s) exceeds duration_seconds + 5 ({duration_seconds + 5}s)",
            )
        )


def _count_stripped_prose_chars(outside_lines: list[str]) -> int:
    kept: list[str] = []
    for line in outside_lines:
        if line.strip() in _REQUIRED_HEADINGS_SET:
            continue
        if _TABLE_DELIM_ROW_RE.match(line):
            continue
        kept.append(line)

    text = "\n".join(kept)
    text = re.sub(r"!\[[^\]]*\]\([^)\n]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)\n]*\)", r"\1", text)
    return len("\n".join(ln for ln in text.split("\n") if ln.strip()))


def _scan_body(
    lines: list[str],
    fm_end_idx: int,
    valid_video_id: str | None,
    resolved_assets_root: Path,
    duration_seconds: float | None,
    errors: list[ValidationIssue],
    flagged_symlink_rels: set[str] | None = None,
) -> tuple[int, int, int, set[Path]]:
    """Scan body lines preserving original 1-based line numbers; return metrics and refs."""
    fence_state: tuple[str, int, int] | None = None
    prev_outside_blank = False
    table_run: list[tuple[int, str]] = []
    h2_entries: list[tuple[int, str]] = []
    outside_lines: list[str] = []
    referenced_files: set[Path] = set()
    first_h1_line: int | None = None
    first_h2_line: int | None = None
    cover_matches: list[tuple[int, str, str]] = []
    image_count = 0
    timestamp_count = 0

    def flush_table() -> None:
        if table_run:
            _validate_table_run(table_run, errors)
            table_run.clear()

    for idx in range(fm_end_idx, len(lines)):
        line = lines[idx]
        lno = idx + 1
        fence_match = _FENCE_RE.match(line)

        if fence_state is None and fence_match and not (
            fence_match.group(2)[0] == "`" and "`" in fence_match.group(3)
        ):
            flush_table()
            prev_outside_blank = False
            fchar = fence_match.group(2)[0]
            flen = len(fence_match.group(2))
            info = fence_match.group(3).strip()
            if fchar == "~":
                errors.append(_issue("error", lno, "TILDE_FENCE", "Tilde code fences are not allowed; use backticks"))
            if not info:
                errors.append(_issue("error", lno, "MISSING_FENCE_LANG", "Opening code fence must include a language tag"))
            elif any(ch.isspace() for ch in info):
                errors.append(
                    _issue("error", lno, "INVALID_FENCE_LANG", f"Code fence language tag must be a single token: {info!r}")
                )
            fence_state = (fchar, flen, lno)
            continue

        if fence_state is not None:
            fchar, flen, _ = fence_state
            if (
                fence_match
                and fence_match.group(2)[0] == fchar
                and len(fence_match.group(2)) >= flen
                and not fence_match.group(3).strip()
            ):
                fence_state = None
            continue

        outside_lines.append(line)

        if line.endswith((" ", "\t")):
            errors.append(_issue("error", lno, "TRAILING_WHITESPACE", "Line has trailing whitespace"))
        if "\t" in line:
            errors.append(_issue("error", lno, "TAB_OUTSIDE_FENCE", "Tab character is not allowed outside code fences"))

        if line == "":
            flush_table()
            if prev_outside_blank:
                errors.append(_issue("error", lno, "CONSECUTIVE_BLANK_LINES", "Two or more consecutive blank lines"))
            prev_outside_blank = True
            continue

        prev_outside_blank = False

        if _THEMATIC_RE.match(line):
            flush_table()
            errors.append(_issue("error", lno, "THEMATIC_BREAK", "Thematic breaks are not allowed in digest body"))
            continue

        if line.lstrip().startswith("|"):
            table_run.append((lno, line))
        else:
            flush_table()

        if first_h1_line is None and line.startswith("# "):
            first_h1_line = lno
        if line.startswith("## "):
            h2_entries.append((idx, line))
            if first_h2_line is None and line == REQUIRED_HEADINGS[0]:
                first_h2_line = lno

        stripped_line = _strip_inline_code_spans(line, "\x01")
        if _PLACEHOLDER_RE.search(stripped_line):
            errors.append(_issue("error", lno, "PLACEHOLDER_STUB", "Unresolved placeholder stub found in prose"))
        if _ENTITY_RE.search(stripped_line):
            errors.append(_issue("error", lno, "HTML_ENTITY", "HTML entity is not allowed outside code spans/fences"))
        if _ARROW_RE.search(stripped_line):
            errors.append(_issue("error", lno, "UNICODE_ARROW", "Unicode arrow is not allowed outside code spans/fences"))

        for img_match in _IMAGE_LINK_RE.finditer(stripped_line):
            if _is_escaped(stripped_line, img_match.start()):
                continue
            image_count += 1
            if _COVER_TARGET_RE.fullmatch(img_match.group(2).strip()):
                cover_matches.append((lno, stripped_line, img_match.group(0)))
            _validate_image_link(
                img_match.group(2),
                lno,
                valid_video_id,
                resolved_assets_root,
                referenced_files,
                errors,
                flagged_symlink_rels=flagged_symlink_rels,
            )

        for ts_match in _TIMESTAMP_LINK_RE.finditer(stripped_line):
            pos = ts_match.start()
            if (pos > 0 and stripped_line[pos - 1] == "!") or _is_escaped(stripped_line, pos):
                continue
            timestamp_count += 1
            _validate_timestamp_link(
                ts_match.group(1),
                ts_match.group(2),
                lno,
                valid_video_id,
                duration_seconds,
                errors,
            )

    flush_table()
    if fence_state is not None:
        errors.append(_issue("error", fence_state[2], "UNCLOSED_FENCE", "Unclosed fenced code block"))

    if cover_matches:
        flagged_lines: set[int] = set()
        for match_idx, (c_lno, c_stripped, c_full) in enumerate(cover_matches):
            if c_lno in flagged_lines:
                continue
            if first_h1_line is None:
                errors.append(
                    _issue(
                        "error",
                        c_lno,
                        "COVER_PLACEMENT",
                        "Cover image requires an H1 ('# <title>') heading above it",
                    )
                )
                flagged_lines.add(c_lno)
                continue
            in_header_slot = c_lno > first_h1_line and (first_h2_line is None or c_lno < first_h2_line)
            standalone_line = c_stripped.strip() == c_full
            blank_above = c_lno - 2 >= 0 and lines[c_lno - 2] == ""
            blank_below = c_lno < len(lines) and lines[c_lno] == ""
            if not (in_header_slot and standalone_line and blank_above and blank_below):
                errors.append(
                    _issue(
                        "error",
                        c_lno,
                        "COVER_PLACEMENT",
                        "Cover image must stand alone between the H1 heading and section 1 with 1 blank line above and below",
                    )
                )
                flagged_lines.add(c_lno)
            elif match_idx > 0:
                errors.append(
                    _issue(
                        "error",
                        c_lno,
                        "COVER_PLACEMENT",
                        "Duplicate cover image embed; only one cover image is allowed",
                    )
                )
                flagged_lines.add(c_lno)

    _check_headings_and_sections(h2_entries, lines, errors)
    prose_chars = _count_stripped_prose_chars(outside_lines)
    return prose_chars, image_count, timestamp_count, referenced_files


def _build_result(
    errors: list[ValidationIssue],
    warnings: list[ValidationIssue],
    metrics: dict[str, object],
) -> dict[str, object]:
    sort_key = lambda item: (item["line"] is None, int(item["line"]) if item["line"] is not None else 0)
    errors.sort(key=sort_key)
    warnings.sort(key=sort_key)
    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "metrics": metrics,
    }


def validate_digest(
    digest_path: Path,
    assets_root: Path | None = None,
    duration_seconds: float | None = None,
    transcript_chars: int | None = None,
    check_assets: bool = False,
) -> dict[str, object]:
    """Validate an exported Markdown digest against structure, link, asset, and hygiene rules."""
    path = Path(digest_path)
    resolved_assets_root = Path(assets_root) if assets_root is not None else path.parent / "assets"
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []
    metrics: dict[str, object] = {
        "prose_chars": 0,
        "transcript_chars": transcript_chars,
        "prose_ratio": None,
        "image_count": 0,
        "timestamp_count": 0,
    }

    try:
        raw = path.read_bytes()
    except OSError as exc:
        errors.append(_issue("error", None, "UNREADABLE_FILE", f"Could not read digest file {path}: {exc}"))
        return _build_result(errors, warnings, metrics)

    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append(_issue("error", 1, "UTF8_BOM", "UTF-8 BOM is not allowed at start of file"))
        raw_body = raw[3:]
    else:
        raw_body = raw

    crlf_count = raw_body.count(b"\r\n")
    if crlf_count > 0 or raw_body.count(b"\r") != crlf_count:
        errors.append(_issue("error", 1, "LINE_ENDINGS", "File must use LF line endings only"))

    try:
        text = raw_body.decode("utf-8")
    except UnicodeDecodeError as exc:
        errors.append(_issue("error", 1, "INVALID_UTF8", f"Digest file is not valid UTF-8: {exc}"))
        return _build_result(errors, warnings, metrics)

    norm_text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = _split_lf_lines(norm_text)

    if not norm_text.endswith("\n") or norm_text.endswith("\n\n"):
        eof_line = max(1, len(lines))
        errors.append(_issue("error", eof_line, "TRAILING_NEWLINE", "File must end with exactly one LF newline"))

    fm_end_idx, key_lines = _find_frontmatter_end(lines)
    valid_video_id = _validate_frontmatter(norm_text, key_lines, errors)

    flagged_symlink_rels: set[str] = set()
    prose_chars, image_count, timestamp_count, referenced_files = _scan_body(
        lines,
        fm_end_idx,
        valid_video_id,
        resolved_assets_root,
        duration_seconds,
        errors,
        flagged_symlink_rels=flagged_symlink_rels,
    )

    metrics["prose_chars"] = prose_chars
    metrics["image_count"] = image_count
    metrics["timestamp_count"] = timestamp_count

    if transcript_chars is not None and transcript_chars > 0:
        ratio = prose_chars / transcript_chars
        metrics["prose_ratio"] = ratio
        if transcript_chars >= 5000:
            if ratio > 0.85:
                errors.append(
                    _issue(
                        "error",
                        None,
                        "ANTI_DUMP_ERROR",
                        f"Stripped prose ratio {ratio:.2%} ({prose_chars}/{transcript_chars}) exceeds 85% limit",
                    )
                )
            elif ratio > 0.60:
                warnings.append(
                    _issue(
                        "warning",
                        None,
                        "ANTI_DUMP_WARNING",
                        f"Stripped prose ratio {ratio:.2%} ({prose_chars}/{transcript_chars}) exceeds 60% warning threshold",
                    )
                )

    if check_assets and valid_video_id is not None:
        if resolved_assets_root.is_symlink():
            if not any(e["code"] == "INVALID_IMAGE_PATH" and "symlink" in str(e["message"]).lower() for e in errors):
                errors.append(
                    _issue(
                        "error",
                        None,
                        "INVALID_IMAGE_PATH",
                        f"Assets root must not be a symlink: {resolved_assets_root}",
                    )
                )
        elif resolved_assets_root.is_dir():
            for asset_file in sorted(p for p in resolved_assets_root.rglob("*") if p.is_symlink() or p.is_file()):
                if asset_file.is_symlink():
                    rel_asset = asset_file.relative_to(resolved_assets_root).as_posix()
                    if rel_asset not in flagged_symlink_rels:
                        flagged_symlink_rels.add(rel_asset)
                        errors.append(
                            _issue(
                                "error",
                                None,
                                "INVALID_IMAGE_PATH",
                                f"Symlink asset is not allowed: {rel_asset}",
                            )
                        )
                elif asset_file.resolve() not in referenced_files:
                    rel_asset = asset_file.relative_to(resolved_assets_root).as_posix()
                    errors.append(
                        _issue(
                            "error",
                            None,
                            "ORPHAN_ASSET",
                            f"Unreferenced asset file in {resolved_assets_root}: {rel_asset}",
                        )
                    )

    return _build_result(errors, warnings, metrics)


def _format_text_report(digest_path: Path, result: dict[str, object]) -> str:
    errors = result["errors"]
    warnings = result["warnings"]
    assert isinstance(errors, list) and isinstance(warnings, list)
    status = "OK" if result["ok"] else "FAILED"
    out = [f"{status}: {digest_path} ({len(errors)} errors, {len(warnings)} warnings)"]
    for issue in [*errors, *warnings]:
        assert isinstance(issue, dict)
        sev = str(issue["severity"]).upper()
        lno = issue["line"]
        loc = f"L{lno}" if lno is not None else "file"
        out.append(f"[{sev}] {loc} {issue['code']}: {issue['message']}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for standalone digest validation."""
    parser = argparse.ArgumentParser(description="Validate an exported YouTube Markdown digest.")
    parser.add_argument("digest", type=Path, help="Path to the Markdown digest file.")
    parser.add_argument(
        "--assets-root",
        type=Path,
        default=None,
        help="Directory holding flat bundle/staged assets (defaults to <digest_dir>/assets).",
    )
    parser.add_argument(
        "--duration-seconds",
        type=float,
        default=None,
        help="Video duration in seconds for timestamp bound checks.",
    )
    parser.add_argument(
        "--transcript-chars",
        type=int,
        default=None,
        help="Normalized transcript character count for anti-dump checks.",
    )
    parser.add_argument(
        "--check-assets",
        action="store_true",
        help="Check that every file in <assets-root>/ is referenced in the digest.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        dest="output_format",
        help="Output report format (default: text).",
    )

    try:
        args = parser.parse_args(argv)
        if args.duration_seconds is not None and (
            not math.isfinite(args.duration_seconds) or args.duration_seconds < 0
        ):
            parser.error("--duration-seconds must be a finite non-negative number")
        if args.transcript_chars is not None and args.transcript_chars < 0:
            parser.error("--transcript-chars must be non-negative")
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    result = validate_digest(
        digest_path=args.digest,
        assets_root=args.assets_root,
        duration_seconds=args.duration_seconds,
        transcript_chars=args.transcript_chars,
        check_assets=args.check_assets,
    )

    if args.output_format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(_format_text_report(args.digest, result))

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
