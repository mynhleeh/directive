"""Single-level paging bit-width and logical-to-physical address translator."""

from __future__ import annotations

from typing import Any


def _require_strict_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def _is_power_of_two(value: int) -> bool:
    return value > 0 and (value & (value - 1)) == 0


def _normalize_page_table(page_table: Any, frames: int) -> dict[int, int | None]:
    if page_table is None:
        return {}
    if not isinstance(page_table, dict):
        raise ValueError("page_table must be a dictionary mapping page -> frame or null")
    normalized: dict[int, int | None] = {}
    for raw_page, raw_frame in page_table.items():
        page_num = _require_strict_int(int(raw_page) if isinstance(raw_page, str) and raw_page.lstrip("-").isdigit() else raw_page, "page key")
        if raw_frame is None:
            normalized[page_num] = None
        else:
            frame_num = _require_strict_int(raw_frame, "frame value")
            if frame_num < 0 or frame_num >= frames:
                raise ValueError(f"Frame index {frame_num} out of range 0..{frames - 1}")
            normalized[page_num] = frame_num
    return normalized


def _translate_single_address(
    addr: int,
    page_size: int,
    max_logical_addr: int,
    table: dict[int, int | None],
) -> dict[str, Any]:
    if addr < 0 or addr >= max_logical_addr:
        return {
            "logical_addr": addr,
            "page": None,
            "offset": None,
            "frame": None,
            "physical_addr": None,
            "status": "OUT_OF_RANGE",
        }
    page_num = addr // page_size
    offset = addr % page_size
    frame = table.get(page_num)
    if frame is None:
        return {
            "logical_addr": addr,
            "page": page_num,
            "offset": offset,
            "frame": None,
            "physical_addr": None,
            "status": "PAGE_FAULT",
        }
    return {
        "logical_addr": addr,
        "page": page_num,
        "offset": offset,
        "frame": frame,
        "physical_addr": frame * page_size + offset,
        "status": "OK",
    }


def solve_paging(
    page_size: int,
    logical_pages: int,
    frames: int,
    page_table: dict[int, int | None] | None = None,
    addrs: list[int] | None = None,
) -> dict[str, Any]:
    """Compute paging bit widths and translate logical addresses via a single-level page table."""
    for label, val in [("page_size", page_size), ("logical_pages", logical_pages), ("frames", frames)]:
        strict_val = _require_strict_int(val, label)
        if not _is_power_of_two(strict_val):
            raise ValueError(f"{label} must be a positive power of 2")

    normalized_table = _normalize_page_table(page_table, frames)
    addr_list: list[int] = []
    if addrs is not None:
        if not isinstance(addrs, list):
            raise ValueError("addrs must be a list of integers")
        addr_list = [_require_strict_int(a, "logical address") for a in addrs]

    offset_bits = page_size.bit_length() - 1
    page_bits = logical_pages.bit_length() - 1
    frame_bits = frames.bit_length() - 1
    max_logical_addr = logical_pages * page_size

    return {
        "offset_bits": offset_bits,
        "page_bits": page_bits,
        "frame_bits": frame_bits,
        "logical_addr_bits": page_bits + offset_bits,
        "physical_addr_bits": frame_bits + offset_bits,
        "translations": [
            _translate_single_address(addr, page_size, max_logical_addr, normalized_table)
            for addr in addr_list
        ],
    }
