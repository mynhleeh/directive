from pathlib import Path

try:
    import pytest
except ImportError:
    pytest = None  # type: ignore[assignment]  # Allows running __main__ PDF integration check without pytest

import course_discovery
from course_discovery import _classify_pdf, discover_course, extract_pdf_pages, search_course


def test_discover_and_search_reorganized_text_and_trackers(tmp_path):
    cards_dir = tmp_path / "renamed_cards"
    cards_dir.mkdir()
    (cards_dir / "unit1.csv").write_text(
        "Thrashing la gi?\tDoi trang lien tuc do thieu khung trang\n"
        "PCB chua gi?\tTrang thai, PC, thanh ghi, thong tin lap lich\n",
        encoding="utf-8",
    )
    notes_dir = tmp_path / "personal_notes"
    notes_dir.mkdir()
    (notes_dir / "mistake-log.md").write_text("# Mistake Log\n", encoding="utf-8")
    (notes_dir / "study-queue.tsv").write_text(
        "id\tchapter\tquestion\tanswer\tinterval_days\tdue_date\treps\tlapses\tlast_result\n",
        encoding="utf-8",
    )
    (notes_dir / "summary.md").write_text(
        "Thrashing occurs when working set exceeds allocated frames in memory.\n",
        encoding="utf-8",
    )

    # Minor #3: duplicate trackers in sibling folders must still be categorized properly
    backup_dir = tmp_path / "zz_backup"
    backup_dir.mkdir()
    (backup_dir / "mistake-log.md").write_text("# Old Mistake Log\n", encoding="utf-8")
    (backup_dir / "study-queue.tsv").write_text(
        "id\tchapter\tquestion\tanswer\tinterval_days\tdue_date\treps\tlapses\tlast_result\n",
        encoding="utf-8",
    )

    inv = discover_course(tmp_path)
    assert len(inv["files"]) == 6
    assert inv["mistake_log_path"] == str(notes_dir / "mistake-log.md")
    assert inv["study_queue_path"] == str(notes_dir / "study-queue.tsv")

    by_rel = {item["rel_path"]: item for item in inv["files"]}
    assert by_rel["personal_notes/mistake-log.md"]["category"] == "mistake_log"
    assert by_rel["zz_backup/mistake-log.md"]["category"] == "mistake_log"
    assert by_rel["personal_notes/study-queue.tsv"]["category"] == "study_queue"
    assert by_rel["zz_backup/study-queue.tsv"]["category"] == "study_queue"

    hits = search_course(tmp_path, "thrashing", limit=5)
    assert len(hits) == 2
    assert all(len(h["snippet"]) <= 240 for h in hits)

    # Whitespace-heavy text (>240 chars) must still keep matched keyword inside snippet
    (notes_dir / "padded.md").write_text(
        ("   \t " * 120) + "Thrashing occurs after heavy leading whitespace." + (" filler" * 60) + "\n",
        encoding="utf-8",
    )
    pad_hits = [h for h in search_course(tmp_path, "thrashing", limit=10) if h["rel_path"].endswith("padded.md")]
    assert len(pad_hits) == 1 and "Thrashing" in pad_hits[0]["snippet"]

    assert _classify_pdf("buoi_4_os.pdf", "Chon dap an chua tat ca phuong an dung\nCau 1: ... A, ... B, ...") == "exam_bank"
    assert _classify_pdf("01_intro.pdf", "BAI GIANG MON HE DIEU HANH\nTai lieu tham khao: Giao trinh") == "slides"
    assert _classify_pdf("03-process-management.pdf", "Operating Systems\nProcess Management\nObjectives") == "slides"
    assert _classify_pdf("book.pdf", "GIAO TRINH HE DIEU HANH\nMUC LUC", pages=185, chars_per_page=2700) == "textbook"


def test_search_course_missing_backend_and_corrupt_files(tmp_path, monkeypatch):
    (tmp_path / "broken.pdf").write_bytes(b"")
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")

    monkeypatch.setattr(course_discovery, "_open_pdf_backend", lambda: (None, None))
    inv = discover_course(tmp_path)
    assert inv["file_count"] == 2
    with pytest.raises(RuntimeError, match="PDF backend"):
        search_course(tmp_path, "anything")


