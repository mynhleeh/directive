"""Question-count spaced-repetition unit tracker CLI (stdlib only)."""

from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

SCHEMA_VERSION = 1
BOX_GAPS: tuple[int, ...] = (2, 5, 12, 25, 50)
BOX_STATUSES: tuple[str, ...] = ("learning", "learning", "learning", "verified", "verified")
NEW_INTERLEAVE_EVERY = 3
VALID_OUTCOMES: tuple[str, ...] = ("correct", "partial", "incorrect", "unsure")
MISS_OUTCOMES: tuple[str, ...] = ("incorrect", "partial", "unsure")
PREFIX_SEPARATORS: tuple[str, ...] = (" ", "-", ".", "_", "/", ":")

_ISO_DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_MD_DELIM_RE = re.compile(r"^:?-{3,}:?$")


class StateError(Exception):
    """Runtime or persisted-state error (CLI exit code 1)."""


class UsageError(Exception):
    """CLI usage or input validation error (CLI exit code 2)."""


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_int(
    value: Any,
    label: str,
    *,
    min_val: int | None = None,
    max_val: int | None = None,
    exc_cls: type[Exception] = StateError,
) -> int:
    if not _is_strict_int(value):
        raise exc_cls(f"Invalid {label}: {value!r}.")
    if min_val is not None and value < min_val:
        raise exc_cls(f"Invalid {label}: {value!r}.")
    if max_val is not None and value > max_val:
        raise exc_cls(f"Invalid {label}: {value!r}.")
    return value


def _read_stdin_utf8() -> str:
    buf = getattr(sys.stdin, "buffer", None)
    try:
        if buf is not None:
            return buf.read().decode("utf-8-sig")
        return sys.stdin.read().lstrip("\ufeff")
    except (OSError, UnicodeDecodeError) as exc:
        raise UsageError(f"Cannot read UTF-8 from stdin: {exc}") from exc


def _no_dup_object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, val in pairs:
        if key in obj:
            raise StateError(f"Duplicate JSON object key in state file: {key!r}.")
        obj[key] = val
    return obj


def normalize_key(raw: str) -> str:
    """Normalize a unit identifier for case- and whitespace-insensitive matching."""
    return " ".join(raw.split()).lower()


def status_for_box(box: int | None) -> str:
    """Derive the 3-label display status from an internal Leitner box."""
    if box is None:
        return "untested"
    if not _is_strict_int(box) or not (0 <= box < len(BOX_STATUSES)):
        raise StateError(f"Invalid box value: {box!r}")
    return BOX_STATUSES[box]


def parse_iso_date(raw: Any, *, exc_cls: type[Exception] = UsageError) -> str:
    """Validate a strict YYYY-MM-DD calendar date string."""
    if not isinstance(raw, str) or not _ISO_DATE_RE.fullmatch(raw):
        raise exc_cls(f"Invalid ISO date (expected YYYY-MM-DD): {raw!r}")
    try:
        date.fromisoformat(raw)
    except ValueError as exc:
        raise exc_cls(f"Invalid calendar date: {raw!r}") from exc
    return raw


def _new_unit_entry(order: int) -> dict[str, Any]:
    return {
        "order": order,
        "box": None,
        "status": "untested",
        "due_at_q": None,
        "last_seen_q": None,
        "last_outcome": None,
        "attempts": 0,
        "correct": 0,
        "incorrect": 0,
        "partial": 0,
        "unsure": 0,
        "streak": 0,
        "in_syllabus": True,
        "traps": [],
    }


def default_state() -> dict[str, Any]:
    """Return an empty in-memory schema_version 1 state."""
    return {
        "schema_version": SCHEMA_VERSION,
        "q_count": 0,
        "due_streak_since_new": 0,
        "updated_at": None,
        "units": {},
    }


