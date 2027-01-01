"""Standalone Markdown hygiene, backtick, link, invariance, and parity checker."""

from __future__ import annotations

import argparse
import html
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys
from urllib.parse import unquote

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
THEMATIC_RE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
HEADING_RE = re.compile(r"^(#{1,6}) (.*)$")
LIST_RE = re.compile(r"^(\s*)([*+-]|\d+\.) (.*)$")
PLAIN_NUM_RE = re.compile(
    r"^((<=|>=|==|!=|<|>|=)\s*)?(0|[1-9][\d,]*)(\.\d+)?"
    r"(%|[–-](0|[1-9][\d,]*)(\.\d+)?%?)?$"
)
ISO_YEAR_MONTH_RE = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])$")
DOUBLE_QUOTE_RE = re.compile(r'^"[^"]+"$|^\'[^\']+\'$')
ENTITY_RE = re.compile(r"&(#\d+|#x[0-9a-fA-F]+|[A-Za-z]+);")
DELIM_BAD_RE = re.compile(r"\|\s*:?(-{4,}|-{1,2}):?\s*(?=\||$)")
DELIM_ROW_RE = re.compile(r"^\|(?:\s*:?-+:?\s*\|)+$")
PADDED_PIPE_RE = re.compile(r"[^| ] {2,}\||\| {2,}[^| ]")
EMPTY_CELL_RE = re.compile(r"\| {3,}\||\|\||\| \|")
CAPS_RE = re.compile(r"^[A-Z][A-Z0-9_-]{1,30}$")
IDENT_RE = re.compile(r"[_/\-\\{}()\[\]|$^*~`#<>;=:]|[a-z][A-Z]")
TAG_RE = re.compile(r"^[A-Za-z0-9_+-]+$")
SETEXT_H1_RE = re.compile(r"^=+\s*$")
SETEXT_H2_RE = re.compile(r"^-+\s*$")
EMPTY_DASH_RE = re.compile(r"\|\s*[—–-]\s*(?=\|)")
MD_REF_DEF_RE = re.compile(r"^\s*\[[^\]]+\]:\s*(<[^>]+>|\S+)")

Block = tuple[str, str, list[str], int]
Span = tuple[int, int, int, str]


def _extract_frontmatter(lines: list[str]) -> tuple[list[str], int]:
    if not lines or lines[0] != "---":
        return [], 0
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            return lines[: idx + 1], idx + 1
    return [], 0


def _is_fence_open(match: re.Match[str] | None) -> bool:
    if not match:
        return False
    return not (match.group(2)[0] == "`" and "`" in match.group(3))


def _is_fence_close(match: re.Match[str] | None, fence: tuple[str, int, str, int, list[str]]) -> bool:
    if not match or match.group(3).strip():
        return False
    return match.group(2)[0] == fence[0] and len(match.group(2)) >= fence[1]


def split_document(text: str) -> tuple[list[str], list[Block]]:
    """Split Markdown into leading frontmatter lines and prose or fence blocks."""
    lines = text.replace("\r\n", "\n").splitlines()
    fm, start = _extract_frontmatter(lines)
    blocks: list[Block] = []
    prose: list[str] = []
    prose_start = start + 1
    fence: tuple[str, int, str, int, list[str]] | None = None
    for idx in range(start, len(lines)):
        line, lno = lines[idx], idx + 1
        match = FENCE_RE.match(line)
        if fence is None and _is_fence_open(match):
            if prose:
                blocks.append(("prose", "", prose, prose_start))
                prose = []
            assert match is not None
            fence = (match.group(2)[0], len(match.group(2)), match.group(3).strip(), lno, [])
        elif fence is not None and _is_fence_close(match, fence):
            blocks.append(("fence", fence[2], fence[4], fence[3]))
            fence, prose_start = None, lno + 1
        else:
            (fence[4] if fence is not None else prose).append(line)
    if fence is not None:
        blocks.append(("unclosed_fence", fence[2], fence[4], fence[3]))
    elif prose:
        blocks.append(("prose", "", prose, prose_start))
    return fm, blocks


def _find_closing_ticks(line: str, pos: int, count: int) -> int:
    n = len(line)
    while pos < n:
        if line[pos] == "`":
            end = pos
            while end < n and line[end] == "`":
                end += 1
            if end - pos == count:
                return pos
            pos = end
        else:
            pos += 1
    return -1


def _is_escaped(line: str, idx: int) -> bool:
    slashes = 0
    while idx - 1 - slashes >= 0 and line[idx - 1 - slashes] == "\\":
        slashes += 1
    return slashes % 2 == 1


