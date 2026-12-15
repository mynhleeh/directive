"""Cross-session KTCT error bank parser and session-spaced Leitner review queue manager."""

from __future__ import annotations

import hashlib
from pathlib import Path
import random
import re
from typing import Any

from ktct_discovery import _require_strict_int
from ktct_nqc import _validate_positive_opt

_UNIT_RANGE_RE = re.compile(r"P(\d+)-([KAT])(\d+)\s*[–-]\s*(?:P\1-\2)?([KAT]?)(\d+)", re.IGNORECASE)
_UNIT_TOKEN_RE = re.compile(r"(?:P(\d+)-)?([KAT])(\d+)", re.IGNORECASE)
_BARE_PART_RE = re.compile(r"^P(\d+)$", re.IGNORECASE)
_LEGACY_CH3_P2_OFFSET = 13  # P2-K14..18 -> P2-K1..5
_LEGACY_CH3_P3_OFFSET = 18  # P3-K19..25 -> P3-K1..7


def _strip_cell(raw: str) -> str:
    return re.sub(r"`([^`]+)`", r"\1", raw).strip()


def _normalize_ch3_unit(part: int, kind: str, k_num: int) -> str:
    if kind == "K" and part == 2 and k_num >= 14:
        return f"P2-K{k_num - _LEGACY_CH3_P2_OFFSET}"
    if kind == "K" and part == 3 and k_num >= 19:
        return f"P3-K{k_num - _LEGACY_CH3_P3_OFFSET}"
    return f"P{part}-{kind}{k_num}"


def _extract_unit_ids(raw_cell: str, chapter: int | None) -> tuple[str, list[str]]:
    # Strip notes in parentheses and backticks before parsing compound/range unit IDs
    before_paren = raw_cell.split("(", 1)[0]
    cleaned = _strip_cell(before_paren).rstrip("*").strip()
    canonical: list[str] = []

    def _add(part: int, kind: str, num: int) -> None:
        norm = _normalize_ch3_unit(part, kind, num) if chapter == 3 else f"P{part}-{kind}{num}"
        if norm not in canonical:
            canonical.append(norm)

    # 1. Expand dash ranges like 'P1-K4–K6' or 'P1-K4-6'
    def _expand_range(m: re.Match[str]) -> str:
        part = int(m.group(1))
        kind = m.group(2).upper()
        start_n, end_n = int(m.group(3)), int(m.group(5))
        if start_n <= end_n <= start_n + 20:
            for num in range(start_n, end_n + 1):
                _add(part, kind, num)
        return " "

    remainder = _UNIT_RANGE_RE.sub(_expand_range, cleaned)

    # 2. Walk explicit or shorthand tokens ('P3-K5, K6', 'P1-A1', 'P3-K5 / P3-A1')
    last_part: int | None = None
    for seg in re.split(r"[,/&]+", remainder):
        seg_clean = seg.strip()
        if not seg_clean:
            continue
        for m in _UNIT_TOKEN_RE.finditer(seg_clean):
            part_str, kind_raw, num_str = m.groups()
            if part_str is not None:
                last_part = int(part_str)
            if last_part is not None:
                _add(last_part, kind_raw.upper(), int(num_str))

    # 3. Bare Part fallback (e.g., 'P3')
    if not canonical:
        bare = _BARE_PART_RE.match(cleaned)
        if bare:
            canonical.append(f"P{int(bare.group(1))}")

    raw_unit = cleaned if cleaned else raw_cell.strip()
    return raw_unit, canonical


def _make_item_id(chapter: int | None, raw_unit_id: str, mistake_summary: str) -> str:
    seed_str = f"{chapter or 0}|{raw_unit_id.strip().lower()}|{mistake_summary.strip()[:80].lower()}"
    digest = hashlib.sha1(seed_str.encode("utf-8")).hexdigest()[:8]
    return f"c{chapter or 0}-{digest}"


def _parse_log_chapter(path: Path, text: str) -> int | None:
    fm_match = re.search(r"(?m)^chapter\s*:\s*(\d+)\s*$", text[:600])
    if fm_match:
        return int(fm_match.group(1))
    stem_match = re.search(r"chapter\s*0*(\d+)", path.stem, re.IGNORECASE)
    return int(stem_match.group(1)) if stem_match else None


