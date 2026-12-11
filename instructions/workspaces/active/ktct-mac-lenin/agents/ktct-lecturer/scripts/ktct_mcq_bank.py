"""Unified multi-bank MCQ parser, filter, and sampler across nqc/*.md, 465.pdf, 689.pdf, and 1-6.pdf."""

from __future__ import annotations

from pathlib import Path
import random
import re
from typing import Any

from ktct_discovery import _open_pdf_backend, _require_strict_int
from ktct_nqc import _validate_positive_opt, parse_nqc_file
import ktct_syllabus

SUPPORTED_BANKS: tuple[str, ...] = ("nqc", "465", "689", "1-6")

_NOISE_LINE_RE = re.compile(
    r"^(?:Scan to open on Stud(?:ocu|eersnel)|Studocu is not sponsored|Downloaded by\b|lOMoARcPSD\|)",
    re.IGNORECASE,
)
_CHAPTER_HEADER_RE = re.compile(r"^(?:CHƯƠNG|CHUONG)\s+(\d+)(?:\s*[:.-]\s*(.*))?$", re.IGNORECASE)
_ANSWER_HEADER_RE = re.compile(r"^ĐÁP\s*ÁN\s+(?:CHƯƠNG|CHUONG)\s+(\d+)\b", re.IGNORECASE)
_ANSWER_PAIR_RE = re.compile(r"(?:Câu|Cau)\s*(\d+)\s+([A-Da-d])\b", re.IGNORECASE)
_PDF_Q_RE = re.compile(r"^(?:Câu|Cau)\s*(\d+)\s*[:.]\s*(.*)$", re.IGNORECASE)
_BARE_NUM_Q_RE = re.compile(r"^(\d{1,3})\.\s+([A-ZÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚĂĐĨŨƠƯẠ-Ỹ“\"].+)$")
_PDF_OPT_RE = re.compile(r"^([A-Da-d])\s*[.),]\s*(.*)$")
_NOPUNCT_OPT_RE = re.compile(r"^([B-Db-d])\s+([A-ZÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚĂĐĨŨƠƯẠ-Ỹ“\"].*)$")
_INLINE_OPT_SPLIT_RE = re.compile(r"\s+(?=[B-Db-d][.)]\s+)")


def _clean_text_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def _is_noise_line(
    line: str,
    *,
    bbox: tuple[float, float, float, float] | None = None,
    page_height: float = 842.0,
    colors: list[int] | None = None,
) -> bool:
    if not line or _NOISE_LINE_RE.match(line):
        return True
    if line.isdigit() and len(line) <= 3:
        if colors and all(c in (0x8C8C8C, 0x4D4D4D, 0x4C4C4C, 0x666666) for c in colors):
            return True
        if bbox is not None and (bbox[1] < 45.0 or bbox[1] > page_height - 95.0):
            return True
    return False


def _match_option_in_context(line: str, existing_opts: dict[str, str]) -> tuple[str, str] | None:
    """Match an option line while preventing wrapped stem initials (e.g., 'C. Mác') before 'A.'."""
    has_a = "A" in existing_opts
    opt_m = _PDF_OPT_RE.match(line)
    if opt_m:
        letter = opt_m.group(1).upper()
        if not has_a and letter != "A":
            return None
        return letter, opt_m.group(2).strip()

    if has_a:
        np_m = _NOPUNCT_OPT_RE.match(line)
        if np_m:
            letter = np_m.group(1).upper()
            order = ("A", "B", "C", "D")
            next_idx = max((order.index(k) for k in existing_opts if k in order), default=0) + 1
            if next_idx < len(order) and letter == order[next_idx]:
                return letter, np_m.group(2).strip()
    return None