def test_discover_and_search_skip_hidden_tool_directories(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "thrashing.md").write_text("Thrashing happens when frames are insufficient.\n", encoding="utf-8")

    for hidden_rel, body in [
        (".agents/skills/doc-drill/SKILL.md", "---\nname: doc-drill\n---\nThrashing noise\n"),
        (".agents/agents/os-lecturer/agent.md", "# Agent\nThrashing\n"),
        (".agents/mistake-log.md", "| Date | Chapter |\n"),
        (".claude/skills/pdf/SKILL.md", "Thrashing in claude dir\n"),
        (".obsidian/plugins.md", "Thrashing\n"),
        (".git/hooks/README.md", "Thrashing\n"),
        ("__pycache__/junk.md", "Thrashing\n"),
    ]:
        p = tmp_path / hidden_rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")

    inv = discover_course(tmp_path)
    assert inv["file_count"] == 1
    assert inv["files"][0]["rel_path"] == "notes/thrashing.md"
    assert inv["mistake_log_path"] is None

    hits = search_course(tmp_path, "thrashing")
    assert len(hits) == 1
    assert hits[0]["rel_path"] == "notes/thrashing.md"

    # Dot-named ancestor directories ABOVE root_path must still work normally
    dot_parent = tmp_path / ".dotroot_host" / "course"
    (dot_parent / "notes").mkdir(parents=True)
    (dot_parent / "notes" / "mem.md").write_text("Paging and virtual memory.\n", encoding="utf-8")
    dot_inv = discover_course(dot_parent)
    assert dot_inv["file_count"] == 1
    assert dot_inv["files"][0]["rel_path"] == "notes/mem.md"