def _dedupe_units(raw_units: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    out: list[str] = []
    for item in raw_units:
        cleaned = item.strip()
        if not cleaned:
            continue
        key = normalize_key(cleaned)
        if key in seen:
            raise UsageError(f"Duplicate unit ID in unit source: {cleaned!r} (conflicts with {seen[key]!r})")
        seen[key] = cleaned
        out.append(cleaned)
    return out


def _split_md_row(line: str) -> list[str] | None:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    parts: list[str] = []
    buf: list[str] = []
    backslashes = 0
    last_was_delim = False
    for ch in stripped:
        if ch == "|" and backslashes % 2 == 0:
            parts.append("".join(buf))
            buf.clear()
            last_was_delim = True
        else:
            buf.append(ch)
            last_was_delim = False
        backslashes = backslashes + 1 if ch == "\\" else 0
    parts.append("".join(buf))
    parts = parts[1:]
    if last_was_delim and parts:
        parts = parts[:-1]
    return parts or None


def _is_md_delim(parts: list[str] | None) -> bool:
    return bool(parts) and all(_MD_DELIM_RE.fullmatch(cell.strip()) for cell in parts)


def _extract_markdown_column(text: str, md_col: int, pattern: re.Pattern[str]) -> list[str]:
    rows: list[list[str] | None] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.lstrip("\ufeff").splitlines():
        if fence_char is not None:
            if re.fullmatch(rf"\s*{re.escape(fence_char)}{{{fence_len},}}\s*", line):
                fence_char = None
                fence_len = 0
            rows.append(None)
            continue
        m_open = _FENCE_OPEN_RE.match(line)
        if m_open:
            marker = m_open.group(1)
            if not (marker[0] == "`" and "`" in line[m_open.end() :]):
                fence_char = marker[0]
                fence_len = len(marker)
                rows.append(None)
                continue
        rows.append(_split_md_row(line))

    extracted: list[str] = []
    for idx, parts in enumerate(rows):
        if not parts or _is_md_delim(parts):
            continue
        if idx + 1 < len(rows) and _is_md_delim(rows[idx + 1]):
            continue
        if len(parts) < md_col:
            continue
        cell = parts[md_col - 1].strip()
        if len(cell) >= 2 and cell.startswith("`") and cell.endswith("`"):
            cell = cell[1:-1].strip()
        if pattern.search(cell):
            extracted.append(cell)
    return extracted


def _parse_flat_units(text: str) -> list[str]:
    trimmed = text.lstrip("\ufeff").strip()
    if trimmed.startswith("["):
        try:
            parsed = json.loads(trimmed)
        except json.JSONDecodeError as exc:
            raise UsageError(f"Invalid JSON in unit source: {exc}") from exc
        if not isinstance(parsed, list):
            raise UsageError("JSON unit source must be a list of non-empty strings.")
        items: list[str] = []
        for idx, entry in enumerate(parsed):
            if not isinstance(entry, str) or not entry.strip():
                raise UsageError(f"JSON unit source entry {idx} must be a non-empty string.")
            items.append(entry)
        return items

    items = []
    for line in text.lstrip("\ufeff").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        items.append(stripped)
    return items


def load_units(
    units_csv: str | None,
    units_file: str | None,
    md_col: int | None,
    unit_pattern: str | None,
    *,
    stdin_text: str | None = None,
) -> list[str]:
    """Load and validate an ordered, deduplicated list of canonical unit IDs."""
    if (units_csv is None) == (units_file is None):
        raise UsageError("Supply exactly one of --units or --units-file.")
    if md_col is not None and units_file is None:
        raise UsageError("--units-md-col requires --units-file.")
    if (md_col is None) != (unit_pattern is None):
        raise UsageError("--units-md-col and --unit-pattern must be supplied together.")

    compiled: re.Pattern[str] | None = None
    if md_col is not None:
        if not _is_strict_int(md_col) or md_col < 1:
            raise UsageError(f"--units-md-col must be a positive integer, got {md_col!r}.")
        try:
            compiled = re.compile(unit_pattern or "")
        except re.error as exc:
            raise UsageError(f"Invalid --unit-pattern regex: {exc}") from exc

    if units_csv is not None:
        return _dedupe_units(units_csv.split(","))

    assert units_file is not None
    if units_file == "-":
        text = _read_stdin_utf8() if stdin_text is None else stdin_text.lstrip("\ufeff")
    else:
        path = Path(units_file)
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            raise UsageError(f"Cannot read --units-file {units_file!r}: {exc}") from exc

    if md_col is not None:
        assert compiled is not None
        return _dedupe_units(_extract_markdown_column(text, md_col, compiled))
    return _dedupe_units(_parse_flat_units(text))


def _validate_trap(trap: Any, unit_key: str, idx: int) -> dict[str, Any]:
    if not isinstance(trap, dict):
        raise StateError(f"Unit {unit_key!r} trap {idx} must be an object.")
    q_val = _require_int(trap.get("q"), f"unit {unit_key!r} trap {idx} 'q'", min_val=1)
    date_val = parse_iso_date(trap.get("date"), exc_cls=StateError)
    outcome = trap.get("outcome")
    if outcome not in VALID_OUTCOMES:
        raise StateError(f"Unit {unit_key!r} trap {idx} has invalid 'outcome': {outcome!r}.")
    note = trap.get("note")
    if not isinstance(note, str) or not note.strip():
        raise StateError(f"Unit {unit_key!r} trap {idx} has invalid 'note'.")
    return {"q": q_val, "date": date_val, "outcome": outcome, "note": note.strip()}


def _validate_unit(unit_key: str, entry: Any, q_count: int) -> dict[str, Any]:
    if not isinstance(entry, dict):
        raise StateError(f"Unit {unit_key!r} must be a JSON object.")

    order = _require_int(entry.get("order"), f"unit {unit_key!r} 'order'", min_val=1)
    in_syllabus = entry.get("in_syllabus")
    if not isinstance(in_syllabus, bool):
        raise StateError(f"Unit {unit_key!r} has invalid 'in_syllabus': {in_syllabus!r}.")
    if "status" not in entry or not isinstance(entry["status"], str):
        raise StateError(f"Unit {unit_key!r} must have a string 'status' field.")

    raw_box = entry.get("box")
    box = None if raw_box is None else _require_int(raw_box, f"unit {unit_key!r} 'box'", min_val=0, max_val=len(BOX_GAPS) - 1)

    raw_due = entry.get("due_at_q")
    if box is None:
        if raw_due is not None:
            raise StateError(f"Unit {unit_key!r} has 'due_at_q' set while 'box' is null.")
        due_at_q = None
    else:
        due_at_q = _require_int(raw_due, f"unit {unit_key!r} 'due_at_q'", min_val=3)

    raw_seen = entry.get("last_seen_q")
    last_seen_q = None if raw_seen is None else _require_int(raw_seen, f"unit {unit_key!r} 'last_seen_q'", min_val=1, max_val=q_count)

    last_outcome = entry.get("last_outcome")
    if last_outcome is not None and last_outcome not in VALID_OUTCOMES:
        raise StateError(f"Unit {unit_key!r} has invalid 'last_outcome': {last_outcome!r}.")

    counts = {
        field: _require_int(entry.get(field), f"unit {unit_key!r} {field!r}", min_val=0)
        for field in ("attempts", "correct", "incorrect", "partial", "unsure", "streak")
    }

    if counts["attempts"] != counts["correct"] + counts["incorrect"] + counts["partial"] + counts["unsure"]:
        raise StateError(f"Unit {unit_key!r} 'attempts' does not equal sum of outcome counters.")
    if counts["streak"] > counts["correct"]:
        raise StateError(f"Unit {unit_key!r} 'streak' exceeds 'correct'.")

    untouched = counts["attempts"] == 0 and last_seen_q is None and last_outcome is None
    if box is None and not untouched:
        raise StateError(f"Unit {unit_key!r} has null 'box' with non-empty history.")
    if box is not None and (counts["attempts"] == 0 or last_seen_q is None or last_outcome is None):
        raise StateError(f"Unit {unit_key!r} has non-null 'box' with missing history.")

    raw_traps = entry.get("traps")
    if not isinstance(raw_traps, list):
        raise StateError(f"Unit {unit_key!r} 'traps' must be a list.")
    traps = [_validate_trap(t, unit_key, i) for i, t in enumerate(raw_traps)]

    return {
        "order": order,
        "box": box,
        "status": status_for_box(box),
        "due_at_q": due_at_q,
        "last_seen_q": last_seen_q,
        "last_outcome": last_outcome,
        **counts,
        "in_syllabus": in_syllabus,
        "traps": traps,
    }


def load_state(state_path: Path) -> tuple[dict[str, Any], bool]:
    """Load and validate persisted state without creating files or directories."""
    if not state_path.exists():
        return default_state(), False
    if state_path.is_dir():
        raise StateError(f"State path is a directory: {state_path}")
    try:
        raw_text = state_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise StateError(f"Cannot read state file {state_path}: {exc}") from exc
    try:
        doc = json.loads(raw_text, object_pairs_hook=_no_dup_object_pairs)
    except json.JSONDecodeError as exc:
        raise StateError(f"Corrupt JSON in state file {state_path}: {exc}") from exc
    if not isinstance(doc, dict):
        raise StateError(f"State file root must be a JSON object: {state_path}")

    version = _require_int(doc.get("schema_version"), "schema_version", min_val=SCHEMA_VERSION, max_val=SCHEMA_VERSION)
    _ = version
    q_count = _require_int(doc.get("q_count"), "q_count", min_val=0)
    due_streak = _require_int(doc.get("due_streak_since_new"), "due_streak_since_new", min_val=0)

    updated_at = doc.get("updated_at")
    if updated_at is not None:
        updated_at = parse_iso_date(updated_at, exc_cls=StateError)

    raw_units = doc.get("units")
    if not isinstance(raw_units, dict):
        raise StateError("'units' must be a JSON object.")

    seen_norm: dict[str, str] = {}
    units: dict[str, dict[str, Any]] = {}
    for key, val in raw_units.items():
        if not isinstance(key, str) or not key.strip():
            raise StateError(f"Invalid unit key in state file: {key!r}.")
        nk = normalize_key(key)
        if nk in seen_norm:
            raise StateError(f"Duplicate normalized unit key in state file: {key!r} and {seen_norm[nk]!r}.")
        seen_norm[nk] = key
        units[key] = _validate_unit(key, val, q_count)

    return (
        {
            "schema_version": SCHEMA_VERSION,
            "q_count": q_count,
            "due_streak_since_new": due_streak,
            "updated_at": updated_at,
            "units": units,
        },
        True,
    )


def sync_units(state: dict[str, Any], canonical_units: list[str]) -> dict[str, str]:
    """Synchronize state['units'] against canonical_units and return active norm -> ID map."""
    existing: dict[str, dict[str, Any]] = state["units"]
    by_norm: dict[str, tuple[str, dict[str, Any]]] = {
        normalize_key(key): (key, val) for key, val in existing.items()
    }
    active_map: dict[str, str] = {}
    synced: dict[str, dict[str, Any]] = {}

    for idx, cid in enumerate(canonical_units, 1):
        nk = normalize_key(cid)
        active_map[nk] = cid
        if nk in by_norm:
            _, entry = by_norm.pop(nk)
            entry["order"] = idx
            entry["in_syllabus"] = True
            entry["status"] = status_for_box(entry["box"])
            synced[cid] = entry
        else:
            synced[cid] = _new_unit_entry(idx)

    for old_key, entry in by_norm.values():
        entry["in_syllabus"] = False
        entry["status"] = status_for_box(entry["box"])
        synced[old_key] = entry

    state["units"] = synced
    return active_map


def save_state_atomic(state_path: Path, state: dict[str, Any]) -> None:
    """Persist state atomically as UTF-8 (no BOM) with LF line endings."""
    ordered_units: dict[str, dict[str, Any]] = {}
    for key, entry in sorted(
        state["units"].items(),
        key=lambda kv: (not kv[1]["in_syllabus"], kv[1]["order"], normalize_key(kv[0])),
    ):
        entry["status"] = status_for_box(entry["box"])
        ordered_units[key] = entry

    payload = {
        "schema_version": SCHEMA_VERSION,
        "q_count": state["q_count"],
        "due_streak_since_new": state["due_streak_since_new"],
        "updated_at": state["updated_at"],
        "units": ordered_units,
    }
    serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"

    state_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".mastery-tmp-", suffix=".json", dir=state_path.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(serialized)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, state_path)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def matches_prefix(unit_id: str, prefix: str) -> bool:
    """Return True when unit_id equals prefix or starts with prefix plus a boundary separator."""
    np = normalize_key(prefix)
    if not np:
        return False
    nu = normalize_key(unit_id)
    return nu == np or any(nu.startswith(np + sep) for sep in PREFIX_SEPARATORS)


