"""Standalone deterministic validator for exported YouTube playlist Markdown digests."""

from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys

import yaml

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from validate_digest import (  # noqa: E402
    ValidationIssue,
    _ARROW_RE,
    _ENTITY_RE,
    _FENCE_RE,
    _PLACEHOLDER_RE,
    _TABLE_DELIM_ROW_RE,
    _THEMATIC_RE,
    _build_result,
    _find_closing_ticks,
    _find_frontmatter_end,
    _format_text_report,
    _is_escaped,
    _issue,
    _split_lf_lines,
    _strip_inline_code_spans,
    _validate_table_run,
)
from video_common import OUTPUT_DIR_NAME, parse_iso_datetime, parse_video_id, split_frontmatter  # noqa: E402

REQUIRED_FRONTMATTER_KEYS: tuple[str, ...] = (
    "list_id",
    "title",
    "channel",
    "url",
    "total_videos",
    "completed_videos",
    "incomplete_videos",
    "failed_videos",
    "status",
    "generated_at",
)

REQUIRED_HEADINGS: tuple[str, ...] = (
    "## 1. Tổng quan & khuyến nghị xem playlist",
    "## 2. Bản đồ nội dung & mạch kiến thức chung",
    "## 3. Danh sách video theo thứ tự & phán quyết",
    "## 4. Thứ tự ưu tiên xem đề xuất",
    "## 5. Điểm giao nhau, lặp lại & mâu thuẫn giữa các video",
    "## 6. Giới hạn, video lỗi & điểm chưa kiểm chứng",
)

_REQUIRED_HEADINGS_SET = frozenset(REQUIRED_HEADINGS)
_SECTION3_HEADING = REQUIRED_HEADINGS[2]
_EXPECTED_TABLE_HEADERS: tuple[str, ...] = (
    "STT",
    "Video",
    "Thời lượng",
    "Phán quyết",
    "Trạng thái",
    "Ghi chú nhanh",
)
_COUNT_KEYS: tuple[str, ...] = (
    "total_videos",
    "completed_videos",
    "incomplete_videos",
    "failed_videos",
)
_VALID_STATUSES = frozenset({"complete", "partial", "incomplete"})
_COMPLETED_ENTRY_STATUSES = frozenset({"complete", "partial", "skipped"})
_INCOMPLETE_ENTRY_STATUSES = frozenset({"incomplete", "unavailable_no_id"})
_FAILED_ENTRY_STATUSES = frozenset({"failed"})
_NO_LINK_ALLOWED_STATUSES = frozenset({"failed", "unavailable_no_id"})
_FAILED_ROW_VERDICTS = frozenset({"FAILED", "INCOMPLETE"})
_NON_NEG_INT_RE = re.compile(r"^[0-9]+$")
_LIST_ID_PLACEHOLDER_RE = re.compile(r"<list_id>")
_MD_LINK_RE = re.compile(r"(?<!!)\[((?:\\.|\[(?:\\.|[^\[\]\\])*\]|[^\[\]\\])+)\]\(([^)\n]*)\)")


def _mask_inline_code_spans(line: str) -> str:
    """Replace inline code spans with equal-length markers so character indices match line."""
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
            span_end = close + (end - idx)
            parts.append(line[cursor:idx])
            parts.append("\x01" * (span_end - idx))
            cursor = span_end
            idx = cursor
        else:
            idx = end

    if cursor == 0:
        return line
    parts.append(line[cursor:])
    return "".join(parts)


def _split_table_cells(raw_row: str) -> list[str] | None:
    """Split a Markdown table row on unescaped pipes outside inline code spans."""
    masked = _mask_inline_code_spans(raw_row)
    pipe_positions = [
        idx
        for idx, ch in enumerate(masked)
        if ch == "|" and not _is_escaped(masked, idx)
    ]
    if len(pipe_positions) < 2:
        return None
    if raw_row[: pipe_positions[0]].strip() != "" or raw_row[pipe_positions[-1] + 1 :].strip() != "":
        return None
    return [
        raw_row[pipe_positions[i] + 1 : pipe_positions[i + 1]].strip()
        for i in range(len(pipe_positions) - 1)
    ]


