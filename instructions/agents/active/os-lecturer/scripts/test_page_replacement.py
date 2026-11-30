import pytest
from page_replacement import solve_page


def test_page_replacement_coursebook_and_onthi_2911():
    cb_refs = [2, 3, 2, 1, 5, 2, 4, 5, 3, 2, 5, 2]
    clk = solve_page(cb_refs, frames=3, algo="clock")
    assert clk["replacement_faults"] == 5
    assert clk["total_faults"] == 8

    exam_refs = [1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, 7, 6, 3, 2, 1, 2, 3, 6]
    opt = solve_page(exam_refs, frames=3, algo="opt")
    assert opt["replacement_faults"] == 8
    assert opt["total_faults"] == 11
    assert solve_page(exam_refs, frames=3, algo="fifo")["replacement_faults"] == 13
    assert solve_page(exam_refs, frames=3, algo="lru")["replacement_faults"] == 12
    assert solve_page(exam_refs, frames=3, algo="clock")["replacement_faults"] == 13


def test_page_opt_tie_breaks_oldest_resident_and_validation():
    res = solve_page([1, 2, 3, 4, 5], frames=3, algo="opt")
    assert res["steps"][3]["replaced"] == 1
    assert res["steps"][4]["replaced"] == 2

    with pytest.raises(ValueError, match="integer"):
        solve_page([1, 2], frames=True, algo="fifo")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="integer"):
        solve_page([True, 2], frames=2, algo="fifo")  # type: ignore[list-item]
    with pytest.raises(ValueError, match="algo"):
        solve_page([1, 2], frames=2, algo=123)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="integer"):
        solve_page([1, 2, 3], frames=2, algo="eclock", dirty_steps=[True])  # type: ignore[list-item]
    with pytest.raises(ValueError, match="dirty_steps"):
        solve_page([1, 2, 3], frames=2, algo="eclock", dirty_steps="0")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="non-negative"):
        solve_page([1, 2, 3], frames=2, algo="eclock", dirty_steps=[-1])


def test_page_eclock_all_dirty_and_priority_passes():
    res = solve_page([1, 2, 3, 4], frames=3, algo="eclock", dirty_steps=[0, 1, 2])
    assert res["total_faults"] == 4
    assert res["replacement_faults"] == 1
    assert res["steps"][-1]["replaced"] == 1

    res_pref = solve_page([1, 2, 3, 4], frames=3, algo="eclock", dirty_steps=[0, 2])
    assert res_pref["steps"][-1]["replaced"] == 2