def _matches_scope(unit_id: str, prefix: str | None, unit: str | None) -> bool:
    if unit is not None:
        return normalize_key(unit_id) == normalize_key(unit)
    if prefix is not None:
        return matches_prefix(unit_id, prefix)
    return True


def _validate_scope_args(prefix: str | None, unit: str | None) -> None:
    if prefix is not None and unit is not None:
        raise UsageError("Cannot supply both --prefix and --unit/--scope-unit.")


def _derived_unit(uid: str, entry: dict[str, Any], q_count: int, *, full: bool) -> dict[str, Any]:
    box = entry["box"]
    due_at_q = entry["due_at_q"]
    is_due = box is not None and q_count >= due_at_q
    is_early = box is not None and q_count < due_at_q
    overdue_by = (q_count - due_at_q) if is_due else None
    base: dict[str, Any] = {
        "id": uid,
        "order": entry["order"],
        "box": box,
        "status": status_for_box(box),
        "due_at_q": due_at_q,
        "overdue_by": overdue_by,
        "is_due": is_due,
        "is_early": is_early,
        "attempts": entry["attempts"],
        "traps": [dict(t) for t in entry["traps"]],
    }
    if full:
        base.update(
            {
                "in_syllabus": entry["in_syllabus"],
                "last_seen_q": entry["last_seen_q"],
                "last_outcome": entry["last_outcome"],
                "correct": entry["correct"],
                "incorrect": entry["incorrect"],
                "partial": entry["partial"],
                "unsure": entry["unsure"],
                "streak": entry["streak"],
            }
        )
    return base


