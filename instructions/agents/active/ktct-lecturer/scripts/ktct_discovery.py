"""Dynamic filesystem discovery, bounded PyMuPDF inspection, search, and page rendering for KTCT Mac - Lenin."""

from __future__ import annotations

import csv
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any

_SUPPORTED_EXTENSIONS = {".pdf", ".csv", ".tsv", ".md"}
_VISUAL_KEY_ADVISORY = (
    "Keys may be encoded visually (underline/highlight/color); verify via Coursebook/econ-calc or render-pages."
)


def _iter_course_files(root_path: Path) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root_path):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d != "__pycache__")
        base = Path(dirpath)
        for fname in sorted(filenames):
            if not fname.startswith(".") and not fname.lower().endswith(".gdoc"):
                found.append(base / fname)
    return sorted(found)


def _require_strict_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def _open_pdf_backend() -> Any | None:
    try:
        import pymupdf  # type: ignore[import-not-found]
        return pymupdf
    except ImportError:
        return None


def _classify_pdf(
    name_lower: str,
    head_text: str,
    pages: int = 0,
    chars_per_page: float = 0.0,
    rel_path: str = "",
) -> str:
    head_upper = head_text.upper()
    head_lower = head_text.lower()
    rel_lower = rel_path.lower()
    if (
        "mcqs/" in rel_lower
        or any(tok in name_lower for tok in ("689", "1-6", "mcq", "quiz", "trac_nghiem", "exam"))
        or re.search(r"(?:câu|cau)\s*1\s*[:/.]", head_lower)
    ):
        return "exam_bank"
    if "coursebook" in name_lower or (
        ("GIÁO TRÌNH" in head_upper or "GIAO TRINH" in head_upper or "MỤC LỤC" in head_upper or "MUC LUC" in head_upper)
        and (pages == 0 or pages >= 80)
    ):
        return "textbook"
    if 0 < pages <= 120 and 0 < chars_per_page < 800 and any(tok in head_upper for tok in ("CHƯƠNG", "CHAPTER", "SLIDE")):
        return "slides"
    return "pdf_document"


def _inspect_pdf(path: Path, name_lower: str, rel: str, pdf_mod: Any | None) -> dict[str, Any]:
    if pdf_mod is None:
        return {"category": "pdf_document", "pdf_backend_missing": True}
    doc = pdf_mod.open(path)
    try:
        pages = len(doc)
        total_chars = 0
        total_imgs = 0
        head_parts: list[str] = []
        for idx in range(pages):
            txt = doc[idx].get_text("text").strip()
            total_chars += len(txt)
            total_imgs += len(doc[idx].get_images())
            if idx < 3:
                head_parts.append(txt[:1000])
        chars_per_page = round(total_chars / pages, 1) if pages else 0.0
        category = _classify_pdf(
            name_lower, "\n".join(head_parts), pages=pages, chars_per_page=chars_per_page, rel_path=rel
        )
        info: dict[str, Any] = {
            "pages": pages,
            "chars_per_page": chars_per_page,
            "image_count": total_imgs,
            "category": category,
        }
        if category == "exam_bank":
            info["visual_key_advisory"] = _VISUAL_KEY_ADVISORY
        return info
    finally:
        doc.close()


def _build_file_entry(path: Path, root_path: Path, pdf_mod: Any | None) -> dict[str, Any]:
    rel = str(path.relative_to(root_path)).replace("\\", "/")
    ext = path.suffix.lower()
    name_lower = path.name.lower()
    entry: dict[str, Any] = {
        "rel_path": rel,
        "ext": ext,
        "size_kb": round(path.stat().st_size / 1024, 1),
    }

    if name_lower == "mistake-log.md":
        entry["category"] = "mistake_log"
    elif name_lower == "study-queue.tsv":
        entry["category"] = "study_queue"
    elif ext == ".pdf":
        try:
            entry.update(_inspect_pdf(path, name_lower, rel, pdf_mod))
        except Exception as exc:
            entry["category"] = "pdf_error"
            entry["error"] = str(exc)
    elif ext in {".csv", ".tsv"}:
        lines = [ln for ln in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines() if ln.strip()]
        entry["row_count"] = len(lines)
        if lines and "\t" in lines[0]:
            entry["category"] = "flashcard_tsv"
        elif ext == ".csv" and lines:
            headers = {h.strip().lower() for h in next(csv.reader([lines[0]]), [])}
            entry["category"] = "quiz_csv" if {"question", "option_a"}.issubset(headers) else "tabular_data"
        else:
            entry["category"] = "tabular_data"
    else:
        entry["category"] = "readme" if name_lower == "readme.md" else "markdown_note"

    return entry