def _strip_cell_backticks(value: str) -> str:
    s = value.strip()
    if len(s) >= 2 and s.startswith("`") and s.endswith("`"):
        return s.strip("`").strip()
    return s


def _extract_markdown_links(cell: str) -> list[tuple[str, str]]:
    """Extract non-image, non-escaped Markdown links outside inline code spans."""
    masked = _mask_inline_code_spans(cell)
    links: list[tuple[str, str]] = []
    for match in _MD_LINK_RE.finditer(masked):
        if _is_escaped(masked, match.start()):
            continue
        label = cell[match.start(1) : match.end(1)]
        target = cell[match.start(2) : match.end(2)]
        links.append((label, target))
    return links


def _has_unsafe_note_link(target: str) -> str | None:
    if not target:
        return "Empty Markdown link target"
    if "\x00" in target:
        return f"NUL byte is not allowed in note link: {target!r}"
    if "\\" in target:
        return f"Backslashes are not allowed in note link: {target!r}"
    if target.startswith("/"):
        return f"Absolute leading '/' is not allowed in note link: {target!r}"
    if re.match(r"^[A-Za-z]:", target):
        return f"Drive-letter path is not allowed in note link: {target!r}"
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", target):
        return f"External URL is not allowed in Section 3 note link: {target!r}"
    if ":" in target:
        return f"Colon is not allowed in note link: {target!r}"
    parts = target.split("/")
    if ".." in parts:
        return f"Parent directory traversal ('..') is not allowed in note link: {target!r}"
    if len(parts) != 2:
        return f"Note link must be a 2-segment relative bundle path '<child_folder>/<child_file>.md': {target!r}"
    folder, filename = parts
    if not folder or not filename or folder == "." or filename == ".":
        return f"Invalid segment in note link: {target!r}"
    if folder.startswith(".") or filename.startswith("."):
        return f"Hidden segment is not allowed in note link: {target!r}"
    if not filename.endswith(".md"):
        return f"Note link must end with '.md': {target!r}"
    return None


def _validate_frontmatter(
    norm_text: str,
    key_lines: dict[str, int],
    errors: list[ValidationIssue],
) -> tuple[str | None, dict[str, int] | None, str | None]:
    """Validate playlist YAML frontmatter; return (list_id, parsed_counts, status)."""
    try:
        meta, _ = split_frontmatter(norm_text)
    except (yaml.YAMLError, ValueError) as exc:
        errors.append(_issue("error", 1, "INVALID_FRONTMATTER", f"Invalid YAML frontmatter: {exc}"))
        return None, None, None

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

    counts: dict[str, int] = {}
    for key in _COUNT_KEYS:
        raw_count = str_values.get(key)
        if raw_count is None:
            continue
        if not _NON_NEG_INT_RE.fullmatch(raw_count):
            errors.append(
                _issue(
                    "error",
                    key_lines.get(key, 1),
                    "INVALID_VIDEO_COUNT",
                    f"Frontmatter '{key}' must be a non-negative integer string, got {raw_count!r}",
                )
            )
            continue
        counts[key] = int(raw_count)

    all_counts = counts if len(counts) == len(_COUNT_KEYS) else None
    if all_counts is not None:
        expected_sum = (
            all_counts["completed_videos"]
            + all_counts["incomplete_videos"]
            + all_counts["failed_videos"]
        )
        if expected_sum != all_counts["total_videos"]:
            errors.append(
                _issue(
                    "error",
                    key_lines.get("total_videos", 1),
                    "COUNT_SUM_MISMATCH",
                    (
                        f"completed_videos ({all_counts['completed_videos']}) + "
                        f"incomplete_videos ({all_counts['incomplete_videos']}) + "
                        f"failed_videos ({all_counts['failed_videos']}) != "
                        f"total_videos ({all_counts['total_videos']})"
                    ),
                )
            )

    status = str_values.get("status")
    valid_status: str | None = None
    if status is not None:
        if status not in _VALID_STATUSES:
            errors.append(
                _issue("error", key_lines.get("status", 1), "INVALID_STATUS", f"Invalid status {status!r}")
            )
        else:
            valid_status = status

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

    if valid_status is not None and all_counts is not None:
        total = all_counts["total_videos"]
        completed = all_counts["completed_videos"]
        incomplete = all_counts["incomplete_videos"]
        failed = all_counts["failed_videos"]
        status_lno = key_lines.get("status", 1)

        if total == 0 and valid_status != "incomplete":
            errors.append(
                _issue(
                    "error",
                    status_lno,
                    "INCONSISTENT_STATUS",
                    "status must be 'incomplete' when total_videos is '0'",
                )
            )
        elif valid_status == "complete" and (failed > 0 or incomplete > 0):
            errors.append(
                _issue(
                    "error",
                    status_lno,
                    "INCONSISTENT_STATUS",
                    "status cannot be 'complete' when failed_videos > 0 or incomplete_videos > 0",
                )
            )
        elif valid_status == "incomplete" and total > 0 and completed != 0:
            errors.append(
                _issue(
                    "error",
                    status_lno,
                    "INCONSISTENT_STATUS",
                    "status cannot be 'incomplete' when total_videos > 0 and completed_videos > 0",
                )
            )

    parsed_counts = all_counts
    if parsed_counts is None and "total_videos" in counts:
        parsed_counts = {"total_videos": counts["total_videos"]}

    return str_values.get("list_id"), parsed_counts, valid_status


