"""Shared KTCT syllabus unit table and noise-filtered unit keyword extractor (acyclic leaf module)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_SYLLABUS_REL = Path(".agents/agents/ktct-lecturer/references/syllabus-map.md")

_ROW = re.compile(r"^\|\s*\*\*Ch\.\s*(\d+)\s*—\s*Phần\s*(I{1,3})\*\*")
_PART_ROMAN = {"I": 1, "II": 2, "III": 3}
_UNIT = re.compile(r"`P(\d)-K(\d+)`\s*(.+?)\s*\(`(\d+(?:-\d+)?)`\)")
_REF = re.compile(r"^\s*(?:c(\d+)\s+)?p(\d+)-k(\d+)\s*$", re.IGNORECASE)
_MATH = re.compile(r"\$[^$]*\$")
_SPLIT = re.compile(r" vs\. | vs | và |[&,:;/()]", re.IGNORECASE)
_NOISE = re.compile(
    r"\b(khái niệm|đặc điểm|nội dung|lý do|tất yếu|vai trò|tổng hợp|hệ quả"
    r"|phân biệt|cơ bản|chủ yếu|tiêu biểu|hiện nay|phương hướng|hộp|tr)\b"
)
_ACRONYMS = {
    "nsld": "năng suất lao động",
    "nslđ": "năng suất lao động",
    "cdld": "cường độ lao động",
    "cđlđ": "cường độ lao động",
    "sxhh": "sản xuất hàng hóa",
    "kttt": "kinh tế thị trường",
    "đhxhcn": "định hướng xã hội chủ nghĩa",
    "slđ": "sức lao động",
    "sld": "sức lao động",
    "gttd": "giá trị thặng dư",
    "cmcn": "cách mạng công nghiệp",
    "cm": "cách mạng",
    "cnh": "công nghiệp hóa",
    "hđh": "hiện đại hóa",
    "ktqt": "kinh tế quốc tế",
    "llsx": "lực lượng sản xuất",
    "qhsx": "quan hệ sản xuất",
    "tbcn": "tư bản chủ nghĩa",
    "đqnn": "độc quyền nhà nước",
    "đq": "độc quyền",
    "tb": "tư bản",
    "tn": "tự nhiên",
    "nn": "nhà nước",
    "kt": "kinh tế",
    "sx": "sản xuất",
    "hh": "hàng hóa",
    "dn": "doanh nghiệp",
    "tt": "thị trường",
    "tg": "thế giới",
    "xh": "xã hội",
    "ppl": "phương pháp luận",
}


def resolve_syllabus_path(root: str | Path | None = None) -> Path:
    """Return the syllabus map inside `root` when present, else the copy bundled with these scripts."""
    if root is not None:
        candidate = Path(root) / _SYLLABUS_REL
        if candidate.is_file():
            return candidate
    return Path(__file__).resolve().parents[1] / "references" / "syllabus-map.md"


def load_units(root: str | Path | None = None) -> list[dict[str, Any]]:
    """Parse the canonical Section 2.1 unit table into units sorted by (chapter, part, unit_num)."""
    text = resolve_syllabus_path(root).read_text(encoding="utf-8")
    units: list[dict[str, Any]] = []
    for line in text.splitlines():
        header = _ROW.match(line)
        if header:
            units.extend(_parse_row(line, int(header.group(1)), _PART_ROMAN[header.group(2)]))
    units.sort(key=lambda unit: (unit["chapter"], unit["part"], unit["unit_num"]))
    return units


def unit_keywords(title: str) -> list[str]:
    """Reduce a unit title to deduplicated matchable keyword phrases (`>= 2` words, no noise/math)."""
    cleaned = _MATH.sub(" ", title).replace("`", " ").replace("*", " ")
    cleaned = cleaned.replace("–", ",").replace("—", " ")
    keywords: list[str] = []
    for phrase in _SPLIT.split(cleaned):
        keyword = _normalize_phrase(phrase)
        if keyword and keyword not in keywords:
            keywords.append(keyword)
    return keywords


def parse_unit_ref(ref: str, default_chapter: int | None = None) -> tuple[int, str]:
    """Resolve `"C3 P1-K5"` or bare `"P1-K5"` (with `default_chapter`) into `(chapter, unit_id)`."""
    match = _REF.match(ref)
    if not match:
        raise ValueError(f"Invalid unit reference: {ref!r} (expected 'P1-K5' or 'C3 P1-K5')")
    chapter = int(match.group(1)) if match.group(1) else default_chapter
    if chapter is None:
        raise ValueError(f"Unit reference {ref!r} needs an explicit chapter, e.g. 'C3 {ref.strip()}'")
    return chapter, f"P{match.group(2)}-K{match.group(3)}"


def _parse_row(line: str, chapter: int, part: int) -> list[dict[str, Any]]:
    cells = line.split("|")
    cell = cells[2] if len(cells) > 2 else ""
    units = []
    for segment in cell.split(" • "):
        match = _UNIT.search(segment)
        if not match:
            continue
        unit_id = f"P{match.group(1)}-K{match.group(2)}"
        title = match.group(3).strip()
        units.append({
            "chapter": chapter,
            "part": part,
            "unit_num": int(match.group(2)),
            "unit_id": unit_id,
            "title": title,
            "keywords": unit_keywords(title),
        })
    return units


def _normalize_phrase(phrase: str) -> str:
    lowered = " ".join(phrase.split()).lower()
    reduced = _NOISE.sub(" ", lowered)
    words = [
        word for word in reduced.split()
        if any(char.isalpha() for char in word) and not any(char.isdigit() for char in word)
    ]
    expanded = " ".join(_ACRONYMS.get(word, word) for word in words)
    return expanded if len(expanded.split()) >= 2 else ""
