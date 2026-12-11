from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from ktct_discovery import _open_pdf_backend

from ktct_pdf_common import (
    _clean_text_line,
    _is_noise_line,
    _match_option_in_context,
    _CHAPTER_HEADER_RE,
    _ANSWER_HEADER_RE,
    _ANSWER_PAIR_RE,
    _PDF_Q_RE,
    _BARE_NUM_Q_RE,
    _PDF_OPT_RE,
    _NOPUNCT_OPT_RE,
    _INLINE_OPT_SPLIT_RE,
)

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


