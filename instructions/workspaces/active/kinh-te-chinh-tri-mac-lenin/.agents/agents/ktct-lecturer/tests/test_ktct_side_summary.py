"""Unit tests for Antigravity side-session transcript summary parser (ktct_side_summary)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import ktct_side_summary


def _write_jsonl(path: Path, records: list[dict | str]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for rec in records:
        lines.append(rec if isinstance(rec, str) else json.dumps(rec, ensure_ascii=False))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _ask_turn(stem: str, multi: bool = False) -> dict:
    return {
        "type": "PLANNER_RESPONSE",
        "tool_calls": [
            {
                "name": "ask_question",
                "args": {
                    "questions": json.dumps(
                        [{"question": stem, "is_multi_select": multi, "options": ["Opt A", "Opt B"]}],
                        ensure_ascii=False,
                    )
                },
            }
        ],
    }


def _ask_turn_graded(stem: str, prev_content: str) -> dict:
    rec = _ask_turn(stem)
    rec["content"] = prev_content
    return rec


def _generic_answer(answer_text: str) -> dict:
    return {
        "type": "GENERIC",
        "content": f"Created At: 2026-12-07T10:00:00+07:00\nA1: {answer_text}",
    }


def test_summarize_mixed_verdicts_and_summary_heading(tmp_path):
    jsonl = _write_jsonl(
        tmp_path / "mixed.jsonl",
        [
            {"type": "USER_INPUT", "content": "<USER_REQUEST>\nquiz C4 P1-K2\n</USER_REQUEST>"},
            _ask_turn("Q1: Giá cả độc quyền là gì?"),
            _generic_answer("Bán cao mua thấp"),
            _ask_turn_graded("Q2: 4 nguồn lợi nhuận?", "**`Chuẩn xác ✅`** (`P1-K2` — Hai chiều giá cả)"),
            _generic_answer("Lao động ngoài xí nghiệp"),
            _ask_turn_graded(
                "Q3: Vì sao giảm chi phí mà giá vẫn cao?",
                "**Đúng một phần ⚠️** (`P1-K2` — Thiếu 1 ý | *Lỗi: `Keyword Trap` — sót nguồn 4*)",
            ),
            _generic_answer("Bóp sản lượng"),
            _ask_turn_graded(
                "Q4: Bản chất lợi nhuận ĐQ?",
                "**`Sai ❌`** (`P1-K2` — *Loại lỗi: `Concept Confusion` — nhầm nguồn gốc*)",
            ),
            _generic_answer("Dừng và tổng kết"),
            {
                "type": "PLANNER_RESPONSE",
                "tool_calls": [],
                "content": "## Tổng kết phiên quiz **`P1-K2`**\n\n- **Phán quyết kiểm chứng:** **`P1-K2` đạt ngưỡng nắm chắc (`verified`)**",
            },
        ],
    )

    res = ktct_side_summary.summarize_side_session(jsonl)
    assert res["user_prompts"] == ["quiz C4 P1-K2"]
    assert res["total_ask_calls"] == 4
    assert res["answered_count"] == 3
    assert res["unanswered_trailing"] == 0
    assert res["ended_cleanly"] is True
    assert res["stop_trigger"] == "Dừng và tổng kết"
    assert res["counts"] == {"correct": 1, "partial": 1, "incorrect": 1, "unsure": 0, "skipped": 0, "stopped": 1}
    assert res["error_types"] == {"Keyword Trap": 1, "Concept Confusion": 1}
    assert len(res["missed_items"]) == 2
    assert res["missed_items"][0]["q_index"] == 2
    assert res["missed_items"][0]["verdict"] == "partial"
    assert res["missed_items"][1]["q_index"] == 3
    assert res["missed_items"][1]["verdict"] == "incorrect"
    assert res["summary_heading"] == "## Tổng kết phiên quiz **`P1-K2`**"
    assert "verified" in (res["mastery_verdict"] or "")


def test_answer_plus_conditional_stop_and_prose_recap(tmp_path):
    jsonl = _write_jsonl(
        tmp_path / "cond_stop.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C4 P2-K3"},
            _ask_turn("Q1: Xuất khẩu tư bản trực tiếp?"),
            _generic_answer("Xây xí nghiệp để trực tiếp kinh doanh, nếu verified hãy dừng và tổng kết lại"),
            {
                "type": "PLANNER_RESPONSE",
                "tool_calls": [],
                "content": "**`Chuẩn xác ✅`** (`P2-K3` — Đầu tư trực tiếp)\n\nTóm lại phiên đã hoàn tất trọn vẹn 1/1 câu.",
            },
        ],
    )

    res = ktct_side_summary.summarize_side_session(jsonl)
    assert res["answered_count"] == 1
    assert res["unanswered_trailing"] == 0
    assert res["counts"]["correct"] == 1
    assert res["counts"]["stopped"] == 0
    assert res["stop_trigger"] is not None
    assert "dừng và tổng kết" in res["stop_trigger"].lower()
    assert res["ended_cleanly"] is True


def test_stop_only_vs_unanswered_trailing(tmp_path):
    switch_jsonl = _write_jsonl(
        tmp_path / "switch.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C4 P1-K1"},
            _ask_turn("Q1: Độc quyền?"),
            _generic_answer("Liên minh lớn"),
            _ask_turn_graded("Q2: Nguyên nhân?", "**Chuẩn xác ✅**"),
            _generic_answer("chuyển đơn vị"),
            {"type": "PLANNER_RESPONSE", "tool_calls": [], "content": "## Tổng kết phiên quiz **`P1-K1`**"},
        ],
    )
    res_switch = ktct_side_summary.summarize_side_session(switch_jsonl)
    assert res_switch["answered_count"] == 1
    assert res_switch["counts"]["stopped"] == 1
    assert res_switch["unanswered_trailing"] == 0
    assert res_switch["stop_trigger"] == "chuyển đơn vị"
    assert res_switch["ended_cleanly"] is True

    hanging_jsonl = _write_jsonl(
        tmp_path / "hanging.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C4 P1-K1"},
            _ask_turn("Q1: Độc quyền?"),
            _generic_answer("Liên minh lớn"),
            _ask_turn_graded("Q2: Câu đang treo chưa trả lời?", "**Chuẩn xác ✅**"),
        ],
    )
    res_hang = ktct_side_summary.summarize_side_session(hanging_jsonl)
    assert res_hang["answered_count"] == 1
    assert res_hang["unanswered_trailing"] == 1
    assert res_hang["ended_cleanly"] is False


def test_unsure_skipped_and_missing_error_type(tmp_path):
    jsonl = _write_jsonl(
        tmp_path / "unsure.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C4 P3-K4"},
            _ask_turn("Q1: Khối khu vực nào?"),
            _generic_answer("Chưa chắc — gợi ý / giải thích giúp mình"),
            _ask_turn_graded("Q2: Câu bỏ qua?", "**`Chưa chắc ⚠️`** (`P3-K4` — Cần ôn lại khối Bắc Mỹ)"),
            _generic_answer("Bỏ qua câu này"),
            _ask_turn("Q3: Tổng hợp?"),
            _generic_answer("Chỉ có 1 ý"),
            _ask_turn_graded("Q4: Tiếp theo?", "**`Đúng một phần ⚠️`** (`P3-K4` — Thiếu 2 chi tiết nhỏ)"),
            _generic_answer("Liên kết đa quốc gia"),
            {"type": "PLANNER_RESPONSE", "tool_calls": [], "content": "**Chuẩn xác ✅**"},
        ],
    )

    res = ktct_side_summary.summarize_side_session(jsonl)
    assert res["answered_count"] == 4
    assert res["counts"]["unsure"] == 1
    assert res["counts"]["skipped"] == 1
    assert res["counts"]["partial"] == 1
    assert res["counts"]["correct"] == 1
    assert res["error_types"] == {}
    assert [m["verdict"] for m in res["missed_items"]] == ["unsure", "partial"]
    assert all(m["error_type"] is None for m in res["missed_items"])


def test_session_id_resolution_corrupt_lines_and_missing_error(tmp_path):
    brain = tmp_path / "brain"
    sid = "abcd-1234"
    log_path = brain / sid / ".system_generated" / "logs" / "transcript.jsonl"
    _write_jsonl(
        log_path,
        [
            {"type": "USER_INPUT", "content": "quiz C1 P1-K1"},
            {"type": "ERROR_MESSAGE", "error": "transient timeout"},
            _ask_turn("Q1: Montchrétien năm nào?"),
            _generic_answer("1615"),
            {"type": "PLANNER_RESPONSE", "tool_calls": [], "content": "**Chuẩn xác ✅**"},
            "{broken-json-tail",
        ],
    )

    res = ktct_side_summary.summarize_side_session(sid, brain_dir=brain)
    assert res["session"] == sid
    assert res["transcript_path"] == str(log_path)
    assert res["answered_count"] == 1
    assert res["counts"]["correct"] == 1

    with pytest.raises(FileNotFoundError):
        ktct_side_summary.summarize_side_session("missing-session-id", brain_dir=brain)


def test_intermediate_tool_calls_defer_grading_and_ignore_tool_generics(tmp_path):
    jsonl = _write_jsonl(
        tmp_path / "tool_calls.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C3 P1-K11"},
            _ask_turn("Q1: Tính m' khi m=40, v=20?"),
            _generic_answer("100%"),
            {"type": "PLANNER_RESPONSE", "content": "", "tool_calls": [{"name": "run_command", "args": {"CommandLine": "econ-calc"}}]},
            {"type": "GENERIC", "content": 'Command exited with code 0.\n{"m_prime_pct": 200.0}'},
            _ask_turn_graded("Q2: Tính M khi V=50, m'=200%?", "**`Sai ❌`** (`P1-K11` — *Loại lỗi: `Formula / Sign Error`*)"),
            _generic_answer("100, nếu verified hãy dừng và tổng kết"),
            {"type": "PLANNER_RESPONSE", "content": "", "tool_calls": [{"name": "run_command", "args": {"CommandLine": "econ-calc"}}]},
            {"type": "GENERIC", "content": 'Command exited with code 0.\n{"M": 100.0}'},
            {"type": "PLANNER_RESPONSE", "tool_calls": [], "content": "**`Chuẩn xác ✅`** (`P1-K11`)"},
        ],
    )

    res = ktct_side_summary.summarize_side_session(jsonl)
    assert res["answered_count"] == 2
    assert res["counts"] == {"correct": 1, "partial": 0, "incorrect": 1, "unsure": 0, "skipped": 0, "stopped": 0}
    assert res["stop_trigger"] == "dừng và tổng kết"
    assert res["ended_cleanly"] is True
    assert len(res["missed_items"]) == 1 and res["missed_items"][0]["answer"] == "100%"


def test_stop_cue_scoping_turn1_drop_and_eof_crash(tmp_path):
    turn1_drop = _write_jsonl(
        tmp_path / "turn1_drop.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C4 P2-K2"},
            {"type": "PLANNER_RESPONSE", "tool_calls": [], "content": "Bắt đầu ngay qua bảng chọn bên dưới nhé!"},
        ],
    )
    res_drop = ktct_side_summary.summarize_side_session(turn1_drop)
    assert res_drop["total_ask_calls"] == 0
    assert res_drop["ended_cleanly"] is False

    prose_stop_word = _write_jsonl(
        tmp_path / "prose_word.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C4 P1-K1"},
            _ask_turn("Q1: Nhận định đúng?"),
            _generic_answer("Độc quyền không chỉ dừng lại ở một ngành mà lan sang lưu thông"),
            _ask_turn_graded("Q2: Tiếp?", "**Chuẩn xác ✅**"),
        ],
    )
    res_prose = ktct_side_summary.summarize_side_session(prose_stop_word)
    assert res_prose["stop_trigger"] is None
    assert res_prose["counts"]["stopped"] == 0
    assert res_prose["counts"]["correct"] == 1
    assert res_prose["unanswered_trailing"] == 1
    assert res_prose["ended_cleanly"] is False

    eof_crash = _write_jsonl(
        tmp_path / "eof_crash.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C4 P1-K1"},
            _ask_turn("Q1: Câu bị lỗi API trước khi chấm?"),
            _generic_answer("Tích tụ sản xuất, nếu verified hãy dừng và tổng kết"),
            {"type": "ERROR_MESSAGE", "error": "timeout"},
        ],
    )
    res_crash = ktct_side_summary.summarize_side_session(eof_crash)
    assert res_crash["answered_count"] == 0
    assert res_crash["counts"]["stopped"] == 0
    assert res_crash["ended_cleanly"] is False


def test_negated_praise_bold_error_type_and_english_closure(tmp_path):
    jsonl = _write_jsonl(
        tmp_path / "neg_en.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C4 P1-K3"},
            _ask_turn("Q1: Bản chất độc quyền nhà nước?"),
            _generic_answer("Nhà nước hoàn toàn tách rời tư bản"),
            {
                "type": "PLANNER_RESPONSE",
                "tool_calls": [],
                "content": (
                    "**Chưa chuẩn xác ❌** (`P1-K3`)\n\n"
                    "- Phần nhầm: Tách rời hai lực lượng.\n"
                    "- **Loại lỗi:** `Keyword Trap` — thiếu cụm \"dung hợp thành một cơ chế thống nhất\".\n\n"
                    "## Quiz Session Summary\n\n"
                    "- **Verification Verdict:** `in-progress`"
                ),
            },
        ],
    )

    res = ktct_side_summary.summarize_side_session(jsonl)
    assert res["counts"]["incorrect"] == 1
    assert res["counts"]["correct"] == 0
    assert res["error_types"] == {"Keyword Trap": 1}
    assert res["missed_items"][0]["verdict"] == "incorrect"
    assert res["summary_heading"] == "## Quiz Session Summary"
    assert res["mastery_verdict"] == "`in-progress`"


def test_prefers_transcript_full_over_truncated_transcript_for_session_id(tmp_path):
    brain = tmp_path / "brain"
    sid = "441a1c9b-a0c9-43e5-b5c0-a59d2ecafc36"
    logs_dir = brain / sid / ".system_generated" / "logs"

    common_records = [
        {"type": "USER_INPUT", "content": "<USER_REQUEST>\nquiz C4 P1-K2\n</USER_REQUEST>"},
        _ask_turn("Q1: Giá cả độc quyền là gì?"),
        _generic_answer("Bán cao mua thấp"),
    ]
    _write_jsonl(
        logs_dir / "transcript.jsonl",
        common_records
        + [
            {
                "type": "PLANNER_RESPONSE",
                "tool_calls": [],
                "content": "## Tổng kết phiên quiz **`P1-K2`**\n\n... [truncated]",
                "truncated_fields": ["content"],
            }
        ],
    )
    _write_jsonl(
        logs_dir / "transcript_full.jsonl",
        common_records
        + [
            {
                "type": "PLANNER_RESPONSE",
                "tool_calls": [],
                "content": "## Tổng kết phiên quiz **`P1-K2`**\n\n- **Phán quyết kiểm chứng:** **`P1-K2` đạt ngưỡng nắm chắc (`verified`)**",
            }
        ],
    )

    res_uuid = ktct_side_summary.summarize_side_session(sid, brain_dir=brain)
    assert res_uuid["transcript_path"].endswith("transcript_full.jsonl")
    assert "`verified`" in (res_uuid["mastery_verdict"] or "")

    res_dir = ktct_side_summary.summarize_side_session(brain / sid)
    assert res_dir["transcript_path"].endswith("transcript_full.jsonl")
    assert "`verified`" in (res_dir["mastery_verdict"] or "")


def test_positive_diagnosis_containing_sai_and_parenthesized_error_tags(tmp_path):
    jsonl = _write_jsonl(
        tmp_path / "pos_sai.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C6 P2-K6"},
            _ask_turn("Q1: Đặc trưng tự chủ?"),
            _generic_answer("Không bị lệ thuộc đường lối"),
            _ask_turn_graded(
                "Q2: Cách mạng công nghiệp là nhảy vọt yếu tố nào?",
                "**Chuẩn xác ✅** — Đúng bản chất. Ba phương án kia sai vì tự cung tự cấp làm suy yếu nội lực.",
            ),
            _generic_answer("Hình thức sở hữu TLSX"),
            _ask_turn_graded(
                "Q3: Phân biệt yếu tố sai?",
                "**Sai ❌** (`Concept Confusion` + `Keyword Trap` — `P1-K5`) — Nhầm LLSX với QHSX.",
            ),
            _generic_answer("Suy nghĩ lại"),
            {
                "type": "PLANNER_RESPONSE",
                "tool_calls": [],
                "content": "**`Chuẩn xác ✅`** (`P1-K1` — Không phải sai lầm)\n\n## Tổng kết phiên quiz",
            },
        ],
    )
    res = ktct_side_summary.summarize_side_session(jsonl)
    assert res["counts"] == {"correct": 2, "partial": 0, "incorrect": 1, "unsure": 0, "skipped": 0, "stopped": 0}
    assert res["error_types"] == {"Concept Confusion + Keyword Trap": 1}
    assert res["missed_items"][0]["error_type"] == "Concept Confusion + Keyword Trap"


def test_wrapped_diagnosis_beyond_three_lines_and_summary_tag_isolation(tmp_path):
    jsonl = _write_jsonl(
        tmp_path / "wrapped_diag.jsonl",
        [
            {"type": "USER_INPUT", "content": "quiz C2 P2-K2"},
            _ask_turn("Q1: Tính tỷ suất giá trị thặng dư khi kéo dài ngày lao động?"),
            _generic_answer("Giữ nguyên m'"),
            _ask_turn_graded(
                "Q2: Công thức giá trị mới?",
                "**Chưa chuẩn xác ❌**\n"
                "Đáp án bạn chọn đang giữ nguyên tỷ lệ cũ.\n"
                "- Bản chất: Khi thời gian lao động thặng dư tăng thêm t' thay đổi trực tiếp.\n"
                "- Lưu ý dấu hiệu: Câu hỏi đổi từ NSLĐ sang kéo dài ngày lao động.\n"
                "- Nhãn chuẩn (`Formula / Sign Error` + `Keyword Trap` — `P2-K2`) — Cần tính lại `m' = t'/t`.",
            ),
            _generic_answer("Ghi nhầm kết luận"),
            {
                "type": "PLANNER_RESPONSE",
                "tool_calls": [],
                "content": (
                    "**Sai ❌**\n"
                    "Chưa đối chiếu đúng điều kiện.\n\n"
                    "## Tổng kết phiên quiz **`P2-K2`**\n\n"
                    "- Các lỗi chính: Q1 (`Concept Confusion`) — nhắc lại bài cũ.\n"
                    "- **Phán quyết kiểm chứng:** `in-progress`"
                ),
            },
        ],
    )
    res = ktct_side_summary.summarize_side_session(jsonl)
    assert res["counts"] == {"correct": 0, "partial": 0, "incorrect": 2, "unsure": 0, "skipped": 0, "stopped": 0}
    assert res["missed_items"][0]["error_type"] == "Formula / Sign Error + Keyword Trap"
    assert res["missed_items"][1]["error_type"] is None
    assert res["error_types"] == {"Formula / Sign Error + Keyword Trap": 1}