def discover_course(root: str | Path) -> dict[str, Any]:
    """Recursively discover KTCT course materials and optional study trackers under root, excluding .gdoc files."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")

    pdf_mod = _open_pdf_backend()
    files: list[dict[str, Any]] = []
    mistake_log_path: str | None = None
    study_queue_path: str | None = None

    for path in _iter_course_files(root_path):
        if path.suffix.lower() not in _SUPPORTED_EXTENSIONS:
            continue
        entry = _build_file_entry(path, root_path, pdf_mod)
        if entry["category"] == "mistake_log" and mistake_log_path is None:
            mistake_log_path = str(path)
        elif entry["category"] == "study_queue" and study_queue_path is None:
            study_queue_path = str(path)
        files.append(entry)

    return {
        "root": str(root_path),
        "pdf_backend": "pymupdf" if pdf_mod is not None else None,
        "file_count": len(files),
        "mistake_log_path": mistake_log_path,
        "study_queue_path": study_queue_path,
        "files": files,
    }


def _make_snippet(clean_text: str, pos: int, max_len: int = 240) -> str:
    if len(clean_text) <= max_len:
        return clean_text
    half = max_len // 2
    start = max(0, pos - half)
    end = min(len(clean_text), start + max_len)
    if end == len(clean_text):
        start = max(0, end - max_len)
    return clean_text[start:end].strip()[:max_len]


def _search_lines(lines: list[str], rel: str, q_lower: str, remaining: int, label_prefix: str) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for idx, raw_line in enumerate(lines, start=1):
        clean = re.sub(r"\s+", " ", raw_line).strip()
        pos = clean.lower().find(q_lower)
        if pos != -1:
            hits.append({"rel_path": rel, "location": f"{label_prefix} {idx}", "snippet": _make_snippet(clean, pos)})
            if len(hits) >= remaining:
                break
    return hits


def _search_pdf_file(path: Path, rel: str, q_lower: str, remaining: int, pdf_mod: Any) -> list[dict[str, Any]]:
    try:
        doc = pdf_mod.open(path)
        try:
            page_texts = [doc[idx].get_text("text") for idx in range(len(doc))]
        finally:
            doc.close()
        return _search_lines(page_texts, rel, q_lower, remaining, "page")
    except Exception:
        return []


def _resolve_search_files(root_path: Path, file_filter: str | Path | None) -> list[Path]:
    all_files = [p for p in _iter_course_files(root_path) if p.suffix.lower() in _SUPPORTED_EXTENSIONS]
    if file_filter is None:
        return all_files
    if isinstance(file_filter, bool) or not isinstance(file_filter, (str, Path)) or not str(file_filter).strip():
        raise ValueError("file_filter must be a non-empty file path")
    raw_filter = str(file_filter).strip()
    pat_norm = raw_filter.replace("\\", "/").lstrip("./").lower()
    target_path = Path(raw_filter)
    pat_resolved = target_path.resolve() if target_path.is_absolute() else (root_path / target_path).resolve()
    filtered = [
        p
        for p in all_files
        if p.resolve() == pat_resolved or str(p.relative_to(root_path)).replace("\\", "/").lower() == pat_norm
    ]
    if not filtered:
        raise FileNotFoundError(f"Matching searchable file not found under {root_path}: {file_filter}")
    return filtered


def search_course(
    root: str | Path,
    query: str,
    limit: int = 10,
    file_filter: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Search course PDFs, CSV/TSV, and Markdown files under root for query."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must not be empty")
    limit_val = _require_strict_int(limit, "limit")
    if limit_val <= 0:
        raise ValueError("limit must be positive")

    all_files = _resolve_search_files(root_path, file_filter)
    pdf_mod = _open_pdf_backend()
    if pdf_mod is None and any(p.suffix.lower() == ".pdf" for p in all_files):
        raise RuntimeError("pymupdf backend is required to search PDF files")

    q_lower = re.sub(r"\s+", " ", query.strip()).lower()
    hits: list[dict[str, Any]] = []
    for path in all_files:
        if len(hits) >= limit_val:
            break
        rel = str(path.relative_to(root_path)).replace("\\", "/")
        remaining = limit_val - len(hits)
        if path.suffix.lower() == ".pdf":
            hits.extend(_search_pdf_file(path, rel, q_lower, remaining, pdf_mod))
        else:
            lines = path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
            hits.extend(_search_lines(lines, rel, q_lower, remaining, "line"))
    return hits


def _validate_page_bounds(start: int, end: int, max_pages: int) -> tuple[int, int, int]:
    start_val = _require_strict_int(start, "start")
    end_val = _require_strict_int(end, "end")
    max_val = _require_strict_int(max_pages, "max_pages")
    if max_val <= 0:
        raise ValueError("max_pages must be positive")
    if start_val <= 0 or end_val < start_val:
        raise ValueError("start and end must satisfy 1 <= start <= end")
    if (end_val - start_val + 1) > max_val:
        raise ValueError(f"Requested {end_val - start_val + 1} pages exceeds max_pages={max_val}")
    return start_val, end_val, max_val


def _open_validated_pdf(pdf_path: str | Path, start: int, end: int, max_pages: int) -> tuple[Path, Any, int, int]:
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")
    start_val, end_val, _ = _validate_page_bounds(start, end, max_pages)
    pdf_mod = _open_pdf_backend()
    if pdf_mod is None:
        raise RuntimeError("pymupdf backend is required to read or render PDF pages")
    return path, pdf_mod, start_val, end_val


def extract_pdf_pages(pdf_path: str | Path, start: int, end: int, max_pages: int = 10) -> dict[str, Any]:
    """Extract text and image counts for an inclusive 1-indexed page range from a PDF file."""
    path, pdf_mod, start_val, end_val = _open_validated_pdf(pdf_path, start, end, max_pages)
    try:
        doc = pdf_mod.open(path)
        try:
            total = len(doc)
            if start_val > total:
                raise ValueError(f"start page {start_val} exceeds total pages {total}")
            clamped_end = min(end_val, total)
            pages_out = []
            for p_num in range(start_val, clamped_end + 1):
                txt = doc[p_num - 1].get_text("text").strip()
                pages_out.append(
                    {
                        "page": p_num,
                        "char_count": len(txt),
                        "image_count": len(doc[p_num - 1].get_images()),
                        "text": txt,
                    }
                )
        finally:
            doc.close()
    except (ValueError, RuntimeError):
        raise
    except Exception as exc:
        raise RuntimeError(f"Failed to read PDF {path}: {exc}") from exc

    return {"file": str(path), "total_pages": total, "pages": pages_out}


def render_pdf_pages(
    pdf_path: str | Path,
    start: int,
    end: int,
    out_dir: str | Path | None = None,
    max_pages: int = 3,
    dpi: int = 150,
) -> dict[str, Any]:
    """Render up to max_pages PDF pages as PNGs in OS temp dir (or explicit out_dir) for multimodal inspection."""
    path, pdf_mod, start_val, end_val = _open_validated_pdf(pdf_path, start, end, max_pages)
    dpi_val = _require_strict_int(dpi, "dpi")
    if not (72 <= dpi_val <= 300):
        raise ValueError("dpi must be between 72 and 300")

    doc = pdf_mod.open(path)
    dest_dir: Path | None = None
    auto_created = False
    try:
        total = len(doc)
        if start_val > total:
            raise ValueError(f"start page {start_val} exceeds total pages {total}")
        clamped_end = min(end_val, total)
        if out_dir is not None:
            dest_dir = Path(out_dir)
        else:
            dest_dir = Path(tempfile.mkdtemp(prefix="ktct_pages_"))
            auto_created = True
        dest_dir.mkdir(parents=True, exist_ok=True)
        rendered: list[dict[str, Any]] = []
        for p_num in range(start_val, clamped_end + 1):
            img_path = dest_dir / f"{path.stem}_p{p_num}.png"
            doc[p_num - 1].get_pixmap(dpi=dpi_val).save(str(img_path))
            rendered.append({"page": p_num, "image_path": str(img_path)})
    except Exception:
        if auto_created and dest_dir is not None:
            shutil.rmtree(dest_dir, ignore_errors=True)
        raise
    finally:
        doc.close()

    return {
        "file": str(path),
        "total_pages": total,
        "out_dir": str(dest_dir),
        "rendered_count": len(rendered),
        "images": rendered,
    }
