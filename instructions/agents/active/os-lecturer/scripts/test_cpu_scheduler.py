import pytest
from cpu_scheduler import solve_cpu


def test_cpu_fcfs_sjf_rr_onthi_3011():
    procs = [
        {"id": "P1", "arrival": 0, "burst": 5},
        {"id": "P2", "arrival": 0, "burst": 3},
        {"id": "P3", "arrival": 0, "burst": 1},
        {"id": "P4", "arrival": 0, "burst": 7},
        {"id": "P5", "arrival": 0, "burst": 4},
    ]
    fcfs = solve_cpu(procs, "fcfs")
    assert fcfs["avg_waiting_time"] == pytest.approx(7.6)
    assert fcfs["avg_turnaround_time"] == pytest.approx(11.6)

    sjf = solve_cpu(procs, "sjf")
    assert sjf["avg_waiting_time"] == pytest.approx(5.2)
    assert [seg["id"] for seg in sjf["timeline"]] == ["P3", "P2", "P5", "P1", "P4"]

    rr = solve_cpu(procs, "rr", quantum=2)
    assert rr["avg_waiting_time"] == pytest.approx(10.0)
    assert [(s["id"], s["start"], s["end"]) for s in rr["timeline"][:5]] == [
        ("P1", 0, 2),
        ("P2", 2, 4),
        ("P3", 4, 5),
        ("P4", 5, 7),
        ("P5", 7, 9),
    ]

    cb_rr = solve_cpu(
        [
            {"id": "P1", "arrival": 0, "burst": 10},
            {"id": "P2", "arrival": 0, "burst": 4},
            {"id": "P3", "arrival": 0, "burst": 2},
        ],
        "rr",
        quantum=2,
    )
    assert cb_rr["avg_waiting_time"] == pytest.approx(16 / 3)

    with pytest.raises(ValueError, match="quantum"):
        solve_cpu(procs, "rr", quantum=0)


def test_cpu_srtf_and_priority_conventions():
    srtf6 = [
        {"id": "P1", "arrival": 0, "burst": 15},
        {"id": "P2", "arrival": 0, "burst": 20},
        {"id": "P3", "arrival": 20, "burst": 20},
        {"id": "P4", "arrival": 25, "burst": 20},
        {"id": "P5", "arrival": 45, "burst": 5},
        {"id": "P6", "arrival": 55, "burst": 15},
    ]
    res6 = solve_cpu(srtf6, "srtf")
    assert res6["avg_waiting_time"] == pytest.approx(15.0)
    assert [(s["id"], s["start"], s["end"]) for s in res6["timeline"]] == [
        ("P1", 0, 15),
        ("P2", 15, 35),
        ("P3", 35, 45),
        ("P5", 45, 50),
        ("P3", 50, 60),
        ("P6", 60, 75),
        ("P4", 75, 95),
    ]

    cb_srtf = solve_cpu(
        [
            {"id": "P1", "arrival": 0, "burst": 8},
            {"id": "P2", "arrival": 0, "burst": 7},
            {"id": "P3", "arrival": 2, "burst": 4},
        ],
        "srtf",
    )
    assert cb_srtf["avg_waiting_time"] == pytest.approx(5.0)

    srtf3 = [
        {"id": "P1", "arrival": 3, "burst": 37},
        {"id": "P2", "arrival": 10, "burst": 20},
        {"id": "P3", "arrival": 24, "burst": 14},
    ]
    assert solve_cpu(srtf3, "srtf")["avg_waiting_time"] == pytest.approx(40 / 3)

    prio_high = [
        {"id": "P1", "arrival": 0, "burst": 5, "priority": 4},
        {"id": "P2", "arrival": 0, "burst": 3, "priority": 1},
        {"id": "P3", "arrival": 0, "burst": 1, "priority": 2},
        {"id": "P4", "arrival": 0, "burst": 7, "priority": 2},
        {"id": "P5", "arrival": 0, "burst": 4, "priority": 3},
    ]
    assert solve_cpu(prio_high, "priority_np", priority_order="high_wins")["avg_waiting_time"] == pytest.approx(8.2)

    prio_low = [
        {"id": "P1", "arrival": 0, "burst": 7, "priority": 4},
        {"id": "P2", "arrival": 0, "burst": 2, "priority": 1},
        {"id": "P3", "arrival": 0, "burst": 1, "priority": 2},
        {"id": "P4", "arrival": 0, "burst": 4, "priority": 2},
    ]
    assert solve_cpu(prio_low, "priority_np", priority_order="low_wins")["avg_waiting_time"] == pytest.approx(3.0)
    with pytest.raises(ValueError, match="priority_order"):
        solve_cpu(prio_low, "priority_np")
    with pytest.raises(ValueError, match="priority_order"):
        solve_cpu(prio_low, "priority_p")

    prio_preempt = [
        {"id": "P1", "arrival": 0, "burst": 6, "priority": 3},
        {"id": "P2", "arrival": 2, "burst": 2, "priority": 1},
    ]
    pp_res = solve_cpu(prio_preempt, "priority_p", priority_order="low_wins")
    assert [(s["id"], s["start"], s["end"]) for s in pp_res["timeline"]] == [
        ("P1", 0, 2),
        ("P2", 2, 4),
        ("P1", 4, 8),
    ]