def scan_inline_spans(line: str) -> list[Span]:
    """Return balanced inline code spans as (start, end, tick_count, content)."""
    spans: list[Span] = []
    idx, n = 0, len(line)
    while idx < n:
        if line[idx] != "`" or _is_escaped(line, idx):
            idx += 1
            continue
        end = idx
        while end < n and line[end] == "`":
            end += 1
        count = end - idx
        close = _find_closing_ticks(line, end, count)
        if close != -1:
            spans.append((idx, close + count, count, line[end:close]))
            idx = close + count
        else:
            idx = end
    return spans


def _strip_inline(line: str, spans: list[Span], replacement: str = "X") -> str:
    if not spans:
        return line
    parts: list[str] = []
    cursor = 0
    for start, end, _, _ in spans:
        parts.append(line[cursor:start])
        parts.append(replacement)
        cursor = end
    parts.append(line[cursor:])
    return "".join(parts)


def _split_unescaped_pipes(row: str) -> list[str]:
    parts: list[str] = []
    cur: list[str] = []
    idx = 0
    while idx < len(row):
        ch = row[idx]
        if ch == "\\" and idx + 1 < len(row):
            cur.append(ch)
            cur.append(row[idx + 1])
            idx += 2
            continue
        if ch == "|":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        idx += 1
    parts.append("".join(cur))
    return parts


def _is_plain_number(content: str) -> bool:
    if ISO_YEAR_MONTH_RE.fullmatch(content):
        return False
    return bool(PLAIN_NUM_RE.fullmatch(content))


def _check_boundaries(raw: bytes, text: str) -> list[str]:
    issues: list[str] = []
    if raw.startswith(b"\xef\xbb\xbf"):
        issues.append("L1: UTF-8 BOM at start of file")
    crlf = raw.count(b"\r\n")
    if raw.count(b"\r") != crlf or (crlf > 0 and raw.count(b"\n") != crlf):
        issues.append("L1: mixed or bare-CR line endings")
    if text.lstrip("\ufeff").startswith("\n"):
        issues.append("L1: leading blank line")
    if not text.endswith("\n") or text.endswith("\n\n"):
        issues.append("L1: file must end with exactly one newline")
    for lno, line in enumerate(text.splitlines(), 1):
        if "\u00a0" in line or "\u200b" in line:
            issues.append(f"L{lno}: invisible space (NBSP or ZWSP)")
    return issues


def _check_fence(block: Block, lines: list[str], fm_len: int) -> list[str]:
    kind, tag, body, start = block
    issues: list[str] = []
    if kind == "unclosed_fence":
        issues.append(f"L{start}: unclosed code fence")
    if lines[start - 1].lstrip().startswith("~"):
        issues.append(f"L{start}: tilde code fence (use backticks)")
    if not tag:
        issues.append(f"L{start}: opening code fence missing language tag")
    if start - 1 > fm_len and lines[start - 2] != "":
        issues.append(f"L{start}: missing blank line before code fence")
    end_idx = start + len(body)
    if kind == "fence" and end_idx + 1 < len(lines) and lines[end_idx + 1] != "":
        issues.append(f"L{end_idx + 1}: missing blank line after code fence")
    return issues


def _has_unspaced_pipe(stripped: str) -> bool:
    for idx, ch in enumerate(stripped):
        if ch != "|" or _is_escaped(stripped, idx):
            continue
        if idx > 0 and stripped[idx - 1] not in (" ", "|"):
            return True
        if idx + 1 < len(stripped) and stripped[idx + 1] not in (" ", "|"):
            return True
    return False


def _has_bad_emphasis(stripped: str, strip_list_marker: bool = True) -> bool:
    text = re.sub(r"^\s*[*+-]\s+", "", stripped) if strip_list_marker else stripped
    clean = re.sub(r"\\.", " ", text)
    if "****" in clean:
        return True
    doubles = list(re.finditer(r"(?<!\*)\*\*(?!\*)", clean))
    for i in range(0, len(doubles) - 1, 2):
        inner = clean[doubles[i].end() : doubles[i + 1].start()]
        if not inner or inner[0].isspace() or inner[-1].isspace():
            return True
    if len(doubles) % 2 == 1:
        pos = doubles[-1]
        if (pos.start() == 0 or clean[pos.start() - 1].isspace()) and (
            pos.end() == len(clean) or clean[pos.end()].isspace()
        ):
            return True
    no_arith = re.sub(r"(?<=\d) \* (?=\d)", " x ", clean)
    singles = list(re.finditer(r"(?<!\*)\*(?!\*)", no_arith))
    for i in range(0, len(singles) - 1, 2):
        inner = no_arith[singles[i].end() : singles[i + 1].start()]
        if not inner or inner[0].isspace() or inner[-1].isspace():
            return True
    return False