def parse_465_chapter_pages(pages_text: list[str]) -> list[dict[str, Any]]:
    """Parse 465.pdf chapter text pages into normalized records paired with chapter answer tables."""
    questions: list[dict[str, Any]] = []
    answer_maps: dict[int, dict[int, str]] = {}

    cur_chapter: int | None = None
    cur_heading: str | None = None
    last_q_num = 0
    in_answer_table = False
    ans_chapter: int | None = None
    ans_buffer: list[str] = []
    current_q: dict[str, Any] | None = None
    last_opt: str | None = None

    def _flush_q() -> None:
        nonlocal current_q, last_opt
        if current_q is None:
            return
        opts = current_q["options"]
        warnings: list[str] = []
        if len(opts) < 2:
            warnings.append("fewer_than_two_options")
        questions.append(
            {
                "source_bank": "465",
                "source_file": "mcqs/465.pdf",
                "chapter": current_q["chapter"],
                "chapter_heading": current_q["chapter_heading"],
                "question_number": current_q["question_number"],
                "stem": _clean_text_line(" ".join(current_q["stem_parts"])),
                "options": {k: _clean_text_line(v) for k, v in opts.items()},
                "correct_answers": [],
                "key_extraction_method": "answer_table",
                "warnings": warnings,
            }
        )
        current_q = None
        last_opt = None

    def _flush_answers() -> None:
        nonlocal ans_chapter, ans_buffer, in_answer_table
        if ans_chapter is not None and ans_buffer:
            joined = " ".join(ans_buffer)
            mapping = answer_maps.setdefault(ans_chapter, {})
            for q_num_str, letter in _ANSWER_PAIR_RE.findall(joined):
                mapping[int(q_num_str)] = letter.upper()
        ans_buffer = []
        ans_chapter = None
        in_answer_table = False

    for page_txt in pages_text:
        for raw_line in page_txt.splitlines():
            line = _clean_text_line(raw_line)
            if _is_noise_line(line):
                continue

            ans_hdr = _ANSWER_HEADER_RE.match(line)
            if ans_hdr:
                _flush_q()
                _flush_answers()
                in_answer_table = True
                ans_chapter = int(ans_hdr.group(1))
                continue

            chap_hdr = _CHAPTER_HEADER_RE.match(line)
            if chap_hdr and line.upper().startswith(("CHƯƠNG", "CHUONG")):
                _flush_q()
                _flush_answers()
                cur_chapter = int(chap_hdr.group(1))
                cur_heading = line
                last_q_num = 0
                continue

            if in_answer_table:
                ans_buffer.append(line)
                continue

            if cur_chapter is None:
                continue

            q_match = _PDF_Q_RE.match(line)
            bare_match = None if q_match else _BARE_NUM_Q_RE.match(line)
            if q_match or (bare_match and int(bare_match.group(1)) == last_q_num + 1):
                _flush_q()
                m = q_match or bare_match
                assert m is not None
                qn = int(m.group(1))
                last_q_num = qn
                current_q = {
                    "chapter": cur_chapter,
                    "chapter_heading": cur_heading,
                    "question_number": qn,
                    "stem_parts": [m.group(2).strip()] if m.group(2).strip() else [],
                    "options": {},
                }
                continue

            if current_q is None:
                if cur_heading and len(line) > 3 and not line.lower().startswith("câu"):
                    cur_heading = f"{cur_heading}: {line}" if ":" not in cur_heading else f"{cur_heading} {line}"
                continue

            opt_parsed = _match_option_in_context(line, current_q["options"])
            if opt_parsed is not None:
                letter, opt_text = opt_parsed
                # Handle inline scholar hints (e.g., 'A. Smith, W. Petty...' preceding real 'A. C. Mác')
                if letter == "A" and list(current_q["options"].keys()) == ["A"]:
                    prev_a = current_q["options"].pop("A")
                    current_q["stem_parts"].append(f"A. {prev_a}".strip())
                current_q["options"][letter] = opt_text
                last_opt = letter
            elif last_opt is not None:
                prev = current_q["options"][last_opt]
                current_q["options"][last_opt] = f"{prev} {line}".strip()
            else:
                current_q["stem_parts"].append(line)

    _flush_q()
    _flush_answers()

    for q in questions:
        ch = q["chapter"]
        qn = q["question_number"]
        ans = answer_maps.get(ch, {}).get(qn) if ch is not None else None
        if ans:
            q["correct_answers"] = [ans]
        else:
            q["warnings"].append("no_marked_answer")
    return questions


