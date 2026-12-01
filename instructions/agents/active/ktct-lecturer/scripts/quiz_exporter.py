"""Deterministic UTF-8 BOM CSV and stdlib OOXML XLSX exporter for KTCT MCQ quizzes."""

from __future__ import annotations

import csv
from pathlib import Path
import re
from typing import Any
from xml.sax.saxutils import escape as xml_escape
import zipfile

QUIZ_COLUMNS: tuple[str, ...] = (
    "id",
    "chapter",
    "difficulty",
    "type",
    "question",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "correct_answer",
    "explanation",
    "source",
)
_SPLIT_QUESTION_COLUMNS: tuple[str, ...] = (
    "id",
    "chapter",
    "difficulty",
    "type",
    "question",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "learner_answer",
)
_SPLIT_KEY_COLUMNS: tuple[str, ...] = ("id", "correct_answer", "explanation", "source")
_OPTION_LETTERS: tuple[str, ...] = ("A", "B", "C", "D")
_OPTION_KEY_MAP: dict[str, str] = {
    "a": "A",
    "option_a": "A",
    "b": "B",
    "option_b": "B",
    "c": "C",
    "option_c": "C",
    "d": "D",
    "option_d": "D",
}
_INVALID_XML_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

_CONTENT_TYPES_HEADER = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/xl/workbook.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
    '<Override PartName="/xl/styles.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
)
_ROOT_RELS_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" '
    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
    'Target="xl/workbook.xml"/>'
    "</Relationships>"
)
_STYLES_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
    '<fonts count="2">'
    '<font><sz val="11"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FF1F2937"/><name val="Calibri"/></font>'
    "</fonts>"
    '<fills count="3">'
    '<fill><patternFill patternType="none"/></fill>'
    '<fill><patternFill patternType="gray125"/></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFE8EEF5"/></patternFill></fill>'
    "</fills>"
    '<borders count="1">'
    '<border><left/><right/><top/><bottom/><diagonal/></border>'
    "</borders>"
    '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
    '<cellXfs count="2">'
    '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1">'
    '<alignment vertical="top" wrapText="1"/>'
    "</xf>"
    '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1">'
    '<alignment vertical="center" wrapText="1"/>'
    "</xf>"
    "</cellXfs>"
    '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
    "</styleSheet>"
)


def _clean_text(value: Any, field: str, required: bool = False) -> str:
    if isinstance(value, bool):
        raise ValueError(f"{field} must not be a boolean")
    if value is None:
        text = ""
    elif isinstance(value, (str, int, float)):
        text = str(value).strip()
    else:
        raise ValueError(f"{field} must be a string")
    text = _INVALID_XML_CTRL_RE.sub("", text)
    if required and not text:
        raise ValueError(f"{field} must not be empty")
    return text


def _normalize_options(item: dict[str, Any], index: int) -> dict[str, str]:
    mapped = {letter: "" for letter in _OPTION_LETTERS}
    if "options" in item and item["options"] is not None:
        raw_opts = item["options"]
        if isinstance(raw_opts, (list, tuple)):
            if not (2 <= len(raw_opts) <= 4):
                raise ValueError(f"Question {index} options list must contain 2 to 4 choices")
            for pos, opt_val in enumerate(raw_opts):
                mapped[_OPTION_LETTERS[pos]] = _clean_text(opt_val, f"question[{index}].options[{pos}]", required=True)
        elif isinstance(raw_opts, dict):
            for raw_k, raw_v in raw_opts.items():
                key_norm = _OPTION_KEY_MAP.get(str(raw_k).strip().lower())
                if key_norm is None:
                    raise ValueError(f"Question {index} has unsupported option key: {raw_k}")
                mapped[key_norm] = _clean_text(raw_v, f"question[{index}].options.{key_norm}")
        else:
            raise ValueError(f"Question {index} options must be a list or dict")
    else:
        for letter in _OPTION_LETTERS:
            key = f"option_{letter.lower()}"
            if key in item:
                mapped[letter] = _clean_text(item[key], f"question[{index}].{key}")

    populated = [letter for letter in _OPTION_LETTERS if mapped[letter]]
    if len(populated) < 2:
        raise ValueError(f"Question {index} options must provide at least 2 non-empty choices")
    return mapped