def _escape_unescaped_pipes(text: str) -> str:
    out: list[str] = []
    for idx, ch in enumerate(text):
        if ch == "|" and not _is_escaped(text, idx):
            out.append(r"\|")
        else:
            out.append(ch)
    return "".join(out)


def _space_unescaped_pipes(text: str) -> str:
    out: list[str] = []
    for idx, ch in enumerate(text):
        if ch == "|" and not _is_escaped(text, idx):
            out.append(" | ")
        else:
            out.append(ch)
    return "".join(out)


def _check_table_row(row: str, lno: int, is_delim: bool) -> list[str]:
    issues: list[str] = []
    row_r = row.rstrip()
    if re.search(r"[^|\s]\s*$", row) or (row_r.endswith("|") and _is_escaped(row_r, len(row_r) - 1)):
        issues.append(f"L{lno}: table row missing closing pipe")
    spans = scan_inline_spans(row)
    for _, _, _, content in spans:
        for idx, ch in enumerate(content):
            if ch == "|" and not _is_escaped(content, idx):
                issues.append(f"L{lno}: unescaped pipe inside table inline code")
                break
    stripped = _strip_inline(row, spans)
    if PADDED_PIPE_RE.search(stripped):
        issues.append(f"L{lno}: padded table pipe")
    if _has_unspaced_pipe(stripped):
        issues.append(f"L{lno}: unspaced table pipe")
    if EMPTY_CELL_RE.search(stripped):
        issues.append(f"L{lno}: empty table cell must use two spaces")
    if EMPTY_DASH_RE.search(stripped):
        issues.append(f"L{lno}: empty table cell must use two spaces (not dash)")
    if is_delim and DELIM_BAD_RE.search(stripped):
        issues.append(f"L{lno}: table delimiter must use exactly 3 hyphens")
    return issues


def _check_table(lines: list[str], start: int, end: int, fm_len: int) -> list[str]:
    issues: list[str] = []
    if start > fm_len and lines[start - 1] != "":
        issues.append(f"L{start + 1}: missing blank line before table")
    if end + 1 < len(lines) and lines[end + 1] != "":
        issues.append(f"L{end + 1}: missing blank line after table")
    elif end + 2 < len(lines) and lines[end + 1] == "" and lines[end + 2].startswith("|"):
        if not (end + 3 < len(lines) and DELIM_ROW_RE.match(lines[end + 3])):
            issues.append(f"L{end + 2}: blank line inside table")
    if end == start or not DELIM_ROW_RE.match(lines[start + 1]):
        issues.append(f"L{start + 1}: table missing delimiter row")
    expected_cols = len(_split_unescaped_pipes(lines[start])) - 2
    for idx in range(start, end + 1):
        row = lines[idx]
        is_delim = idx == start + 1 and bool(DELIM_ROW_RE.match(row))
        issues.extend(_check_table_row(row, idx + 1, is_delim))
        cols = len(_split_unescaped_pipes(row)) - 2
        if cols != expected_cols:
            issues.append(f"L{idx + 1}: table column count {cols} != {expected_cols}")
    return issues


def _find_unescaped(line: str, pos: int, target: str) -> int:
    while pos < len(line):
        if line[pos] == "\\" and pos + 1 < len(line):
            pos += 2
            continue
        if line[pos] == target:
            return pos + 1
        pos += 1
    return -1


def _skip_dest_or_code(line: str, pos: int) -> int:
    ch = line[pos]
    if ch == "\\":
        return min(pos + 2, len(line))
    if ch == "`":
        end = pos
        while end < len(line) and line[end] == "`":
            end += 1
        close = _find_closing_ticks(line, end, end - pos)
        return close + (end - pos) if close != -1 else end
    if ch in ('"', "'") and pos > 0 and line[pos - 1] == " ":
        return _find_unescaped(line, pos + 1, ch)
    return pos + 1


def _has_closing_link_paren(line: str, pos: int) -> bool:
    while pos < len(line) and line[pos] == " ":
        pos += 1
    if pos < len(line) and line[pos] == "<":
        pos = _find_unescaped(line, pos + 1, ">")
        if pos == -1:
            return False
    depth = 1
    while 0 <= pos < len(line):
        ch = line[pos]
        if ch in ("\\", "`", '"', "'"):
            pos = _skip_dest_or_code(line, pos)
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return True
        pos += 1
    return False