def _boxes_overlap_highlight(
    line_bbox: tuple[float, float, float, float],
    rect: tuple[float, float, float, float],
) -> bool:
    x0 = max(line_bbox[0], rect[0])
    y0 = max(line_bbox[1], rect[1])
    x1 = min(line_bbox[2], rect[2])
    y1 = min(line_bbox[3], rect[3])
    if x1 <= x0 or y1 <= y0:
        return False
    line_h = max(1.0, line_bbox[3] - line_bbox[1])
    return (x1 - x0) >= 6.0 and (y1 - y0) >= 0.35 * line_h


def _underline_matches_line(
    line_bbox: tuple[float, float, float, float],
    underline: tuple[float, float, float, float],
) -> bool:
    x0 = max(line_bbox[0], underline[0])
    x1 = min(line_bbox[2], underline[2])
    if (x1 - x0) < 4.0:
        return False
    return (line_bbox[1] - 2.0) <= underline[1] <= (line_bbox[3] + 6.0) and abs(underline[3] - line_bbox[3]) <= 6.5


def _split_line_segments(
    text: str,
    bbox: tuple[float, float, float, float],
    colors: list[int],
    spans: list[dict[str, Any]] | None,
) -> list[tuple[str, tuple[float, float, float, float], list[int]]]:
    """Split lines containing multiple inline options (e.g., 'B. ... C. ...') with proportional x bboxes."""
    if not _PDF_OPT_RE.match(text):
        return [(text, bbox, colors)]
    parts = [p.strip() for p in _INLINE_OPT_SPLIT_RE.split(text) if p.strip()]
    if len(parts) <= 1:
        return [(text, bbox, colors)]

    total_len = max(1, len(text))
    x0, y0, x1, y1 = bbox
    width = max(1.0, x1 - x0)
    segments: list[tuple[str, tuple[float, float, float, float], list[int]]] = []
    cursor = 0
    for seg in parts:
        idx = text.find(seg, cursor)
        if idx == -1:
            idx = cursor
        end_idx = idx + len(seg)
        seg_x0 = x0 + (idx / total_len) * width
        seg_x1 = x0 + (end_idx / total_len) * width
        seg_bbox = (seg_x0, y0, seg_x1, y1)
        if spans:
            seg_cols = [
                int(sp.get("color", 0))
                for sp in spans
                if sp.get("bbox") and sp["bbox"][2] >= seg_x0 and sp["bbox"][0] <= seg_x1
            ] or colors
        else:
            seg_cols = colors
        segments.append((seg, seg_bbox, seg_cols))
        cursor = end_idx
    return segments


