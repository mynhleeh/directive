"""Unit tests for cn_toolkit.py."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import cn_toolkit as tk  # noqa: E402


def test_discover_dynamic_temp_workspace(tmp_path: Path) -> None:
    (tmp_path / "lecture").mkdir()
    (tmp_path / "lecture" / "01-intro.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "book").mkdir()
    (tmp_path / "book" / "computer networking.md").write_text("# Book\n", encoding="utf-8")

    assets = tk.discover_assets(tmp_path)
    assert assets["lecture"] == ["lecture/01-intro.pdf"]
    assert assets["book"] == ["book/computer networking.md"]
    assert assets["practice"] == []


def test_calc_delay() -> None:
    res = tk.calc_delay(length_bits=8000, rate_bps=1_000_000, distance_m=2000, speed_mps=2e8, hops=2)
    assert pytest.approx(res["d_trans_s"], rel=1e-9) == 0.008
    assert pytest.approx(res["d_prop_s"], rel=1e-9) == 0.00001
    assert pytest.approx(res["d_total_s"], rel=1e-9) == 2 * 0.00801


def test_calc_subnet_and_lpm() -> None:
    res = tk.calc_subnet(
        "192.168.10.130/25",
        split_prefix=26,
        lpm_prefixes=["192.168.0.0/16", "192.168.10.0/24", "192.168.10.128/25"],
    )
    assert res["network"] == "192.168.10.128"
    assert res["broadcast"] == "192.168.10.255"
    assert res["usable_hosts"] == 126
    assert res["subnets"] == ["192.168.10.128/26", "192.168.10.192/26"]
    assert res["lpm_match"] == "192.168.10.128/25"


def test_calc_crc_roundtrip() -> None:
    res = tk.calc_crc("101110", "1001")
    frame = res["transmitted_frame"]
    ok = tk.calc_crc("101110", "1001", verify_frame=frame)
    assert ok["valid"] is True
    flipped = ("0" if frame[0] == "1" else "1") + frame[1:]
    bad = tk.calc_crc("101110", "1001", verify_frame=flipped)
    assert bad["valid"] is False


def test_calc_checksum_wraparound() -> None:
    res = tk.calc_checksum(["0xE666", "0xD555"])
    # 0xE666 + 0xD555 = 0x1BBBB -> wrap carry -> 0xBBBC -> ~0xBBBC = 0x4443
    assert res["sum_16bit"] == "0xBBBC"
    assert res["checksum"] == "0x4443"


def test_calc_route_dijkstra_and_bellman_ford() -> None:
    edges = ["A-B:1", "B-C:2", "A-C:5"]
    dij = tk.calc_route("dijkstra", "A", edges)
    bf = tk.calc_route("bellman-ford", "A", edges)
    assert dij["steps"][-1]["distances"] == {"A": 0.0, "B": 1.0, "C": 3.0}
    assert bf["steps"][-1]["distances"] == {"A": 0.0, "B": 1.0, "C": 3.0}


def test_calc_tcp_reno() -> None:
    trace = tk.calc_tcp(cwnd=1, ssthresh=8, events=["ack", "ack", "ack", "dup3", "timeout"])
    assert [step["cwnd"] for step in trace] == [2.0, 4.0, 8.0, 7.0, 1.0]
    assert trace[3]["ssthresh"] == 4.0
    assert trace[4]["ssthresh"] == 3.5