def _is_backtick_link_label(line: str, start: int, end: int) -> bool:
    if start < 1 or line[start - 1] != "[" or _is_escaped(line, start - 1):
        return False
    if start >= 2 and line[start - 2] == "!" and not _is_escaped(line, start - 2):
        return False
    return line[end : end + 2] == "](" and _has_closing_link_paren(line, end + 2)


def _check_inline_and_chars(line: str, lno: int, is_table: bool) -> list[str]:
    issues: list[str] = []
    spans = scan_inline_spans(line)
    for start, end, count, content in spans:
        if not content.strip():
            issues.append(f"L{lno}: empty inline backtick span")
        elif count != 1:
            continue
        elif _is_plain_number(content):
            issues.append(f"L{lno}: plain number wrapped in backticks (`{content}`)")
        elif DOUBLE_QUOTE_RE.fullmatch(content):
            issues.append(f"L{lno}: double-wrapped quoted string in backticks")
        elif _is_backtick_link_label(line, start, end):
            issues.append(f"L{lno}: backtick-wrapped link label (`{content}`)")
    stripped = _strip_inline(line, spans)
    if ENTITY_RE.search(stripped):
        issues.append(f"L{lno}: HTML entity outside code")
    if "→" in stripped or "⇒" in stripped:
        issues.append(f"L{lno}: Unicode arrow outside code")
    bad_emphasis = (
        any(_has_bad_emphasis(cell, strip_list_marker=False) for cell in _split_unescaped_pipes(stripped))
        if is_table
        else _has_bad_emphasis(stripped)
    )
    if bad_emphasis:
        issues.append(f"L{lno}: malformed or spaced emphasis")
    if is_table:
        if re.search(r"[^| ]  +[^| ]", stripped):
            issues.append(f"L{lno}: multiple consecutive spaces")
    elif re.search(r"[^ ]  +[^ ]", stripped.lstrip()):
        issues.append(f"L{lno}: multiple consecutive spaces")
    return issues


def _is_setext_base(line: str) -> bool:
    stripped = line.lstrip()
    if not stripped or stripped[0] in ("|", "#", ">"):
        return False
    return not bool(re.match(r"^([*+-]|\d+\.) ", stripped))


def _check_heading(
    line: str,
    idx: int,
    lines: list[str],
    fm_len: int,
    state: dict[str, int],
) -> list[str]:
    issues: list[str] = []
    lno = idx + 1
    if re.match(r"^#{1,6}[^# ]", line):
        issues.append(f"L{lno}: heading missing space after #")
    match = HEADING_RE.match(line)
    if not match:
        return issues
    level = len(match.group(1))
    if level == 1:
        state["h1_count"] += 1
        if state["h1_count"] > 1:
            issues.append(f"L{lno}: multiple H1 headings")
    if re.search(r"\s#+\s*$", line):
        issues.append(f"L{lno}: closing # on heading")
    if idx > fm_len and lines[idx - 1] != "":
        issues.append(f"L{lno}: missing blank line before heading")
    if idx + 1 < len(lines) and lines[idx + 1] != "":
        issues.append(f"L{lno}: missing blank line after heading")
    prev = state["prev_h"]
    if prev and level - prev > 1:
        issues.append(f"L{lno}: heading jump H{prev} -> H{level}")
    state["prev_h"] = level
    return issues


def _reset_list_if_dedented(line: str, state: dict) -> None:
    indent = len(line) - len(line.lstrip(" "))
    state["counters"] = {k: v for k, v in state["counters"].items() if indent >= k + 2}
    state["last"] = {k: v for k, v in state["last"].items() if indent >= k + 2}
    state["blank"] = False


