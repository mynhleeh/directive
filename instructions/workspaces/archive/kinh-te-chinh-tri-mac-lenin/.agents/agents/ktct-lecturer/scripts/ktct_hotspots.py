from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

import ktct_mcq_bank
import ktct_syllabus
from ktct_error_bank import query_error_bank

_ORDERS = ("priority", "sequential")


def _positive_opt(value: int | None, name: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _resolve_args(
    order: str, chapter: int | None, part: int | None, sample: int | None, seed: int | None
) -> tuple[int | None, int | None, int | None, int | None]:
    if order not in _ORDERS:
        raise ValueError(f"Unsupported order '{order}'. Expected one of: {', '.join(_ORDERS)}")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise ValueError("seed must be an integer")
    return _positive_opt(chapter, "chapter"), _positive_opt(part, "part"), _positive_opt(sample, "sample"), seed


def _scope_units(units: list[dict[str, Any]], chapter: int | None, part: int | None) -> list[dict[str, Any]]:
    if chapter is not None and not any(u["chapter"] == chapter for u in units):
        raise ValueError(f"Chapter {chapter} has no syllabus units")
    if part is not None and not any(u["part"] == part for u in units):
        raise ValueError(f"Part {part} has no syllabus units")
    scoped = [
        u
        for u in units
        if (chapter is None or u["chapter"] == chapter) and (part is None or u["part"] == part)
    ]
    if not scoped:
        raise ValueError("No syllabus units match the requested scope")
    return scoped


def _load_queue(root_path: Path) -> tuple[bool, list[dict[str, Any]]]:
    # Read-only: a missing review-queue.json is normal and MUST never be created here.
    path = root_path / "knowledge-logs" / "review-queue.json"
    if not path.is_file():
        return False, []
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    items = data.get("items") if isinstance(data, dict) else None
    return True, [item for item in (items or []) if isinstance(item, dict)]


def _gather_signals(root_path: Path, all_units: list[dict[str, Any]]) -> dict[str, Any]:
    unit_keys = {(unit["chapter"], unit["unit_id"]) for unit in all_units}
    exact, extended, totals = _index_errors(query_error_bank(root_path).get("items") or [], unit_keys)
    questions = ktct_mcq_bank.query_mcq_bank(root_path, include_unmapped=True).get("questions") or []
    chapter_mcq, unit_hits = _index_bank(questions, all_units)
    queue_present, queue_items = _load_queue(root_path)
    return {
        "exact": exact,
        "extended": extended,
        "totals": totals,
        "chapter_mcq": chapter_mcq,
        "unit_hits": unit_hits,
        "queue_present": queue_present,
        "queue_items": queue_items,
    }


def _index_errors(
    rows: list[dict[str, Any]], unit_keys: set[tuple[int, str]]
) -> tuple[dict[tuple[int, str], int], dict[int, int], dict[int, int]]:
    exact: dict[tuple[int, str], int] = {}
    extended: dict[int, int] = {}
    totals: dict[int, int] = {}
    for row in rows:
        chapter = row.get("chapter")
        if not isinstance(chapter, int):
            continue
        totals[chapter] = totals.get(chapter, 0) + 1
        known = [uid for uid in row.get("unit_ids") or [] if (chapter, uid) in unit_keys]
        if not known:
            extended[chapter] = extended.get(chapter, 0) + 1
            continue
        for uid in known:
            exact[(chapter, uid)] = exact.get((chapter, uid), 0) + 1
    return exact, extended, totals


def _index_bank(
    questions: list[dict[str, Any]], units: list[dict[str, Any]]
) -> tuple[dict[int, int], dict[tuple[int, str], int]]:
    chapter_counts: dict[int, int] = {}
    hits: dict[tuple[int, str], int] = {}
    for question in questions:
        chapter = question.get("chapter")
        if isinstance(chapter, int):
            chapter_counts[chapter] = chapter_counts.get(chapter, 0) + 1
        haystack = ktct_mcq_bank.question_search_text(question)
        for unit in units:
            if chapter is not None and unit["chapter"] != chapter:
                continue
            key = (unit["chapter"], unit["unit_id"])
            if any(keyword in haystack for keyword in unit["keywords"]):
                hits[key] = hits.get(key, 0) + 1
    return chapter_counts, hits


def _queue_signals(
    items: list[dict[str, Any]], chapter: int, unit_id: str, session: str | None
) -> dict[str, Any]:
    matching = [
        item
        for item in items
        if not item.get("graduated") and item.get("chapter") == chapter and unit_id in (item.get("unit_ids") or [])
    ]
    boxes = [int(item.get("box") or 1) for item in matching]
    token = (session or "").strip()
    in_session = any(
        token and (token in (item.get("sessions_passed") or []) or token == (item.get("last_session") or ""))
        for item in matching
    )
    return {
        "unresolved_queue_count": len(matching),
        "min_box": min(boxes) if boxes else None,
        "wrong_count": max((int(item.get("wrong_count") or 0) for item in matching), default=0),
        "box_bonus": sum(4 - box for box in boxes),
        "already_in_session": bool(in_session),
    }


def _unit_row(
    unit: dict[str, Any],
    *,
    error_count: int,
    signals: dict[str, Any],
    chapter_mcq_count: int,
    unit_mcq_hits: int,
) -> dict[str, Any]:
    priority = (
        signals["box_bonus"]
        + 3 * error_count
        + round(chapter_mcq_count / 100.0, 2)
        + round(min(unit_mcq_hits, 20) * 0.1, 2)
    )
    return {
        "chapter": unit["chapter"],
        "part": unit["part"],
        "unit_num": unit["unit_num"],
        "unit_id": unit["unit_id"],
        "title": unit["title"],
        "error_count": error_count,
        "unresolved_queue_count": signals["unresolved_queue_count"],
        "min_box": signals["min_box"],
        "wrong_count": signals["wrong_count"],
        "box_bonus": signals["box_bonus"],
        "already_in_session": signals["already_in_session"],
        "chapter_mcq_count": chapter_mcq_count,
        "unit_mcq_hits": unit_mcq_hits,
        "priority_score": round(priority, 2),
        "weight": round(1.0 + priority, 2),
    }


def _priority_key(unit: dict[str, Any]) -> tuple[Any, ...]:
    return (
        1 if unit["already_in_session"] else 0,
        unit["min_box"] if unit["min_box"] is not None else 4,
        -unit["wrong_count"],
        -unit["weight"],
        unit["chapter"],
        unit["part"],
        unit["unit_num"],
    )


def _natural_key(unit: dict[str, Any]) -> tuple[int, int, int]:
    return unit["chapter"], unit["part"], unit["unit_num"]


def _weighted_sample(rows: list[dict[str, Any]], n: int, seed: int | None) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    keyed = [(rng.random() ** (1.0 / max(row["weight"], 0.01)), index, row) for index, row in enumerate(rows)]
    keyed.sort(key=lambda item: (-item[0], item[1]))
    return [row for _, _, row in keyed[:n]]


def _allocate(chapters: list[int], weights: dict[int, float], n: int) -> dict[int, int]:
    quotas = {chapter: 0 for chapter in chapters}
    if n <= 0 or not chapters:
        return quotas
    remaining = n
    if n >= len(chapters):
        quotas = {chapter: 1 for chapter in chapters}
        remaining = n - len(chapters)
    total = sum(weights[chapter] for chapter in chapters) or float(len(chapters))
    raw = {chapter: remaining * weights[chapter] / total for chapter in chapters}
    for chapter in chapters:
        quotas[chapter] += int(raw[chapter])
    leftovers = n - sum(quotas.values())
    order = sorted(chapters, key=lambda chapter: (-(raw[chapter] - int(raw[chapter])), chapter))
    for index in range(max(0, leftovers)):
        quotas[order[index % len(order)]] += 1
    return quotas


def _stratified_sample(rows: list[dict[str, Any]], n: int, seed: int | None) -> list[dict[str, Any]]:
    by_chapter: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        by_chapter.setdefault(row["chapter"], []).append(row)
    chapters = sorted(by_chapter)
    weights = {chapter: float(sum(row["weight"] for row in by_chapter[chapter])) for chapter in chapters}
    remaining = min(n, len(rows))
    quotas = dict.fromkeys(chapters, 0)
    while remaining:
        available = [ch for ch in chapters if quotas[ch] < len(by_chapter[ch])]
        allocation = _allocate(available, weights, remaining)
        for ch in available:
            take = min(allocation[ch], len(by_chapter[ch]) - quotas[ch])
            quotas[ch] += take
            remaining -= take
    picked: list[dict[str, Any]] = []
    for chapter in chapters:
        picked.extend(_weighted_sample(by_chapter[chapter], quotas[chapter], seed))
    return picked


def _select(
    rows: list[dict[str, Any]], *, order: str, sample: int | None, stratified: bool, seed: int | None
) -> list[dict[str, Any]]:
    sorter = _priority_key if order == "priority" else _natural_key
    if sample is None or order == "sequential":
        return sorted(rows, key=sorter)[:sample]
    picked = _stratified_sample(rows, sample, seed) if stratified else _weighted_sample(rows, sample, seed)
    return sorted(picked, key=sorter)


def _chapter_summaries(
    all_units: list[dict[str, Any]],
    extended: dict[int, int],
    totals: dict[int, int],
    chapter_mcq: dict[int, int],
) -> dict[str, dict[str, int]]:
    return {
        str(chapter): {
            "errors": totals.get(chapter, 0) - extended.get(chapter, 0),
            "part_extended_errors": extended.get(chapter, 0),
            "mcq_count": chapter_mcq.get(chapter, 0),
        }
        for chapter in sorted({unit["chapter"] for unit in all_units})
    }


def _build_rows(
    scoped: list[dict[str, Any]], signals: dict[str, Any], session: str | None
) -> list[dict[str, Any]]:
    return [
        _unit_row(
            unit,
            error_count=signals["exact"].get((unit["chapter"], unit["unit_id"]), 0),
            signals=_queue_signals(signals["queue_items"], unit["chapter"], unit["unit_id"], session),
            chapter_mcq_count=signals["chapter_mcq"].get(unit["chapter"], 0),
            unit_mcq_hits=signals["unit_hits"].get((unit["chapter"], unit["unit_id"]), 0),
        )
        for unit in scoped
    ]


def _scope_block(chapter: int | None, part: int | None, selected: int, in_scope: int) -> dict[str, Any]:
    return {"chapter": chapter, "part": part, "unit_count": selected, "in_scope": in_scope}


def compute_hotspots(
    root: str | Path,
    *,
    chapter: int | None = None,
    part: int | None = None,
    order: str = "priority",
    sample: int | None = None,
    stratified: bool = False,
    session: str | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Rank syllabus units by a transparent continuous weight from logged errors, opt-in queue state, and bank inventory."""
    root_path = Path(root)
    if not root_path.is_dir():
        raise FileNotFoundError(f"Course root directory not found: {root_path}")
    chapter_val, part_val, sample_val, seed_val = _resolve_args(order, chapter, part, sample, seed)

    all_units = ktct_syllabus.load_units(root_path)
    scoped = _scope_units(all_units, chapter_val, part_val)
    signals = _gather_signals(root_path, all_units)
    rows = _build_rows(scoped, signals, session)
    selected = _select(rows, order=order, sample=sample_val, stratified=stratified, seed=seed_val)

    return {
        "root": str(root_path),
        "scope": _scope_block(chapter_val, part_val, len(selected), len(rows)),
        "order": order,
        "sample": sample_val,
        "stratified": bool(stratified),
        "seed": seed_val,
        "session": session,
        "queue_present": signals["queue_present"],
        "total_errors": sum(signals["totals"].values()),
        "chapter_summaries": _chapter_summaries(
            all_units, signals["extended"], signals["totals"], signals["chapter_mcq"]
        ),
        "units": selected,
    }


def render_markdown(result: dict[str, Any]) -> str:
    lines = [
        "| Unit | Ch | Part | Errors | Queue | Box bonus | In session | Bank hits | Weight |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in result["units"]:
        lines.append(
            f"| `{row['unit_id']}` {row['title']} | {row['chapter']} | {row['part']} | {row['error_count']} "
            f"| {row['unresolved_queue_count']} | {row['box_bonus']} | {row['already_in_session']} "
            f"| {row['unit_mcq_hits']} | {row['weight']} |"
        )
    lines.append("")
    lines.append(
        f"Total logged errors: {result['total_errors']} | queue present: {result['queue_present']} "
        f"| order: {result['order']} | weight = 1.0 + priority_score (bank inventory is not exam probability)"
    )
    return "\n".join(lines) + "\n"