def _normalize_correct_answer(raw_answer: Any, options: dict[str, str], index: int) -> str:
    if isinstance(raw_answer, bool) or not isinstance(raw_answer, str):
        raise ValueError(f"Question {index} correct_answer must be an option letter string")
    parts = [p.strip().upper() for p in raw_answer.split(",") if p.strip()]
    if not parts:
        raise ValueError(f"Question {index} correct_answer must not be empty")
    deduped = list(dict.fromkeys(parts))
    for letter in deduped:
        if letter not in options or not options[letter]:
            raise ValueError(f"Question {index} correct_answer references missing option: {letter}")
    return ",".join(deduped)


def _normalize_questions(questions: list[dict[str, Any]] | dict[str, Any]) -> list[dict[str, str]]:
    if isinstance(questions, dict):
        if "questions" not in questions:
            raise ValueError("Input dict must contain a 'questions' list")
        raw_list = questions["questions"]
    else:
        raw_list = questions

    if not isinstance(raw_list, list) or not raw_list:
        raise ValueError("questions must be a non-empty list")

    normalized: list[dict[str, str]] = []
    for idx, item in enumerate(raw_list, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Question {idx} must be an object")
        q_id = _clean_text(item.get("id"), f"question[{idx}].id") or f"Q{idx:02d}"
        q_text = _clean_text(item.get("question"), f"question[{idx}].question", required=True)
        opts = _normalize_options(item, idx)
        answer = _normalize_correct_answer(item.get("correct_answer"), opts, idx)
        normalized.append(
            {
                "id": q_id,
                "chapter": _clean_text(item.get("chapter"), f"question[{idx}].chapter"),
                "difficulty": _clean_text(item.get("difficulty"), f"question[{idx}].difficulty"),
                "type": _clean_text(item.get("type"), f"question[{idx}].type") or "mcq",
                "question": q_text,
                "option_a": opts["A"],
                "option_b": opts["B"],
                "option_c": opts["C"],
                "option_d": opts["D"],
                "correct_answer": answer,
                "explanation": _clean_text(item.get("explanation"), f"question[{idx}].explanation"),
                "source": _clean_text(item.get("source"), f"question[{idx}].source"),
            }
        )
    return normalized


def _resolve_format_and_layout(out: Path, fmt: str | None, layout: str | None) -> tuple[str, str]:
    ext_fmt = out.suffix.lower().lstrip(".")
    resolved_fmt = fmt.strip().lower() if fmt is not None else ext_fmt
    if resolved_fmt not in {"csv", "xlsx"}:
        raise ValueError("format must be 'csv' or 'xlsx'")
    if ext_fmt and ext_fmt != resolved_fmt:
        raise ValueError(f"Output extension '.{ext_fmt}' conflicts with format '{resolved_fmt}'")

    default_layout = "split" if resolved_fmt == "xlsx" else "flat"
    resolved_layout = layout.strip().lower() if layout is not None else default_layout
    if resolved_layout not in {"split", "flat"}:
        raise ValueError("layout must be 'split' or 'flat'")
    if resolved_fmt == "csv" and resolved_layout == "split":
        raise ValueError("split layout is only supported for xlsx format")
    return resolved_fmt, resolved_layout


def _col_letter(col_idx_1based: int) -> str:
    letters: list[str] = []
    num = col_idx_1based
    while num > 0:
        num, rem = divmod(num - 1, 26)
        letters.append(chr(ord("A") + rem))
    return "".join(reversed(letters))


def _escape_xml_text(text: str) -> str:
    return xml_escape(_INVALID_XML_CTRL_RE.sub("", text))


def _build_worksheet_xml(headers: tuple[str, ...], rows: list[list[str]]) -> str:
    all_rows = [list(headers), *rows]
    widths: list[int] = []
    for col_i in range(len(headers)):
        max_len = max(
            max((len(line) for line in str(row[col_i]).splitlines()), default=0)
            for row in all_rows
        )
        widths.append(min(max(max_len + 4, 12), 55))

    cols_xml = "".join(
        f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>'
        for i, w in enumerate(widths, start=1)
    )
    row_xml_parts: list[str] = []
    for r_idx, row_vals in enumerate(all_rows, start=1):
        style_id = 1 if r_idx == 1 else 0
        cells_xml = []
        for c_idx, val in enumerate(row_vals, start=1):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            escaped = _escape_xml_text(val)
            cells_xml.append(
                f'<c r="{ref}" s="{style_id}" t="inlineStr"><is><t xml:space="preserve">{escaped}</t></is></c>'
            )
        row_xml_parts.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetViews>"
        '<sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        "</sheetView>"
        "</sheetViews>"
        f"<cols>{cols_xml}</cols>"
        f'<sheetData>{"".join(row_xml_parts)}</sheetData>'
        "</worksheet>"
    )


