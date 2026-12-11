"""Persistent session-spaced review queue operations."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import re
from typing import Any

from ktct_discovery import _require_strict_int
from ktct_nqc import _validate_positive_opt
from ktct_side_summary import summarize_side_session
from ktct_error_log import _extract_unit_ids, _make_item_id, _item_matches_filters, query_error_bank

_VALID_OUTCOMES = ("correct", "partial", "incorrect", "unsure")


def _resolve_queue_path(root_path: Path, queue_path: str | Path | None) -> Path:
    if queue_path is not None:
        return Path(queue_path)
    return root_path / "knowledge-logs" / "review-queue.json"


def _load_queue(qpath: Path) -> dict[str, Any]:
    if not qpath.is_file():
        raise FileNotFoundError(
            f"Review queue file not found: {qpath}. Run 'review-queue init' only after learner consent."
        )
    data = json.loads(qpath.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError(f"Invalid review-queue JSON format: {qpath}")
    return data


def _save_queue(qpath: Path, payload: dict[str, Any]) -> None:
    qpath.parent.mkdir(parents=True, exist_ok=True)
    qpath.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _new_queue_entry(item: dict[str, Any], *, source: str) -> dict[str, Any]:
    return {
        "item_id": item["item_id"],
        "chapter": item.get("chapter"),
        "raw_unit_id": item.get("raw_unit_id", ""),
        "unit_ids": item.get("unit_ids", []),
        "error_type": item.get("error_type") or "",
        "mistake_summary": item.get("mistake_summary", ""),
        "canonical_fix": item.get("canonical_fix", ""),
        "source_ref": item.get("source_ref", ""),
        "origin": source,
        "box": 1,
        "streak": 0,
        "wrong_count": 1,
        "sessions_passed": [],
        "graduated": False,
        "last_session": None,
        "last_reviewed": item.get("date") or date.today().isoformat(),
        "notes": [],
    }


def init_review_queue(
    root: str | Path,
    *,
    queue_path: str | Path | None = None,
    side_session: str | Path | None = None,
    chapter: int | None = None,
    brain_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Create or idempotently merge knowledge-logs/review-queue.json from error-bank and optional side-summary."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")
    qpath = _resolve_queue_path(root_path, queue_path)

    existing_by_id: dict[str, dict[str, Any]] = {}
    if qpath.is_file():
        existing = _load_queue(qpath)
        for entry in existing["items"]:
            existing_by_id[entry["item_id"]] = entry

    added_count = 0
    eb = query_error_bank(root_path)
    for item in eb["items"]:
        iid = item["item_id"]
        if iid not in existing_by_id:
            existing_by_id[iid] = _new_queue_entry(item, source="error_bank")
            added_count += 1

    if side_session is not None:
        summary = summarize_side_session(side_session, brain_dir=brain_dir)
        ch_val = _validate_positive_opt(chapter, "chapter")
        if ch_val is None:
            for prompt in summary.get("user_prompts", []):
                m_ch = re.search(r"\bC(\d+)\b", prompt, re.IGNORECASE)
                if m_ch:
                    ch_val = int(m_ch.group(1))
                    break
        today_str = date.today().isoformat()
        for missed in summary.get("missed_items", []):
            diag = str(missed.get("diagnosis_line") or "")
            raw_unit, canon_units = _extract_unit_ids(diag, ch_val)
            stem = str(missed.get("stem") or "").strip()
            ans = str(missed.get("answer") or "").strip()
            mistake_summary = f"{stem} -> [{ans}]".strip()
            iid = _make_item_id(ch_val, raw_unit, mistake_summary)
            if iid not in existing_by_id:
                existing_by_id[iid] = _new_queue_entry(
                    {
                        "item_id": iid,
                        "chapter": ch_val,
                        "raw_unit_id": raw_unit,
                        "unit_ids": canon_units,
                        "error_type": missed.get("error_type") or "",
                        "mistake_summary": mistake_summary,
                        "canonical_fix": diag,
                        "source_ref": f"side:{summary['session']}",
                        "date": today_str,
                    },
                    source="side_summary",
                )
                added_count += 1

    items_list = list(existing_by_id.values())
    payload = {
        "schema_version": 1,
        "graduation_rule": "box==3 and streak>=3 and distinct_sessions>=2",
        "items": items_list,
    }
    _save_queue(qpath, payload)
    return {
        "queue_path": str(qpath),
        "total_items": len(items_list),
        "added_count": added_count,
        "items": items_list,
    }


def get_due_items(
    root: str | Path,
    *,
    queue_path: str | Path | None = None,
    chapter: int | None = None,
    unit: str | None = None,
    error_type: str | None = None,
    limit: int = 10,
    session: str | None = None,
    include_graduated: bool = False,
) -> dict[str, Any]:
    """Return prioritized due items (box ASC, wrong_count DESC, last_reviewed ASC) without auto-creating queue."""
    root_path = Path(root)
    qpath = _resolve_queue_path(root_path, queue_path)
    data = _load_queue(qpath)

    ch_val = _validate_positive_opt(chapter, "chapter")
    limit_val = _validate_positive_opt(limit, "limit")
    sess_norm = session.strip() if isinstance(session, str) and session.strip() else None

    candidates: list[dict[str, Any]] = []
    for item in data["items"]:
        if not include_graduated and item.get("graduated", False):
            continue
        if not _item_matches_filters(item, chapter=ch_val, unit=unit, error_type=error_type):
            continue
        candidates.append(item)

    def _sort_key(it: dict[str, Any]) -> tuple[int, int, int, str]:
        already_in_sess = 1 if (sess_norm and sess_norm in (it.get("sessions_passed") or [])) else 0
        return (
            already_in_sess,
            int(it.get("box", 1)),
            -int(it.get("wrong_count", 1)),
            str(it.get("last_reviewed") or ""),
        )

    candidates.sort(key=_sort_key)
    selected = candidates[:limit_val] if limit_val is not None else candidates
    return {
        "queue_path": str(qpath),
        "due_count": len(candidates),
        "returned_count": len(selected),
        "items": selected,
    }


def record_review_outcome(
    root: str | Path,
    *,
    item_id: str,
    outcome: str,
    session: str | None = None,
    review_date: str | None = None,
    note: str | None = None,
    queue_path: str | Path | None = None,
) -> dict[str, Any]:
    """Update one item's Leitner box, streak, session history, and graduation status deterministically."""
    outcome_norm = outcome.strip().lower()
    if outcome_norm not in _VALID_OUTCOMES:
        raise ValueError(f"Unsupported outcome '{outcome}'. Expected one of: {', '.join(_VALID_OUTCOMES)}")

    root_path = Path(root)
    qpath = _resolve_queue_path(root_path, queue_path)
    data = _load_queue(qpath)

    target: dict[str, Any] | None = next((it for it in data["items"] if it.get("item_id") == item_id), None)
    if target is None:
        raise KeyError(f"Item ID not found in review queue: {item_id}")

    rev_date = (review_date or "").strip() or date.today().isoformat()
    sess_token = (session or "").strip() or rev_date

    if outcome_norm == "correct":
        target["streak"] = int(target.get("streak", 0)) + 1
        target["box"] = min(int(target.get("box", 1)) + 1, 3)
        sessions_passed = list(target.get("sessions_passed") or [])
        if sess_token not in sessions_passed:
            sessions_passed.append(sess_token)
        target["sessions_passed"] = sessions_passed
        target["graduated"] = (
            target["box"] == 3 and target["streak"] >= 3 and len(target["sessions_passed"]) >= 2
        )
    else:
        target["box"] = 1
        target["streak"] = 0
        target["sessions_passed"] = []
        target["wrong_count"] = int(target.get("wrong_count", 0)) + 1
        target["graduated"] = False

    target["last_reviewed"] = rev_date
    if session and session.strip():
        target["last_session"] = session.strip()
    if note and note.strip():
        notes = list(target.get("notes") or [])
        notes.append(f"{rev_date}: {note.strip()}")
        target["notes"] = notes

    _save_queue(qpath, data)
    return {
        "queue_path": str(qpath),
        "item": target,
    }
