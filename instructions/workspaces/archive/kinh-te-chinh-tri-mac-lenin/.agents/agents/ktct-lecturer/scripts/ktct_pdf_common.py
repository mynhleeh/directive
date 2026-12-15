from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from ktct_discovery import _open_pdf_backend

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


