"""Dynamic filesystem discovery, bounded PDF inspection, and safe page rendering for KTCT Mac - Lenin."""

from __future__ import annotations

import csv
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

_SUPPORTED_EXTENSIONS = {".pdf", ".csv", ".tsv", ".md", ".xlsx"}
_QUIZ_FILENAME_TOKENS = ("quiz", "mcq", "exam", "trac_nghiem", "kiem_tra")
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


def _open_pdf_backend() -> tuple[str | None, Any]:
    try:
        import pymupdf  # type: ignore[import-not-found]
        return "pymupdf", pymupdf
    except ImportError:
        pass
    try:
        import pypdf  # type: ignore[import-not-found]
        return "pypdf", pypdf
    except ImportError:
        return None, None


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


def _inspect_pdf_pymupdf(path: Path, name_lower: str, rel: str, mod: Any) -> dict[str, Any]:
    doc = mod.open(path)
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


def _inspect_pdf_pypdf(path: Path, name_lower: str, rel: str, mod: Any) -> dict[str, Any]:
    reader = mod.PdfReader(str(path))
    pages = len(reader.pages)
    total_chars = 0
    head_parts: list[str] = []
    for idx in range(pages):
        txt = (reader.pages[idx].extract_text() or "").strip()
        total_chars += len(txt)
        if idx < 3:
            head_parts.append(txt[:1000])
    chars_per_page = round(total_chars / pages, 1) if pages else 0.0
    category = _classify_pdf(
        name_lower, "\n".join(head_parts), pages=pages, chars_per_page=chars_per_page, rel_path=rel
    )
    info: dict[str, Any] = {
        "pages": pages,
        "chars_per_page": chars_per_page,
        "pdf_backend": "pypdf",
        "category": category,
    }
    if category == "exam_bank":
        info["visual_key_advisory"] = _VISUAL_KEY_ADVISORY
    return info


def _inspect_pdf(path: Path, name_lower: str, rel: str, backend: str | None, mod: Any) -> dict[str, Any]:
    if backend is None:
        return {"category": "pdf_document", "pdf_backend_missing": True}
    if backend == "pymupdf":
        return _inspect_pdf_pymupdf(path, name_lower, rel, mod)
    return _inspect_pdf_pypdf(path, name_lower, rel, mod)


def _read_xlsx_sheet_map(zf: zipfile.ZipFile) -> list[tuple[str, str]]:
    wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
    rel_targets: dict[str, str] = {}
    if "xl/_rels/workbook.xml.rels" in zf.namelist():
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        for rel_el in rels_root.iter():
            if rel_el.tag.endswith("}Relationship") and "Id" in rel_el.attrib and "Target" in rel_el.attrib:
                target = rel_el.attrib["Target"].lstrip("/")
                if not target.startswith("xl/"):
                    target = f"xl/{target}"
                rel_targets[rel_el.attrib["Id"]] = target

    sheets: list[tuple[str, str]] = []
    for el in wb_root.iter():
        if el.tag.endswith("}sheet") and "name" in el.attrib:
            r_id = next((val for key, val in el.attrib.items() if key.endswith("}id") or key == "r:id"), "")
            target = rel_targets.get(r_id, f"xl/worksheets/sheet{len(sheets) + 1}.xml")
            sheets.append((el.attrib["name"], target))
    return sheets


def _inspect_xlsx(path: Path, name_lower: str) -> dict[str, Any]:
    with zipfile.ZipFile(path, "r") as zf:
        sheet_map = _read_xlsx_sheet_map(zf)
        sheet_names = [name for name, _ in sheet_map]
        row_count = 0
        if sheet_map and sheet_map[0][1] in zf.namelist():
            s1_root = ET.fromstring(zf.read(sheet_map[0][1]))
            row_count = sum(1 for el in s1_root.iter() if el.tag.endswith("}row"))

    name_set = set(sheet_names)
    is_quiz = (
        {"Questions", "Answer_Key"}.issubset(name_set)
        or "Quiz" in name_set
        or any(tok in name_lower for tok in _QUIZ_FILENAME_TOKENS)
    )
    return {
        "sheets": sheet_names,
        "sheet_count": len(sheet_names),
        "row_count": row_count,
        "category": "quiz_xlsx" if is_quiz else "spreadsheet_xlsx",
    }


