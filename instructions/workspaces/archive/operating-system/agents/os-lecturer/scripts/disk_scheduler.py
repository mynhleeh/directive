"""Disk arm scheduling algorithms (FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK)."""

from __future__ import annotations

from typing import Any

_VALID_ALGOS = {"fcfs", "sstf", "scan", "cscan", "look", "clook"}
_DIRECTIONAL_ALGOS = {"scan", "cscan", "look", "clook"}


def _require_strict_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def _validate_disk_inputs(
    head: Any,
    requests: Any,
    algo: Any,
    cylinders: Any,
    direction: Any,
    visit_boundary: Any,
) -> tuple[int, list[int], str, int, str | None]:
    cyl_count = _require_strict_int(cylinders, "cylinders")
    if cyl_count <= 0:
        raise ValueError("cylinders must be a positive integer")

    head_pos = _require_strict_int(head, "head")
    if head_pos < 0 or head_pos >= cyl_count:
        raise ValueError(f"head {head_pos} out of range 0..{cyl_count - 1}")

    if not isinstance(requests, list) or not requests:
        raise ValueError("requests must be a non-empty list of integers")
    req_list: list[int] = []
    for idx, req in enumerate(requests):
        cyl = _require_strict_int(req, f"requests[{idx}]")
        if cyl < 0 or cyl >= cyl_count:
            raise ValueError(f"request cylinder {cyl} out of range 0..{cyl_count - 1}")
        req_list.append(cyl)

    if not isinstance(algo, str):
        raise ValueError("algo must be a string")
    algo_norm = algo.strip().lower()
    if algo_norm not in _VALID_ALGOS:
        raise ValueError(f"Unsupported disk algorithm: {algo}")

    if not isinstance(visit_boundary, bool):
        raise ValueError("visit_boundary must be a boolean")

    if algo_norm in _DIRECTIONAL_ALGOS:
        if not isinstance(direction, str) or direction not in {"up", "down"}:
            raise ValueError("direction must be explicitly set to 'up' or 'down'")
        dir_norm: str | None = direction
    else:
        dir_norm = direction if isinstance(direction, str) else None

    return head_pos, req_list, algo_norm, cyl_count, dir_norm


def _plan_sstf(head: int, requests: list[int]) -> list[tuple[int, bool]]:
    remaining = list(requests)
    curr = head
    waypoints: list[tuple[int, bool]] = []
    while remaining:
        best_idx = min(range(len(remaining)), key=lambda i: (abs(remaining[i] - curr), i))
        nxt = remaining.pop(best_idx)
        waypoints.append((nxt, False))
        curr = nxt
    return waypoints


def _plan_directional_waypoints(
    head: int,
    requests: list[int],
    algo: str,
    cylinders: int,
    direction: str,
    visit_boundary: bool,
) -> list[tuple[int, bool]]:
    equal = [r for r in requests if r == head]
    lower = sorted(r for r in requests if r < head)
    higher = sorted(r for r in requests if r > head)

    if direction == "down":
        ahead = equal + list(reversed(lower))
        behind = higher
        edge_first, edge_wrap = 0, cylinders - 1
    else:
        ahead = equal + higher
        behind = list(reversed(lower))
        edge_first, edge_wrap = cylinders - 1, 0

    waypoints: list[tuple[int, bool]] = [(cyl, False) for cyl in ahead]
    if not behind:
        return waypoints

    need_edge = ahead[-1] != edge_first if ahead else head != edge_first
    if algo == "scan":
        if visit_boundary and need_edge:
            waypoints.append((edge_first, False))
        waypoints.extend((cyl, False) for cyl in behind)
    elif algo == "look":
        waypoints.extend((cyl, False) for cyl in behind)
    elif algo == "cscan":
        wrap_seq = list(reversed(behind))
        if visit_boundary:
            if need_edge:
                waypoints.append((edge_first, False))
            waypoints.append((edge_wrap, True))
            tail = wrap_seq[1:] if wrap_seq[0] == edge_wrap else wrap_seq
            waypoints.extend((cyl, False) for cyl in tail)
        else:
            waypoints.append((wrap_seq[0], True))
            waypoints.extend((cyl, False) for cyl in wrap_seq[1:])
    else:  # clook
        wrap_seq = list(reversed(behind))
        waypoints.append((wrap_seq[0], True))
        waypoints.extend((cyl, False) for cyl in wrap_seq[1:])

    return waypoints


def _compute_seek_metrics(
    head: int, waypoints: list[tuple[int, bool]]
) -> tuple[list[int], int, int, list[dict[str, Any]]]:
    path = [head]
    moves: list[dict[str, Any]] = []
    service_dist = 0
    wrap_dist = 0
    curr = head

    for nxt, is_wrap in waypoints:
        dist = abs(nxt - curr)
        if is_wrap:
            wrap_dist += dist
        else:
            service_dist += dist
        moves.append({"from": curr, "to": nxt, "distance": dist, "wrap": is_wrap})
        path.append(nxt)
        curr = nxt

    return path, service_dist, wrap_dist, moves


def solve_disk(
    head: int,
    requests: list[int],
    algo: str,
    cylinders: int = 200,
    direction: str | None = None,
    visit_boundary: bool = True,
) -> dict[str, Any]:
    """Simulate disk arm scheduling and return path plus service and wrap seek distances."""
    head_pos, req_list, algo_norm, cyl_count, dir_norm = _validate_disk_inputs(
        head, requests, algo, cylinders, direction, visit_boundary
    )

    if algo_norm == "fcfs":
        waypoints = [(r, False) for r in req_list]
    elif algo_norm == "sstf":
        waypoints = _plan_sstf(head_pos, req_list)
    else:
        assert dir_norm is not None
        waypoints = _plan_directional_waypoints(
            head_pos, req_list, algo_norm, cyl_count, dir_norm, visit_boundary
        )

    path, service_dist, wrap_dist, moves = _compute_seek_metrics(head_pos, waypoints)
    return {
        "algo": algo_norm,
        "path": path,
        "service_seek_distance": service_dist,
        "wrap_jump_distance": wrap_dist,
        "total_seek_distance": service_dist + wrap_dist,
        "moves": moves,
    }
