import csv
import xml.etree.ElementTree as ET
import zipfile

import pytest
from quiz_exporter import QUIZ_COLUMNS, export_quiz


def test_export_quiz_csv_bom_and_option_normalization(tmp_path):
    out = tmp_path / "exams" / "generated" / "os_c2.csv"
    items = [
        {
            "chapter": "C2-Process",
            "difficulty": "easy",
            "question": "PCB lưu thông tin nào (<registers> & PC)?",
            "options": ["CPU registers & PC", "Disk superblock", "FAT table", "TLB cache"],
            "correct_answer": "a",
            "explanation": "PCB giữ ngữ cảnh tiến trình.",
            "source": "[Textbook Ch2, p. 42]",
        },
        {
            "id": "Q99",
            "type": "true_false",
            "question": "User-level thread block toàn bộ tiến trình khi gọi blocking syscall.",
            "options": {"A": "Đúng", "B": "Sai"},
            "correct_answer": "A",
        },
    ]
    res = export_quiz(items, out)
    assert res["exported"] == 2
    assert res["format"] == "csv"
    assert res["layout"] == "flat"
    raw = out.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    with out.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    assert tuple(rows[0]) == QUIZ_COLUMNS
    assert rows[1] == [
        "Q01",
        "C2-Process",
        "easy",
        "mcq",
        "PCB lưu thông tin nào (<registers> & PC)?",
        "CPU registers & PC",
        "Disk superblock",
        "FAT table",
        "TLB cache",
        "A",
        "PCB giữ ngữ cảnh tiến trình.",
        "[Textbook Ch2, p. 42]",
    ]
    assert rows[2][:10] == [
        "Q99",
        "",
        "",
        "true_false",
        "User-level thread block toàn bộ tiến trình khi gọi blocking syscall.",
        "Đúng",
        "Sai",
        "",
        "",
        "A",
    ]


def test_export_quiz_xlsx_split_and_flat_valid_ooxml_and_xml_safety(tmp_path):
    split_out = tmp_path / "os_quiz.xlsx"
    items = {
        "title": "OS Memory Quiz",
        "questions": [
            {
                "chapter": "C3-Memory",
                "difficulty": "medium",
                "question": "Check `a[i][j]` & page fault < 3\x00\x0b?",
                "option_a": "Row-major\nsequential",
                "option_b": "Column-major",
                "option_c": "Random",
                "option_d": "Static",
                "correct_answer": "A, C",
                "explanation": "C stores 2D arrays row-major.",
                "source": "[Slide Ch3]",
            }
        ],
    }
    res_split = export_quiz(items, split_out)
    assert res_split["format"] == "xlsx"
    assert res_split["layout"] == "split"
    assert res_split["sheets"] == ["Questions", "Answer_Key"]

    with zipfile.ZipFile(split_out) as zf:
        names = set(zf.namelist())
        assert {
            "[Content_Types].xml",
            "_rels/.rels",
            "xl/workbook.xml",
            "xl/_rels/workbook.xml.rels",
            "xl/styles.xml",
            "xl/worksheets/sheet1.xml",
            "xl/worksheets/sheet2.xml",
        } <= names
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        sheet_names = [el.attrib["name"] for el in wb.iter() if el.tag.endswith("}sheet")]
        assert sheet_names == ["Questions", "Answer_Key"]

        s1_root = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
        s1_texts = [el.text or "" for el in s1_root.iter() if el.tag.endswith("}t")]
        assert "learner_answer" in s1_texts
        assert "Row-major\nsequential" in s1_texts
        assert "Check `a[i][j]` & page fault < 3?" in s1_texts
        assert "C stores 2D arrays row-major." not in s1_texts
        assert any(el.attrib.get("ySplit") == "1" for el in s1_root.iter() if el.tag.endswith("}pane"))

        s2_root = ET.fromstring(zf.read("xl/worksheets/sheet2.xml"))
        s2_texts = [el.text or "" for el in s2_root.iter() if el.tag.endswith("}t")]
        assert s2_texts == [
            "id",
            "correct_answer",
            "explanation",
            "source",
            "Q01",
            "A,C",
            "C stores 2D arrays row-major.",
            "[Slide Ch3]",
        ]

    flat_out = tmp_path / "os_flat.xlsx"
    res_flat = export_quiz(items, flat_out, layout="flat")
    assert res_flat["format"] == "xlsx"
    assert res_flat["layout"] == "flat"
    assert res_flat["sheets"] == ["Quiz"]
    with zipfile.ZipFile(flat_out) as zf:
        wb_flat = ET.fromstring(zf.read("xl/workbook.xml"))
        assert [el.attrib["name"] for el in wb_flat.iter() if el.tag.endswith("}sheet")] == ["Quiz"]
        s1_flat = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
        flat_texts = [el.text or "" for el in s1_flat.iter() if el.tag.endswith("}t")]
        assert tuple(flat_texts[:12]) == QUIZ_COLUMNS
        assert "A,C" in flat_texts


def test_export_quiz_validation_and_overwrite_guard(tmp_path):
    valid = [{"question": "Q?", "options": ["Opt1", "Opt2"], "correct_answer": "A"}]
    csv_out = tmp_path / "q.csv"
    export_quiz(valid, csv_out)
    with pytest.raises(FileExistsError):
        export_quiz(valid, csv_out, overwrite=False)
    export_quiz(valid, csv_out, overwrite=True)

    with pytest.raises(ValueError, match="empty"):
        export_quiz([], tmp_path / "empty.csv")
    with pytest.raises(ValueError, match="split"):
        export_quiz(valid, tmp_path / "bad.csv", layout="split")
    with pytest.raises(ValueError, match="correct_answer"):
        export_quiz([{"question": "Q?", "options": ["Opt1", "Opt2"], "correct_answer": "D"}], tmp_path / "bad2.csv")
    with pytest.raises(ValueError, match="correct_answer"):
        export_quiz([{"question": "Q?", "options": ["Opt1", "Opt2"], "correct_answer": True}], tmp_path / "bad3.csv")
    with pytest.raises(ValueError, match="options"):
        export_quiz([{"question": "Q?", "options": ["OnlyOne"], "correct_answer": "A"}], tmp_path / "bad4.csv")
    with pytest.raises(ValueError, match="format"):
        export_quiz(valid, tmp_path / "bad.txt")
    with pytest.raises(ValueError, match="overwrite"):
        export_quiz(valid, tmp_path / "bad_ow.csv", overwrite="yes")  # type: ignore[arg-type]
