import pytest
from disk_scheduler import solve_disk


def test_disk_scheduling_coursebook_p175_p177():
    reqs = [95, 180, 34, 119, 11, 123, 62, 64]
    assert solve_disk(50, reqs, "fcfs")["total_seek_distance"] == 644

    sstf = solve_disk(50, reqs, "sstf")
    assert sstf["path"] == [50, 62, 64, 34, 11, 95, 119, 123, 180]
    assert sstf["total_seek_distance"] == 236

    scan = solve_disk(50, reqs, "scan", cylinders=200, direction="down")
    assert scan["path"] == [50, 34, 11, 0, 62, 64, 95, 119, 123, 180]
    assert scan["total_seek_distance"] == 230

    cscan = solve_disk(50, reqs, "cscan", cylinders=200, direction="down")
    assert cscan["path"] == [50, 34, 11, 0, 199, 180, 123, 119, 95, 64, 62]
    assert (
        cscan["service_seek_distance"],
        cscan["wrap_jump_distance"],
        cscan["total_seek_distance"],
    ) == (187, 199, 386)

    look = solve_disk(50, reqs, "look", cylinders=200, direction="down")
    assert look["path"] == [50, 34, 11, 62, 64, 95, 119, 123, 180]
    assert look["total_seek_distance"] == 208

    clook = solve_disk(50, reqs, "clook", cylinders=200, direction="down")
    assert clook["path"] == [50, 34, 11, 180, 123, 119, 95, 64, 62]
    assert (
        clook["service_seek_distance"],
        clook["wrap_jump_distance"],
        clook["total_seek_distance"],
    ) == (157, 169, 326)


def test_disk_one_sided_and_boundary_self_move_fix():
    ahead_only = solve_disk(50, [60, 80], "scan", cylinders=200, direction="up")
    assert ahead_only["path"] == [50, 60, 80]
    assert ahead_only["total_seek_distance"] == 30

    behind_only = solve_disk(50, [20, 40], "cscan", cylinders=200, direction="up")
    assert behind_only["path"] == [50, 199, 0, 20, 40]
    assert (behind_only["service_seek_distance"], behind_only["wrap_jump_distance"]) == (189, 199)

    ahead_down = solve_disk(50, [20, 40], "scan", cylinders=200, direction="down")
    assert ahead_down["path"] == [50, 40, 20]
    assert ahead_down["total_seek_distance"] == 30

    behind_look_down = solve_disk(50, [60, 80], "look", cylinders=200, direction="down")
    assert behind_look_down["path"] == [50, 60, 80]
    assert behind_look_down["total_seek_distance"] == 30

    behind_clook_down = solve_disk(50, [60, 80], "clook", cylinders=200, direction="down")
    assert behind_clook_down["path"] == [50, 80, 60]
    assert (
        behind_clook_down["service_seek_distance"],
        behind_clook_down["wrap_jump_distance"],
        behind_clook_down["total_seek_distance"],
    ) == (20, 30, 50)

    # Minor #3: head already at boundary with only behind requests must not emit 0->0 or 199->199
    scan_at_zero = solve_disk(0, [60, 80], "scan", cylinders=200, direction="down")
    assert scan_at_zero["path"] == [0, 60, 80]
    assert scan_at_zero["moves"][0] == {"from": 0, "to": 60, "distance": 60, "wrap": False}

    cscan_at_zero = solve_disk(0, [60, 80], "cscan", cylinders=200, direction="down")
    assert cscan_at_zero["path"] == [0, 199, 80, 60]
    assert (
        cscan_at_zero["service_seek_distance"],
        cscan_at_zero["wrap_jump_distance"],
        cscan_at_zero["total_seek_distance"],
    ) == (139, 199, 338)

    scan_at_max = solve_disk(199, [20, 40], "scan", cylinders=200, direction="up")
    assert scan_at_max["path"] == [199, 40, 20]

    cscan_at_max = solve_disk(199, [20, 40], "cscan", cylinders=200, direction="up")
    assert cscan_at_max["path"] == [199, 0, 20, 40]

    # C-SCAN must not emit a duplicate 0->0 or 199->199 self-move when requests include edge_wrap
    cscan_wrap_up = solve_disk(50, [0, 20, 199], "cscan", cylinders=200, direction="up", visit_boundary=True)
    assert cscan_wrap_up["path"] == [50, 199, 0, 20]
    assert cscan_wrap_up["moves"] == [
        {"from": 50, "to": 199, "distance": 149, "wrap": False},
        {"from": 199, "to": 0, "distance": 199, "wrap": True},
        {"from": 0, "to": 20, "distance": 20, "wrap": False},
    ]

    cscan_wrap_down = solve_disk(50, [0, 20, 199], "cscan", cylinders=200, direction="down", visit_boundary=True)
    assert cscan_wrap_down["path"] == [50, 20, 0, 199]
    assert (cscan_wrap_down["service_seek_distance"], cscan_wrap_down["wrap_jump_distance"]) == (50, 199)


def test_disk_validation_rejects_bool_and_invalid_inputs():
    with pytest.raises(ValueError, match="direction"):
        solve_disk(50, [60], "scan")
    with pytest.raises(ValueError, match="out of range"):
        solve_disk(50, [250], "fcfs", cylinders=200)
    with pytest.raises(ValueError, match="integer"):
        solve_disk(True, [60], "fcfs")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="integer"):
        solve_disk(50, [60], "fcfs", cylinders=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="integer"):
        solve_disk(50, [False, 60], "fcfs")  # type: ignore[list-item]
    with pytest.raises(ValueError, match="requests"):
        solve_disk(50, "60,80", "fcfs")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="visit_boundary"):
        solve_disk(50, [60], "scan", direction="up", visit_boundary="yes")  # type: ignore[arg-type]