def _check_playlist_headings_and_sections(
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


def _scan_body(
    lines: list[str],
    fm_end_idx: int,
    errors: list[ValidationIssue],
) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Scan body lines for Markdown hygiene; return (h2_entries, outside_lines_with_lno)."""
    fence_state: tuple[str, int, int] | None = None
    prev_outside_blank = False
    table_run: list[tuple[int, str]] = []
    h2_entries: list[tuple[int, str]] = []
    outside_lines_with_lno: list[tuple[int, str]] = []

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

        outside_lines_with_lno.append((lno, line))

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

        if line.startswith("## "):
            h2_entries.append((idx, line))

        stripped_line = _strip_inline_code_spans(line, "\x01")
        if _PLACEHOLDER_RE.search(stripped_line) or _LIST_ID_PLACEHOLDER_RE.search(stripped_line):
            errors.append(_issue("error", lno, "PLACEHOLDER_STUB", "Unresolved placeholder stub found in prose"))
        if _ENTITY_RE.search(stripped_line):
            errors.append(_issue("error", lno, "HTML_ENTITY", "HTML entity is not allowed outside code spans/fences"))
        if _ARROW_RE.search(stripped_line):
            errors.append(_issue("error", lno, "UNICODE_ARROW", "Unicode arrow is not allowed outside code spans/fences"))

    flush_table()
    if fence_state is not None:
        errors.append(_issue("error", fence_state[2], "UNCLOSED_FENCE", "Unclosed fenced code block"))

    _check_playlist_headings_and_sections(h2_entries, lines, errors)
    return h2_entries, outside_lines_with_lno


def _parse_bundle_dir(
    raw_bd: object,
    resolved_output_dir: Path | None,
    errors: list[ValidationIssue],
) -> tuple[str | None, bool]:
    if raw_bd is None:
        return None, False
    if not isinstance(raw_bd, str) or not raw_bd:
        errors.append(
            _issue("error", None, "INVALID_PLAYLIST_BUNDLE_DIR", f"bundle_dir must be a non-empty string, got {raw_bd!r}")
        )
        return None, True
    if (
        "\x00" in raw_bd
        or ":" in raw_bd
        or "\\" in raw_bd
        or raw_bd.startswith("/")
        or raw_bd.endswith("/")
    ):
        errors.append(
            _issue(
                "error",
                None,
                "INVALID_PLAYLIST_BUNDLE_DIR",
                f"bundle_dir must be a relative POSIX path '{OUTPUT_DIR_NAME}/<pl_folder>', got {raw_bd!r}",
            )
        )
        return None, True
    parts = raw_bd.split("/")
    if (
        len(parts) != 2
        or parts[0] != OUTPUT_DIR_NAME
        or not parts[1]
        or parts[1] in {".", ".."}
        or parts[1].startswith(".")
    ):
        errors.append(
            _issue(
                "error",
                None,
                "INVALID_PLAYLIST_BUNDLE_DIR",
                f"bundle_dir must have exact 2-segment form '{OUTPUT_DIR_NAME}/<pl_folder>', got {raw_bd!r}",
            )
        )
        return None, True
    if resolved_output_dir is not None and (
        resolved_output_dir.is_symlink() or (resolved_output_dir / parts[1]).is_symlink()
    ):
        errors.append(
            _issue("error", None, "INVALID_PLAYLIST_BUNDLE_DIR", f"bundle_dir points to a symlink: {raw_bd!r}")
        )
        return None, True
    return raw_bd, False


def _load_playlist_state(
    playlist_state_path: Path,
    list_id: str | None,
    counts: dict[str, int] | None,
    errors: list[ValidationIssue],
    resolved_output_dir: Path | None = None,
) -> tuple[list[dict[str, object]] | None, str | None, bool]:
    try:
        raw = Path(playlist_state_path).read_text(encoding="utf-8")
        state = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(
            _issue("error", None, "INVALID_PLAYLIST_STATE", f"Could not load playlist state {playlist_state_path}: {exc}")
        )
        return None, None, False

    if not isinstance(state, dict) or not isinstance(state.get("entries"), list):
        errors.append(
            _issue("error", None, "INVALID_PLAYLIST_STATE", "Playlist state must be a JSON object with an 'entries' list")
        )
        return None, None, False

    if list_id is not None and state.get("list_id") is not None and str(state["list_id"]) != list_id:
        errors.append(
            _issue(
                "error",
                None,
                "LIST_ID_MISMATCH",
                f"Frontmatter list_id {list_id!r} does not match state.json list_id {state['list_id']!r}",
            )
        )

    raw_entries = state["entries"]
    entries: list[dict[str, object]] = []
    expected_completed = 0
    expected_incomplete = 0
    expected_failed = 0
    all_entries_valid = True

    for idx, entry in enumerate(raw_entries):
        if not isinstance(entry, dict):
            errors.append(
                _issue("error", None, "INVALID_PLAYLIST_STATE", f"State entry at index {idx} must be a JSON object")
            )
            all_entries_valid = False
            continue
        entries.append(entry)
        entry_status = entry.get("status")
        if entry_status in _COMPLETED_ENTRY_STATUSES:
            expected_completed += 1
        elif entry_status in _INCOMPLETE_ENTRY_STATUSES:
            expected_incomplete += 1
        elif entry_status in _FAILED_ENTRY_STATUSES:
            expected_failed += 1
        else:
            errors.append(
                _issue(
                    "error",
                    None,
                    "INVALID_STATE_ENTRY_STATUS",
                    f"State entry {entry.get('index', idx)} has unexpected status {entry_status!r}",
                )
            )
            all_entries_valid = False

    if not all_entries_valid:
        return None, None, False

    if counts is not None and all(k in counts for k in _COUNT_KEYS):
        if (
            counts["total_videos"] != len(entries)
            or counts["completed_videos"] != expected_completed
            or counts["incomplete_videos"] != expected_incomplete
            or counts["failed_videos"] != expected_failed
        ):
            errors.append(
                _issue(
                    "error",
                    None,
                    "STATE_COUNT_MISMATCH",
                    (
                        f"Frontmatter counts (total={counts['total_videos']}, completed={counts['completed_videos']}, "
                        f"incomplete={counts['incomplete_videos']}, failed={counts['failed_videos']}) "
                        f"do not match state.json (total={len(entries)}, completed={expected_completed}, "
                        f"incomplete={expected_incomplete}, failed={expected_failed})"
                    ),
                )
            )

    bundle_dir, bundle_dir_invalid = _parse_bundle_dir(state.get("bundle_dir"), resolved_output_dir, errors)
    return entries, bundle_dir, bundle_dir_invalid


def _cross_check_child_digest(
    child_path: Path,
    lno: int,
    verdict_cell: str,
    status_cell: str,
    expected_video_id: object,
    errors: list[ValidationIssue],
) -> None:
    try:
        child_text = child_path.read_text(encoding="utf-8")
        child_meta, _ = split_frontmatter(child_text)
    except (OSError, UnicodeDecodeError, yaml.YAMLError, ValueError) as exc:
        errors.append(
            _issue("error", lno, "INVALID_CHILD_DIGEST", f"Could not read child digest {child_path.name}: {exc}")
        )
        return

    child_verdict = child_meta.get("verdict")
    if verdict_cell != child_verdict:
        errors.append(
            _issue(
                "error",
                lno,
                "CHILD_VERDICT_MISMATCH",
                f"Row Phán quyết {verdict_cell!r} does not match child verdict {child_verdict!r}",
            )
        )

    child_status = child_meta.get("status")
    if status_cell != child_status:
        errors.append(
            _issue(
                "error",
                lno,
                "CHILD_STATUS_MISMATCH",
                f"Row Trạng thái {status_cell!r} does not match child status {child_status!r}",
            )
        )

    child_video_id = child_meta.get("video_id")
    if child_video_id is not None:
        try:
            parsed_child_id = parse_video_id(str(child_video_id))
        except ValueError as exc:
            errors.append(
                _issue("error", lno, "INVALID_CHILD_DIGEST", f"Invalid child video_id in {child_path.name}: {exc}")
            )
            return
        if isinstance(expected_video_id, str) and expected_video_id and parsed_child_id != expected_video_id:
            errors.append(
                _issue(
                    "error",
                    lno,
                    "CHILD_VIDEO_ID_MISMATCH",
                    f"Child digest video_id {parsed_child_id!r} does not match state video_id {expected_video_id!r}",
                )
            )


def _extract_table_runs(section_lines: list[tuple[int, str]]) -> list[list[tuple[int, str]]]:
    runs: list[list[tuple[int, str]]] = []
    current: list[tuple[int, str]] = []
    for lno, line in section_lines:
        if line.lstrip().startswith("|"):
            current.append((lno, line))
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    return runs


def _validate_section3(
    h2_entries: list[tuple[int, str]],
    outside_lines_with_lno: list[tuple[int, str]],
    total_lines: int,
    total_videos: int | None,
    state_entries: list[dict[str, object]] | None,
    bundle_dir: str | None,
    bundle_dir_invalid: bool,
    playlist_state_supplied: bool,
    digest_parent: Path,
    resolved_output_dir: Path | None,
    errors: list[ValidationIssue],
) -> int:
    """Validate Section 3 explanation or 6-column table and child links; return row_count."""
    sec3_pos: int | None = None
    for pos, (_, heading_text) in enumerate(h2_entries):
        if heading_text == _SECTION3_HEADING:
            sec3_pos = pos
            break

    if sec3_pos is None:
        return 0

    sec3_heading_lno = h2_entries[sec3_pos][0] + 1
    next_h2_lno = (h2_entries[sec3_pos + 1][0] + 1) if sec3_pos + 1 < len(h2_entries) else (total_lines + 1)
    sec3_lines = [
        (lno, ln)
        for lno, ln in outside_lines_with_lno
        if sec3_heading_lno < lno < next_h2_lno
    ]
    table_runs = _extract_table_runs(sec3_lines)

    if total_videos == 0:
        if table_runs:
            errors.append(
                _issue(
                    "error",
                    table_runs[0][0][0],
                    "UNEXPECTED_SECTION3_TABLE",
                    "Section 3 must not contain a table when total_videos is '0'",
                )
            )
        has_explanation = any(ln.strip() and not ln.lstrip().startswith("|") for _, ln in sec3_lines)
        if not has_explanation:
            errors.append(
                _issue(
                    "error",
                    sec3_heading_lno,
                    "MISSING_SECTION3_EXPLANATION",
                    "Section 3 must contain a short non-empty explanation line when total_videos is '0'",
                )
            )
        return 0

    missing_bundle_dir_emitted = False

    def emit_missing_bundle_dir() -> None:
        nonlocal missing_bundle_dir_emitted
        if (
            not missing_bundle_dir_emitted
            and state_entries is not None
            and bundle_dir is None
            and not bundle_dir_invalid
        ):
            errors.append(
                _issue(
                    "error",
                    sec3_heading_lno,
                    "MISSING_PLAYLIST_BUNDLE_DIR",
                    "Playlist state is missing bundle_dir for linked child notes",
                )
            )
            missing_bundle_dir_emitted = True

    if state_entries is not None and any(
        entry.get("status") not in _NO_LINK_ALLOWED_STATUSES for entry in state_entries
    ):
        emit_missing_bundle_dir()

    if not table_runs:
        if total_videos is not None and total_videos > 0:
            errors.append(
                _issue(
                    "error",
                    sec3_heading_lno,
                    "MISSING_SECTION3_TABLE",
                    "Section 3 must contain the 6-column playlist video table",
                )
            )
        return 0

    if len(table_runs) > 1:
        errors.append(
            _issue(
                "error",
                table_runs[1][0][0],
                "MULTIPLE_SECTION3_TABLES",
                "Section 3 must contain only one video table",
            )
        )

    table_run = table_runs[0]
    if len(table_run) < 2:
        errors.append(
            _issue(
                "error",
                table_run[0][0],
                "INVALID_SECTION3_TABLE",
                "Section 3 table must include a header row and delimiter row",
            )
        )
        return 0

    header_lno, header_raw = table_run[0]
    header_cells = _split_table_cells(header_raw)
    if header_cells != list(_EXPECTED_TABLE_HEADERS):
        errors.append(
            _issue(
                "error",
                header_lno,
                "INVALID_SECTION3_TABLE",
                f"Section 3 table header must be {list(_EXPECTED_TABLE_HEADERS)!r}, got {header_cells!r}",
            )
        )

    delim_lno, delim_raw = table_run[1]
    delim_cells = _split_table_cells(delim_raw)
    if not _TABLE_DELIM_ROW_RE.match(delim_raw) or delim_cells is None or len(delim_cells) != 6:
        errors.append(
            _issue(
                "error",
                delim_lno,
                "INVALID_SECTION3_TABLE",
                "Section 3 table delimiter row must have 6 columns",
            )
        )

    data_rows = table_run[2:]
    row_count = len(data_rows)

    if total_videos is not None and row_count != total_videos:
        errors.append(
            _issue(
                "error",
                header_lno,
                "ROW_COUNT_MISMATCH",
                f"Section 3 table has {row_count} rows, expected {total_videos}",
            )
        )

    if state_entries is not None and row_count != len(state_entries):
        errors.append(
            _issue(
                "error",
                header_lno,
                "STATE_ROW_COUNT_MISMATCH",
                f"Section 3 table has {row_count} rows, state.json has {len(state_entries)} entries",
            )
        )

    align_state = state_entries is not None and row_count == len(state_entries)
    check_files = resolved_output_dir is not None

    for row_idx, (lno, raw_row) in enumerate(data_rows, start=1):
        cells = _split_table_cells(raw_row)
        if cells is None or len(cells) != 6:
            continue

        stt_val = _strip_cell_backticks(cells[0])
        if stt_val != str(row_idx):
            errors.append(
                _issue("error", lno, "INVALID_STT", f"Expected sequential STT {row_idx!r}, got {stt_val!r}")
            )

        video_cell = cells[1]
        verdict_cell = _strip_cell_backticks(cells[3])
        status_cell = _strip_cell_backticks(cells[4])
        links = _extract_markdown_links(video_cell)

        safe_targets: list[str] = []
        for _, target_raw in links:
            target = target_raw.strip()
            unsafe_msg = _has_unsafe_note_link(target)
            if unsafe_msg is not None:
                errors.append(_issue("error", lno, "INVALID_NOTE_LINK", unsafe_msg))
            else:
                safe_targets.append(target)

        entry = state_entries[row_idx - 1] if align_state and state_entries is not None else None
        if entry is not None and entry.get("index") != row_idx:
            errors.append(
                _issue(
                    "error",
                    lno,
                    "STATE_INDEX_MISMATCH",
                    f"Row {row_idx} does not match state entry index {entry.get('index')!r}",
                )
            )

        if entry is not None and entry.get("status") in _NO_LINK_ALLOWED_STATUSES:
            expected_entry_status = entry.get("status")
            if status_cell != expected_entry_status:
                errors.append(
                    _issue(
                        "error",
                        lno,
                        "ENTRY_STATUS_MISMATCH",
                        f"Row Trạng thái {status_cell!r} does not match state entry status {expected_entry_status!r}",
                    )
                )
            if verdict_cell not in _FAILED_ROW_VERDICTS:
                errors.append(
                    _issue(
                        "error",
                        lno,
                        "INVALID_FAILED_VERDICT",
                        f"Row Phán quyết for {entry.get('status')!r} entry must be INCOMPLETE or FAILED, got {verdict_cell!r}",
                    )
                )
            if safe_targets:
                emit_missing_bundle_dir()
            if check_files:
                failed_lookup_root: Path | None = (
                    resolved_output_dir / PurePosixPath(bundle_dir).name
                    if (state_entries is not None and bundle_dir is not None and resolved_output_dir is not None)
                    else None
                )
                if failed_lookup_root is not None:
                    for target in safe_targets:
                        if not (failed_lookup_root / target).is_file():
                            errors.append(
                                _issue(
                                    "error",
                                    lno,
                                    "BROKEN_LINK",
                                    f"Broken Markdown link in {entry.get('status')!r} row: {target!r}",
                                )
                            )
            continue

        if entry is not None:
            note_path_raw = entry.get("note_path")
            if not isinstance(note_path_raw, str) or not note_path_raw.strip():
                errors.append(
                    _issue(
                        "error",
                        lno,
                        "MISSING_STATE_NOTE_PATH",
                        f"State entry {row_idx} with status {entry.get('status')!r} is missing note_path",
                    )
                )
            elif not links:
                display_rel = "/".join(PurePosixPath(note_path_raw.replace("\\", "/")).parts[-2:])
                errors.append(
                    _issue(
                        "error",
                        lno,
                        "MISSING_NOTE_LINK",
                        f"Row {row_idx} must contain a relative Markdown link to {display_rel!r}",
                    )
                )
            elif safe_targets and bundle_dir is not None:
                raw_parts = note_path_raw.split("/")
                np_safe = (
                    "\x00" not in note_path_raw
                    and ":" not in note_path_raw
                    and "\\" not in note_path_raw
                    and not note_path_raw.startswith("/")
                    and all(seg not in {"", ".", ".."} and not seg.startswith(".") for seg in raw_parts)
                )
                expected_rel: str | None = None
                if np_safe:
                    try:
                        rel_obj = PurePosixPath(note_path_raw).relative_to(PurePosixPath(bundle_dir))
                        if len(rel_obj.parts) == 2 and rel_obj.parts[1].endswith(".md"):
                            expected_rel = rel_obj.as_posix()
                    except ValueError:
                        expected_rel = None
                if expected_rel is None:
                    errors.append(
                        _issue(
                            "error",
                            lno,
                            "CHILD_OUTSIDE_PLAYLIST_BUNDLE",
                            (
                                f"State entry {row_idx} note_path {note_path_raw!r} must lie strictly inside "
                                f"{bundle_dir!r} as '<child_folder>/<child_file>.md'"
                            ),
                        )
                    )
                elif safe_targets[0] != expected_rel:
                    errors.append(
                        _issue(
                            "error",
                            lno,
                            "NOTE_LINK_MISMATCH",
                            f"Row {row_idx} links to {safe_targets[0]!r}, expected {expected_rel!r}",
                        )
                    )

        lookup_root: Path | None = None
        if check_files:
            if state_entries is not None:
                if bundle_dir is not None and resolved_output_dir is not None:
                    lookup_root = resolved_output_dir / PurePosixPath(bundle_dir).name
            elif not playlist_state_supplied:
                lookup_root = digest_parent

        if lookup_root is not None:
            for target in safe_targets:
                child_path = lookup_root / target
                if not child_path.is_file():
                    errors.append(
                        _issue(
                            "error",
                            lno,
                            "MISSING_CHILD_NOTE",
                            f"Referenced child digest does not exist: {target!r}",
                        )
                    )
                    continue
                _cross_check_child_digest(
                    child_path=child_path,
                    lno=lno,
                    verdict_cell=verdict_cell,
                    status_cell=status_cell,
                    expected_video_id=entry.get("video_id") if entry is not None else None,
                    errors=errors,
                )

    return row_count


def validate_playlist(
    digest_path: Path,
    playlist_state_path: Path | None = None,
    output_dir: Path | None = None,
) -> dict[str, object]:
    """Validate an exported playlist Markdown digest against structure, hygiene, and state/child contracts."""
    path = Path(digest_path)
    resolved_output_dir: Path | None = None
    if output_dir is not None:
        resolved_output_dir = Path(output_dir)
    elif playlist_state_path is not None:
        resolved_output_dir = path.parent.parent

    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []
    metrics: dict[str, object] = {
        "row_count": 0,
        "total_videos": None,
    }

    try:
        raw = path.read_bytes()
    except OSError as exc:
        errors.append(_issue("error", None, "UNREADABLE_FILE", f"Could not read playlist digest {path}: {exc}"))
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
        errors.append(_issue("error", 1, "INVALID_UTF8", f"Playlist digest file is not valid UTF-8: {exc}"))
        return _build_result(errors, warnings, metrics)

    norm_text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = _split_lf_lines(norm_text)

    if not norm_text.endswith("\n") or norm_text.endswith("\n\n"):
        eof_line = max(1, len(lines))
        errors.append(_issue("error", eof_line, "TRAILING_NEWLINE", "File must end with exactly one LF newline"))

    fm_end_idx, key_lines = _find_frontmatter_end(lines)
    list_id, counts, _ = _validate_frontmatter(norm_text, key_lines, errors)
    total_videos = counts.get("total_videos") if counts is not None else None
    metrics["total_videos"] = total_videos

    h2_entries, outside_lines_with_lno = _scan_body(lines, fm_end_idx, errors)

    state_entries: list[dict[str, object]] | None = None
    bundle_dir: str | None = None
    bundle_dir_invalid = False
    playlist_state_supplied = playlist_state_path is not None
    if playlist_state_path is not None:
        state_entries, bundle_dir, bundle_dir_invalid = _load_playlist_state(
            playlist_state_path, list_id, counts, errors, resolved_output_dir=resolved_output_dir
        )

    row_count = _validate_section3(
        h2_entries=h2_entries,
        outside_lines_with_lno=outside_lines_with_lno,
        total_lines=len(lines),
        total_videos=total_videos,
        state_entries=state_entries,
        bundle_dir=bundle_dir,
        bundle_dir_invalid=bundle_dir_invalid,
        playlist_state_supplied=playlist_state_supplied,
        digest_parent=path.parent,
        resolved_output_dir=resolved_output_dir,
        errors=errors,
    )
    metrics["row_count"] = row_count

    return _build_result(errors, warnings, metrics)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for standalone playlist digest validation."""
    parser = argparse.ArgumentParser(description="Validate an exported YouTube playlist Markdown digest.")
    parser.add_argument("digest", type=Path, help="Path to the playlist Markdown digest file.")
    parser.add_argument(
        "--playlist-state",
        type=Path,
        default=None,
        help="Optional path to cache/playlists/<list_id>/state.json for entry cross-checks.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional root output/ directory holding playlist bundles (defaults to <digest_dir>/.. when --playlist-state is provided).",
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
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    result = validate_playlist(
        digest_path=args.digest,
        playlist_state_path=args.playlist_state,
        output_dir=args.output_dir,
    )

    if args.output_format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(_format_text_report(args.digest, result))

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
