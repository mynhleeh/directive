"""Page replacement simulator supporting OPT, FIFO, LRU, Clock, and Enhanced Clock (U, M)."""

from __future__ import annotations

from collections import deque
from typing import Any


def _require_strict_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def _select_victim_opt(
    slots: list[int | None],
    future: list[int],
    loaded_at: list[int],
) -> int:
    def _opt_key(slot_idx: int) -> tuple[float, int]:
        pg = slots[slot_idx]
        assert pg is not None
        next_pos = float(future.index(pg)) if pg in future else float("inf")
        return (next_pos, -loaded_at[slot_idx])

    return max(range(len(slots)), key=_opt_key)


def _select_victim_clock(use_bits: list[int], hand: int) -> tuple[int, int]:
    frames = len(use_bits)
    while use_bits[hand] == 1:
        use_bits[hand] = 0
        hand = (hand + 1) % frames
    pos = hand
    return pos, (pos + 1) % frames


def _select_victim_eclock(
    use_bits: list[int],
    mod_bits: list[int],
    hand: int,
) -> tuple[int, int]:
    frames = len(use_bits)
    for _ in range(2):
        for offset in range(frames):
            cand = (hand + offset) % frames
            if use_bits[cand] == 0 and mod_bits[cand] == 0:
                return cand, (cand + 1) % frames
        for offset in range(frames):
            cand = (hand + offset) % frames
            if use_bits[cand] == 0 and mod_bits[cand] == 1:
                return cand, (cand + 1) % frames
            use_bits[cand] = 0
    raise RuntimeError("Enhanced Clock failed to select victim frame")


def _record_page_step(
    step_idx: int,
    page: int,
    slots: list[int | None],
    use_bits: list[int],
    mod_bits: list[int],
    hand: int,
    *,
    fault: bool,
    cold_miss: bool,
    replaced: int | None,
) -> dict[str, Any]:
    return {
        "step": step_idx,
        "ref": page,
        "frames": list(slots),
        "use_bits": list(use_bits),
        "mod_bits": list(mod_bits),
        "clock_hand": hand,
        "fault": fault,
        "cold_miss": cold_miss,
        "replaced": replaced,
    }


def solve_page(
    refs: list[int],
    frames: int,
    algo: str,
    dirty_steps: list[int] | None = None,
) -> dict[str, Any]:
    """Simulate page replacement (opt, fifo, lru, clock, eclock) and return step trace."""
    if not isinstance(refs, list) or not refs:
        raise ValueError("refs must be a non-empty list")
    strict_frames = _require_strict_int(frames, "frames")
    if strict_frames <= 0:
        raise ValueError("frames must be a positive integer")
    strict_refs = [_require_strict_int(r, "reference page") for r in refs]

    if not isinstance(algo, str):
        raise ValueError("algo must be a string")
    algo_norm = algo.strip().lower()
    if algo_norm not in {"opt", "fifo", "lru", "clock", "eclock"}:
        raise ValueError(f"Unsupported page replacement algorithm: {algo}")

    dirty_set: set[int] = set()
    if dirty_steps is not None:
        if not isinstance(dirty_steps, list):
            raise ValueError("dirty_steps must be a list of step indices")
        for step in dirty_steps:
            step_val = _require_strict_int(step, "dirty step")
            if step_val < 0:
                raise ValueError("dirty_steps entries must be non-negative")
            dirty_set.add(step_val)
    slots: list[int | None] = [None] * strict_frames
    use_bits = [0] * strict_frames
    mod_bits = [0] * strict_frames
    loaded_at = [0] * strict_frames
    fifo_queue: deque[int] = deque()
    last_used: dict[int, int] = {}
    hand = 0

    total_faults = 0
    replacement_faults = 0
    hits = 0
    steps: list[dict[str, Any]] = []

    for step_idx, page in enumerate(strict_refs):
        is_dirty = step_idx in dirty_set

        if page in slots:
            pos = slots.index(page)
            use_bits[pos] = 1
            if is_dirty:
                mod_bits[pos] = 1
            last_used[page] = step_idx
            hits += 1
            steps.append(
                _record_page_step(
                    step_idx, page, slots, use_bits, mod_bits, hand,
                    fault=False, cold_miss=False, replaced=None,
                )
            )
            continue

        total_faults += 1
        if None in slots:
            pos = slots.index(None)
            slots[pos] = page
            use_bits[pos] = 1
            mod_bits[pos] = 1 if is_dirty else 0
            loaded_at[pos] = step_idx
            fifo_queue.append(pos)
            last_used[page] = step_idx
            hand = (pos + 1) % strict_frames
            steps.append(
                _record_page_step(
                    step_idx, page, slots, use_bits, mod_bits, hand,
                    fault=True, cold_miss=True, replaced=None,
                )
            )
            continue

        replacement_faults += 1
        if algo_norm == "fifo":
            pos = fifo_queue.popleft()
            fifo_queue.append(pos)
        elif algo_norm == "lru":
            pos = min(range(strict_frames), key=lambda idx: last_used[slots[idx]])  # type: ignore[index]
        elif algo_norm == "opt":
            pos = _select_victim_opt(slots, strict_refs[step_idx + 1 :], loaded_at)
        elif algo_norm == "clock":
            pos, hand = _select_victim_clock(use_bits, hand)
        else:
            pos, hand = _select_victim_eclock(use_bits, mod_bits, hand)

        evicted = slots[pos]
        slots[pos] = page
        use_bits[pos] = 1
        mod_bits[pos] = 1 if is_dirty else 0
        loaded_at[pos] = step_idx
        last_used[page] = step_idx
        steps.append(
            _record_page_step(
                step_idx, page, slots, use_bits, mod_bits, hand,
                fault=True, cold_miss=False, replaced=evicted,
            )
        )

    return {
        "algo": algo_norm,
        "frames": strict_frames,
        "total_faults": total_faults,
        "replacement_faults": replacement_faults,
        "hits": hits,
        "steps": steps,
    }
