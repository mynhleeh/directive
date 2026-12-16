"""Deterministic UTF-8 BOM CSV exporter for KTCT MCQ quizzes (delegate .xlsx workbooks to xlsx skill)."""

from __future__ import annotations

import csv
from pathlib import Path
import re
from typing import Any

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
_CTRL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _clean_text(value: Any, field: str, required: bool = False) -> str:
    if isinstance(value, bool):
        raise ValueError(f"{field} must not be a boolean")
    if value is None:
        text = ""
    elif isinstance(value, (str, int, float)):
        text = str(value).strip()
    else:
        raise ValueError(f"{field} must be a string")
    text = _CTRL_CHAR_RE.sub("", text)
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

    if sum(1 for val in mapped.values() if val) < 2:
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
        opts = _normalize_options(item, idx)
        normalized.append(
            {
                "id": _clean_text(item.get("id"), f"question[{idx}].id") or f"Q{idx:02d}",
                "chapter": _clean_text(item.get("chapter"), f"question[{idx}].chapter"),
                "difficulty": _clean_text(item.get("difficulty"), f"question[{idx}].difficulty"),
                "type": _clean_text(item.get("type"), f"question[{idx}].type") or "mcq",
                "question": _clean_text(item.get("question"), f"question[{idx}].question", required=True),
                "option_a": opts["A"],
                "option_b": opts["B"],
                "option_c": opts["C"],
                "option_d": opts["D"],
                "correct_answer": _normalize_correct_answer(item.get("correct_answer"), opts, idx),
                "explanation": _clean_text(item.get("explanation"), f"question[{idx}].explanation"),
                "source": _clean_text(item.get("source"), f"question[{idx}].source"),
            }
        )
    return normalized


def export_quiz(
    questions: list[dict[str, Any]] | dict[str, Any],
    out_path: str | Path,
    fmt: str | None = None,
    overwrite: bool = False,
    title: str | None = None,
) -> dict[str, Any]:
    """Export validated KTCT MCQ/quiz questions to a UTF-8 BOM CSV file."""
    if not isinstance(overwrite, bool):
        raise ValueError("overwrite must be a boolean")

    dest = Path(out_path)
    ext_fmt = dest.suffix.lower().lstrip(".")
    resolved_fmt = fmt.strip().lower() if fmt is not None else (ext_fmt or "csv")
    if resolved_fmt != "csv":
        raise ValueError(
            "Only 'csv' format is supported directly by ktct_quiz; export CSV or use workspace 'xlsx' skill for Excel workbooks"
        )
    if ext_fmt and ext_fmt != "csv":
        raise ValueError(f"Output extension '.{ext_fmt}' conflicts with csv format")

    normalized = _normalize_questions(questions)
    if dest.exists() and not overwrite:
        raise FileExistsError(f"Output file already exists (pass overwrite=True to replace): {dest}")

    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(QUIZ_COLUMNS)
        for row in normalized:
            writer.writerow([row[col] for col in QUIZ_COLUMNS])

    result: dict[str, Any] = {
        "exported": len(normalized),
        "format": "csv",
        "out_path": str(dest),
    }
    resolved_title = (
        _clean_text(title, "title")
        if title is not None
        else (_clean_text(questions.get("title"), "title") if isinstance(questions, dict) else "")
    )
    if resolved_title:
        result["title"] = resolved_title
    return result
