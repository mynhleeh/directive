import pytest
from paging_address import solve_paging


def test_paging_bits_and_address_translation():
    bits = solve_paging(page_size=1024, logical_pages=512, frames=64)
    assert (bits["offset_bits"], bits["page_bits"], bits["logical_addr_bits"]) == (10, 9, 19)
    assert (bits["frame_bits"], bits["physical_addr_bits"]) == (6, 16)

    tr = solve_paging(
        page_size=1024,
        logical_pages=4,
        frames=8,
        page_table={0: 1, 1: None, 2: 4, 3: 0},
        addrs=[1020, 2060, 1500, 5000, -1],
    )["translations"]
    assert tr[0]["physical_addr"] == 2044
    assert tr[1]["physical_addr"] == 4108
    assert tr[2]["status"] == "PAGE_FAULT"
    assert tr[3]["status"] == "OUT_OF_RANGE"
    assert tr[4]["status"] == "OUT_OF_RANGE"


def test_paging_validation_rejects_bool_and_bad_shapes():
    with pytest.raises(ValueError, match="power of 2"):
        solve_paging(page_size=1000, logical_pages=4, frames=8)
    with pytest.raises(ValueError, match="integer"):
        solve_paging(page_size=True, logical_pages=4, frames=8)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="page_table"):
        solve_paging(page_size=1024, logical_pages=4, frames=8, page_table=[1, 2])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="integer"):
        solve_paging(page_size=1024, logical_pages=4, frames=8, page_table={0: True})  # type: ignore[dict-item]
    with pytest.raises(ValueError, match="integer"):
        solve_paging(page_size=1024, logical_pages=4, frames=8, addrs=[True])  # type: ignore[list-item]