def _active_counts(items: list[tuple[str, dict[str, Any]]], q_count: int) -> dict[str, int]:
    counts = {"total": len(items), "untested": 0, "learning": 0, "verified": 0, "due": 0, "early": 0}
    for _, entry in items:
        st_label = status_for_box(entry["box"])
        counts[st_label] += 1
        if entry["box"] is not None:
            if q_count >= entry["due_at_q"]:
                counts["due"] += 1
            else:
                counts["early"] += 1
    return counts


def _due_key(item: tuple[str, dict[str, Any]]) -> tuple[int, int, int, int]:
    _, entry = item
    wrong_total = entry["incorrect"] + entry["partial"] + entry["unsure"]
    return (entry["box"], entry["due_at_q"], -wrong_total, entry["order"])


def _early_key(item: tuple[str, dict[str, Any]]) -> tuple[int, int, int]:
    _, entry = item
    return (entry["due_at_q"], entry["box"], entry["order"])


def _priority_key(item: tuple[str, dict[str, Any]], q_count: int) -> tuple[int, int, int, int, int, str]:
    uid, entry = item
    nk = normalize_key(uid)
    if not entry["in_syllabus"]:
        return (3, entry["order"], 0, 0, 0, nk)
    if entry["box"] is None:
        return (1, entry["order"], 0, 0, 0, nk)
    if q_count >= entry["due_at_q"]:
        b, d, nw, o = _due_key(item)
        return (0, b, d, nw, o, nk)
    d, b, o = _early_key(item)
    return (2, d, b, o, 0, nk)