def _build_file_entry(path: Path, root_path: Path, backend: str | None, pdf_mod: Any) -> dict[str, Any]:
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
            entry.update(_inspect_pdf(path, name_lower, rel, backend, pdf_mod))
        except Exception as exc:
            entry["category"] = "pdf_error"
            entry["error"] = str(exc)
    elif ext == ".xlsx":
        try:
            entry.update(_inspect_xlsx(path, name_lower))
        except Exception as exc:
            entry["category"] = "xlsx_error"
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
    """Recursively discover KTCT course materials and study trackers under root, excluding project.gdoc."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")

    backend, pdf_mod = _open_pdf_backend()
    files: list[dict[str, Any]] = []
    mistake_log_path: str | None = None
    study_queue_path: str | None = None

    for path in _iter_course_files(root_path):
        if path.suffix.lower() not in _SUPPORTED_EXTENSIONS:
            continue
        entry = _build_file_entry(path, root_path, backend, pdf_mod)
        if entry["category"] == "mistake_log" and mistake_log_path is None:
            mistake_log_path = str(path)
        elif entry["category"] == "study_queue" and study_queue_path is None:
            study_queue_path = str(path)
        files.append(entry)

    return {
        "root": str(root_path),
        "pdf_backend": backend,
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


def _search_text_file(path: Path, rel: str, q_lower: str, remaining: int) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig", errors="ignore").splitlines(), start=1):
        clean = re.sub(r"\s+", " ", line).strip()
        idx = clean.lower().find(q_lower)
        if idx != -1:
            hits.append({"rel_path": rel, "location": f"line {line_no}", "snippet": _make_snippet(clean, idx)})
            if len(hits) >= remaining:
                break
    return hits


def _load_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    sst_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    return [
        "".join(t.text or "" for t in si.iter() if t.tag.endswith("}t"))
        for si in sst_root.iter()
        if si.tag.endswith("}si")
    ]


def _extract_xlsx_cell_text(cell: ET.Element, shared_strings: list[str]) -> str:
    cell_type = cell.attrib.get("t", "")
    if cell_type == "s":
        v_el = next((el for el in cell if el.tag.endswith("}v")), None)
        if v_el is not None and v_el.text and v_el.text.isdigit():
            idx = int(v_el.text)
            if 0 <= idx < len(shared_strings):
                return shared_strings[idx]
        return ""
    inline_parts = [el.text or "" for el in cell.iter() if el.tag.endswith("}t")]
    if inline_parts:
        return "".join(inline_parts)
    v_el = next((el for el in cell if el.tag.endswith("}v")), None)
    return (v_el.text or "") if v_el is not None else ""


def _search_xlsx_file(path: Path, rel: str, q_lower: str, remaining: int) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    try:
        with zipfile.ZipFile(path, "r") as zf:
            shared_strings = _load_shared_strings(zf)
            sheet_map = _read_xlsx_sheet_map(zf)
            for sheet_name, target in sheet_map:
                if target not in zf.namelist():
                    continue
                ws_root = ET.fromstring(zf.read(target))
                for row_idx, row_el in enumerate(ws_root.iter(), start=0):
                    if not row_el.tag.endswith("}row"):
                        continue
                    row_num = row_el.attrib.get("r", str(row_idx + 1))
                    cells = [_extract_xlsx_cell_text(c, shared_strings) for c in row_el if c.tag.endswith("}c")]
                    clean = re.sub(r"\s+", " ", " | ".join(part for part in cells if part)).strip()
                    idx = clean.lower().find(q_lower)
                    if idx != -1:
                        hits.append(
                            {
                                "rel_path": rel,
                                "location": f"{sheet_name} row {row_num}",
                                "snippet": _make_snippet(clean, idx),
                            }
                        )
                        if len(hits) >= remaining:
                            return hits
    except Exception:
        return hits
    return hits


def _search_pdf_file(
    path: Path,
    rel: str,
    q_lower: str,
    remaining: int,
    backend: str | None,
    pdf_mod: Any,
) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    if backend is None:
        return hits
    try:
        if backend == "pymupdf":
            doc = pdf_mod.open(path)
            try:
                for p_idx in range(len(doc)):
                    clean = re.sub(r"\s+", " ", doc[p_idx].get_text("text")).strip()
                    idx = clean.lower().find(q_lower)
                    if idx != -1:
                        hits.append(
                            {
                                "rel_path": rel,
                                "location": f"page {p_idx + 1}",
                                "snippet": _make_snippet(clean, idx),
                            }
                        )
                        if len(hits) >= remaining:
                            break
            finally:
                doc.close()
        else:
            reader = pdf_mod.PdfReader(str(path))
            for p_idx, page in enumerate(reader.pages):
                clean = re.sub(r"\s+", " ", page.extract_text() or "").strip()
                idx = clean.lower().find(q_lower)
                if idx != -1:
                    hits.append(
                        {
                            "rel_path": rel,
                            "location": f"page {p_idx + 1}",
                            "snippet": _make_snippet(clean, idx),
                        }
                    )
                    if len(hits) >= remaining:
                        break
    except Exception:
        return hits
    return hits


def search_course(
    root: str | Path,
    query: str,
    limit: int = 10,
    file_filter: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Search course PDFs, CSV/TSV, XLSX, and Markdown files under root for query."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must not be empty")
    limit_val = _require_strict_int(limit, "limit")
    if limit_val <= 0:
        raise ValueError("limit must be positive")
    if file_filter is not None and (isinstance(file_filter, bool) or not isinstance(file_filter, (str, Path)) or not str(file_filter).strip()):
        raise ValueError("file_filter must be a non-empty file path")

    q_lower = re.sub(r"\s+", " ", query.strip()).lower()
    all_files = [p for p in _iter_course_files(root_path) if p.suffix.lower() in _SUPPORTED_EXTENSIONS]
    if file_filter is not None:
        raw_filter = str(file_filter).strip()
        pat_norm = raw_filter.replace("\\", "/").lstrip("./").lower()
        target_path = Path(raw_filter)
        pat_resolved = target_path.resolve() if target_path.is_absolute() else (root_path / target_path).resolve()
        all_files = [
            p
            for p in all_files
            if p.resolve() == pat_resolved
            or str(p.relative_to(root_path)).replace("\\", "/").lower() == pat_norm
        ]
        if not all_files:
            raise FileNotFoundError(f"Matching searchable file not found under {root_path}: {file_filter}")

    backend, pdf_mod = _open_pdf_backend()
    if backend is None and any(p.suffix.lower() == ".pdf" for p in all_files):
        raise RuntimeError("PDF backend (pymupdf or pypdf) is required to search PDF files")

    hits: list[dict[str, Any]] = []
    for path in all_files:
        if len(hits) >= limit_val:
            break
        ext = path.suffix.lower()
        rel = str(path.relative_to(root_path)).replace("\\", "/")
        remaining = limit_val - len(hits)
        if ext in {".md", ".csv", ".tsv"}:
            hits.extend(_search_text_file(path, rel, q_lower, remaining))
        elif ext == ".xlsx":
            hits.extend(_search_xlsx_file(path, rel, q_lower, remaining))
        elif ext == ".pdf":
            hits.extend(_search_pdf_file(path, rel, q_lower, remaining, backend, pdf_mod))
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


def extract_pdf_pages(pdf_path: str | Path, start: int, end: int, max_pages: int = 10) -> dict[str, Any]:
    """Extract text and image counts for an inclusive 1-indexed page range from a PDF file."""
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")
    start_val, end_val, _ = _validate_page_bounds(start, end, max_pages)

    backend, pdf_mod = _open_pdf_backend()
    if backend is None:
        raise RuntimeError("PDF backend (pymupdf or pypdf) is required to extract PDF pages")

    try:
        if backend == "pymupdf":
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
        else:
            reader = pdf_mod.PdfReader(str(path))
            total = len(reader.pages)
            if start_val > total:
                raise ValueError(f"start page {start_val} exceeds total pages {total}")
            clamped_end = min(end_val, total)
            pages_out = []
            for p_num in range(start_val, clamped_end + 1):
                txt = (reader.pages[p_num - 1].extract_text() or "").strip()
                pages_out.append({"page": p_num, "char_count": len(txt), "image_count": None, "text": txt})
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
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")
    start_val, end_val, _ = _validate_page_bounds(start, end, max_pages)
    dpi_val = _require_strict_int(dpi, "dpi")
    if not (72 <= dpi_val <= 300):
        raise ValueError("dpi must be between 72 and 300")

    backend, pdf_mod = _open_pdf_backend()
    if backend != "pymupdf":
        raise RuntimeError("pymupdf backend is required to render PDF pages")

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