def _check_list_line(line: str, lno: int, state: dict) -> list[str]:
    issues: list[str] = []
    if re.match(r"^\s*[*+] ", line):
        issues.append(f"L{lno}: use - for unordered list")
    if re.match(r"^\s*(-|\d+\.) {2,}\S", line):
        issues.append(f"L{lno}: multiple spaces after list marker")
    match = LIST_RE.match(line)
    if not match:
        _reset_list_if_dedented(line, state)
        return issues
    indent, marker = len(match.group(1)), match.group(2)
    kind = "ol" if marker.endswith(".") else "ul"
    if state["blank"] and state["last"].get(indent) == kind:
        issues.append(f"L{lno}: blank line between list items")
    state["counters"] = {k: v for k, v in state["counters"].items() if (k <= indent if kind == "ol" else k < indent)}
    if kind == "ol":
        num, expected = int(marker[:-1]), state["counters"].get(indent, 1)
        if num not in ({expected, 1} if state["block_gap"] else {expected}):
            issues.append(f"L{lno}: expected ordered item {expected}., got {num}.")
        state["counters"][indent] = num + 1
    state["last"] = {k: v for k, v in state["last"].items() if k < indent}
    state["last"][indent] = kind
    state["blank"] = state["block_gap"] = False
    return issues


def _check_prose_line(
    line: str,
    idx: int,
    lines: list[str],
    fm_len: int,
    hstate: dict[str, int],
    lstate: dict,
) -> list[str]:
    lno = idx + 1
    issues: list[str] = []
    if line.endswith((" ", "\t")):
        issues.append(f"L{lno}: trailing whitespace")
    if "\t" in line:
        issues.append(f"L{lno}: tab character outside code fence")
    if line == "":
        if idx > fm_len and lines[idx - 1] == "":
            issues.append(f"L{lno}: two or more consecutive blank lines")
        lstate["blank"] = True
        return issues
    prev_line = lines[idx - 1] if idx > fm_len else ""
    if _is_setext_base(prev_line) and (SETEXT_H1_RE.match(line) or SETEXT_H2_RE.match(line)):
        issues.append(f"L{lno}: setext heading underline")
    elif THEMATIC_RE.match(line):
        issues.append(f"L{lno}: thematic break")
    elif SETEXT_H1_RE.match(line):
        issues.append(f"L{lno}: setext heading underline")
    issues.extend(_check_heading(line, idx, lines, fm_len, hstate))
    issues.extend(_check_list_line(line, lno, lstate))
    issues.extend(_check_inline_and_chars(line, lno, False))
    return issues


def _check_table_run(body: list[str], offset: int, start: int, lines: list[str], fm_len: int) -> tuple[list[str], int]:
    end = offset
    while end + 1 < len(body) and body[end + 1].startswith("|"):
        end += 1
    issues = _check_table(lines, start - 1 + offset, start - 1 + end, fm_len)
    for pos in range(offset, end + 1):
        row = body[pos]
        if row.endswith((" ", "\t")):
            issues.append(f"L{start + pos}: trailing whitespace")
        if "\t" in row:
            issues.append(f"L{start + pos}: tab character outside code fence")
        issues.extend(_check_inline_and_chars(row, start + pos, True))
    return issues, end + 1


def _check_prose_block(block: Block, lines: list[str], fm_len: int, hstate: dict[str, int], lstate: dict) -> list[str]:
    _, _, body, start = block
    issues: list[str] = []
    offset = 0
    while offset < len(body):
        if body[offset].startswith("|"):
            t_issues, offset = _check_table_run(body, offset, start, lines, fm_len)
            issues.extend(t_issues)
            lstate["last"].clear()
            lstate["blank"], lstate["block_gap"] = False, True
        else:
            issues.extend(_check_prose_line(body[offset], start - 1 + offset, lines, fm_len, hstate, lstate))
            offset += 1
    return issues


def lint_bytes(raw: bytes) -> list[str]:
    """Run Markdown syntax, whitespace, table, heading, and hard backtick checks."""
    text = raw.decode("utf-8").replace("\r\n", "\n")
    issues = _check_boundaries(raw, text)
    lines = text.splitlines()
    fm, blocks = split_document(text)
    fm_len = len(fm)
    hstate = {"prev_h": 0, "h1_count": 0}
    lstate = {"counters": {}, "last": {}, "blank": False, "block_gap": False}
    for block in blocks:
        if block[0] == "prose":
            issues.extend(_check_prose_block(block, lines, fm_len, hstate, lstate))
        else:
            issues.extend(_check_fence(block, lines, fm_len))
            lstate["last"].clear()
            lstate["blank"], lstate["block_gap"] = False, True
    return issues


