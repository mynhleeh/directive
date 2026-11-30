"""CPU scheduling simulator supporting FCFS, SJF, SRTF, Round Robin, and Priority modes."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any


@dataclass
class _ProcState:
    idx: int
    proc_id: str
    arrival: int
    burst: int
    remaining: int
    priority: int | float | None = None
    finish_time: int | None = None


def _require_strict_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def _append_segment(timeline: list[dict[str, Any]], proc_id: str, start: int, end: int) -> None:
    if end <= start:
        return
    if timeline and timeline[-1]["id"] == proc_id and timeline[-1]["end"] == start:
        timeline[-1]["end"] = end
    else:
        timeline.append({"id": proc_id, "start": start, "end": end})


def _prio_rank(proc: _ProcState, priority_order: str | None) -> float:
    assert proc.priority is not None
    return float(proc.priority) if priority_order == "low_wins" else -float(proc.priority)


def _validate_cpu_inputs(
    processes: Any,
    algo: str,
    quantum: int | None,
    priority_order: str | None,
    rr_tie: str,
) -> tuple[str, list[_ProcState]]:
    if not isinstance(processes, list) or not processes:
        raise ValueError("processes must be a non-empty list")
    if not isinstance(algo, str):
        raise ValueError("algo must be a string")

    algo_norm = algo.strip().lower()
    if algo_norm not in {"fcfs", "sjf", "srtf", "rr", "priority_np", "priority_p"}:
        raise ValueError(f"Unsupported CPU algorithm: {algo}")

    if algo_norm in {"priority_np", "priority_p"} and priority_order not in {"low_wins", "high_wins"}:
        raise ValueError("priority_order must be explicitly set to 'low_wins' or 'high_wins'")

    if algo_norm == "rr":
        if isinstance(quantum, bool) or not isinstance(quantum, int) or quantum <= 0:
            raise ValueError("quantum must be a positive integer for Round Robin")
        if rr_tie not in {"arrival_first", "requeue_first"}:
            raise ValueError("rr_tie must be 'arrival_first' or 'requeue_first'")

    states: list[_ProcState] = []
    for idx, item in enumerate(processes):
        if not isinstance(item, dict):
            raise ValueError(f"Process entry at index {idx} must be a dictionary")
        raw_id = item.get("id")
        if (
            raw_id is None
            or isinstance(raw_id, bool)
            or not isinstance(raw_id, (str, int))
            or not str(raw_id).strip()
        ):
            raise ValueError(f"Process entry at index {idx} has invalid or missing 'id'")
        if "burst" not in item:
            raise ValueError(f"Process {item['id']} is missing 'burst'")

        arrival = _require_strict_int(item.get("arrival", 0), "arrival")
        burst = _require_strict_int(item["burst"], "burst")
        if arrival < 0 or burst <= 0:
            raise ValueError(f"Invalid arrival/burst for process {item['id']}")

        prio = item.get("priority")
        if algo_norm in {"priority_np", "priority_p"}:
            if prio is None or isinstance(prio, bool) or not isinstance(prio, (int, float)):
                raise ValueError(f"Missing numeric priority for process {item['id']}")

        states.append(
            _ProcState(
                idx=idx,
                proc_id=str(item["id"]),
                arrival=arrival,
                burst=burst,
                remaining=burst,
                priority=prio,
            )
        )
    return algo_norm, states


def _run_non_preemptive(
    states: list[_ProcState],
    algo_norm: str,
    priority_order: str | None,
) -> list[dict[str, Any]]:
    timeline: list[dict[str, Any]] = []
    t = 0
    while any(s.remaining > 0 for s in states):
        ready = [s for s in states if s.remaining > 0 and s.arrival <= t]
        if not ready:
            t = min(s.arrival for s in states if s.remaining > 0)
            ready = [s for s in states if s.remaining > 0 and s.arrival <= t]

        if algo_norm == "fcfs":
            chosen = min(ready, key=lambda s: (s.arrival, s.idx))
        elif algo_norm == "sjf":
            chosen = min(ready, key=lambda s: (s.burst, s.arrival, s.idx))
        else:
            chosen = min(ready, key=lambda s: (_prio_rank(s, priority_order), s.arrival, s.idx))

        end = t + chosen.burst
        _append_segment(timeline, chosen.proc_id, t, end)
        chosen.finish_time = end
        chosen.remaining = 0
        t = end
    return timeline


def _run_preemptive(
    states: list[_ProcState],
    algo_norm: str,
    priority_order: str | None,
) -> list[dict[str, Any]]:
    timeline: list[dict[str, Any]] = []
    t = 0
    while any(s.remaining > 0 for s in states):
        ready = [s for s in states if s.remaining > 0 and s.arrival <= t]
        if not ready:
            t = min(s.arrival for s in states if s.remaining > 0)
            ready = [s for s in states if s.remaining > 0 and s.arrival <= t]

        if algo_norm == "srtf":
            chosen = min(ready, key=lambda s: (s.remaining, s.arrival, s.idx))
        else:
            chosen = min(ready, key=lambda s: (_prio_rank(s, priority_order), s.arrival, s.idx))

        future_arrivals = [s.arrival for s in states if s.remaining > 0 and s.arrival > t]
        next_arr = min(future_arrivals) if future_arrivals else None
        dt = chosen.remaining if next_arr is None else min(chosen.remaining, next_arr - t)
        _append_segment(timeline, chosen.proc_id, t, t + dt)
        chosen.remaining -= dt
        t += dt
        if chosen.remaining == 0:
            chosen.finish_time = t
    return timeline


def _run_round_robin(states: list[_ProcState], quantum: int, rr_tie: str) -> list[dict[str, Any]]:
    timeline: list[dict[str, Any]] = []
    pending = sorted(states, key=lambda s: (s.arrival, s.idx))
    p_idx = 0
    ready_q: deque[_ProcState] = deque()
    t = 0

    while p_idx < len(pending) and pending[p_idx].arrival <= t:
        ready_q.append(pending[p_idx])
        p_idx += 1

    while ready_q or p_idx < len(pending):
        if not ready_q:
            t = pending[p_idx].arrival
            while p_idx < len(pending) and pending[p_idx].arrival <= t:
                ready_q.append(pending[p_idx])
                p_idx += 1

        chosen = ready_q.popleft()
        dt = min(chosen.remaining, quantum)
        end = t + dt
        _append_segment(timeline, chosen.proc_id, t, end)
        chosen.remaining -= dt

        while p_idx < len(pending) and pending[p_idx].arrival < end:
            ready_q.append(pending[p_idx])
            p_idx += 1

        at_end: list[_ProcState] = []
        while p_idx < len(pending) and pending[p_idx].arrival == end:
            at_end.append(pending[p_idx])
            p_idx += 1

        if rr_tie == "arrival_first":
            ready_q.extend(at_end)
            if chosen.remaining > 0:
                ready_q.append(chosen)
        else:
            if chosen.remaining > 0:
                ready_q.append(chosen)
            ready_q.extend(at_end)

        if chosen.remaining == 0:
            chosen.finish_time = end
        t = end
    return timeline


def _summarize_cpu_metrics(algo_norm: str, timeline: list[dict[str, Any]], states: list[_ProcState]) -> dict[str, Any]:
    proc_results: list[dict[str, Any]] = []
    for s in states:
        assert s.finish_time is not None
        turnaround = s.finish_time - s.arrival
        waiting = turnaround - s.burst
        proc_results.append(
            {
                "id": s.proc_id,
                "arrival": s.arrival,
                "burst": s.burst,
                "finish_time": s.finish_time,
                "turnaround_time": turnaround,
                "waiting_time": waiting,
            }
        )
    n = len(proc_results)
    return {
        "algo": algo_norm,
        "timeline": timeline,
        "processes": proc_results,
        "avg_waiting_time": sum(p["waiting_time"] for p in proc_results) / n,
        "avg_turnaround_time": sum(p["turnaround_time"] for p in proc_results) / n,
    }


def solve_cpu(
    processes: list[dict[str, Any]],
    algo: str,
    quantum: int | None = None,
    priority_order: str | None = None,
    rr_tie: str = "arrival_first",
) -> dict[str, Any]:
    """Simulate CPU scheduling and return Gantt timeline plus waiting/turnaround metrics."""
    algo_norm, states = _validate_cpu_inputs(processes, algo, quantum, priority_order, rr_tie)
    if algo_norm in {"fcfs", "sjf", "priority_np"}:
        timeline = _run_non_preemptive(states, algo_norm, priority_order)
    elif algo_norm in {"srtf", "priority_p"}:
        timeline = _run_preemptive(states, algo_norm, priority_order)
    else:
        assert quantum is not None
        timeline = _run_round_robin(states, quantum, rr_tie)
    return _summarize_cpu_metrics(algo_norm, timeline, states)