def apply_outcome(
    state: dict[str, Any],
    canonical_id: str,
    outcome: str,
    review_date: str,
    note: str | None = None,
) -> dict[str, Any]:
    """Apply one graded outcome to state in place and return its delta summary."""
    outcome_norm = outcome.strip().lower()
    if outcome_norm not in VALID_OUTCOMES:
        raise UsageError(f"Invalid outcome: {outcome!r} (expected one of {', '.join(VALID_OUTCOMES)}).")
    if canonical_id not in state["units"]:
        raise UsageError(f"Unknown unit ID: {canonical_id!r}.")

    entry = state["units"][canonical_id]
    q_before: int = state["q_count"]
    q_after = q_before + 1
    box_before: int | None = entry["box"]
    status_before = status_for_box(box_before)
    due_before: int | None = entry["due_at_q"]

    if box_before is None:
        classification = "new"
        state["due_streak_since_new"] = 0
        if outcome_norm == "correct":
            box_after = 1
            entry["streak"] = 1
        else:
            box_after = 0
            entry["streak"] = 0
    else:
        assert due_before is not None
        is_due = q_before >= due_before
        classification = "due" if is_due else "early"
        if is_due:
            state["due_streak_since_new"] += 1
        if outcome_norm == "correct":
            box_after = min(box_before + 1, len(BOX_GAPS) - 1) if is_due else box_before
            entry["streak"] += 1
        else:
            box_after = 0
            entry["streak"] = 0

    due_after = q_after + BOX_GAPS[box_after]
    status_after = status_for_box(box_after)

    state["q_count"] = q_after
    state["updated_at"] = review_date
    entry["box"] = box_after
    entry["status"] = status_after
    entry["due_at_q"] = due_after
    entry["last_seen_q"] = q_after
    entry["last_outcome"] = outcome_norm
    entry["attempts"] += 1
    entry[outcome_norm] += 1

    trap_added = False
    trap_updated = False
    if note is not None:
        trimmed = note.strip()
        if trimmed:
            norm_note = normalize_key(trimmed)
            for existing in entry["traps"]:
                if normalize_key(existing["note"]) == norm_note:
                    existing["q"] = q_after
                    existing["date"] = review_date
                    existing["outcome"] = outcome_norm
                    existing["note"] = trimmed
                    trap_updated = True
                    break
            if not trap_updated:
                entry["traps"].append(
                    {"q": q_after, "date": review_date, "outcome": outcome_norm, "note": trimmed}
                )
                trap_added = True

    return {
        "unit": canonical_id,
        "outcome": outcome_norm,
        "classification": classification,
        "box_before": box_before,
        "box_after": box_after,
        "status_before": status_before,
        "status_after": status_after,
        "due_at_q_before": due_before,
        "due_at_q_after": due_after,
        "trap_added": trap_added,
        "trap_updated": trap_updated,
    }


def select_next(
    state: dict[str, Any],
    initialized: bool,
    *,
    prefix: str | None = None,
    unit: str | None = None,
    due_only: bool = False,
) -> dict[str, Any]:
    """Select the highest-priority active unit in scope using 3:1 mixed ordering."""
    _validate_scope_args(prefix, unit)
    q_count: int = state["q_count"]
    due_streak: int = state["due_streak_since_new"]
    scoped = [
        (uid, entry)
        for uid, entry in state["units"].items()
        if entry["in_syllabus"] and _matches_scope(uid, prefix, unit)
    ]
    counts = _active_counts(scoped, q_count)

    if not scoped:
        return {
            "initialized": initialized,
            "q_count": q_count,
            "due_streak_since_new": due_streak,
            "counts": counts,
            "reason": "empty_scope",
            "unit": None,
        }

    due = sorted([it for it in scoped if it[1]["box"] is not None and q_count >= it[1]["due_at_q"]], key=_due_key)
    untested = sorted([it for it in scoped if it[1]["box"] is None], key=lambda it: it[1]["order"])
    early = [it for it in scoped if it[1]["box"] is not None and q_count < it[1]["due_at_q"]]

    if due_only:
        if due:
            picked, reason = due[0], "due"
        else:
            return {
                "initialized": initialized,
                "q_count": q_count,
                "due_streak_since_new": due_streak,
                "counts": counts,
                "reason": "no_due",
                "unit": None,
            }
    elif due and untested and due_streak >= NEW_INTERLEAVE_EVERY:
        picked, reason = untested[0], "new_interleave"
    elif due:
        picked, reason = due[0], "due"
    elif untested:
        picked, reason = untested[0], "new_no_due"
    else:
        picked, reason = min(early, key=_early_key), "early_fallback"

    return {
        "initialized": initialized,
        "q_count": q_count,
        "due_streak_since_new": due_streak,
        "counts": counts,
        "reason": reason,
        "unit": _derived_unit(picked[0], picked[1], q_count, full=False),
    }