def _parse_error_rows_from_log(path: Path, root_path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    chapter = _parse_log_chapter(path, text)
    rel_path = str(path.resolve().relative_to(root_path.resolve())).replace("\\", "/")

    lines = text.splitlines()
    in_s3 = False
    header_seen = False
    delim_seen = False
    items: list[dict[str, Any]] = []

    for ln in lines:
        s = ln.strip()
        if s.startswith("## "):
            in_s3 = ("nhật ký lỗi" in s.lower()) or ("error log" in s.lower())
            header_seen = False
            delim_seen = False
            continue
        if in_s3 and s.startswith("#"):
            break
        if not in_s3 or not s.startswith("|"):
            continue
        if not header_seen:
            header_seen = True
            continue
        if not delim_seen and re.match(r"^\|\s*:?-{3,}:?\s*\|", s):
            delim_seen = True
            continue
        if not delim_seen:
            continue

        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 5:
            continue
        date_val = _strip_cell(cells[0])
        raw_unit_id, unit_ids = _extract_unit_ids(cells[1], chapter)
        error_type = _strip_cell(cells[2])
        mistake_summary = cells[3].strip()
        canonical_fix = cells[4].strip()
        source_ref = _strip_cell(cells[5]) if len(cells) > 5 else ""

        items.append(
            {
                "item_id": _make_item_id(chapter, raw_unit_id, mistake_summary),
                "chapter": chapter,
                "raw_unit_id": raw_unit_id,
                "unit_ids": unit_ids,
                "date": date_val,
                "error_type": error_type,
                "mistake_summary": mistake_summary,
                "canonical_fix": canonical_fix,
                "source_ref": source_ref,
                "log_file": rel_path,
            }
        )
    return items


def _item_matches_filters(
    item: dict[str, Any],
    *,
    chapter: int | None = None,
    unit: str | None = None,
    error_type: str | None = None,
) -> bool:
    if chapter is not None and item.get("chapter") != chapter:
        return False
    if unit is not None:
        unit_norm = unit.strip().upper()
        if unit_norm:
            raw_tokens = {
                f"P{int(p)}-{k.upper()}{int(n)}"
                for p, k, n in _UNIT_TOKEN_RE.findall(item.get("raw_unit_id", ""))
                if p
            }
            canon_tokens = {u.upper() for u in item.get("unit_ids", [])}
            all_tokens = raw_tokens | canon_tokens
            if _BARE_PART_RE.match(unit_norm):
                if not any(t == unit_norm or t.startswith(f"{unit_norm}-") for t in all_tokens):
                    return False
            elif unit_norm not in all_tokens:
                return False
    if error_type is not None:
        err_norm = error_type.strip().lower()
        if err_norm and err_norm not in (item.get("error_type") or "").lower():
            return False
    return True


def query_error_bank(
    root: str | Path,
    *,
    chapter: int | None = None,
    unit: str | None = None,
    error_type: str | None = None,
    sample: int | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Read and filter logged errors from knowledge-logs/chapter*.md without modifying files."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")

    ch_val = _validate_positive_opt(chapter, "chapter")
    sample_val = _validate_positive_opt(sample, "sample")
    seed_val = _require_strict_int(seed, "seed") if seed is not None else None

    klogs_dir = root_path / "knowledge-logs"
    all_items: list[dict[str, Any]] = []
    if klogs_dir.is_dir():
        for p in sorted(klogs_dir.glob("*.md")):
            all_items.extend(_parse_error_rows_from_log(p, root_path))

    matched = [
        item
        for item in all_items
        if _item_matches_filters(item, chapter=ch_val, unit=unit, error_type=error_type)
    ]

    selected = list(matched)
    if sample_val is not None:
        rng = random.Random(seed_val)
        selected = rng.sample(selected, min(sample_val, len(selected)))

    return {
        "root": str(root_path),
        "total_errors": len(all_items),
        "matched_count": len(matched),
        "returned_count": len(selected),
        "items": selected,
    }


