"""Dynamic filesystem discovery, search, and bounded PDF inspection for OS courses."""

from __future__ import annotations

import csv
from html.parser import HTMLParser
import os
from pathlib import Path
import re
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
_HTML_EXTENSIONS = {".html", ".htm"}
_SUPPORTED_EXTENSIONS = {".pdf", ".csv", ".tsv", ".ppt", ".pptx", ".md", ".xlsx", *_IMAGE_EXTENSIONS, *_HTML_EXTENSIONS}
_EXAM_IMAGE_TOKENS = frozenset({"exam", "exams", "past", "midterm", "final"})
_EXAM_IMAGE_SUBSTRINGS = ("de_thi", "dethi", "hoc_lai")
_QUIZ_FILENAME_TOKENS = ("quiz", "mcq", "exam", "trac_nghiem", "kiem_tra")


def _iter_course_files(root_path: Path) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root_path):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d != "__pycache__")
        base = Path(dirpath)
        for fname in sorted(filenames):
            if not fname.startswith("."):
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
) -> str:
    head_upper = head_text.upper()
    head_lower = head_text.lower()
    if re.search(r"\bkey\b", name_lower) or re.search(r"(?:đáp|dap)\s*(?:án|an)\s*[:=]", head_lower):
        return "exam_key"
    if (
        any(
            tok in name_lower
            for tok in ["onthi", "exam", "buổi", "buoi", "300 câu", "300 cau", "question", "quiz", "mcq", "trac_nghiem"]
        )
        or re.search(r"(?:câu|cau)\s*1\s*[:/.]", head_lower)
        or (
            re.search(r"(?:^|\n)\s*1\s*/\s*\S", head_lower)
            and re.search(r"(?:^|\n)\s*a\s*[/.]\s*\S", head_lower)
            and re.search(r"(?:^|\n)\s*b\s*[/.]\s*\S", head_lower)
        )
    ):
        return "exam_bank"
    if (
        "BÀI GIẢNG" in head_upper
        or "BAI GIANG" in head_upper
        or "slide" in name_lower
        or ("operating systems" in head_lower and "objectives" in head_lower)
        or (0 < pages <= 120 and 0 < chars_per_page < 800 and any(tok in head_upper for tok in ["CHƯƠNG", "CHAPTER", "SLIDE"]))
    ):
        return "slides"
    if "coursebook" in name_lower or (
        ("GIÁO TRÌNH" in head_upper or "GIAO TRINH" in head_upper or "MỤC LỤC" in head_upper or "MUC LUC" in head_upper)
        and (pages == 0 or pages >= 80)
    ):
        return "textbook"
    return "pdf_document"


def _is_image_heavy(
    pages: int,
    chars_per_page: float,
    total_imgs: int,
    low_text_img_pages: int,
    img_checked: bool = True,
) -> bool:
    if pages <= 0:
        return False
    if not img_checked:
        return chars_per_page < 80
    return (chars_per_page < 150 and total_imgs > 0) or (
        low_text_img_pages / pages >= 0.4 and chars_per_page < 200
    )


def _inspect_pdf_pymupdf(path: Path, name_lower: str, mod: Any) -> dict[str, Any]:
    doc = mod.open(path)
    try:
        pages = len(doc)
        total_chars = 0
        total_imgs = 0
        low_text_img_pages = 0
        head_parts: list[str] = []
        for idx in range(pages):
            txt = doc[idx].get_text("text").strip()
            imgs = len(doc[idx].get_images())
            total_chars += len(txt)
            total_imgs += imgs
            if len(txt) < 80 and imgs > 0:
                low_text_img_pages += 1
            if idx < 3:
                head_parts.append(txt[:1000])
        chars_per_page = round(total_chars / pages, 1) if pages else 0.0
        return {
            "pages": pages,
            "chars_per_page": chars_per_page,
            "image_count": total_imgs,
            "image_heavy": _is_image_heavy(pages, chars_per_page, total_imgs, low_text_img_pages),
            "category": _classify_pdf(name_lower, "\n".join(head_parts), pages=pages, chars_per_page=chars_per_page),
        }
    finally:
        doc.close()