def extract_visual_keys_from_page_data(
    pages: list[dict[str, Any]],
    *,
    source_bank: str,
) -> list[dict[str, Any]]:
    """Parse structured page dicts (text lines + color/highlight/underline geometry) into MCQ records."""
    source_file = f"mcqs/{source_bank}.pdf"
    key_method = "yellow_highlight_or_red_text" if source_bank == "1-6" else "underline_vector"
    questions: list[dict[str, Any]] = []

    cur_chapter: int | None = None
    cur_heading: str | None = None
    current_q: dict[str, Any] | None = None
    last_opt: str | None = None

    def _flush() -> None:
        nonlocal current_q, last_opt
        if current_q is None:
            return
        opts = current_q["options"]
        answers = current_q["correct_answers"]
        warnings: list[str] = []
        if len(opts) < 2:
            warnings.append("fewer_than_two_options")
        if not answers:
            warnings.append("no_marked_answer")
        questions.append(
            {
                "source_bank": source_bank,
                "source_file": source_file,
                "chapter": current_q["chapter"],
                "chapter_heading": current_q["chapter_heading"],
                "question_number": current_q["question_number"],
                "stem": _clean_text_line(" ".join(current_q["stem_parts"])),
                "options": {k: _clean_text_line(v) for k, v in opts.items()},
                "correct_answers": answers,
                "key_extraction_method": key_method,
                "warnings": warnings,
            }
        )
        current_q = None
        last_opt = None

    for page in pages:
        page_h = float(page.get("height", 842.0))
        yellow_rects: list[tuple[float, float, float, float]] = page.get("yellow_rects", [])
        underline_rects: list[tuple[float, float, float, float]] = page.get("underline_rects", [])

        sorted_lines = sorted(
            page.get("lines", []),
            key=lambda item: (round(float(item["bbox"][1]) / 4.0), round(float(item["bbox"][0]), 1)),
        )

        for ln in sorted_lines:
            raw_text = str(ln.get("text") or "")
            text = _clean_text_line(raw_text)
            bbox = tuple(float(v) for v in ln["bbox"])
            colors = [int(c) for c in ln.get("colors", [])]

            if _is_noise_line(text, bbox=bbox, page_height=page_h, colors=colors):
                continue

            if source_bank == "1-6":
                chap_hdr = _CHAPTER_HEADER_RE.match(text)
                if chap_hdr and text.lower().startswith("chương"):
                    _flush()
                    cur_chapter = int(chap_hdr.group(1))
                    cur_heading = text
                    continue

            q_match = _PDF_Q_RE.match(text)
            if q_match:
                _flush()
                current_q = {
                    "chapter": cur_chapter if source_bank == "1-6" else None,
                    "chapter_heading": cur_heading if source_bank == "1-6" else None,
                    "question_number": int(q_match.group(1)),
                    "stem_parts": [q_match.group(2).strip()] if q_match.group(2).strip() else [],
                    "options": {},
                    "correct_answers": [],
                }
                continue

            if current_q is None:
                continue

            for seg_text, seg_bbox, seg_colors in _split_line_segments(text, bbox, colors, ln.get("spans")):
                if source_bank == "1-6":
                    is_marked = (0xFF0000 in seg_colors) or any(
                        _boxes_overlap_highlight(seg_bbox, yr) for yr in yellow_rects
                    )
                else:
                    is_marked = any(_underline_matches_line(seg_bbox, ur) for ur in underline_rects)

                opt_parsed = _match_option_in_context(seg_text, current_q["options"])
                if opt_parsed is not None:
                    letter, opt_text = opt_parsed
                    current_q["options"][letter] = opt_text
                    last_opt = letter
                    if is_marked and letter not in current_q["correct_answers"]:
                        current_q["correct_answers"].append(letter)
                elif last_opt is not None:
                    prev = current_q["options"][last_opt]
                    current_q["options"][last_opt] = f"{prev} {seg_text}".strip()
                    if is_marked and last_opt not in current_q["correct_answers"]:
                        current_q["correct_answers"].append(last_opt)
                else:
                    current_q["stem_parts"].append(seg_text)

    _flush()
    return questions


