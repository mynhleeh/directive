"""Unit tests and PyMuPDF integration checks for unified KTCT MCQ bank parser (ktct_mcq_bank)."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from typing import Any

try:
    import pytest
except ImportError:
    pytest = None  # type: ignore[assignment]  # Allows running __main__ PyMuPDF check under system Python

import ktct_mcq_bank
from ktct_mcq_bank import (
    extract_visual_keys_from_page_data,
    parse_465_chapter_pages,
    query_mcq_bank,
)


def test_parse_465_text_shared_answer_page_and_multicolumn_table():
    pages = [
        (
            "465 Câu Trắc nghiệm KTCT\n"
            "Scan to open on Studeersnel\n"
            "Downloaded by Tester (test@example.com)\n"
            "CHƯƠNG 2\n"
            "HÀNG HÓA, THỊ TRƯỜNG\n"
            "Câu 1: Sản xuất hàng hóa là\n"
            "A. Tự cấp tự túc\n"
            "B. Trao đổi mua bán\n"
            "C. Tích trữ\n"
            "D. Trao đổi, mua bán\n"
        ),
        (
            "Câu 105: Khuyết tật KTTT gồm:\n"
            "A. Ý 1\n"
            "B. Ý 2\n"
            "C. Ý 3\n"
            "D. Tiềm ẩn rủi ro khủng hoảng\n"
            "ĐÁP ÁN CHƯƠNG 2\n"
            "Câu 1\nD\nCâu 105\nD\n"
            "lOMoARcPSD|67111989\n"
        ),
    ]

    records = parse_465_chapter_pages(pages)
    assert len(records) == 2
    q1, q105 = records
    assert q1["source_bank"] == "465"
    assert q1["chapter"] == 2
    assert q1["question_number"] == 1
    assert q1["correct_answers"] == ["D"]
    assert q1["key_extraction_method"] == "answer_table"

    assert q105["question_number"] == 105
    assert q105["options"]["D"] == "Tiềm ẩn rủi ro khủng hoảng"
    assert "ĐÁP ÁN" not in q105["options"]["D"]
    assert q105["correct_answers"] == ["D"]


def test_bbox_key_extractors_and_chapter_unmapped_filtering(tmp_path):
    # Test 1-6.pdf yellow highlight + red text geometry across multi-line option
    pages_16: list[dict[str, Any]] = [
        {
            "page_num": 3,
            "lines": [
                {"bbox": (50.0, 40.0, 220.0, 55.0), "text": "Chương 1: ĐỐI TƯỢNG", "colors": [0x0]},
                {"bbox": (50.0, 70.0, 320.0, 85.0), "text": "Câu 1. Thuật ngữ xuất hiện năm nào?", "colors": [0x0]},
                {"bbox": (60.0, 95.0, 140.0, 110.0), "text": "A. 1610", "colors": [0x0]},
                {"bbox": (60.0, 115.0, 140.0, 130.0), "text": "B. 1615", "colors": [0x0]},
                {"bbox": (60.0, 135.0, 140.0, 150.0), "text": "C. 1612", "colors": [0x0]},
                {"bbox": (50.0, 165.0, 340.0, 180.0), "text": "Câu 2. Lợi ích kinh tế là động lực:", "colors": [0x0]},
                {"bbox": (60.0, 185.0, 300.0, 200.0), "text": "a. Phụ thuộc", "colors": [0x0]},
                {"bbox": (60.0, 205.0, 300.0, 220.0), "text": "b. Quyết định trực tiếp", "colors": [0xFF0000]},
                {"bbox": (60.0, 225.0, 300.0, 240.0), "text": "và gián tiếp", "colors": [0xFF0000]},
            ],
            "yellow_rects": [(58.0, 114.0, 142.0, 131.0)],
            "underline_rects": [],
        }
    ]
    res_16 = extract_visual_keys_from_page_data(pages_16, source_bank="1-6")
    assert len(res_16) == 2
    assert res_16[0]["chapter"] == 1 and res_16[0]["correct_answers"] == ["B"]
    assert res_16[1]["correct_answers"] == ["B"]
    assert "và gián tiếp" in res_16[1]["options"]["B"]

    # Test 689.pdf black underline geometry (flat unmapped chapter=None)
    pages_689: list[dict[str, Any]] = [
        {
            "page_num": 2,
            "lines": [
                {"bbox": (50.0, 60.0, 300.0, 75.0), "text": "Câu 1. Ai nêu thuật ngữ KTCT?", "colors": [0x0]},
                {"bbox": (60.0, 85.0, 250.0, 100.0), "text": "a. A. Montchrétien", "colors": [0x0]},
                {"bbox": (60.0, 105.0, 250.0, 120.0), "text": "b. W. Petty", "colors": [0x0]},
            ],
            "yellow_rects": [],
            "underline_rects": [(60.0, 100.5, 72.0, 101.2)],
        }
    ]
    res_689 = extract_visual_keys_from_page_data(pages_689, source_bank="689")
    assert len(res_689) == 1
    assert res_689[0]["chapter"] is None
    assert res_689[0]["correct_answers"] == ["A"]
    assert res_689[0]["key_extraction_method"] == "underline_vector"

    # Test query_mcq_bank with nqc + deterministic sampling + invalid source guard
    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir(parents=True)
    (nqc_dir / "chapter1.md").write_text(
        "# Chương 1: ĐỐI TƯỢNG\n\nCâu 1: Năm 1615?\n*A. Montchrétien\nB. Smith\n\nCâu 2: Trừu tượng hóa?\nA. Ngẫu nhiên\n*B. Bền vững\n",
        encoding="utf-8",
    )
    out = query_mcq_bank(tmp_path, sources=["nqc"], chapter=1, sample=1, seed=42)
    assert out["returned_count"] == 1
    assert out["questions"][0]["source_bank"] == "nqc"
    assert out["questions"][0]["key_extraction_method"] == "markdown_asterisk"

    with pytest.raises(ValueError, match="Unsupported source"):
        query_mcq_bank(tmp_path, sources=["invalid"])


def test_chapter_excludes_unmapped_689_unless_flag_set(tmp_path, monkeypatch):
    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir(parents=True)
    (nqc_dir / "chapter1.md").write_text(
        "# Chương 1: ĐỐI TƯỢNG\n\nCâu 1: Địa tô là gì?\n*A. Phần giá trị thặng dư\nB. Lợi nhuận\n",
        encoding="utf-8",
    )
    fake_689 = [
        {
            "source_bank": "689",
            "source_file": "mcqs/689.pdf",
            "chapter": None,
            "chapter_heading": None,
            "question_number": 412,
            "stem": "Địa tô chênh lệch I thu được trên loại ruộng đất nào?",
            "options": {"A": "Tốt và trung bình", "B": "Xấu nhất"},
            "correct_answers": ["A"],
            "key_extraction_method": "underline_vector",
            "warnings": [],
        }
    ]
    monkeypatch.setattr(ktct_mcq_bank, "_load_pdf_bank", lambda path, bank, root_path: fake_689 if bank == "689" else [])
    (tmp_path / "mcqs" / "689.pdf").write_bytes(b"%PDF-stub")

    excluded = query_mcq_bank(tmp_path, sources=["nqc", "689"], chapter=1)
    assert excluded["matched_count"] == 1
    assert [q["source_bank"] for q in excluded["questions"]] == ["nqc"]

    included = query_mcq_bank(tmp_path, sources=["nqc", "689"], chapter=1, include_unmapped=True)
    assert included["matched_count"] == 2
    assert {q["source_bank"] for q in included["questions"]} == {"nqc", "689"}

    queried_all = query_mcq_bank(tmp_path, sources=["nqc", "689"], query="Địa tô")
    assert queried_all["matched_count"] == 2


def test_unsorted_lines_punctuation_inline_dual_options_stroked_underlines_and_465_quirks():
    # 1. 465.pdf: numbered Q without 'Câu' (28.) + repeated 'A.' scholar hint before real 'A.'
    pages_465 = [
        (
            "CHƯƠNG 5\n"
            "Câu 16: Chọn đáp án đúng: Trong những nhà tư tưởng sau, ai là nhà kinh tế?\n"
            "A. Smith, W. Petty, D. Recardo\n"
            "A. C. Mác\n"
            "B. A. Smith\n"
            "C. D. Ricardo\n"
            "D. W. Petty\n"
            "Câu 27: Chọn câu đúng?\n"
            "A. Ý A27\nB. Ý B27\nC. Ý C27\nD. Ý D27\n"
            "28. Đặc trưng nào phản ánh thuộc tính định hướng XHCN?\n"
            "A. về mục tiêu\n"
            "B. về quan hệ gắn tăng trưởng với công bằng xã hội\n"
            "C. về phân phối\n"
            "D. về quản lý\n"
            "ĐÁP ÁN CHƯƠNG 5\n"
            "Câu 16\nA\nCâu 27\nD\nCâu 28\nB\n"
        )
    ]
    r465 = parse_465_chapter_pages(pages_465)
    assert [q["question_number"] for q in r465] == [16, 27, 28]
    assert r465[0]["options"]["A"] == "C. Mác"
    assert "Smith" in r465[0]["stem"]
    assert r465[1]["options"]["D"] == "Ý D27" and r465[1]["correct_answers"] == ["D"]
    assert r465[2]["correct_answers"] == ["B"]

    # 2. 1-6.pdf: unsorted dict lines (patched yellow line emitted first), comma/no-punct options, inline dual options
    pages_16: list[dict[str, Any]] = [
        {
            "page_num": 92,
            "lines": [
                # Out-of-order y=315 emitted before y=115!
                {"bbox": (21.5, 315.0, 260.0, 330.0), "text": "A. Cách mạng công nghiệp lần thứ nhất", "colors": [0x0]},
                {"bbox": (21.5, 83.0, 260.0, 98.0), "text": "Chương 6: CÔNG NGHIỆP HÓA", "colors": [0x0]},
                {"bbox": (21.5, 115.0, 320.0, 130.0), "text": "Câu 4. Tiền đề CMCN lần 1?", "colors": [0x0]},
                {"bbox": (21.5, 145.0, 140.0, 160.0), "text": "A. Dệt vải", "colors": [0x0]},
                {"bbox": (345.5, 145.0, 440.0, 160.0), "text": "B. Cơ khí", "colors": [0x0]},
                {"bbox": (21.5, 175.0, 140.0, 190.0), "text": "C. Tự động", "colors": [0x0]},
                {"bbox": (345.5, 175.0, 440.0, 190.0), "text": "D, Hóa chất", "colors": [0x0]},
                {"bbox": (21.5, 235.0, 320.0, 250.0), "text": "Câu 5. Chuyển lao động thủ công sang máy móc?", "colors": [0x0]},
                {"bbox": (21.5, 345.0, 260.0, 360.0), "text": "B Công nghiệp hóa", "colors": [0x0]},
                {"bbox": (21.5, 375.0, 260.0, 390.0), "text": "C Tự động hóa", "colors": [0x0]},
                # Inline dual option line with yellow highlight ONLY on right half (C.)
                {"bbox": (21.5, 420.0, 360.0, 435.0), "text": "Câu 6. Chọn câu đúng?", "colors": [0x0]},
                {"bbox": (21.5, 450.0, 220.0, 465.0), "text": "A. Ý một", "colors": [0x0]},
                {"bbox": (21.5, 480.0, 500.0, 495.0), "text": "B. Ý hai. C. Ý ba đúng.", "colors": [0x0]},
                {"bbox": (21.5, 510.0, 220.0, 525.0), "text": "D. Ý bốn", "colors": [0x0]},
            ],
            "yellow_rects": [(20.0, 144.0, 130.0, 161.0), (20.0, 314.0, 250.0, 331.0), (260.0, 479.0, 495.0, 496.0)],
            "underline_rects": [],
        }
    ]
    r16 = extract_visual_keys_from_page_data(pages_16, source_bank="1-6")
    assert [q["question_number"] for q in r16] == [4, 5, 6]
    assert r16[0]["options"]["D"] == "Hóa chất" and r16[0]["correct_answers"] == ["A"]
    assert r16[1]["options"]["A"] == "Cách mạng công nghiệp lần thứ nhất"
    assert r16[1]["options"]["B"] == "Công nghiệp hóa" and r16[1]["options"]["C"] == "Tự động hóa"
    assert r16[1]["correct_answers"] == ["A"]
    assert r16[2]["options"]["B"] == "Ý hai." and r16[2]["options"]["C"] == "Ý ba đúng."
    assert r16[2]["correct_answers"] == ["C"]


def test_unit_filter_comma_or_and_balanced(tmp_path):
    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir(parents=True)
    (nqc_dir / "chapter3.md").write_text(
        "# Chương 3\n\nCâu 1: Tư bản bất biến là gì?\n*A. c\nB. v\n\n"
        "Câu 2: Tư bản khả biến là gì?\nA. c\n*B. v\n\n"
        "Câu 3: Địa tô tuyệt đối?\n*A. x\nB. y\n",
        encoding="utf-8",
    )

    comma = query_mcq_bank(tmp_path, sources=["nqc"], query="tư bản bất biến,tư bản khả biến")
    assert comma["matched_count"] == 2

    with pytest.raises(ValueError):
        query_mcq_bank(tmp_path, sources=["nqc"], unit="C3 P1-K5", chapter=2)

    unit = query_mcq_bank(tmp_path, sources=["nqc"], unit="C3 P1-K5")
    assert unit["matched_count"] == 2
    assert all(question["chapter"] == 3 for question in unit["questions"])

    bare = query_mcq_bank(tmp_path, sources=["nqc"], unit="P1-K5", chapter=3)
    assert bare["matched_count"] == unit["matched_count"]

    with pytest.raises(ValueError):
        query_mcq_bank(tmp_path, sources=["nqc"], unit="C9 P9-K9")

    zero_keyword = query_mcq_bank(tmp_path, sources=["nqc"], unit="C3 P1-K11")
    assert zero_keyword["matched_count"] == 0 and zero_keyword["returned_count"] == 0

    balanced = query_mcq_bank(tmp_path, sources=["nqc"], sample=2, seed=1, balanced=True)
    assert balanced["returned_count"] == 2


def test_balanced_sample_gives_small_bank_its_share():
    items: list[dict[str, Any]] = [{"source_bank": "nqc", "question_number": n} for n in range(10)]
    items += [{"source_bank": "689", "question_number": n} for n in range(2)]

    picked = ktct_mcq_bank._balanced_sample(items, 4, seed=1)

    assert len(picked) == 4
    assert sum(1 for item in picked if item["source_bank"] == "689") == 2


if __name__ == "__main__":
    live_root = Path(r"G:\My Drive\02-modules\kinh-te-chinh-tri-mac-lenin")
    res_all = query_mcq_bank(live_root)
    print("Bank totals:", res_all["by_bank"], "total=", res_all["total_questions"])
    assert res_all["by_bank"]["nqc"] == 446
    assert res_all["by_bank"]["465"] >= 450
    assert res_all["by_bank"]["689"] >= 680
    assert res_all["by_bank"]["1-6"] >= 430
    print("PyMuPDF real MCQ-bank integration verification PASSED")