def report_advisory_spans(raw: bytes) -> list[str]:
    """Return non-failing single-backtick spans with plain words, phrases, or ALL-CAPS."""
    text = raw.decode("utf-8").replace("\r\n", "\n")
    _, blocks = split_document(text)
    hits: list[str] = []
    for kind, _, body, start in blocks:
        if kind != "prose":
            continue
        for offset, line in enumerate(body):
            for _, _, count, content in scan_inline_spans(line):
                if count != 1 or not content.strip():
                    continue
                if _is_plain_number(content) or DOUBLE_QUOTE_RE.fullmatch(content):
                    continue
                if CAPS_RE.fullmatch(content) or (
                    not IDENT_RE.search(content) and not re.search(r"\.[a-z0-9]{1,5}$", content)
                ):
                    hits.append(f"L{start + offset}: `{content}`")
    return hits


def _clean_link_target(raw: str) -> str | None:
    val = re.sub(r'\s+(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')\s*$', "", raw.strip()).strip()
    if val.startswith("<") and val.endswith(">"):
        val = val[1:-1].strip()
    val = val.split("#", 1)[0].strip()
    if not val or val.lower().startswith(("http://", "https://", "mailto:", "file://", "#")):
        return None
    if any(ch in val for ch in ("<", ">", "{", "}")):
        return None
    return unquote(val)


def _iter_inline_link_destinations(line: str) -> list[str]:
    """Extract inline Markdown link/image destinations with balanced parentheses."""
    dests: list[str] = []
    pos = 0
    length = len(line)
    while pos < length:
        idx = line.find("](", pos)
        if idx == -1:
            break
        if idx > 0 and _is_escaped(line, idx):
            pos = idx + 2
            continue
        start = idx + 2
        cur = start
        while cur < length and line[cur] == " ":
            cur += 1
        if cur < length and line[cur] == "<":
            close_angle = _find_unescaped(line, cur + 1, ">")
            if close_angle == -1:
                pos = start
                continue
            dest = line[cur:close_angle]
            cur = close_angle
            while cur < length and line[cur] != ")":
                if line[cur] in ('"', "'"):
                    q_end = _find_unescaped(line, cur + 1, line[cur])
                    cur = q_end if q_end != -1 else length
                    continue
                if line[cur] == "\\":
                    cur += 2
                    continue
                cur += 1
            if cur < length and line[cur] == ")":
                dests.append(dest)
                pos = cur + 1
                continue
            pos = start
            continue
        depth = 1
        while 0 <= cur < length:
            ch = line[cur]
            if ch in ("\\", "`", '"', "'"):
                cur = _skip_dest_or_code(line, cur)
                continue
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    dests.append(line[start:cur])
                    pos = cur + 1
                    break
            cur += 1
        else:
            pos = start
            continue
        if depth != 0:
            pos = start
    return dests


def _is_non_relative_local(cand: str) -> bool:
    win = PureWindowsPath(cand)
    return PurePosixPath(cand).is_absolute() or bool(win.drive or win.root)


def check_links(path: Path) -> list[str]:
    """Verify local relative Markdown links and reference definitions resolve on disk."""
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    _, blocks = split_document(text)
    issues: list[str] = []
    base = path.parent
    for kind, _, body, start in blocks:
        if kind != "prose":
            continue
        for offset, line in enumerate(body):
            lno = start + offset
            stripped = _strip_inline(line, scan_inline_spans(line), "")
            candidates: list[str] = []
            for raw_dest in _iter_inline_link_destinations(stripped):
                cand = _clean_link_target(raw_dest)
                if cand:
                    candidates.append(cand)
            m_ref = MD_REF_DEF_RE.match(stripped)
            if m_ref:
                cand = _clean_link_target(m_ref.group(1))
                if cand:
                    candidates.append(cand)
            for cand in candidates:
                if _is_non_relative_local(cand):
                    issues.append(f"L{lno}: non-relative local link '{cand}'")
                elif not (base / cand).exists():
                    issues.append(f"L{lno}: broken local link '{cand}'")
    return issues


def _flatten_prose(lines: list[str], start_line: int = 1) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    idx = 0
    while idx < len(lines):
        line, lno = lines[idx], start_line + idx
        nxt = lines[idx + 1] if idx + 1 < len(lines) else ""
        if _is_setext_base(line) and SETEXT_H1_RE.match(nxt):
            out.append((lno, f"# {line.strip()}"))
            idx += 2
        elif _is_setext_base(line) and SETEXT_H2_RE.match(nxt):
            out.append((lno, f"## {line.strip()}"))
            idx += 2
        else:
            if line.strip() and not THEMATIC_RE.match(line) and not SETEXT_H1_RE.match(line):
                out.append((lno, line))
            idx += 1
    return out


