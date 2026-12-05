"""Unit tests for Azota-cloned Markdown MCQ bank parser and sampler (ktct_nqc)."""

from __future__ import annotations

from pathlib import Path
import pytest

from ktct_nqc import parse_nqc_file, query_nqc_bank


def test_parse_nqc_file_variants_multiline_and_warnings(tmp_path):
    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir(parents=True)
    ch1 = nqc_dir / "chapter1.md"
    ch1.write_text(
        "---\n"
        "url: https://azota.vn/de-thi/4th9xo\n"
        "---\n\n"
        "# Chương 1: ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP\n\n"
        "Câu 1: Dòng 1 của câu hỏi\n"
        "dòng 2 tiếp theo:\n"
        "A. Lựa chọn A\n"
        "*B. Lựa chọn B\n"
        "C. Lựa chọn C\n"
        "D. Lựa chọn D\n\n"
        "Cau 2. Câu có nhiều đáp án đúng và ngoặc tròn:\n"
        "*A) Ý 1\n"
        "B) Ý 2\n"
        "*C) Ý 3\n\n"
        "Câu 3: Câu thiếu dấu sao:\n"
        "A. Một\n"
        "B. Hai\n\n"
        "Câu 4: Câu chỉ có một phương án:\n"
        "*A. Duy nhất\n",
        encoding="utf-8",
    )

    parsed = parse_nqc_file(ch1, root_path=tmp_path)
    assert parsed["rel_path"] == "mcqs/nqc/chapter1.md"
    assert parsed["source_url"] == "https://azota.vn/de-thi/4th9xo"
    assert parsed["chapter"] == 1
    assert parsed["chapter_heading"] == "Chương 1: ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP"
    assert parsed["question_count"] == 4

    q1, q2, q3, q4 = parsed["questions"]
    assert q1["question_number"] == 1
    assert q1["stem"] == "Dòng 1 của câu hỏi dòng 2 tiếp theo:"
    assert q1["options"] == {"A": "Lựa chọn A", "B": "Lựa chọn B", "C": "Lựa chọn C", "D": "Lựa chọn D"}
    assert q1["correct_answers"] == ["B"]
    assert q1["warnings"] == []

    assert q2["question_number"] == 2
    assert q2["correct_answers"] == ["A", "C"]
    assert q2["warnings"] == []

    assert q3["correct_answers"] == []
    assert "no_marked_answer" in q3["warnings"]

    assert q4["correct_answers"] == ["A"]
    assert "fewer_than_two_options" in q4["warnings"]


def test_parse_nqc_file_supports_bold_markdown_question_headers(tmp_path):
    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir(parents=True)
    bold_md = nqc_dir / "chapter2.md"
    bold_md.write_text(
        "# Chương 2: HÀNG HÓA\n\n"
        "**Câu 1:** Sản xuất hàng hóa là\n"
        "A. Tự tiêu dùng\n"
        "*B. Trao đổi, mua bán\n\n"
        "**Cau 2**: Mục đích?\n"
        "*A. Lưu thông\n"
        "B. Tích trữ\n",
        encoding="utf-8",
    )

    parsed = parse_nqc_file(bold_md, root_path=tmp_path)
    assert parsed["chapter"] == 2
    assert parsed["question_count"] == 2
    assert parsed["questions"][0]["stem"] == "Sản xuất hàng hóa là"
    assert parsed["questions"][0]["correct_answers"] == ["B"]
    assert parsed["questions"][1]["stem"] == "Mục đích?"
    assert parsed["questions"][1]["correct_answers"] == ["A"]


def test_query_nqc_bank_filtering_sampling_and_empty_dir(tmp_path):
    (tmp_path / "mcqs").mkdir()
    empty_res = query_nqc_bank(tmp_path)
    assert empty_res["file_count"] == 0
    assert empty_res["total_questions"] == 0
    assert empty_res["returned_count"] == 0
    assert empty_res["questions"] == []

    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir()
    (nqc_dir / "chapter1.md").write_text(
        "# Chương 1: PHƯƠNG PHÁP\n\n"
        "Câu 1: Trừu tượng hóa khoa học là gì?\n*A. Gạt bỏ ngẫu nhiên\nB. Ngẫu nhiên hóa\n\n"
        "Câu 2: Năm 1615 có sự kiện gì?\nA. Adam Smith\n*B. Montchrétien\n\n"
        "Câu 3: Phương pháp trừu tượng hóa đòi hỏi gì?\n*A. Tách dấu hiệu bền vững\nB. Sao chép hiện tượng\n",
        encoding="utf-8",
    )
    (nqc_dir / "chapter2.md").write_text(
        "# Chương 2: HÀNG HÓA\n\n"
        "Câu 1: Lao động trừu tượng tạo ra gì?\nA. Giá trị sử dụng\n*B. Giá trị hàng hóa\n",
        encoding="utf-8",
    )

    ch1_all = query_nqc_bank(tmp_path, chapter=1)
    assert ch1_all["file_count"] == 2
    assert ch1_all["total_questions"] == 4
    assert ch1_all["matched_count"] == 3

    vi_filtered = query_nqc_bank(tmp_path, chapter=1, query="trừu tượng")
    assert vi_filtered["matched_count"] == 2
    assert [q["question_number"] for q in vi_filtered["questions"]] == [1, 3]

    s1 = query_nqc_bank(tmp_path, chapter=1, sample=2, seed=42)
    s2 = query_nqc_bank(tmp_path, chapter=1, sample=2, seed=42)
    assert s1["returned_count"] == 2
    assert [q["question_number"] for q in s1["questions"]] == [q["question_number"] for q in s2["questions"]]

    oversized = query_nqc_bank(tmp_path, chapter=1, sample=99, seed=7)
    assert oversized["returned_count"] == 3

    limited = query_nqc_bank(tmp_path, query="trừu tượng", limit=1)
    assert limited["matched_count"] == 3
    assert limited["returned_count"] == 1

    with pytest.raises(FileNotFoundError):
        query_nqc_bank(tmp_path, file_filter="mcqs/nqc/missing.md")
    with pytest.raises(FileNotFoundError):
        query_nqc_bank(tmp_path / "no_such_dir")


def test_query_nqc_bank_rejects_bool_and_non_positive_ints(tmp_path):
    (tmp_path / "mcqs" / "nqc").mkdir(parents=True)
    for kwargs in [
        {"limit": True},
        {"limit": 0},
        {"sample": False},
        {"sample": -1},
        {"chapter": 0},
        {"chapter": True},
        {"seed": True},
    ]:
        with pytest.raises(ValueError):
            query_nqc_bank(tmp_path, **kwargs)  # type: ignore[arg-type]