def build_status(
    state: dict[str, Any],
    state_path: Path,
    initialized: bool,
    *,
    prefix: str | None = None,
    unit: str | None = None,
    include_all: bool = False,
    sort_by: str = "order",
) -> dict[str, Any]:
    """Build the status JSON payload for the requested scope."""
    _validate_scope_args(prefix, unit)
    if sort_by not in ("order", "priority"):
        raise UsageError(f"Invalid --sort value: {sort_by!r} (expected 'order' or 'priority').")

    q_count: int = state["q_count"]
    matching = [(uid, entry) for uid, entry in state["units"].items() if _matches_scope(uid, prefix, unit)]
    active = [it for it in matching if it[1]["in_syllabus"]]
    archived = [it for it in matching if not it[1]["in_syllabus"]]

    counts = _active_counts(active, q_count)
    counts["archived"] = len(archived)

    visible = active + (archived if include_all else [])
    if sort_by == "priority":
        visible.sort(key=lambda it: _priority_key(it, q_count))
    else:
        visible.sort(key=lambda it: (not it[1]["in_syllabus"], it[1]["order"], normalize_key(it[0])))

    return {
        "state_path": str(state_path),
        "initialized": initialized,
        "q_count": q_count,
        "due_streak_since_new": state["due_streak_since_new"],
        "updated_at": state["updated_at"],
        "counts": counts,
        "units": [_derived_unit(uid, entry, q_count, full=True) for uid, entry in visible],
    }