def _write_csv(out: Path, rows: list[dict[str, str]]) -> None:
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(QUIZ_COLUMNS)
        for row in rows:
            writer.writerow([row[col] for col in QUIZ_COLUMNS])


def _write_xlsx(out: Path, rows: list[dict[str, str]], layout: str) -> list[str]:
    if layout == "split":
        sheets: list[tuple[str, tuple[str, ...], list[list[str]]]] = [
            (
                "Questions",
                _SPLIT_QUESTION_COLUMNS,
                [[row.get(col, "") for col in _SPLIT_QUESTION_COLUMNS] for row in rows],
            ),
            (
                "Answer_Key",
                _SPLIT_KEY_COLUMNS,
                [[row[col] for col in _SPLIT_KEY_COLUMNS] for row in rows],
            ),
        ]
    else:
        sheets = [
            (
                "Quiz",
                QUIZ_COLUMNS,
                [[row[col] for col in QUIZ_COLUMNS] for row in rows],
            )
        ]

    sheet_overrides = "".join(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    content_types_xml = f"{_CONTENT_TYPES_HEADER}{sheet_overrides}</Types>"

    wb_sheets_xml = "".join(
        f'<sheet name="{xml_escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
        for i, (name, _, _) in enumerate(sheets, start=1)
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f"<sheets>{wb_sheets_xml}</sheets>"
        "</workbook>"
    )
    wb_rels_items = "".join(
        f'<Relationship Id="rId{i}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        f'Target="worksheets/sheet{i}.xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    styles_rel_id = len(sheets) + 1
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f"{wb_rels_items}"
        f'<Relationship Id="rId{styles_rel_id}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
        "</Relationships>"
    )

    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", _ROOT_RELS_XML)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/styles.xml", _STYLES_XML)
        for idx, (_, headers, sheet_rows) in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", _build_worksheet_xml(headers, sheet_rows))

    return [name for name, _, _ in sheets]


def export_quiz(
    questions: list[dict[str, Any]] | dict[str, Any],
    out_path: str | Path,
    fmt: str | None = None,
    layout: str | None = None,
    overwrite: bool = False,
    title: str | None = None,
) -> dict[str, Any]:
    """Export validated KTCT MCQ/quiz questions to UTF-8 BOM CSV or stdlib OOXML XLSX."""
    if not isinstance(overwrite, bool):
        raise ValueError("overwrite must be a boolean")

    dest = Path(out_path)
    resolved_fmt, resolved_layout = _resolve_format_and_layout(dest, fmt, layout)
    normalized = _normalize_questions(questions)

    if dest.exists() and not overwrite:
        raise FileExistsError(f"Output file already exists (pass overwrite=True to replace): {dest}")

    dest.parent.mkdir(parents=True, exist_ok=True)
    if resolved_fmt == "csv":
        _write_csv(dest, normalized)
        sheets: list[str] = []
    else:
        sheets = _write_xlsx(dest, normalized, resolved_layout)

    result: dict[str, Any] = {
        "exported": len(normalized),
        "format": resolved_fmt,
        "layout": resolved_layout,
        "out_path": str(dest),
    }
    if sheets:
        result["sheets"] = sheets
    resolved_title = (
        _clean_text(title, "title")
        if title is not None
        else (_clean_text(questions.get("title"), "title") if isinstance(questions, dict) else "")
    )
    if resolved_title:
        result["title"] = resolved_title
    return result