def _inspect_pdf_pypdf(path: Path, name_lower: str, mod: Any) -> dict[str, Any]:
    reader = mod.PdfReader(str(path))
    pages = len(reader.pages)
    total_chars = 0
    total_imgs = 0
    img_checked = True
    low_text_img_pages = 0
    head_parts: list[str] = []
    for idx in range(pages):
        page = reader.pages[idx]
        txt = (page.extract_text() or "").strip()
        total_chars += len(txt)
        if img_checked:
            try:
                imgs = len(page.images)
                total_imgs += imgs
                if len(txt) < 80 and imgs > 0:
                    low_text_img_pages += 1
            except Exception:
                img_checked = False
        if idx < 3:
            head_parts.append(txt[:1000])
    chars_per_page = round(total_chars / pages, 1) if pages else 0.0
    return {
        "pages": pages,
        "chars_per_page": chars_per_page,
        "image_count": total_imgs if img_checked else None,
        "image_heavy": _is_image_heavy(
            pages, chars_per_page, total_imgs, low_text_img_pages, img_checked=img_checked
        ),
        "pdf_backend": "pypdf",
        "category": _classify_pdf(name_lower, "\n".join(head_parts), pages=pages, chars_per_page=chars_per_page),
    }


def _inspect_pdf(path: Path, name_lower: str, backend: str | None, mod: Any) -> dict[str, Any]:
    if backend is None:
        return {"category": "pdf_document", "pdf_backend_missing": True}
    if backend == "pymupdf":
        return _inspect_pdf_pymupdf(path, name_lower, mod)
    return _inspect_pdf_pypdf(path, name_lower, mod)


def _classify_image(rel: str) -> str:
    lower = rel.lower()
    parts = set(re.split(r"[/\\_\-. ]+", lower))
    if (parts & _EXAM_IMAGE_TOKENS) or any(sub in lower for sub in _EXAM_IMAGE_SUBSTRINGS):
        return "past_exam_image"
    return "course_image"


def _classify_markdown(rel: str, name_lower: str) -> str:
    if name_lower == "readme.md":
        return "readme"
    parent_parts = rel.lower().split("/")[:-1]
    if any(
        parent_parts[i : i + 2] == ["exams", "past"]
        for i in range(max(0, len(parent_parts) - 1))
    ):
        return "past_exam"
    if name_lower == "priority.md" and parent_parts[-1:] == ["exams"]:
        return "exam_priority"
    return "markdown_note"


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
            entry.update(_inspect_pdf(path, name_lower, backend, pdf_mod))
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
    elif ext in {".ppt", ".pptx"}:
        entry["category"] = "slides_ppt"
    elif ext in _HTML_EXTENSIONS:
        try:
            entry.update(_inspect_html(path))
        except Exception as exc:
            entry["category"] = "html_error"
            entry["error"] = str(exc)
    elif ext in _IMAGE_EXTENSIONS:
        entry["category"] = _classify_image(rel)
    else:
        entry["category"] = _classify_markdown(rel, name_lower)

    return entry