def _extract_pdf_page_dicts(pdf_path: Path) -> list[dict[str, Any]]:
    pymupdf = _open_pdf_backend()
    if pymupdf is None:
        raise RuntimeError(f"PyMuPDF is required to parse PDF bank: {pdf_path.name}")
    doc = pymupdf.open(pdf_path)
    pages: list[dict[str, Any]] = []
    try:
        for idx, page in enumerate(doc, start=1):
            yellow_rects: list[tuple[float, float, float, float]] = []
            underline_rects: list[tuple[float, float, float, float]] = []
            for dr in page.get_drawings():
                rect = dr.get("rect")
                if rect is None:
                    continue
                tup = (float(rect.x0), float(rect.y0), float(rect.x1), float(rect.y1))
                fill = dr.get("fill")
                stroke_col = dr.get("color")
                if fill is not None and len(fill) >= 3 and fill[0] >= 0.95 and fill[1] >= 0.95 and fill[2] <= 0.15:
                    yellow_rects.append(tup)
                elif rect.height < 3.0 and rect.width > 4.0 and (
                    fill == (0.0, 0.0, 0.0) or (fill is None and stroke_col == (0.0, 0.0, 0.0))
                ):
                    underline_rects.append(tup)

            lines: list[dict[str, Any]] = []
            text_dict = page.get_text("dict", sort=True)
            for block in text_dict.get("blocks", []):
                for ln in block.get("lines", []):
                    spans = ln.get("spans", [])
                    txt = "".join(str(sp.get("text") or "") for sp in spans)
                    if not txt.strip():
                        continue
                    cols = [int(sp.get("color", 0)) for sp in spans if str(sp.get("text") or "").strip()]
                    span_meta = [
                        {"bbox": tuple(float(v) for v in sp["bbox"]), "color": int(sp.get("color", 0))}
                        for sp in spans
                        if sp.get("bbox") and str(sp.get("text") or "").strip()
                    ]
                    bb = ln.get("bbox", (0.0, 0.0, 0.0, 0.0))
                    lines.append(
                        {
                            "bbox": (float(bb[0]), float(bb[1]), float(bb[2]), float(bb[3])),
                            "text": txt,
                            "colors": cols,
                            "spans": span_meta,
                        }
                    )

            pages.append(
                {
                    "page_num": idx,
                    "height": float(page.rect.height),
                    "lines": lines,
                    "yellow_rects": yellow_rects,
                    "underline_rects": underline_rects,
                }
            )
    finally:
        doc.close()
    return pages