def test_discover_classifies_past_exam_and_course_images(tmp_path):
    past_dir = tmp_path / "exams" / "past"
    past_dir.mkdir(parents=True)
    (past_dir / "22_23-hoc_lai-01-01.jpg").write_bytes(b"\xff\xd8\xff\xe0")
    (past_dir / "19_20-cn_attt.jpeg").write_bytes(b"\xff\xd8\xff\xe0")

    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (notes_dir / "de_thi_2024.jpg").write_bytes(b"\xff\xd8\xff\xe0")
    (notes_dir / "paging_diagram.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (notes_dir / "summary.md").write_text("Virtual memory paging review.\n", encoding="utf-8")

    hidden_img = tmp_path / ".agents" / "skills" / "canvas" / "sample.png"
    hidden_img.parent.mkdir(parents=True)
    hidden_img.write_bytes(b"\x89PNG\r\n\x1a\n")

    inv = discover_course(tmp_path)
    assert inv["file_count"] == 5
    by_rel = {item["rel_path"]: item for item in inv["files"]}
    assert by_rel["exams/past/22_23-hoc_lai-01-01.jpg"]["category"] == "past_exam_image"
    assert by_rel["exams/past/19_20-cn_attt.jpeg"]["category"] == "past_exam_image"
    assert by_rel["notes/de_thi_2024.jpg"]["category"] == "past_exam_image"
    assert by_rel["notes/paging_diagram.png"]["category"] == "course_image"
    assert by_rel["notes/summary.md"]["category"] == "markdown_note"

    hits = search_course(tmp_path, "paging")
    assert len(hits) == 1 and hits[0]["rel_path"] == "notes/summary.md"


def test_discover_classifies_markdown_past_exams_and_priority(tmp_path):
    past_dir = tmp_path / "exams" / "past"
    past_dir.mkdir(parents=True)
    (past_dir / "24_25-01.md").write_text("Deadlock Banker trace problem.\n", encoding="utf-8")
    (past_dir / "23_24.jpg").write_bytes(b"\xff\xd8\xff\xe0")
    (past_dir / "priority.md").write_text("Past paper labeled priority.\n", encoding="utf-8")
    (past_dir / "README.md").write_text("# Past Exams\n", encoding="utf-8")
    (tmp_path / "exams" / "Priority.md").write_text("### Chương 3\n1. Bộ nhớ ảo\n", encoding="utf-8")
    (tmp_path / "exams" / "notes.md").write_text("Exam prep checklist.\n", encoding="utf-8")

    nested_archive_priority = tmp_path / "exams" / "archive"
    nested_archive_priority.mkdir()
    (nested_archive_priority / "priority.md").write_text("Archived priority draft.\n", encoding="utf-8")

    nested_past = tmp_path / "archive" / "EXAMS" / "PAST"
    nested_past.mkdir(parents=True)
    (nested_past / "19_20.MD").write_text("FAT16 cluster calculation.\n", encoding="utf-8")

    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (notes_dir / "priority.md").write_text("Personal study schedule.\n", encoding="utf-8")
    (notes_dir / "de_thi_notes.md").write_text("Personal de_thi study notes.\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# OS Course\n", encoding="utf-8")

    inv = discover_course(tmp_path)
    assert inv["file_count"] == 11
    by_rel = {item["rel_path"]: item["category"] for item in inv["files"]}
    assert by_rel["exams/past/24_25-01.md"] == "past_exam"
    assert by_rel["exams/past/23_24.jpg"] == "past_exam_image"
    assert by_rel["exams/past/priority.md"] == "past_exam"
    assert by_rel["exams/past/README.md"] == "readme"
    assert by_rel["exams/Priority.md"] == "exam_priority"
    assert by_rel["exams/notes.md"] == "markdown_note"
    assert by_rel["exams/archive/priority.md"] == "markdown_note"
    assert by_rel["archive/EXAMS/PAST/19_20.MD"] == "past_exam"
    assert by_rel["notes/priority.md"] == "markdown_note"
    assert by_rel["notes/de_thi_notes.md"] == "markdown_note"
    assert by_rel["README.md"] == "readme"

    deadlock_hits = search_course(tmp_path, "Banker")
    priority_hits = search_course(tmp_path, "Bộ nhớ ảo")
    fat_hits = search_course(tmp_path, "FAT16")
    assert [h["rel_path"] for h in deadlock_hits] == ["exams/past/24_25-01.md"]
    assert [h["rel_path"] for h in priority_hits] == ["exams/Priority.md"]
    assert [h["rel_path"] for h in fat_hits] == ["archive/EXAMS/PAST/19_20.MD"]


def test_discovery_search_extract_validation(tmp_path, monkeypatch):
    missing_dir = tmp_path / "missing"
    with pytest.raises(FileNotFoundError):
        discover_course(missing_dir)
    with pytest.raises(FileNotFoundError):
        search_course(missing_dir, "paging")
    with pytest.raises(ValueError, match="query"):
        search_course(tmp_path, "   ")
    with pytest.raises(ValueError, match="limit"):
        search_course(tmp_path, "paging", limit=0)
    with pytest.raises(ValueError, match="limit"):
        search_course(tmp_path, "paging", limit=True)  # type: ignore[arg-type]

    sample_pdf = tmp_path / "sample.pdf"
    sample_pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(course_discovery, "_open_pdf_backend", lambda: (None, None))
    with pytest.raises(FileNotFoundError):
        extract_pdf_pages(tmp_path / "absent.pdf", 1, 2)
    with pytest.raises(ValueError, match="max_pages"):
        extract_pdf_pages(sample_pdf, 1, 15, max_pages=10)
    with pytest.raises(ValueError, match="integer"):
        extract_pdf_pages(sample_pdf, True, 2)  # type: ignore[arg-type]
    with pytest.raises(RuntimeError, match="PDF backend"):
        extract_pdf_pages(sample_pdf, 1, 2)


def verify_pdf_with_pymupdf() -> None:
    import struct
    import tempfile
    import zlib
    import pymupdf  # type: ignore[import-not-found]
    import pypdf  # type: ignore[import-not-found]

    def _tiny_png() -> bytes:
        def chunk(tag: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
        idat = chunk(b"IDAT", zlib.compress(b"\x00\x00\x00\x00"))
        iend = chunk(b"IEND", b"")
        return b"\x89PNG\r\n\x1a\n" + ihdr + idat + iend

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        sub = root / "slides_renamed"
        sub.mkdir()

        text_pdf = sub / "mem.pdf"
        doc = pymupdf.open()
        doc.new_page().insert_text((72, 72), "Trang 1: Thrashing xay ra khi thieu khung trang")
        doc.new_page().insert_text((72, 72), "Trang 2: Working set model")
        doc.save(text_pdf)
        doc.close()

        img_pdf = sub / "onthi_scan.pdf"
        idoc = pymupdf.open()
        idoc.new_page().insert_image(pymupdf.Rect(50, 50, 150, 150), stream=_tiny_png())
        idoc.save(img_pdf)
        idoc.close()

        late_img_pdf = sub / "late_scan.pdf"
        ldoc = pymupdf.open()
        for _ in range(10):
            ldoc.new_page()
        for _ in range(2):
            ldoc.new_page().insert_image(pymupdf.Rect(50, 50, 150, 150), stream=_tiny_png())
        ldoc.save(late_img_pdf)
        ldoc.close()

        padded_pdf = sub / "padded.pdf"
        pdoc = pymupdf.open()
        pp1 = pdoc.new_page()
        for row_i in range(25):
            pp1.insert_text((72, 60 + row_i * 15), "   .   .   .   .   .   .   .   .   .   .")
        pp1.insert_textbox(
            pymupdf.Rect(72, 460, 540, 740),
            "Thrashing keyword must stay inside snippet" + (" tail" * 70),
        )
        pdoc.save(padded_pdf)
        pdoc.close()

        corrupt_pdf = sub / "corrupt.pdf"
        corrupt_pdf.write_bytes(b"not a valid pdf")

        exam_dir = root / "exam-prep"
        exam_dir.mkdir()
        nested_slide = exam_dir / "lecture_intro.pdf"
        sdoc = pymupdf.open()
        sdoc.new_page().insert_text((72, 72), "BAI GIANG MON HE DIEU HANH\nChuong 1")
        sdoc.save(nested_slide)
        sdoc.close()

        inv = discover_course(root)
        by_name = {Path(item["rel_path"]).name: item for item in inv["files"]}
        assert by_name["mem.pdf"]["pages"] == 2
        assert by_name["mem.pdf"]["image_heavy"] is False
        assert by_name["onthi_scan.pdf"]["image_heavy"] is True
        assert by_name["late_scan.pdf"]["image_heavy"] is True
        assert by_name["late_scan.pdf"]["image_count"] == 2
        assert by_name["corrupt.pdf"]["category"] == "pdf_error"
        assert by_name["lecture_intro.pdf"]["category"] == "slides"

        hits = search_course(root, "thrashing")
        assert len(hits) == 2
        assert all("Thrashing" in h["snippet"] for h in hits)

        orig_open = course_discovery._open_pdf_backend
        course_discovery._open_pdf_backend = lambda: ("pypdf", pypdf)
        try:
            inv_pypdf = discover_course(root)
            by_pypdf = {Path(item["rel_path"]).name: item for item in inv_pypdf["files"]}
            assert by_pypdf["onthi_scan.pdf"]["image_heavy"] is True
            extracted_pypdf = extract_pdf_pages(text_pdf, 1, 2)
            assert len(extracted_pypdf["pages"]) == 2
            try:
                extract_pdf_pages(corrupt_pdf, 1, 1)
                raise AssertionError("Expected RuntimeError on corrupt PDF under pypdf")
            except RuntimeError:
                pass
        finally:
            course_discovery._open_pdf_backend = orig_open

        extracted = extract_pdf_pages(text_pdf, 1, 2)
        assert len(extracted["pages"]) == 2
        assert "Working set" in extracted["pages"][1]["text"]


def test_discover_and_search_xlsx_quiz_csv_and_mcq_pdf(tmp_path):
    from quiz_exporter import export_quiz
    import zipfile

    exams_dir = tmp_path / "exams" / "generated"
    exams_dir.mkdir(parents=True)
    xlsx_path = exams_dir / "os_memory.xlsx"
    csv_path = exams_dir / "os_memory.csv"
    questions = [
        {
            "chapter": "C3-Memory",
            "difficulty": "medium",
            "question": "Belady anomaly happens in which replacement policy?",
            "options": ["OPT", "LRU", "FIFO", "LFU"],
            "correct_answer": "C",
            "explanation": "FIFO suffers from Belady's anomaly.",
            "source": "[Textbook Ch3]",
        }
    ]
    export_quiz(questions, xlsx_path)
    export_quiz(questions, csv_path)

    # Generic spreadsheet using sharedStrings.xml (like Excel/openpyxl)
    shared_xlsx = tmp_path / "notes" / "schedule.xlsx"
    shared_xlsx.parent.mkdir(parents=True)
    with zipfile.ZipFile(shared_xlsx, "w") as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/></Types>',
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Plan" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        )
        zf.writestr(
            "xl/sharedStrings.xml",
            '<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            "<si><t>Topic</t></si><si><t>Belady check</t></si></sst>",
        )
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c></row>'
            '<row r="2"><c r="A2" t="s"><v>1</v></c></row></sheetData></worksheet>',
        )

    corrupt_xlsx = tmp_path / "broken.xlsx"
    corrupt_xlsx.write_bytes(b"not a zip")

    inv = discover_course(tmp_path)
    by_rel = {item["rel_path"]: item for item in inv["files"]}
    assert by_rel["exams/generated/os_memory.xlsx"]["category"] == "quiz_xlsx"
    assert by_rel["exams/generated/os_memory.xlsx"]["sheets"] == ["Questions", "Answer_Key"]
    assert by_rel["exams/generated/os_memory.xlsx"]["row_count"] == 2
    assert by_rel["exams/generated/os_memory.csv"]["category"] == "quiz_csv"
    assert by_rel["notes/schedule.xlsx"]["category"] == "spreadsheet_xlsx"
    assert by_rel["broken.xlsx"]["category"] == "xlsx_error"

    hits = search_course(tmp_path, "belady", limit=10)
    hit_rels = {h["rel_path"] for h in hits}
    assert "exams/generated/os_memory.xlsx" in hit_rels
    assert "exams/generated/os_memory.csv" in hit_rels
    assert "notes/schedule.xlsx" in hit_rels
    assert "broken.xlsx" not in hit_rels

    assert _classify_pdf("300_questions-theory.pdf", "Contents\n1/ OS\na/ Hardware\nb/ Software") == "exam_bank"
    assert _classify_pdf("theory_bank.pdf", "Contents\n1/ He dieu hanh?\na/ A\nb/ B") == "exam_bank"


def test_discover_and_search_html_interactive_visualizers(tmp_path):
    refs = tmp_path / "references"
    refs.mkdir()
    (refs / "pager-stepper.html").write_text(
        """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Paging Simulator Lab</title>
  <style>.unusedCssSecretToken { color: red; }</style>
</head>
<body>
  <main data-kv-archetype="stepper">
    <h1>Virtual Memory TLB Stepper</h1>
    <svg viewBox="0 0 200 100"><rect x="10" y="10" width="50" height="30"/></svg>
    <button id="btn-prev">Prev</button>
    <button id="btn-next">Next</button>
    <button id="btn-reset">Reset</button>
    <label><input type="checkbox" data-kv-control="predict"> Predict</label>
  </main>
  <script>const secretVarInsideScript = "paging hidden";</script>
</body>
</html>
""",
        encoding="utf-8",
    )
    (refs / "notes-page.html").write_text(
        "<!DOCTYPE html><html><head><title>Course Syllabus Overview</title></head>"
        "<body><h1>Operating Systems Schedule</h1><p>Weekly reading plan.</p></body></html>\n",
        encoding="utf-8",
    )

    inv = discover_course(tmp_path)
    by_rel = {item["rel_path"]: item for item in inv["files"]}
    assert "references/pager-stepper.html" in by_rel
    assert by_rel["references/pager-stepper.html"]["category"] == "interactive_visualizer"
    assert by_rel["references/pager-stepper.html"]["title"] == "Paging Simulator Lab"
    assert by_rel["references/pager-stepper.html"]["archetype"] == "stepper"

    assert "references/notes-page.html" in by_rel
    assert by_rel["references/notes-page.html"]["category"] == "html_reference"
    assert by_rel["references/notes-page.html"]["title"] == "Course Syllabus Overview"

    title_hits = search_course(tmp_path, "Paging Simulator", limit=5)
    assert any(h["rel_path"] == "references/pager-stepper.html" for h in title_hits)

    heading_hits = search_course(tmp_path, "Virtual Memory TLB", limit=5)
    assert any(h["rel_path"] == "references/pager-stepper.html" for h in heading_hits)

    # Inline script/style tokens must NOT leak into HTML text search hits
    assert search_course(tmp_path, "secretVarInsideScript", limit=5) == []
    assert search_course(tmp_path, "unusedCssSecretToken", limit=5) == []


if __name__ == "__main__":
    verify_pdf_with_pymupdf()
    print("PDF integration verification PASSED")