def _transform_plain(seg: str, is_table: bool) -> str:
    seg = html.unescape(seg).replace("→", "->").replace("⇒", "->")
    if is_table:
        while True:
            updated = EMPTY_DASH_RE.sub("| ", seg)
            if updated == seg:
                break
            seg = updated
        seg = _space_unescaped_pipes(seg)
    return re.sub(r" {2,}", " ", seg)


def _normalize_mech(line: str, is_table: bool) -> str:
    line = line.strip()
    if line.startswith("#"):
        match = re.match(r"^(#{1,6})\s*(.*)$", line)
        if match:
            title = re.sub(r"\s+#+$", "", match.group(2))
            line = f"{match.group(1)} {title}"
    else:
        line = re.sub(r"^[*+-]\s+", "- ", line)
        line = re.sub(r"^\d+\.\s+", "1. ", line)
    spans = scan_inline_spans(line)
    parts: list[str] = []
    cursor = 0
    for start, end, _, _ in spans:
        parts.append(_transform_plain(line[cursor:start], is_table))
        parts.append(line[start:end])
        cursor = end
    parts.append(_transform_plain(line[cursor:], is_table))
    return "".join(parts).strip()


def _span_alts(content: str, is_table: bool) -> list[str]:
    alts = {f"`{content}`", content, f'"{content}"', f"'{content}'", f"*{content}*", f"**{content}**"}
    if is_table and "|" in content:
        esc = _escape_unescaped_pipes(content)
        alts.update({f"`{esc}`", esc})
    if DOUBLE_QUOTE_RE.fullmatch(content):
        inner = content[1:-1]
        alts.update({inner, f"`{inner}`", f'"{inner}"', f"'{inner}'", f"*{inner}*", f"**{inner}**"})
    return sorted(alts, key=len, reverse=True)


def _escape_plain(seg: str, is_table: bool) -> str:
    if not is_table:
        return re.sub(r"(\\ )+", r"\\s+", re.escape(seg))
    parts: list[str] = []
    cur = 0
    for match in re.finditer(r"(?<!\\)((?:\\\\)*)\|", seg):
        parts.append(re.sub(r"(\\ )+", r"\\s+", re.escape(seg[cur : match.end(1)])))
        parts.append(r"\\?\|")
        cur = match.end()
    parts.append(re.sub(r"(\\ )+", r"\\s+", re.escape(seg[cur:])))
    return "".join(parts)


def _line_invariant_regex(old_line: str, is_table: bool) -> re.Pattern[str]:
    parts: list[str] = ["^"]
    cursor = 0
    for start, end, count, content in scan_inline_spans(old_line):
        parts.append(_escape_plain(old_line[cursor:start], is_table))
        alts = _span_alts(content, is_table) if count == 1 else [old_line[start:end]]
        parts.append("(?:" + "|".join(re.escape(a) for a in alts) + ")")
        cursor = end
    parts.append(_escape_plain(old_line[cursor:], is_table))
    parts.append("$")
    return re.compile("".join(parts))


def _delim_sig(line: str) -> list[tuple[bool, bool]]:
    cells = [c.strip() for c in line.strip().split("|")[1:-1]]
    return [(c.startswith(":"), c.endswith(":")) for c in cells]


def _lines_match(old_line: str, new_line: str) -> bool:
    if DELIM_ROW_RE.match(old_line.strip()) and DELIM_ROW_RE.match(new_line.strip()):
        return _delim_sig(old_line) == _delim_sig(new_line)
    old_t, new_t = old_line.lstrip().startswith("|"), new_line.lstrip().startswith("|")
    old_norm = _normalize_mech(old_line, old_t)
    new_norm = _normalize_mech(new_line, new_t)
    return bool(_line_invariant_regex(old_norm, old_t).fullmatch(new_norm))


def _check_block_pair(ob: Block, nb: Block) -> list[str]:
    if ob[0] != nb[0]:
        return [f"L{nb[3]}: block type changed {ob[0]} -> {nb[0]}"]
    if ob[0] != "prose":
        if ob[2] != nb[2]:
            return [f"L{nb[3]}: fenced code block body changed"]
        if ob[1] != nb[1] and not (ob[1] == "" and TAG_RE.fullmatch(nb[1])):
            return [f"L{nb[3]}: fence tag changed '{ob[1]}' -> '{nb[1]}'"]
        return []
    old_lines, new_lines = _flatten_prose(ob[2], ob[3]), _flatten_prose(nb[2], nb[3])
    if len(old_lines) != len(new_lines):
        return [f"L{nb[3]}: prose line count changed {len(old_lines)} -> {len(new_lines)}"]
    for (_, ol), (nlno, nl) in zip(old_lines, new_lines):
        if not _lines_match(ol, nl):
            return [f"L{nlno}: invariant mismatch:\n  OLD: {ol}\n  NEW: {nl}"]
    return []


