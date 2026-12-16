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

from ktct_pdf_text import parse_465_chapter_pages
from ktct_pdf_visual import _extract_pdf_page_dicts, extract_visual_keys_from_page_data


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
