"""Unit tests for KTCT cross-session error bank & session-spaced Leitner review queue (ktct_error_bank)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import ktct_error_bank
from ktct_error_bank import (
    get_due_items,
    init_review_queue,
    query_error_bank,
    record_review_outcome,
)


def _write_sample_logs(root: Path) -> None:
    kdir = root / "knowledge-logs"
    kdir.mkdir(parents=True, exist_ok=True)
    (kdir / "chapter3.md").write_text(
        "---\n"
        "chapter: 3\n"
        'title: "Giá trị thặng dư"\n'
        "status: verified\n"
        'verified_units: "25/25"\n'
        "last_reviewed: 2026-12-06\n"
        "---\n\n"
        "# Log C3\n\n"
        "## 3. Nhật ký Lỗi, Từ khóa & Cặp bẫy\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi đã vấp trong phiên | Chuẩn hóa theo giáo trình | Nguồn |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| `2026-12-06` | `P2-K15` *(phản xạ `Q4`)* | `Keyword Trap` | Bỏ sót vế chênh lệch tư bản sử dụng | Cần nêu đủ tích lũy | `[Giáo trình C3, tr. 95]` |\n"
        "| `2026-12-06` | `P3-K21 / P3-K22` (`Azota Q15`) | `Concept Confusion` & `Formula / Sign Error` | Cộng nhầm $p'$ với $\\bar{p}'$ | $G_{SX} = k + \\bar{p}$ | `[Giáo trình C3, tr. 103]` |\n\n"
        "### Cặp bẫy & So sánh\n\n| Bẫy | Chuẩn |\n| --- | --- |\n| p vs m | khác hình thức |\n",
        encoding="utf-8",
    )
    (kdir / "chapter5.md").write_text(
        "---\n"
        "chapter: 5\n"
        'title: "KTTT ĐHXHCN"\n'
        "status: verified\n"
        'verified_units: "12/12"\n'
        "last_reviewed: 2026-12-09\n"
        "---\n\n"
        "## 3. Nhật ký Lỗi, Từ khóa & Cặp bẫy\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi đã vấp trong phiên | Chuẩn hóa theo giáo trình | Nguồn |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| `2026-12-08` | `P1-K4` | `Concept Confusion` | Nhầm vai trò nền tảng và chủ đạo | KTNN chủ đạo; KTNN + KTTT nền tảng | `[Giáo trình C5, tr. 163]` |\n",
        encoding="utf-8",
    )


def test_legacy_ch3_mapping_and_session_spaced_graduation(tmp_path):
    _write_sample_logs(tmp_path)

    all_err = query_error_bank(tmp_path)
    assert all_err["total_errors"] == 3

    ch3_p2 = query_error_bank(tmp_path, chapter=3, unit="P2-K2")
    assert ch3_p2["matched_count"] == 1
    assert ch3_p2["items"][0]["raw_unit_id"] == "P2-K15"
    assert "P2-K2" in ch3_p2["items"][0]["unit_ids"]

    ch3_p3 = query_error_bank(tmp_path, chapter=3, unit="P3-K3")
    assert ch3_p3["matched_count"] == 1
    assert set(ch3_p3["items"][0]["unit_ids"]) >= {"P3-K3", "P3-K4"}

    by_type = query_error_bank(tmp_path, error_type="formula")
    assert by_type["matched_count"] == 1

    # Initialize queue and test anti-gaming session-spaced graduation
    q_init = init_review_queue(tmp_path)
    assert q_init["total_items"] == 3
    target_id = ch3_p2["items"][0]["item_id"]

    # 3 passes inside the SAME session 's1' -> box=3, streak=3, but graduated=False!
    for _ in range(3):
        rec1 = record_review_outcome(tmp_path, item_id=target_id, outcome="correct", session="s1", review_date="2026-12-09")
    assert rec1["item"]["box"] == 3
    assert rec1["item"]["streak"] == 3
    assert rec1["item"]["graduated"] is False
    assert rec1["item"]["sessions_passed"] == ["s1"]

    # 1 more pass in a SECOND distinct session 's2' -> graduated=True!
    rec2 = record_review_outcome(tmp_path, item_id=target_id, outcome="correct", session="s2", review_date="2026-12-09")
    assert rec2["item"]["graduated"] is True
    assert rec2["item"]["sessions_passed"] == ["s1", "s2"]

    # Missing/tripping resets box=1, streak=0, graduated=False, wrong_count += 1
    rec3 = record_review_outcome(tmp_path, item_id=target_id, outcome="incorrect", session="s3", note="Nhầm lại")
    assert rec3["item"]["box"] == 1
    assert rec3["item"]["streak"] == 0
    assert rec3["item"]["graduated"] is False
    assert rec3["item"]["wrong_count"] == 2


def test_init_idempotent_and_side_session_merge(tmp_path):
    _write_sample_logs(tmp_path)
    first = init_review_queue(tmp_path)
    first_item_id = first["items"][0]["item_id"]

    record_review_outcome(tmp_path, item_id=first_item_id, outcome="correct", session="s1")

    # Write a fake side-session transcript with 1 missed item
    side_jsonl = tmp_path / "side.jsonl"
    side_jsonl.write_text(
        "\n".join(
            [
                json.dumps({"type": "USER_INPUT", "content": "quiz C5 P1-K4"}),
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "ask_question", "args": {"questions": [{"question": "Kinh tế nào giữ vai trò chủ đạo?"}]}}],
                    }
                ),
                json.dumps({"type": "GENERIC", "content": "A1: Kinh tế tư nhân"}),
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [],
                        "content": "**Sai ❌** (`Concept Confusion` — `P1-K4`) — Kinh tế nhà nước mới giữ vai trò chủ đạo.\n\n## Tổng kết phiên quiz",
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    merged = init_review_queue(tmp_path, side_session=side_jsonl, chapter=5)
    assert merged["total_items"] == 4
    preserved = next(it for it in merged["items"] if it["item_id"] == first_item_id)
    assert preserved["box"] == 2 and preserved["streak"] == 1

    # Re-running init with same side_session must not duplicate
    merged2 = init_review_queue(tmp_path, side_session=side_jsonl, chapter=5)
    assert merged2["total_items"] == 4


def test_due_prioritization_and_missing_queue_error(tmp_path):
    _write_sample_logs(tmp_path)

    # Must NOT auto-create review-queue.json on due or record
    with pytest.raises(FileNotFoundError):
        get_due_items(tmp_path)
    assert not (tmp_path / "knowledge-logs" / "review-queue.json").exists()

    init_res = init_review_queue(tmp_path)
    ids = [it["item_id"] for it in init_res["items"]]

    # Advance ids[0] to box=2, ids[1] fails (wrong_count=2, box=1)
    record_review_outcome(tmp_path, item_id=ids[0], outcome="correct", session="s1", review_date="2026-12-09")
    record_review_outcome(tmp_path, item_id=ids[1], outcome="incorrect", session="s1", review_date="2026-12-09")

    due = get_due_items(tmp_path, limit=10)
    assert due["due_count"] == 3
    # Highest wrong_count in box 1 comes first; box 2 item comes last
    assert due["items"][0]["item_id"] == ids[1]
    assert due["items"][-1]["item_id"] == ids[0]

    # Graduate ids[0] and check exclusion vs include_graduated
    record_review_outcome(tmp_path, item_id=ids[0], outcome="correct", session="s1", review_date="2026-12-09")
    record_review_outcome(tmp_path, item_id=ids[0], outcome="correct", session="s2", review_date="2026-12-09")
    due_active = get_due_items(tmp_path, limit=10)
    assert due_active["due_count"] == 2
    assert all(it["item_id"] != ids[0] for it in due_active["items"])

    due_all = get_due_items(tmp_path, limit=10, include_graduated=True)
    assert due_all["due_count"] == 3


def test_extended_unit_ids_ranges_comma_lists_and_failure_resets_sessions_passed(tmp_path):
    kdir = tmp_path / "knowledge-logs"
    kdir.mkdir(parents=True)
    (kdir / "chapter1.md").write_text(
        "---\nchapter: 1\n---\n## 3. Nhật ký Lỗi\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi đã vấp | Chuẩn hóa | Nguồn |\n| --- | --- | --- | --- | --- | --- |\n"
        "| `2026-12-03` | `P3-K5, K6` | `Concept Confusion` | Nhầm PPL | Tách PPL | C1 |\n",
        encoding="utf-8",
    )
    (kdir / "chapter2.md").write_text(
        "---\nchapter: 2\n---\n## 3. Nhật ký Lỗi\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi đã vấp | Chuẩn hóa | Nguồn |\n| --- | --- | --- | --- | --- | --- |\n"
        "| `2026-12-04` | `P1-A1` | `Concept Confusion` | Sai A1 | Đủ A1 | C2 |\n"
        "| `2026-12-04` | `P1-T2` | `Keyword Trap` | Sai T2 | Đủ T2 | C2 |\n"
        "| `2026-12-04` | `P3-K5 / P3-A1` | `Concept Confusion` | Sót P3-A1 | Đủ | C2 |\n"
        "| `2026-12-05` | `P3` (`Azota Q115`) | `Keyword Trap` | Sai P3 | Đủ | C2 |\n",
        encoding="utf-8",
    )
    (kdir / "chapter3.md").write_text(
        "---\nchapter: 3\n---\n## 3. Nhật ký Lỗi\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi đã vấp | Chuẩn hóa | Nguồn |\n| --- | --- | --- | --- | --- | --- |\n"
        "| `2026-12-06` | `P1-K4`–`K6` (`Gate 1`) | `Concept Confusion` | Nhầm 4-6 | Tách 4-6 | C3 |\n",
        encoding="utf-8",
    )

    assert query_error_bank(tmp_path, chapter=1, unit="P3-K6")["matched_count"] == 1
    assert query_error_bank(tmp_path, chapter=2, unit="P1-A1")["matched_count"] == 1
    assert query_error_bank(tmp_path, chapter=2, unit="P1-T2")["matched_count"] == 1
    assert query_error_bank(tmp_path, chapter=2, unit="P3-A1")["matched_count"] == 1
    assert query_error_bank(tmp_path, chapter=2, unit="P3")["matched_count"] == 2
    assert query_error_bank(tmp_path, chapter=3, unit="P1-K5")["matched_count"] == 1

    # Failure must reset sessions_passed so post-failure graduation still requires >= 2 distinct sessions
    init_res = init_review_queue(tmp_path)
    p1_a1_id = query_error_bank(tmp_path, chapter=2, unit="P1-A1")["items"][0]["item_id"]
    record_review_outcome(tmp_path, item_id=p1_a1_id, outcome="correct", session="s1")
    record_review_outcome(tmp_path, item_id=p1_a1_id, outcome="incorrect", session="s2")
    for _ in range(3):
        after_fail = record_review_outcome(tmp_path, item_id=p1_a1_id, outcome="correct", session="s2")
    assert after_fail["item"]["box"] == 3
    assert after_fail["item"]["streak"] == 3
    assert after_fail["item"]["sessions_passed"] == ["s2"]
    assert after_fail["item"]["graduated"] is False

    # Unit & error_type filters on get_due_items
    due_unit = get_due_items(tmp_path, unit="P1-K5")
    assert due_unit["due_count"] == 1 and "P1-K5" in due_unit["items"][0]["unit_ids"]
    due_type = get_due_items(tmp_path, error_type="keyword")
    assert due_type["due_count"] == 2


def test_record_sets_last_session_and_keeps_reset_rule(tmp_path):
    _write_sample_logs(tmp_path)
    q_init = init_review_queue(tmp_path)
    ch5_item = next(item for item in q_init["items"] if item["chapter"] == 5)
    assert ch5_item["last_session"] is None
    assert all(item["last_session"] is None for item in q_init["items"])

    first = record_review_outcome(tmp_path, item_id=ch5_item["item_id"], outcome="correct", session="s1")
    assert first["item"]["last_session"] == "s1"

    second = record_review_outcome(tmp_path, item_id=ch5_item["item_id"], outcome="incorrect", session="s2")
    assert second["item"]["last_session"] == "s2"
    assert second["item"]["box"] == 1 and second["item"]["streak"] == 0
    assert second["item"]["sessions_passed"] == [] and second["item"]["graduated"] is False

    third = record_review_outcome(tmp_path, item_id=ch5_item["item_id"], outcome="correct")
    assert third["item"]["last_session"] == "s2"

