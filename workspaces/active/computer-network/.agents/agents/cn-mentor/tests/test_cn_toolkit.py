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
    (tmp_path / "book" / "computer-networking" / "images" / "sub").mkdir(parents=True)
    (tmp_path / "book" / "computer-networking" / "computer networking.md").write_text(
        "# Book\n", encoding="utf-8"
    )
    (tmp_path / "book" / "computer-networking" / "images" / "sub" / "a.png").write_bytes(b"PNG")
    (tmp_path / "book" / "Kurose-7" / "imgs").mkdir(parents=True)
    (tmp_path / "book" / "Kurose-7" / "imgs" / "b.jpg").write_bytes(b"JPG")
    (tmp_path / "practice" / "26.10.24" / "media").mkdir(parents=True)
    (tmp_path / "practice" / "26.10.24" / "media" / "c.png").write_bytes(b"PNG")
    (tmp_path / "practice" / "__pycache__").mkdir(parents=True)
    (tmp_path / "practice" / "__pycache__" / "x.pyc").write_bytes(b"PYC")
    (tmp_path / "practice" / "lab1").mkdir(parents=True)
    (tmp_path / "practice" / "lab1" / "Screenshot 1.png").write_bytes(b"PNG")

    assets = tk.discover_assets(tmp_path)
    assert assets["lecture"] == ["lecture/01-intro.pdf"]
    assert assets["book"] == ["book/computer-networking/computer networking.md"]
    assert assets["practice"] == ["practice/lab1/Screenshot 1.png"]


def test_search_materials_uses_primary_8th_edition_only(tmp_path: Path) -> None:
    (tmp_path / "book" / "computer-networking").mkdir(parents=True)
    (tmp_path / "book" / "computer-networking" / "computer networking.md").write_text(
        "Intro\nTCP 8th edition detail\nTCP second match\n", encoding="utf-8"
    )
    (tmp_path / "book" / "Kurose-7").mkdir(parents=True)
    (tmp_path / "book" / "Kurose-7" / "Kurose-7.md").write_text(
        "TCP 7th edition legacy\n", encoding="utf-8"
    )

    hits = tk.search_materials(tmp_path, "TCP", scope="book")
    assert len(hits) == 2
    assert hits[0]["source"] == "book/computer-networking/computer networking.md"
    assert hits[0]["locator"] == "line 2"
    assert "8th" in hits[0]["snippet"]
    assert all(h["source"] == "book/computer-networking/computer networking.md" for h in hits)

    limited = tk.search_materials(tmp_path, "TCP", scope="book", limit=1)
    assert len(limited) == 1
    assert limited[0]["locator"] == "line 2"


def test_search_materials_missing_book_and_nonpositive_limit(tmp_path: Path) -> None:
    assert tk.search_materials(tmp_path, "TCP", scope="all") == []

    (tmp_path / "book" / "Kurose-7").mkdir(parents=True)
    (tmp_path / "book" / "Kurose-7" / "Kurose-7.md").write_text("TCP 7th\n", encoding="utf-8")
    assert tk.search_materials(tmp_path, "TCP", scope="all") == []
    with pytest.raises(FileNotFoundError):
        tk.search_materials(tmp_path, "TCP", scope="book")

    (tmp_path / "book" / "computer-networking").mkdir(parents=True)
    (tmp_path / "book" / "computer-networking" / "computer networking.md").write_text(
        "TCP 8th\n", encoding="utf-8"
    )
    assert tk.search_materials(tmp_path, "TCP", scope="book", limit=0) == []
    assert tk.search_materials(tmp_path, "TCP", scope="book", limit=-1) == []


def test_search_materials_empty_lecture_dir_skips_pymupdf(tmp_path: Path) -> None:
    (tmp_path / "lecture").mkdir()
    assert tk.search_materials(tmp_path, "TCP", scope="lecture") == []

    (tmp_path / "book" / "computer-networking").mkdir(parents=True)
    (tmp_path / "book" / "computer-networking" / "computer networking.md").write_text(
        "TCP 8th\n", encoding="utf-8"
    )
    hits = tk.search_materials(tmp_path, "TCP", scope="all")
    assert len(hits) == 1
    assert hits[0]["source"] == "book/computer-networking/computer networking.md"


def test_extract_pdf_pages_missing_file_and_invalid_range(tmp_path: Path) -> None:
    missing = tmp_path / "missing.pdf"
    with pytest.raises(ValueError):
        tk.extract_pdf_pages(missing, 0, 1)
    with pytest.raises(ValueError):
        tk.extract_pdf_pages(missing, 3, 2)
    with pytest.raises(FileNotFoundError):
        tk.extract_pdf_pages(missing, 1, 1)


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