class _CourseHTMLParser(HTMLParser):
    def __init__(self, *, collect_text: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self._collect_text = collect_text
        self._skip_depth = 0
        self._in_title = False
        self._in_h1 = False
        self.title_chunks: list[str] = []
        self.h1_chunks: list[str] = []
        self.svg_count = 0
        self.canvas_count = 0
        self.control_count = 0
        self.explorer_hooks = 0
        self.kv_archetype: str | None = None
        self.has_step_hint = False
        self.visible_lines: dict[int, list[str]] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._handle_element(tag, attrs, is_self_closing=False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._handle_element(tag, attrs, is_self_closing=True)

    def _handle_element(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
        *,
        is_self_closing: bool,
    ) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): ("" if v is None else v) for k, v in attrs}
        attr_keys = {k.lower() for k, _ in attrs}

        if tag_l in {"script", "style"}:
            if not is_self_closing:
                self._skip_depth += 1
            return
        if tag_l == "title" and not is_self_closing:
            self._in_title = True
        elif tag_l == "h1" and not self.h1_chunks and not is_self_closing:
            self._in_h1 = True
        elif tag_l == "svg":
            self.svg_count += 1
        elif tag_l == "canvas":
            self.canvas_count += 1

        if "data-kv-archetype" in attr_map and self.kv_archetype is None:
            cand = attr_map["data-kv-archetype"].strip().lower()
            if cand in {"stepper", "explorer"}:
                self.kv_archetype = cand

        if tag_l in {"button", "input", "select"}:
            self.control_count += 1
            ident = " ".join(
                attr_map.get(k, "") for k in ("id", "data-kv-control", "aria-label", "name") if attr_map.get(k)
            ).lower()
            if any(tok in ident for tok in ("prev", "next", "play", "step")):
                self.has_step_hint = True

        if attr_keys & {"data-region", "data-part", "data-mode", "data-preset", "data-kv-control"}:
            self.explorer_hooks += 1

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l in {"script", "style"} and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag_l == "title":
            self._in_title = False
        elif tag_l == "h1":
            self._in_h1 = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title:
            self.title_chunks.append(data)
        if self._in_h1:
            self.h1_chunks.append(data)
        if self._collect_text and data.strip():
            line_no = self.getpos()[0]
            self.visible_lines.setdefault(line_no, []).append(data)