def _load_pdf_bank(path: Path, bank: str, root_path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    if bank == "465":
        pymupdf = _open_pdf_backend()
        if pymupdf is None:
            raise RuntimeError(f"PyMuPDF is required to parse PDF bank: {path.name}")
        doc = pymupdf.open(path)
        try:
            pages_text = [page.get_text("text", sort=True) for page in doc]
        finally:
            doc.close()
        return parse_465_chapter_pages(pages_text)
    pages = _extract_pdf_page_dicts(path)
    return extract_visual_keys_from_page_data(pages, source_bank=bank)


def _load_nqc_bank(root_path: Path) -> list[dict[str, Any]]:
    nqc_dir = root_path / "mcqs" / "nqc"
    if not nqc_dir.is_dir():
        return []
    records: list[dict[str, Any]] = []
    for path in sorted(p for p in nqc_dir.rglob("*.md") if p.is_file() and not p.name.startswith(".")):
        parsed = parse_nqc_file(path, root_path=root_path)
        for q in parsed["questions"]:
            records.append(
                {
                    **q,
                    "source_bank": "nqc",
                    "key_extraction_method": "markdown_asterisk",
                }
            )
    return records


def _validate_sources(sources: list[str] | None) -> list[str]:
    if sources is None:
        return list(SUPPORTED_BANKS)
    cleaned: list[str] = []
    for raw in sources:
        for tok in str(raw).split(","):
            name = tok.strip().lower()
            if not name:
                continue
            if name not in SUPPORTED_BANKS:
                raise ValueError(f"Unsupported source bank '{name}'. Supported: {', '.join(SUPPORTED_BANKS)}")
            if name not in cleaned:
                cleaned.append(name)
    if not cleaned:
        raise ValueError("sources must contain at least one bank name")
    return cleaned


def _split_query_terms(query: str | None) -> list[str]:
    if not isinstance(query, str):
        return []
    return [re.sub(r"\s+", " ", term).strip().lower() for term in query.split(",") if term.strip()]


def _balanced_sample(items: list[dict[str, Any]], n: int, seed: int | None = None) -> list[dict[str, Any]]:
    """Deal round-robin across `source_bank` buckets so a small bank still gets its share within `n`."""
    rng = random.Random(seed)
    buckets: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        buckets.setdefault(str(item.get("source_bank") or ""), []).append(item)
    for bucket in buckets.values():
        rng.shuffle(bucket)
    order = sorted(buckets)
    dealt: list[dict[str, Any]] = []
    while len(dealt) < n and any(buckets[name] for name in order):
        for name in order:
            if buckets[name] and len(dealt) < n:
                dealt.append(buckets[name].pop(0))
    return dealt


def _resolve_unit_scope(unit: str | None, chapter: int | None, root: Path) -> tuple[int | None, str | None, list[str]]:
    if unit is None:
        return chapter, None, []
    unit_chapter, unit_id = ktct_syllabus.parse_unit_ref(unit, chapter)
    if chapter is not None and chapter != unit_chapter:
        raise ValueError(f"Unit {unit!r} belongs to chapter {unit_chapter}, conflicting with chapter={chapter}")
    record = next(
        (item for item in ktct_syllabus.load_units(root) if item["chapter"] == unit_chapter and item["unit_id"] == unit_id),
        None,
    )
    if record is None:
        raise ValueError(f"Unknown unit reference: {unit!r}")
    return unit_chapter, unit_id, record["keywords"]


def question_search_text(item: dict[str, Any]) -> str:
    text = " ".join([item["stem"], *item["options"].values()])
    return " ".join(text.lower().split())


def _item_matches(
    item: dict[str, Any],
    *,
    chapter: int | None,
    include_unmapped: bool,
    query_terms: list[str],
    unit_id: str | None,
    unit_keywords: list[str],
) -> bool:
    item_chapter = item.get("chapter")
    if chapter is not None:
        if item_chapter is None:
            if not include_unmapped:
                return False
        elif item_chapter != chapter:
            return False
    if not query_terms and unit_id is None:
        return True
    haystack = question_search_text(item)
    if query_terms and not any(term in haystack for term in query_terms):
        return False
    return unit_id is None or any(keyword in haystack for keyword in unit_keywords)


def query_mcq_bank(
    root: str | Path,
    *,
    sources: list[str] | None = None,
    chapter: int | None = None,
    include_unmapped: bool = False,
    query: str | None = None,
    limit: int | None = None,
    sample: int | None = None,
    seed: int | None = None,
    unit: str | None = None,
    balanced: bool = False,
) -> dict[str, Any]:
    """Query, filter, and deterministically sample MCQs across nqc/*.md, 465.pdf, 689.pdf, and 1-6.pdf."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")

    active_sources = _validate_sources(sources)
    chapter_val = _validate_positive_opt(chapter, "chapter")
    limit_val = _validate_positive_opt(limit, "limit")
    sample_val = _validate_positive_opt(sample, "sample")
    seed_val = _require_strict_int(seed, "seed") if seed is not None else None
    chapter_val, unit_id, unit_keywords = _resolve_unit_scope(unit, chapter_val, root_path)
    query_terms = _split_query_terms(query)

    all_records: list[dict[str, Any]] = []
    by_bank: dict[str, int] = {}

    for bank in active_sources:
        if bank == "nqc":
            loaded = _load_nqc_bank(root_path)
        else:
            loaded = _load_pdf_bank(root_path / "mcqs" / f"{bank}.pdf", bank, root_path)
        by_bank[bank] = len(loaded)
        all_records.extend(loaded)

    matched = [
        item
        for item in all_records
        if _item_matches(
            item,
            chapter=chapter_val,
            include_unmapped=include_unmapped,
            query_terms=query_terms,
            unit_id=unit_id,
            unit_keywords=unit_keywords,
        )
    ]

    selected = list(matched)
    if sample_val is not None:
        take = min(sample_val, len(selected))
        if balanced:
            selected = _balanced_sample(selected, take, seed_val)
        else:
            selected = random.Random(seed_val).sample(selected, take)
    if limit_val is not None:
        selected = selected[:limit_val]

    return {
        "root": str(root_path),
        "sources": active_sources,
        "by_bank": by_bank,
        "total_questions": len(all_records),
        "matched_count": len(matched),
        "returned_count": len(selected),
        "questions": selected,
    }
