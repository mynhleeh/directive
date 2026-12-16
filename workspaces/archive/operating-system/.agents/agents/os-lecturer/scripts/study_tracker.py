"""Persistent mistake log and spaced-repetition flashcard queue trackers."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
import re
from typing import Any

_INTERVAL_LADDER = [1, 3, 7, 14]
_STUDY_QUEUE_HEADER = "id\tchapter\tquestion\tanswer\tinterval_days\tdue_date\treps\tlapses\tlast_result"
_MISTAKE_TABLE_HEADER = (
    "| Date | Chapter | Concept | Error Type | Trap | Fix |\n"
    "| --- | --- | --- | --- | --- | --- |\n"
)


def _require_strict_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def _sanitize_cell(val: str) -> str:
    return re.sub(r"\s+", " ", val).strip().replace("|", r"\|")


def _clean_tsv_field(val: str) -> str:
    return re.sub(r"[\t\r\n]+", " ", val).strip()


def _parse_iso_date(date_str: str | None) -> dt.date:
    if date_str is None:
        return dt.date.today()
    return dt.date.fromisoformat(date_str)


def _prepare_mistake_prefix(target: Path) -> str:
    if not target.is_file():
        return "# Operating Systems Mistake Log\n\n" + _MISTAKE_TABLE_HEADER
    existing = target.read_text(encoding="utf-8")
    if not existing.strip():
        return "# Operating Systems Mistake Log\n\n" + _MISTAKE_TABLE_HEADER
    if "| Date | Chapter |" not in existing:
        existing = existing.rstrip() + "\n\n" + _MISTAKE_TABLE_HEADER
    return existing.rstrip() + "\n"


def log_mistake(
    file_path: str | Path,
    chapter: str,
    concept: str,
    error_type: str,
    trap: str,
    fix: str,
    date_str: str | None = None,
) -> dict[str, Any]:
    """Append a structured mistake entry to mistake-log.md, creating table headers if needed."""
    target = Path(file_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    iso_date = _parse_iso_date(date_str).isoformat()
    prefix = _prepare_mistake_prefix(target)
    row = (
        f"| {iso_date} | {_sanitize_cell(chapter)} | {_sanitize_cell(concept)} | "
        f"{_sanitize_cell(error_type)} | {_sanitize_cell(trap)} | {_sanitize_cell(fix)} |\n"
    )
    target.write_text(prefix + row, encoding="utf-8")
    return {"file": str(target), "date": iso_date, "chapter": chapter, "concept": concept}


def _read_queue(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return []
    start_idx = 1 if lines[0].startswith("id\tchapter\tquestion\t") else 0
    cards: list[dict[str, Any]] = []
    for ln in lines[start_idx:]:
        parts = ln.split("\t")
        if len(parts) < 9:
            continue
        cards.append(
            {
                "id": parts[0],
                "chapter": parts[1],
                "question": parts[2],
                "answer": parts[3],
                "interval_days": int(parts[4]),
                "due_date": parts[5],
                "reps": int(parts[6]),
                "lapses": int(parts[7]),
                "last_result": parts[8],
            }
        )
    return cards


def _write_queue(path: Path, cards: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [_STUDY_QUEUE_HEADER]
    for card in cards:
        lines.append(
            "\t".join(
                [
                    _clean_tsv_field(str(card["id"])),
                    _clean_tsv_field(str(card["chapter"])),
                    _clean_tsv_field(str(card["question"])),
                    _clean_tsv_field(str(card["answer"])),
                    str(card["interval_days"]),
                    str(card["due_date"]),
                    str(card["reps"]),
                    str(card["lapses"]),
                    _clean_tsv_field(str(card["last_result"])),
                ]
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _next_card_id(cards: list[dict[str, Any]]) -> str:
    max_num = 0
    for card in cards:
        match = re.fullmatch(r"C(\d+)", str(card["id"]))
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f"C{max_num + 1:03d}"


def queue_add(
    file_path: str | Path,
    chapter: str,
    question: str,
    answer: str,
    due_date: str | None = None,
    interval_days: int = 1,
) -> dict[str, Any]:
    """Add a new spaced-repetition card to study-queue.tsv."""
    interval_val = _require_strict_int(interval_days, "interval_days")
    if interval_val <= 0:
        raise ValueError("interval_days must be positive")
    target = Path(file_path)
    cards = _read_queue(target)
    card = {
        "id": _next_card_id(cards),
        "chapter": _clean_tsv_field(chapter),
        "question": _clean_tsv_field(question),
        "answer": _clean_tsv_field(answer),
        "interval_days": interval_val,
        "due_date": _parse_iso_date(due_date).isoformat(),
        "reps": 0,
        "lapses": 0,
        "last_result": "new",
    }
    cards.append(card)
    _write_queue(target, cards)
    return card


def queue_due(file_path: str | Path, on_date: str | None = None) -> list[dict[str, Any]]:
    """Return all cards due on or before on_date, ordered by due_date then id."""
    target_date = _parse_iso_date(on_date).isoformat()
    cards = _read_queue(Path(file_path))
    due = [card for card in cards if card["due_date"] <= target_date]
    return sorted(due, key=lambda card: (card["due_date"], card["id"]))


def _advance_card(card: dict[str, Any], result: str, review_date: dt.date) -> dict[str, Any]:
    if result == "pass":
        curr_int = int(card["interval_days"])
        next_int = next((step for step in _INTERVAL_LADDER if step > curr_int), _INTERVAL_LADDER[-1])
        card["interval_days"] = next_int
        card["reps"] = int(card["reps"]) + 1
        card["last_result"] = "pass"
    else:
        next_int = _INTERVAL_LADDER[0]
        card["interval_days"] = next_int
        card["lapses"] = int(card["lapses"]) + 1
        card["last_result"] = "fail"
    card["due_date"] = (review_date + dt.timedelta(days=next_int)).isoformat()
    return dict(card)


def queue_review(
    file_path: str | Path,
    card_id: str,
    result: str,
    on_date: str | None = None,
) -> dict[str, Any]:
    """Update a card's spaced-repetition interval (1 -> 3 -> 7 -> 14) after review."""
    if not isinstance(result, str):
        raise ValueError("result must be 'pass' or 'fail'")
    res_norm = result.strip().lower()
    if res_norm not in {"pass", "fail"}:
        raise ValueError("result must be 'pass' or 'fail'")

    target = Path(file_path)
    cards = _read_queue(target)
    review_date = _parse_iso_date(on_date)

    updated: dict[str, Any] | None = None
    for card in cards:
        if card["id"] == card_id:
            updated = _advance_card(card, res_norm, review_date)
            break

    if updated is None:
        raise ValueError(f"Card id not found: {card_id}")

    _write_queue(target, cards)
    return updated


def export_tsv(study_queue_tsv: str | Path, out_path: str | Path) -> dict[str, Any]:
    """Export study-queue.tsv into 2-column Question<TAB>Answer format."""
    cards = _read_queue(Path(study_queue_tsv))
    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    rows = [f"{_clean_tsv_field(c['question'])}\t{_clean_tsv_field(c['answer'])}" for c in cards]
    dest.write_text(("\n".join(rows) + "\n") if rows else "", encoding="utf-8")
    return {"exported": len(rows), "out_path": str(dest)}