def _inspect_html(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8-sig")
    parser = _CourseHTMLParser(collect_text=False)
    parser.feed(raw)
    parser.close()

    title = re.sub(r"\s+", " ", "".join(parser.title_chunks)).strip()
    if not title:
        title = re.sub(r"\s+", " ", "".join(parser.h1_chunks)).strip()
    if not title:
        title = path.stem

    has_stage = (parser.svg_count + parser.canvas_count) > 0
    is_interactive = bool(parser.kv_archetype) or (
        has_stage and (parser.control_count > 0 or parser.explorer_hooks > 0)
    )
    info: dict[str, Any] = {
        "title": title[:160],
        "category": "interactive_visualizer" if is_interactive else "html_reference",
    }
    if is_interactive:
        if parser.kv_archetype:
            info["archetype"] = parser.kv_archetype
        elif parser.has_step_hint:
            info["archetype"] = "stepper"
        else:
            info["archetype"] = "explorer"
    return info


def discover_course(root: str | Path) -> dict[str, Any]:
    """Recursively discover course materials and study trackers under root without fixed folder names."""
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
            hits.append(
                {
                    "rel_path": rel,
                    "location": f"line {line_no}",
                    "snippet": _make_snippet(clean, idx),
                }
            )
            if len(hits) >= remaining:
                break
    return hits


def _load_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    sst_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    strings: list[str] = []
    for si in sst_root.iter():
        if si.tag.endswith("}si"):
            strings.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t")))
    return strings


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
            if not sheet_map:
                sheet_map = [
                    (Path(name).stem, name)
                    for name in sorted(zf.namelist())
                    if name.startswith("xl/worksheets/") and name.endswith(".xml")
                ]
            for sheet_name, target in sheet_map:
                if target not in zf.namelist():
                    continue
                ws_root = ET.fromstring(zf.read(target))
                for row_idx, row_el in enumerate(ws_root.iter(), start=0):
                    if not row_el.tag.endswith("}row"):
                        continue
                    row_num = row_el.attrib.get("r", str(row_idx + 1))
                    cells = [
                        _extract_xlsx_cell_text(c, shared_strings)
                        for c in row_el
                        if c.tag.endswith("}c")
                    ]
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


def _search_html_file(path: Path, rel: str, q_lower: str, remaining: int) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    try:
        parser = _CourseHTMLParser(collect_text=True)
        parser.feed(path.read_text(encoding="utf-8-sig", errors="ignore"))
        parser.close()
        for line_no in sorted(parser.visible_lines):
            clean = re.sub(r"\s+", " ", " ".join(parser.visible_lines[line_no])).strip()
            idx = clean.lower().find(q_lower)
            if idx != -1:
                hits.append(
                    {
                        "rel_path": rel,
                        "location": f"line {line_no}",
                        "snippet": _make_snippet(clean, idx),
                    }
                )
                if len(hits) >= remaining:
                    break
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


def search_course(root: str | Path, query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search PDF, CSV/TSV, and Markdown files under root for query and return bounded snippets."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must not be empty")
    limit_val = _require_strict_int(limit, "limit")
    if limit_val <= 0:
        raise ValueError("limit must be positive")

    q_lower = re.sub(r"\s+", " ", query.strip()).lower()
    backend, pdf_mod = _open_pdf_backend()
    all_files = _iter_course_files(root_path)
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
        elif ext in _HTML_EXTENSIONS:
            hits.extend(_search_html_file(path, rel, q_lower, remaining))
        elif ext == ".xlsx":
            hits.extend(_search_xlsx_file(path, rel, q_lower, remaining))
        elif ext == ".pdf":
            hits.extend(_search_pdf_file(path, rel, q_lower, remaining, backend, pdf_mod))
    return hits


def _extract_pages_pymupdf(path: Path, start: int, end: int, mod: Any) -> tuple[int, list[dict[str, Any]]]:
    doc = mod.open(path)
    try:
        total = len(doc)
        if start > total:
            raise ValueError(f"start page {start} exceeds total pages {total}")
        clamped_end = min(end, total)
        pages_out = []
        for p_num in range(start, clamped_end + 1):
            txt = doc[p_num - 1].get_text("text").strip()
            pages_out.append(
                {
                    "page": p_num,
                    "char_count": len(txt),
                    "image_count": len(doc[p_num - 1].get_images()),
                    "text": txt,
                }
            )
        return total, pages_out
    finally:
        doc.close()


def _extract_pages_pypdf(path: Path, start: int, end: int, mod: Any) -> tuple[int, list[dict[str, Any]]]:
    reader = mod.PdfReader(str(path))
    total = len(reader.pages)
    if start > total:
        raise ValueError(f"start page {start} exceeds total pages {total}")
    clamped_end = min(end, total)
    pages_out = []
    for p_num in range(start, clamped_end + 1):
        txt = (reader.pages[p_num - 1].extract_text() or "").strip()
        pages_out.append(
            {
                "page": p_num,
                "char_count": len(txt),
                "image_count": None,
                "text": txt,
            }
        )
    return total, pages_out


def extract_pdf_pages(pdf_path: str | Path, start: int, end: int, max_pages: int = 10) -> dict[str, Any]:
    """Extract text for an inclusive 1-indexed page range from a PDF file."""
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")
    start_val = _require_strict_int(start, "start")
    end_val = _require_strict_int(end, "end")
    max_val = _require_strict_int(max_pages, "max_pages")
    if max_val <= 0:
        raise ValueError("max_pages must be positive")
    if start_val <= 0 or end_val < start_val:
        raise ValueError("start and end must satisfy 1 <= start <= end")
    if (end_val - start_val + 1) > max_val:
        raise ValueError(f"Requested {end_val - start_val + 1} pages exceeds max_pages={max_val}")

    backend, pdf_mod = _open_pdf_backend()
    if backend is None:
        raise RuntimeError("PDF backend (pymupdf or pypdf) is required to extract PDF pages")

    try:
        if backend == "pymupdf":
            total, pages_out = _extract_pages_pymupdf(path, start_val, end_val, pdf_mod)
        else:
            total, pages_out = _extract_pages_pypdf(path, start_val, end_val, pdf_mod)
    except (ValueError, RuntimeError):
        raise
    except Exception as exc:
        raise RuntimeError(f"Failed to read PDF {path}: {exc}") from exc
    return {"file": str(path), "total_pages": total, "pages": pages_out}
