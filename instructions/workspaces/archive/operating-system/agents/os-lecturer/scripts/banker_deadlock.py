"""Banker's algorithm for deadlock avoidance safety checks and request simulation."""

from __future__ import annotations

from typing import Any


def _require_strict_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def _validate_vector(vec: Any, field: str, expected_len: int | None = None) -> list[int]:
    if not isinstance(vec, list) or not vec:
        raise ValueError(f"{field} must be a non-empty list of integers")
    if expected_len is not None and len(vec) != expected_len:
        raise ValueError(f"{field} must match resource count {expected_len}")
    result: list[int] = []
    for idx, val in enumerate(vec):
        num = _require_strict_int(val, f"{field}[{idx}]")
        if num < 0:
            raise ValueError(f"{field} entries must be non-negative")
        result.append(num)
    return result


def _validate_matrix(matrix: Any, field: str, expected_cols: int) -> list[list[int]]:
    if not isinstance(matrix, list) or not matrix:
        raise ValueError(f"{field} must be a non-empty 2D matrix")
    rows: list[list[int]] = []
    for i, row in enumerate(matrix):
        if not isinstance(row, list) or len(row) != expected_cols:
            raise ValueError(
                f"All {field} matrix rows and available vector must match resource count"
            )
        rows.append(_validate_vector(row, f"{field}[{i}]", expected_cols))
    return rows


def _compute_need(alloc: list[list[int]], max_need: list[list[int]]) -> list[list[int]]:
    need: list[list[int]] = []
    for i, (alloc_row, max_row) in enumerate(zip(alloc, max_need)):
        row_need: list[int] = []
        for j, (a_val, m_val) in enumerate(zip(alloc_row, max_row)):
            if a_val > m_val:
                raise ValueError(f"Invalid alloc/max_need at process {i}, resource {j}")
            row_need.append(m_val - a_val)
        need.append(row_need)
    return need


def _validate_request(request: Any, n_procs: int, m_res: int) -> tuple[int, list[int]]:
    if not isinstance(request, (tuple, list)) or len(request) != 2:
        raise ValueError("request must be a (pid, vector) pair")
    raw_pid, raw_vec = request
    pid = _require_strict_int(raw_pid, "request pid")
    if pid < 0 or pid >= n_procs:
        raise ValueError(f"request pid {pid} out of range 0..{n_procs - 1}")
    req_vec = _validate_vector(raw_vec, "request vector", m_res)
    return pid, req_vec


def _safety_check(
    available: list[int],
    alloc: list[list[int]],
    need: list[list[int]],
) -> tuple[bool, list[str], list[dict[str, Any]]]:
    n = len(alloc)
    m = len(available)
    work = list(available)
    finished = [False] * n
    sequence: list[str] = []
    trace: list[dict[str, Any]] = []

    while len(sequence) < n:
        progressed = False
        for i in range(n):
            if not finished[i] and all(need[i][j] <= work[j] for j in range(m)):
                work_before = list(work)
                work = [work[j] + alloc[i][j] for j in range(m)]
                finished[i] = True
                pid = f"P{i + 1}"
                sequence.append(pid)
                trace.append(
                    {
                        "process": pid,
                        "need": list(need[i]),
                        "work_before": work_before,
                        "work_after": list(work),
                    }
                )
                progressed = True
                break
        if not progressed:
            break

    return all(finished), sequence, trace


def solve_banker(
    available: list[int],
    alloc: list[list[int]],
    max_need: list[list[int]],
    request: tuple[int, list[int]] | None = None,
) -> dict[str, Any]:
    """Run Banker's safety check and optional resource-request simulation."""
    avail_vec = _validate_vector(available, "available")
    m = len(avail_vec)
    alloc_mat = _validate_matrix(alloc, "alloc", m)
    max_mat = _validate_matrix(max_need, "max_need", m)
    if len(alloc_mat) != len(max_mat):
        raise ValueError("alloc and max_need must be non-empty matrices of equal row count")

    n = len(alloc_mat)
    need = _compute_need(alloc_mat, max_mat)

    if request is None:
        is_safe, sequence, trace = _safety_check(avail_vec, alloc_mat, need)
        return {
            "need": need,
            "is_safe": is_safe,
            "safe_sequence": sequence,
            "request_granted": None,
            "reason": "Safe state" if is_safe else "Unsafe state: no complete allocation sequence",
            "trace": trace,
        }

    pid, req_vec = _validate_request(request, n, m)
    if any(req_vec[j] > need[pid][j] for j in range(m)):
        return {
            "need": need,
            "is_safe": False,
            "safe_sequence": [],
            "request_granted": False,
            "reason": f"Denied: request exceeds Need for P{pid + 1}",
            "trace": [],
        }

    if any(req_vec[j] > avail_vec[j] for j in range(m)):
        return {
            "need": need,
            "is_safe": False,
            "safe_sequence": [],
            "request_granted": False,
            "reason": f"Denied: request exceeds Available resources for P{pid + 1}",
            "trace": [],
        }

    avail_new = [avail_vec[j] - req_vec[j] for j in range(m)]
    alloc_new = [list(row) for row in alloc_mat]
    need_new = [list(row) for row in need]
    for j in range(m):
        alloc_new[pid][j] += req_vec[j]
        need_new[pid][j] -= req_vec[j]

    is_safe, sequence, trace = _safety_check(avail_new, alloc_new, need_new)
    return {
        "need": need_new,
        "is_safe": is_safe,
        "safe_sequence": sequence,
        "request_granted": is_safe,
        "reason": "Granted: resulting state is safe" if is_safe else "Denied: resulting state is unsafe",
        "trace": trace,
    }