def _nonempty_blocks(blocks: list[Block]) -> list[Block]:
    return [b for b in blocks if b[0] != "prose" or _flatten_prose(b[2])]


def check_invariant(old_raw: bytes, new_raw: bytes) -> list[str]:
    """Verify new_raw differs from old_raw only by allowed formatting-only edits."""
    old_fm, old_raw_blocks = split_document(old_raw.decode("utf-8").removeprefix("\ufeff"))
    new_fm, new_raw_blocks = split_document(new_raw.decode("utf-8"))
    if old_fm != new_fm:
        return ["L1: frontmatter changed"]
    old_blocks, new_blocks = _nonempty_blocks(old_raw_blocks), _nonempty_blocks(new_raw_blocks)
    if len(old_blocks) != len(new_blocks):
        return [f"block count changed {len(old_blocks)} -> {len(new_blocks)}"]
    for ob, nb in zip(old_blocks, new_blocks):
        err = _check_block_pair(ob, nb)
        if err:
            return err
    return []


def _strip_fm_text(text: str) -> str:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        return text
    for idx in range(1, len(lines)):
        if lines[idx].rstrip("\r\n") == "---":
            return "".join(lines[idx + 1 :])
    return text


def check_parity(raw_a: bytes, raw_b: bytes, body_only: bool = False, ignore_eol: bool = False) -> list[str]:
    """Compare two files for exact, ignore-EOL, or body-only parity."""
    if not body_only and not ignore_eol:
        return [] if raw_a == raw_b else ["files differ"]
    ta, tb = raw_a.decode("utf-8"), raw_b.decode("utf-8")
    if ignore_eol:
        ta, tb = ta.replace("\r\n", "\n"), tb.replace("\r\n", "\n")
    if body_only:
        ta, tb = _strip_fm_text(ta), _strip_fm_text(tb)
    return [] if ta == tb else ["files differ"]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Standalone Markdown hygiene and parity checker.")
    parser.add_argument("files", nargs="*", help="Markdown file paths.")
    parser.add_argument("--report-spans", action="store_true", help="Print advisory inline-code spans.")
    parser.add_argument("--check-links", action="store_true", help="Verify local relative Markdown links exist.")
    parser.add_argument("--check-invariant", action="store_true", help="Compare OLD NEW formatting invariance.")
    parser.add_argument("--check-parity", action="store_true", help="Compare A B parity.")
    parser.add_argument("--body-only", action="store_true", help="Ignore YAML frontmatter in parity.")
    parser.add_argument("--ignore-eol", action="store_true", help="Normalize CRLF/LF in parity.")
    return parser


def _validate_args(args: argparse.Namespace) -> str | None:
    modes = sum(bool(x) for x in (args.report_spans, args.check_links, args.check_invariant, args.check_parity))
    if modes > 1:
        return "Modes --report-spans, --check-links, --check-invariant, and --check-parity are mutually exclusive."
    if (args.body_only or args.ignore_eol) and not args.check_parity:
        return "Flags --body-only and --ignore-eol require --check-parity."
    if (args.check_invariant or args.check_parity) and len(args.files) != 2:
        return "Expected exactly 2 file paths."
    if not args.files:
        return "Expected at least 1 file path."
    return None


def _run_pair_mode(args: argparse.Namespace) -> int:
    ra, rb = Path(args.files[0]).read_bytes(), Path(args.files[1]).read_bytes()
    errs = check_invariant(ra, rb) if args.check_invariant else check_parity(ra, rb, args.body_only, args.ignore_eol)
    for err in errs:
        print(err)
    return 1 if errs else 0


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint returning 0 on pass and 1 on failure or usage error."""
    args = _build_parser().parse_args(argv)
    error = _validate_args(args)
    if error:
        print(error)
        return 1
    try:
        if args.check_invariant or args.check_parity:
            return _run_pair_mode(args)
        failed = False
        for fpath in args.files:
            path = Path(fpath)
            if args.check_links:
                hits = check_links(path)
            elif args.report_spans:
                hits = report_advisory_spans(path.read_bytes())
            else:
                hits = lint_bytes(path.read_bytes())
            for hit in hits:
                print(f"{fpath}: {hit}")
            failed = failed or (bool(hits) and not args.report_spans)
        return 1 if failed else 0
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
