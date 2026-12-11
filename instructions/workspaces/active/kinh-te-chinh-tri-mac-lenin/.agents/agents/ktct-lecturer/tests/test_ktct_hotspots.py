from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from ktct_hotspots import compute_hotspots, render_markdown
from ktct_mcq_bank import query_mcq_bank

_LOG_HEAD = (
    "---\nchapter: {ch}\ntitle: \"Chương {ch}\"\nstatus: verified\n---\n\n"
    "## 3. Nhật ký Lỗi, Từ khóa & Cặp bẫy\n\n"
    "| Ngày | Đơn vị | Loại lỗi | Lỗi đã vấp trong phiên | Chuẩn hóa theo giáo trình | Nguồn |\n"
    "| --- | --- | --- | --- | --- | --- |\n"
)


def _row(day: str, unit: str) -> str:
    return (
        f"| `{day}` | `{unit}` | `Concept Confusion` | Nhầm khái niệm cơ bản "
        "| Nêu đúng khái niệm | `[Giáo trình, tr. 10]` |\n"
    )


def _make_root(tmp_path: Path, queue_items: list[dict] | None = None) -> Path:
    kdir = tmp_path / "knowledge-logs"
    kdir.mkdir(parents=True, exist_ok=True)
    rows = _row("2026-12-08", "P1-K4") + _row("2026-12-09", "P1-K4") + _row("2026-12-09", "P2-K1")
    (kdir / "chapter2.md").write_text(_LOG_HEAD.format(ch=2) + rows, encoding="utf-8")
    nqc = tmp_path / "mcqs" / "nqc"
    nqc.mkdir(parents=True, exist_ok=True)
    (nqc / "chapter2.md").write_text(
        "# Chương 2\n\nCâu 1: Năng suất lao động là gì?\n*A. x\nB. y\n\n"
        "Câu 2: Cường độ lao động khác năng suất lao động thế nào?\n*A. x\nB. y\n",
        encoding="utf-8",
    )
    if queue_items is not None:
        payload = {"schema_version": 1, "items": queue_items}
        (kdir / "review-queue.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return tmp_path


def _u(result: dict, chapter: int, unit_id: str) -> dict:
    return next(u for u in result["units"] if u["chapter"] == chapter and u["unit_id"] == unit_id)


@pytest.mark.parametrize("lookup", ["query", "unit", "hotspots"])
def test_only_stems_and_options_contribute_keyword_hits(tmp_path, lookup):
    bank = tmp_path / "mcqs" / "nqc"
    bank.mkdir(parents=True)
    (bank / "chapter2.md").write_text(
        "# Chương 2: Năng suất lao động\n\n"
        "Câu 1: Năng suất lao động?\n*A. x\nB. y\n\n"
        "Câu 2: Khái niệm nào?\n*A. Năng suất lao động\nB. y\n\n"
        "Câu 3: Khái niệm nào khác?\n*A. x\nB. y\n",
        encoding="utf-8",
    )
    if lookup == "hotspots":
        assert _u(compute_hotspots(tmp_path), 2, "P1-K4")["unit_mcq_hits"] == 2
    else:
        filters = {"query": "năng suất lao động"} if lookup == "query" else {"unit": "C2 P1-K4"}
        questions = query_mcq_bank(tmp_path, **filters)["questions"]
        assert [q["question_number"] for q in questions] == [1, 2]


def test_weights_continuous_baseline_and_no_queue_creation(tmp_path):
    root = _make_root(tmp_path)

    r = compute_hotspots(root)

    assert len(r["units"]) == 121
    assert all(u["weight"] >= 1.0 for u in r["units"])
    hot = _u(r, 2, "P1-K4")
    cold = _u(r, 2, "P1-K1")
    assert hot["error_count"] == 2 and hot["weight"] > cold["weight"] >= 1.0
    assert hot["weight"] == 7.22 and cold["weight"] == 1.02
    assert hot["chapter_mcq_count"] == 2 and hot["unit_mcq_hits"] == 2
    assert hot["min_box"] is None and hot["box_bonus"] == 0
    assert "tier" not in hot and r["queue_present"] is False
    assert r["total_errors"] == 3
    assert r["chapter_summaries"]["2"] == {"errors": 3, "part_extended_errors": 0, "mcq_count": 2}
    assert not (root / "knowledge-logs" / "review-queue.json").exists()


def test_sequential_vs_priority_and_seeded_weighted_sample(tmp_path):
    root = _make_root(tmp_path)

    seq = compute_hotspots(root, chapter=2, order="sequential")["units"]
    natural = [(u["part"], int(u["unit_id"].split("K")[1])) for u in seq]
    assert natural == sorted(natural)
    pri = compute_hotspots(root, chapter=2, order="priority")["units"]
    assert pri[0]["unit_id"] == "P1-K4"

    first = compute_hotspots(root, sample=12, seed=5)["units"]
    second = compute_hotspots(root, sample=12, seed=5)["units"]
    assert [u["unit_id"] for u in first] == [u["unit_id"] for u in second]
    assert len(first) == 12

    strat = compute_hotspots(root, sample=12, seed=5, stratified=True)["units"]
    assert len(strat) == 12
    assert {u["chapter"] for u in strat} == {1, 2, 3, 4, 5, 6}


def test_queue_signals_and_session_deprioritization(tmp_path):
    queue_items = [
        {
            "item_id": "x1",
            "chapter": 2,
            "unit_ids": ["P2-K1"],
            "box": 1,
            "streak": 0,
            "wrong_count": 3,
            "sessions_passed": ["s1"],
            "graduated": False,
            "last_session": "s1",
        }
    ]
    root = _make_root(tmp_path, queue_items=queue_items)

    r = compute_hotspots(root, chapter=2, session="s1")
    k1 = _u(r, 2, "P2-K1")

    assert r["queue_present"] is True
    assert k1["unresolved_queue_count"] == 1 and k1["box_bonus"] == 3
    assert k1["min_box"] == 1 and k1["wrong_count"] == 3
    assert k1["already_in_session"] is True
    assert r["units"][0]["unit_id"] != "P2-K1"
    other = compute_hotspots(root, chapter=2, session="s2")
    assert _u(other, 2, "P2-K1")["already_in_session"] is False


@pytest.mark.parametrize(("requested", "expected"), [(120, 120), (121, 121), (122, 121)])
def test_stratified_sample_fills_available_places(tmp_path, requested, expected):
    rows = compute_hotspots(_make_root(tmp_path), sample=requested, stratified=True, seed=3)["units"]
    assert len(rows) == len({(row["chapter"], row["unit_id"]) for row in rows}) == expected


@pytest.mark.parametrize("seed", [3, 17])
def test_sequential_sample_starts_at_first_unit_in_scope(tmp_path, seed):
    rows = compute_hotspots(_make_root(tmp_path), chapter=2, part=1, order="sequential", sample=3, seed=seed)["units"]
    assert [row["unit_id"] for row in rows] == ["P1-K1", "P1-K2", "P1-K3"]


def test_extended_and_bare_unit_rows_count_only_as_extended(tmp_path):
    kdir = tmp_path / "knowledge-logs"
    kdir.mkdir(parents=True, exist_ok=True)
    long_tail = _LOG_HEAD.format(ch=2) + _row("2026-12-08", "P1-A1") + _row("2026-12-09", "P2")
    (kdir / "chapter2.md").write_text(long_tail, encoding="utf-8")

    r = compute_hotspots(tmp_path, chapter=2)

    assert r["total_errors"] == 2
    assert r["chapter_summaries"]["2"] == {"errors": 0, "part_extended_errors": 2, "mcq_count": 0}
    assert sum(u["error_count"] for u in r["units"]) == 0
    markdown = render_markdown(r)
    assert markdown.startswith("| Unit |") and "P1-K4" in markdown


def test_compute_hotspots_rejects_bad_arguments(tmp_path):
    root = _make_root(tmp_path)

    with pytest.raises(ValueError):
        compute_hotspots(root, order="random")
    with pytest.raises(ValueError):
        compute_hotspots(root, chapter=9)
    with pytest.raises(ValueError):
        compute_hotspots(root, sample=0)


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    script = Path(__file__).resolve().parents[1] / "scripts" / "ktct_toolkit.py"
    return subprocess.run(
        [sys.executable, "-B", str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_cli_hotspots_markdown_and_invalid_sample(tmp_path):
    root = _make_root(tmp_path)

    ok = _run_cli("hotspots", "--root", str(root), "--chapter", "2", "--order", "sequential", "--format", "markdown")
    assert ok.returncode == 0
    assert "| Unit |" in ok.stdout and "P1-K4" in ok.stdout

    as_json = _run_cli("hotspots", "--root", str(root), "--chapter", "2", "--json")
    assert as_json.returncode == 0
    assert json.loads(as_json.stdout)["chapter_summaries"]["2"]["errors"] == 3

    bad = _run_cli("hotspots", "--root", str(root), "--sample", "0")
    assert bad.returncode == 2 and "Traceback" not in bad.stderr