def test_cpu_rr_simultaneous_tie_break_and_idle_gap():
    procs = [
        {"id": "P1", "arrival": 0, "burst": 4},
        {"id": "P2", "arrival": 2, "burst": 2},
    ]
    arr_first = solve_cpu(procs, "rr", quantum=2, rr_tie="arrival_first")
    req_first = solve_cpu(procs, "rr", quantum=2, rr_tie="requeue_first")
    assert [(s["id"], s["start"], s["end"]) for s in arr_first["timeline"]] == [
        ("P1", 0, 2),
        ("P2", 2, 4),
        ("P1", 4, 6),
    ]
    assert [(s["id"], s["start"], s["end"]) for s in req_first["timeline"]] == [
        ("P1", 0, 4),
        ("P2", 4, 6),
    ]

    idle_procs = [
        {"id": "P1", "arrival": 2, "burst": 3},
        {"id": "P2", "arrival": 8, "burst": 2},
    ]
    idle_res = solve_cpu(idle_procs, "fcfs")
    assert [(s["id"], s["start"], s["end"]) for s in idle_res["timeline"]] == [
        ("P1", 2, 5),
        ("P2", 8, 10),
    ]
    assert idle_res["avg_waiting_time"] == pytest.approx(0.0)


def test_cpu_input_shape_and_bool_validation():
    with pytest.raises(ValueError, match="processes"):
        solve_cpu({"id": "P1", "burst": 2}, "fcfs")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="dictionary"):
        solve_cpu(["P1"], "fcfs")  # type: ignore[list-item]
    with pytest.raises(ValueError, match="missing 'id'"):
        solve_cpu([{"arrival": 0, "burst": 2}], "fcfs")
    with pytest.raises(ValueError, match="missing 'burst'"):
        solve_cpu([{"id": "P1", "arrival": 0}], "fcfs")
    with pytest.raises(ValueError, match="integer"):
        solve_cpu([{"id": "P1", "arrival": 0, "burst": True}], "fcfs")
    with pytest.raises(ValueError, match="quantum"):
        solve_cpu([{"id": "P1", "arrival": 0, "burst": 2}], "rr", quantum=True)
    with pytest.raises(ValueError, match="id"):
        solve_cpu([{"id": None, "arrival": 0, "burst": 2}], "fcfs")
    with pytest.raises(ValueError, match="id"):
        solve_cpu([{"id": True, "arrival": 0, "burst": 2}], "fcfs")
    with pytest.raises(ValueError, match="algo"):
        solve_cpu([{"id": "P1", "arrival": 0, "burst": 2}], 123)  # type: ignore[arg-type]
