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


def _strip_yaml_quotes(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
        return val[1:-1]
    if val.lower() in {"null", "~"}:
        return ""
    return val


def _parse_int_or_none(raw: str | None) -> int | None:
    if raw is None or not raw.strip():
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None


def parse_knowledge_log_metadata(path: Path) -> dict[str, Any]:
    """Extract YAML frontmatter and error-log row statistics from a knowledge-logs/*.md file."""
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    lines = text.splitlines()
    fm: dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        close_idx = next((idx for idx in range(1, len(lines)) if lines[idx].strip() == "---"), None)
        if close_idx is not None:
            for line in lines[1:close_idx]:
                if ":" in line:
                    key, val = line.split(":", 1)
                    fm[key.strip()] = _strip_yaml_quotes(val)

    in_error_section = False
    header_seen = False
    delim_seen = False
    has_date_column = False
    error_count = 0
    for line in lines:
        s = line.strip()
        if s.startswith("## "):
            in_error_section = ("nhật ký lỗi" in s.lower()) or ("error log" in s.lower())
            header_seen = False
            delim_seen = False
            continue
        if in_error_section and s.startswith("#"):
            in_error_section = False
            continue
        if not in_error_section:
            continue
        if not s.startswith("|"):
            if delim_seen:
                in_error_section = False
            continue
        if not header_seen:
            header_seen = True
            first_col = s.split("|")[1].strip().lower() if len(s.split("|")) > 1 else ""
            has_date_column = first_col == "ngày"
            continue
        if not delim_seen and re.match(r"^\|\s*:?-{3,}:?\s*\|", s):
            delim_seen = True
            continue
        if delim_seen:
            error_count += 1

    return {
        "chapter": _parse_int_or_none(fm.get("chapter")),
        "part": _parse_int_or_none(fm.get("part")),
        "title": fm.get("title") or None,
        "source": fm.get("source") or None,
        "status": fm.get("status") or None,
        "verified_units": fm.get("verified_units") or None,
        "depth_policy": fm.get("depth_policy") or None,
        "last_reviewed": fm.get("last_reviewed") or None,
        "error_count": error_count,
        "has_date_column": has_date_column,
    }


def _is_knowledge_log(rel_path: str, meta: dict[str, Any]) -> bool:
    rel_lower = rel_path.lower()
    return rel_lower.startswith("knowledge-logs/") or (
        meta.get("chapter") is not None and meta.get("verified_units") is not None
    )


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
    elif name_lower == "readme.md":
        entry["category"] = "readme"
    elif rel.lower().startswith("mcqs/"):
        entry["category"] = "exam_bank"
        entry["format"] = "markdown_azota"
        entry["key_encoding"] = "markdown_asterisk"
    else:
        meta = parse_knowledge_log_metadata(path)
        if _is_knowledge_log(rel, meta):
            entry["category"] = "knowledge_log"
            entry.update(meta)
        else:
            entry["category"] = "markdown_note"

    return entry


def discover_course(root: str | Path) -> dict[str, Any]:
    """Recursively discover KTCT course materials and knowledge logs under root, excluding .gdoc files."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")

    pdf_mod = _open_pdf_backend()
    files: list[dict[str, Any]] = []
    knowledge_logs: list[dict[str, Any]] = []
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
        elif entry["category"] == "knowledge_log":
            knowledge_logs.append(entry)
        files.append(entry)

    klogs_dir_path = root_path / "knowledge-logs"
    knowledge_logs_dir = str(klogs_dir_path) if klogs_dir_path.is_dir() else None
    knowledge_logs.sort(key=lambda x: (x.get("chapter") or 999, x.get("part") or 999, x["rel_path"]))

    return {
        "root": str(root_path),
        "pdf_backend": "pymupdf" if pdf_mod is not None else None,
        "file_count": len(files),
        "knowledge_logs_dir": knowledge_logs_dir,
        "knowledge_logs": knowledge_logs,
        "mistake_log_path": mistake_log_path,
        "study_queue_path": study_queue_path,
        "files": files,
    }


def summarize_knowledge_logs(root: str | Path) -> dict[str, Any]:
    """Summarize progress, review dates, and logged errors across all knowledge-logs/*.md files."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")

    logs: list[dict[str, Any]] = []
    for path in _iter_course_files(root_path):
        if path.suffix.lower() != ".md":
            continue
        rel = str(path.relative_to(root_path)).replace("\\", "/")
        if path.name.lower() == "readme.md":
            continue
        meta = parse_knowledge_log_metadata(path)
        if _is_knowledge_log(rel, meta):
            logs.append({"rel_path": rel, **meta})

    logs.sort(key=lambda x: (x.get("chapter") or 999, x.get("part") or 999, x["rel_path"]))
    klogs_dir_path = root_path / "knowledge-logs"
    return {
        "root": str(root_path),
        "knowledge_logs_dir": str(klogs_dir_path) if klogs_dir_path.is_dir() else None,
        "total_logs": len(logs),
        "verified_count": sum(1 for item in logs if item.get("status") == "verified"),
        "in_progress_count": sum(1 for item in logs if item.get("status") == "in-progress"),
        "total_errors": sum(int(item.get("error_count", 0)) for item in logs),
        "logs": logs,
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