def format_status_table(payload: dict[str, Any], *, include_all: bool = False) -> str:
    """Render a compact summary line and Markdown table from a status JSON payload."""
    c = payload["counts"]
    summary = (
        f"Q: {payload['q_count']} | Due streak: {payload['due_streak_since_new']}/{NEW_INTERLEAVE_EVERY} | "
        f"Due: {c['due']} | Untested: {c['untested']} | Learning: {c['learning']} | Verified: {c['verified']}"
    )
    if include_all and c["archived"] > 0:
        summary += f" | Archived: {c['archived']}"

    lines = [
        summary,
        "",
        "| Unit | Status | Box | Due@Q | Flag | Acc | Traps |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for u in payload["units"]:
        box_s = "-" if u["box"] is None else str(u["box"])
        due_s = "-" if u["due_at_q"] is None else str(u["due_at_q"])
        if not u["in_syllabus"]:
            flag = "archived"
        elif u["is_due"]:
            flag = f"due (+{u['overdue_by']})"
        elif u["is_early"]:
            flag = "early"
        else:
            flag = "new"
        acc = f"{u['correct']}/{u['attempts']}"
        safe_id = re.sub(r"(\\*)\|", lambda m: m.group(1) * 2 + r"\|", re.sub(r"[\r\n]+", " ", u["id"]))
        lines.append(f"| {safe_id} | {u['status']} | {box_s} | {due_s} | {flag} | {acc} | {len(u['traps'])} |")
    return "\n".join(lines)


def validate_batch_items(
    raw_items: Any,
    active_map: dict[str, str],
    default_date: str,
) -> list[tuple[str | None, str, str | None, str]]:
    """Validate all record-batch items before applying any transition."""
    if not isinstance(raw_items, list):
        raise UsageError("Batch input root must be a JSON array.")

    allowed = set(VALID_OUTCOMES) | {"skip"}
    validated: list[tuple[str | None, str, str | None, str]] = []
    for idx, item in enumerate(raw_items):
        if not isinstance(item, dict):
            raise UsageError(f"Batch item {idx} must be a JSON object.")
        raw_unit = item.get("unit")
        if not isinstance(raw_unit, str) or not raw_unit.strip():
            raise UsageError(f"Batch item {idx} 'unit' must be a non-empty string.")
        raw_outcome = item.get("outcome")
        if not isinstance(raw_outcome, str) or raw_outcome.strip().lower() not in allowed:
            raise UsageError(f"Batch item {idx} has invalid 'outcome': {raw_outcome!r}.")
        if "note" in item and not isinstance(item["note"], str):
            raise UsageError(f"Batch item {idx} 'note' must be a string when present.")
        if "date" in item and not isinstance(item["date"], str):
            raise UsageError(f"Batch item {idx} 'date' must be a string when present.")

        outcome = raw_outcome.strip().lower()
        if outcome == "skip":
            validated.append((None, "skip", None, default_date))
            continue

        nk = normalize_key(raw_unit)
        if nk not in active_map:
            raise UsageError(f"Batch item {idx} references unknown or archived unit: {raw_unit!r}.")
        item_date = parse_iso_date(item["date"], exc_cls=UsageError) if "date" in item else default_date
        validated.append((active_map[nk], outcome, item.get("note"), item_date))
    return validated


def _add_common_args(sub: argparse.ArgumentParser) -> None:
    sub.add_argument("--state", required=True, help="Path to the JSON state file.")
    sub.add_argument("--units", default=None, help="Comma-separated canonical unit IDs.")
    sub.add_argument("--units-file", default=None, help="Path to unit list (.txt, .json, .md) or '-' for stdin.")
    sub.add_argument("--units-md-col", type=int, default=None, help="1-based Markdown table column index.")
    sub.add_argument("--unit-pattern", default=None, help="Regex required with --units-md-col.")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Question-count spaced-repetition unit tracker.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Summarize counts and per-unit mastery state (read-only).")
    _add_common_args(p_status)
    p_status.add_argument("--prefix", default=None, help="Boundary-safe case-insensitive unit prefix filter.")
    p_status.add_argument("--unit", default=None, help="Single unit filter.")
    p_status.add_argument("--all", action="store_true", dest="include_all", help="Include archived units.")
    p_status.add_argument("--sort", choices=("order", "priority"), default="order", dest="sort_by")
    p_status.add_argument("--format", choices=("json", "table"), default="json", dest="fmt")

    p_next = sub.add_parser("next", help="Return the highest-priority unit in scope (read-only).")
    _add_common_args(p_next)
    p_next.add_argument("--prefix", default=None, help="Boundary-safe case-insensitive unit prefix filter.")
    p_next.add_argument("--unit", default=None, help="Single unit filter.")
    p_next.add_argument("--due-only", action="store_true", help="Restrict selection to due units only.")

    p_rec = sub.add_parser("record", help="Record one graded quiz outcome and return delta plus next.")
    _add_common_args(p_rec)
    p_rec.add_argument("--unit", required=True, help="Unit ID to record.")
    p_rec.add_argument("--outcome", required=True, help="Graded outcome: correct, partial, incorrect, unsure.")
    p_rec.add_argument("--init", action="store_true", help="Allow creating the state file when absent.")
    p_rec.add_argument("--note", default=None, help="Optional concise trap/root-cause note.")
    p_rec.add_argument("--date", default=None, help="Optional YYYY-MM-DD override (defaults to today).")
    p_rec.add_argument("--prefix", default=None, help="Scope filter for embedded next.")
    p_rec.add_argument("--scope-unit", default=None, help="Single-unit scope filter for embedded next.")
    p_rec.add_argument("--due-only", action="store_true", help="Restrict embedded next to due units.")

    p_batch = sub.add_parser("record-batch", help="Record a JSON array of graded outcomes atomically.")
    _add_common_args(p_batch)
    p_batch.add_argument("--input", required=True, help="Path to JSON array file or '-' for stdin.")
    p_batch.add_argument("--init", action="store_true", help="Allow creating the state file when absent.")
    p_batch.add_argument("--date", default=None, help="Optional default YYYY-MM-DD (defaults to today).")
    p_batch.add_argument("--prefix", default=None, help="Scope filter for embedded next.")
    p_batch.add_argument("--scope-unit", default=None, help="Single-unit scope filter for embedded next.")
    p_batch.add_argument("--due-only", action="store_true", help="Restrict embedded next to due units.")

    return parser


def _configure_utf8_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8")
            except (AttributeError, OSError, ValueError):
                pass


def _safe_print(text: str, *, stream: Any = None) -> None:
    target = sys.stdout if stream is None else stream
    try:
        print(text, file=target)
    except UnicodeEncodeError:
        print(text.encode("ascii", errors="replace").decode("ascii"), file=target)


def _print_json(payload: dict[str, Any]) -> None:
    try:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    except UnicodeEncodeError:
        print(json.dumps(payload, indent=2, ensure_ascii=True))


def _ensure_initialized(state_path: Path, initialized: bool, allow_init: bool) -> None:
    if not initialized and not allow_init:
        raise StateError(f"State file does not exist: {state_path}. Pass --init after confirming the path.")


def _batch_payload(
    state_path: Path,
    initialized: bool,
    written: bool,
    skipped_count: int,
    q_before: int,
    state: dict[str, Any],
    deltas: list[dict[str, Any]],
    nxt: dict[str, Any],
) -> dict[str, Any]:
    return {
        "state_path": str(state_path),
        "initialized": initialized,
        "written": written,
        "recorded_count": len(deltas),
        "skipped_count": skipped_count,
        "q_count_before": q_before,
        "q_count_after": state["q_count"],
        "due_streak_since_new": state["due_streak_since_new"],
        "deltas": deltas,
        "next": nxt,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning 0 on success, 1 on state/runtime error, 2 on usage/input error."""
    _configure_utf8_streams()
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2

    try:
        if not args.state.strip():
            raise UsageError("--state must be a non-empty path.")
        state_path = Path(args.state)
        if args.command == "record-batch" and args.units_file == "-" and args.input == "-":
            raise UsageError("Cannot read both --units-file and --input from stdin ('-').")

        if args.command in ("status", "next"):
            _validate_scope_args(args.prefix, args.unit)
            canonical_units = load_units(args.units, args.units_file, args.units_md_col, args.unit_pattern)
            state, initialized = load_state(state_path)
            sync_units(state, canonical_units)
            if args.command == "status":
                payload = build_status(
                    state,
                    state_path,
                    initialized,
                    prefix=args.prefix,
                    unit=args.unit,
                    include_all=args.include_all,
                    sort_by=args.sort_by,
                )
                if args.fmt == "table":
                    _safe_print(format_status_table(payload, include_all=args.include_all))
                else:
                    _print_json(payload)
            else:
                _print_json(select_next(state, initialized, prefix=args.prefix, unit=args.unit, due_only=args.due_only))
            return 0

        _validate_scope_args(args.prefix, args.scope_unit)
        review_date = (
            date.today().isoformat() if args.date is None else parse_iso_date(args.date, exc_cls=UsageError)
        )
        canonical_units = load_units(args.units, args.units_file, args.units_md_col, args.unit_pattern)
        if not canonical_units:
            raise UsageError(f"Unit source is empty; cannot run '{args.command}'.")

        if args.command == "record":
            outcome_norm = args.outcome.strip().lower()
            if outcome_norm not in VALID_OUTCOMES:
                raise UsageError(f"Invalid outcome: {args.outcome!r} (expected one of {', '.join(VALID_OUTCOMES)}).")
            active_lookup = {normalize_key(cid): cid for cid in canonical_units}
            nk = normalize_key(args.unit)
            if nk not in active_lookup:
                raise UsageError(f"Unknown or archived unit ID: {args.unit!r}.")
            state, initialized = load_state(state_path)
            _ensure_initialized(state_path, initialized, args.init)
            sync_units(state, canonical_units)
            delta = apply_outcome(state, active_lookup[nk], outcome_norm, review_date, note=args.note)
            save_state_atomic(state_path, state)
            nxt = select_next(state, True, prefix=args.prefix, unit=args.scope_unit, due_only=args.due_only)
            _print_json(
                {
                    "state_path": str(state_path),
                    "initialized": True,
                    "written": True,
                    "q_count": state["q_count"],
                    "due_streak_since_new": state["due_streak_since_new"],
                    "delta": delta,
                    "next": nxt,
                }
            )
            return 0

        # record-batch: load/validate existing state before inspecting --input (corrupt state always exits 1)
        state, initialized = load_state(state_path)
        active_map = sync_units(state, canonical_units)
        if args.input == "-":
            batch_text = _read_stdin_utf8()
        else:
            try:
                batch_text = Path(args.input).read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError) as exc:
                raise UsageError(f"Cannot read --input {args.input!r}: {exc}") from exc
        try:
            raw_items = json.loads(batch_text)
        except json.JSONDecodeError as exc:
            raise UsageError(f"Invalid JSON in --input: {exc}") from exc

        validated = validate_batch_items(raw_items, active_map, review_date)
        skipped_count = sum(1 for cid, _, _, _ in validated if cid is None)
        non_skip = [item for item in validated if item[0] is not None]
        q_before = state["q_count"]

        if not non_skip:
            nxt = select_next(state, initialized, prefix=args.prefix, unit=args.scope_unit, due_only=args.due_only)
            _print_json(_batch_payload(state_path, initialized, False, skipped_count, q_before, state, [], nxt))
            return 0

        _ensure_initialized(state_path, initialized, args.init)
        deltas = [apply_outcome(state, cid, outcome, item_date, note=note) for cid, outcome, note, item_date in non_skip if cid is not None]
        save_state_atomic(state_path, state)
        nxt = select_next(state, True, prefix=args.prefix, unit=args.scope_unit, due_only=args.due_only)
        _print_json(_batch_payload(state_path, True, True, skipped_count, q_before, state, deltas, nxt))
        return 0
    except UsageError as exc:
        _safe_print(f"Error: {exc}", stream=sys.stderr)
        return 2
    except (StateError, OSError) as exc:
        _safe_print(f"Error: {exc}", stream=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
