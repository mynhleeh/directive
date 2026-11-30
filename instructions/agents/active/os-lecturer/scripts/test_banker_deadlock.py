import pytest
from banker_deadlock import solve_banker


def test_banker_coursebook_p85_p86_safe_and_requests():
    avail = [3, 3, 4]
    alloc = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1]]
    max_need = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2]]

    safe = solve_banker(avail, alloc, max_need)
    assert safe["is_safe"] is True
    assert safe["need"] == [[7, 4, 3], [1, 2, 2], [6, 0, 0], [0, 1, 1]]
    assert len(safe["safe_sequence"]) == 4
    assert safe["request_granted"] is None

    # Request causing unsafe state (note: Need of P1 is [7,4,3], [0,3,0] <= Need and <= Avail,
    # Wait: after granting [0,3,0] to P1, avail becomes [3,0,4], P4 needs [0,1,1] > [3,0,4]? Yes! So unsafe.)
    denied_unsafe = solve_banker(avail, alloc, max_need, request=(0, [0, 3, 0]))
    assert denied_unsafe["request_granted"] is False
    assert denied_unsafe["is_safe"] is False

    # Request exceeding Need must be rejected cleanly
    over_need = solve_banker(avail, alloc, max_need, request=(3, [1, 0, 0]))
    assert over_need["request_granted"] is False
    assert "need" in over_need["reason"].lower()

    # Request exceeding Available must be rejected cleanly
    over_avail = solve_banker(avail, alloc, max_need, request=(0, [4, 0, 0]))
    assert over_avail["request_granted"] is False
    assert "available" in over_avail["reason"].lower()

    # Valid safe request by P4 (index 3): (0, 1, 0) <= Need (0, 1, 1) and <= Avail (3, 3, 4)
    granted = solve_banker(avail, alloc, max_need, request=(3, [0, 1, 0]))
    assert granted["request_granted"] is True
    assert granted["is_safe"] is True
    assert granted["need"][3] == [0, 0, 1]


def test_banker_unsafe_initial_state():
    res = solve_banker(
        available=[0, 0],
        alloc=[[1, 0], [0, 1]],
        max_need=[[2, 1], [1, 2]],
    )
    assert res["is_safe"] is False
    assert res["safe_sequence"] == []
    assert res["request_granted"] is None


def test_banker_validation_rejects_bool_and_malformed_shapes():
    avail = [3, 3, 4]
    alloc = [[0, 1, 0], [2, 0, 0]]
    max_need = [[7, 5, 3], [3, 2, 2]]

    with pytest.raises(ValueError, match="integer"):
        solve_banker([True, 3, 4], alloc, max_need)  # type: ignore[list-item]
    with pytest.raises(ValueError, match="integer"):
        solve_banker(avail, [[0, False, 0], [2, 0, 0]], max_need)  # type: ignore[list-item]
    with pytest.raises(ValueError, match="integer"):
        solve_banker(avail, alloc, [[7, 5, 3], [3, 2, True]])  # type: ignore[list-item]
    with pytest.raises(ValueError, match="matrix"):
        solve_banker(avail, "not-a-matrix", max_need)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="available"):
        solve_banker("not-a-list", alloc, max_need)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="request"):
        solve_banker(avail, alloc, max_need, request=(0,))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="integer"):
        solve_banker(avail, alloc, max_need, request=(True, [0, 0, 0]))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="integer"):
        solve_banker(avail, alloc, max_need, request=(0, [True, 0, 0]))  # type: ignore[list-item]
    with pytest.raises(ValueError, match="Invalid alloc/max_need"):
        solve_banker(avail, [[2, 0, 0]], [[1, 0, 0]])
    with pytest.raises(ValueError, match="out of range"):
        solve_banker(avail, alloc, max_need, request=(5, [0, 0, 0]))
