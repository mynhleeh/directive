"""Parser, filter, and deterministic sampler for Azota-cloned Markdown MCQ banks (mcqs/nqc/*.md)."""

from __future__ import annotations

from pathlib import Path
import random
import re
from typing import Any

from ktct_discovery import _require_strict_int, _strip_yaml_quotes

_QUESTION_RE = re.compile(
    r"^(?:\*\*|__)?(?:câu|cau)\s*(\d+)(?:\*\*|__)?\s*[:.](?:\*\*|__)?\s*(.+)$",
    re.IGNORECASE,
)
_OPTION_RE = re.compile(r"^(\*?)\s*([A-Da-d])\s*[.)]\s*(.+)$")
_HEADING_RE = re.compile(r"^#\s+(.+)$")
_CHAPTER_NUM_RE = re.compile(r"(?:chương|chuong|chapter|c)\s*0*(\d+)", re.IGNORECASE)


def _extract_frontmatter_and_body(lines: list[str]) -> tuple[dict[str, str], list[str]]:
    fm: dict[str, str] = {}
    start_idx = 0
    if lines and lines[0].strip() == "---":
        close_idx = next((idx for idx in range(1, len(lines)) if lines[idx].strip() == "---"), None)
        if close_idx is not None:
            for line in lines[1:close_idx]:
                if ":" in line:
                    key, val = line.split(":", 1)
                    fm[key.strip()] = _strip_yaml_quotes(val)
            start_idx = close_idx + 1
    return fm, lines[start_idx:]


def _infer_chapter(heading: str | None, path: Path) -> int | None:
    for candidate in (heading or "", path.stem):
        match = _CHAPTER_NUM_RE.search(candidate)
        if match:
            return int(match.group(1))
    return None


def _finalize_question(
    raw: dict[str, Any],
    *,
    rel_path: str,
    source_url: str | None,
    chapter: int | None,
    chapter_heading: str | None,
) -> dict[str, Any]:
    options: dict[str, str] = raw["options"]
    correct_answers: list[str] = raw["correct_answers"]
    warnings: list[str] = []
    if len(options) < 2:
        warnings.append("fewer_than_two_options")
    if not correct_answers:
        warnings.append("no_marked_answer")
    return {
        "source_file": rel_path,
        "source_url": source_url,
        "chapter": chapter,
        "chapter_heading": chapter_heading,
        "question_number": raw["question_number"],
        "stem": " ".join(raw["stem_parts"]).strip(),
        "options": options,
        "correct_answers": correct_answers,
        "warnings": warnings,
    }


def parse_nqc_file(path: str | Path, root_path: str | Path | None = None) -> dict[str, Any]:
    """Parse one Azota-cloned Markdown MCQ file into structured question records."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"NQC Markdown file not found: {file_path}")

    rel_path = (
        str(file_path.resolve().relative_to(Path(root_path).resolve())).replace("\\", "/")
        if root_path is not None
        else file_path.name
    )
    lines = file_path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
    fm, body = _extract_frontmatter_and_body(lines)
    source_url = fm.get("url") or None

    chapter_heading: str | None = None
    questions: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    last_opt_letter: str | None = None

    def _flush() -> None:
        nonlocal current, last_opt_letter
        if current is None:
            return
        questions.append(
            _finalize_question(
                current,
                rel_path=rel_path,
                source_url=source_url,
                chapter=_infer_chapter(chapter_heading, file_path),
                chapter_heading=chapter_heading,
            )
        )
        current = None
        last_opt_letter = None

    for raw_line in body:
        line = raw_line.strip()
        if not line:
            continue
        h_match = _HEADING_RE.match(line)
        if h_match:
            _flush()
            chapter_heading = h_match.group(1).strip()
            continue
        q_match = _QUESTION_RE.match(line)
        if q_match:
            _flush()
            current = {
                "question_number": int(q_match.group(1)),
                "stem_parts": [q_match.group(2).strip()],
                "options": {},
                "correct_answers": [],
            }
            continue
        if current is None:
            continue
        o_match = _OPTION_RE.match(line)
        if o_match:
            star, letter_raw, text = o_match.groups()
            letter = letter_raw.upper()
            current["options"][letter] = text.strip()
            if star == "*" and letter not in current["correct_answers"]:
                current["correct_answers"].append(letter)
            last_opt_letter = letter
        elif last_opt_letter is not None:
            current["options"][last_opt_letter] = f"{current['options'][last_opt_letter]} {line}".strip()
        else:
            current["stem_parts"].append(line)

    _flush()
    chapter = _infer_chapter(chapter_heading, file_path)
    return {
        "rel_path": rel_path,
        "source_url": source_url,
        "chapter": chapter,
        "chapter_heading": chapter_heading,
        "question_count": len(questions),
        "questions": questions,
    }


def _validate_positive_opt(value: int | None, field: str) -> int | None:
    if value is None:
        return None
    val = _require_strict_int(value, field)
    if val <= 0:
        raise ValueError(f"{field} must be positive")
    return val


def _resolve_nqc_files(root_path: Path, file_filter: str | Path | None) -> list[Path]:
    if file_filter is not None:
        if isinstance(file_filter, bool) or not isinstance(file_filter, (str, Path)) or not str(file_filter).strip():
            raise ValueError("file_filter must be a non-empty file path")
        candidate = Path(file_filter)
        target = candidate if candidate.is_absolute() else root_path / candidate
        if not target.is_file():
            raise FileNotFoundError(f"Matching NQC file not found under {root_path}: {file_filter}")
        return [target]

    nqc_dir = root_path / "mcqs" / "nqc"
    if not nqc_dir.is_dir():
        return []
    return sorted(p for p in nqc_dir.rglob("*.md") if p.is_file() and not p.name.startswith("."))


def query_nqc_bank(
    root: str | Path,
    *,
    file_filter: str | Path | None = None,
    chapter: int | None = None,
    query: str | None = None,
    limit: int | None = None,
    sample: int | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Load, filter, and optionally sample questions from mcqs/nqc/*.md under root."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")

    chapter_val = _validate_positive_opt(chapter, "chapter")
    limit_val = _validate_positive_opt(limit, "limit")
    sample_val = _validate_positive_opt(sample, "sample")
    seed_val = _require_strict_int(seed, "seed") if seed is not None else None
    q_norm = re.sub(r"\s+", " ", query.strip()).lower() if isinstance(query, str) and query.strip() else None

    files_parsed = [parse_nqc_file(p, root_path=root_path) for p in _resolve_nqc_files(root_path, file_filter)]
    all_questions = [q for f in files_parsed for q in f["questions"]]

    matched: list[dict[str, Any]] = []
    for item in all_questions:
        if chapter_val is not None and item.get("chapter") != chapter_val:
            continue
        if q_norm is not None:
            haystack = " ".join(
                [item.get("chapter_heading") or "", item["stem"], *item["options"].values()]
            ).lower()
            if q_norm not in re.sub(r"\s+", " ", haystack):
                continue
        matched.append(item)

    selected = list(matched)
    if sample_val is not None:
        rng = random.Random(seed_val)
        selected = rng.sample(selected, min(sample_val, len(selected)))
    if limit_val is not None:
        selected = selected[:limit_val]

    return {
        "root": str(root_path),
        "file_count": len(files_parsed),
        "total_questions": len(all_questions),
        "matched_count": len(matched),
        "returned_count": len(selected),
        "files": [
            {
                "rel_path": f["rel_path"],
                "chapter": f["chapter"],
                "source_url": f["source_url"],
                "question_count": f["question_count"],
            }
            for f in files_parsed
        ],
        "questions": selected,
    }
