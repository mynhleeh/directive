"""Unit tests and PyMuPDF integration checks for KTCT course discovery and PDF inspection."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shutil
import tempfile

try:
    import pytest
except ImportError:
    pytest = None  # type: ignore[assignment]  # Allows running __main__ PyMuPDF check under system Python

import ktct_discovery
from ktct_discovery import _classify_pdf, discover_course, extract_pdf_pages, render_pdf_pages, search_course


def _make_text_workspace(tmp_path: Path) -> None:
    (tmp_path / "project.gdoc").write_text('{"doc_id":"ignored"}', encoding="utf-8")
    (tmp_path / "README.md").write_text("---\nname: ktct\n---\n", encoding="utf-8")
    (tmp_path / ".agents" / "rules").mkdir(parents=True)
    (tmp_path / ".agents" / "rules" / "secret.md").write_text("gia tri thang du", encoding="utf-8")
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "chuong3.md").write_text("Ty suat gia tri thang du m' = m/v * 100%.\n", encoding="utf-8")


def test_discover_ignores_project_gdoc_and_hidden_dirs(tmp_path):
    _make_text_workspace(tmp_path)
    (tmp_path / "mcqs").mkdir()
    (tmp_path / "mcqs" / "689.pdf").write_bytes(b"")
    (tmp_path / "mcqs" / "1-6.pdf").write_bytes(b"")
    (tmp_path / "coursebook.pdf").write_bytes(b"")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "mistake-log.md").write_text("# Log\n", encoding="utf-8")
    (tmp_path / "docs" / "study-queue.tsv").write_text("question\tanswer\n", encoding="utf-8")
    (tmp_path / "knowledge-logs").mkdir()
    (tmp_path / "knowledge-logs" / "c1-p1.md").write_text(
        "---\nchapter: 1\npart: 1\ntitle: \"Phan 1\"\nstatus: verified\nverified_units: \"12/12\"\nlast_reviewed: 2026-12-03\n---\n"
        "# Log\n\n## 3. Nhật ký Lỗi, Từ khóa & Cặp bẫy\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi | Chuẩn | Nguồn |\n| --- | --- | --- | --- | --- | --- |\n"
        "| 2026-12-03 | K3 | Keyword | A | B | C1 |\n\n"
        "### Cặp bẫy & So sánh\n\n| Bẫy | Bản chất |\n| --- | --- |\n| Trap 1 | Note 1 |\n",
        encoding="utf-8",
    )

    (tmp_path / "knowledge-logs" / "c9-unclosed.md").write_text("---\nchapter: 9\nstatus: verified\n", encoding="utf-8")
    (tmp_path / "knowledge-logs" / "c9-nulls.md").write_text(
        "---\nchapter: 2\ntitle: null\ndepth_policy: ~\nstatus: verified\n---\n"
        "# Empty Error Sec\n\n## 3. Nhật ký Lỗi\n\nChưa có lỗi.\n\n"
        "### Bảng bẫy\n\n| Ngày | Lỗi |\n| --- | --- |\n| 2026-12-04 | Trap |\n",
        encoding="utf-8",
    )

    inv = discover_course(tmp_path)
    rels = {f["rel_path"]: f for f in inv["files"]}
    assert "project.gdoc" not in rels
    assert ".agents/rules/secret.md" not in rels
    assert "README.md" in rels
    assert "notes/chuong3.md" in rels
    assert rels["knowledge-logs/c1-p1.md"]["category"] == "knowledge_log"
    assert rels["knowledge-logs/c1-p1.md"]["status"] == "verified"
    assert rels["knowledge-logs/c1-p1.md"]["error_count"] == 1
    assert rels["knowledge-logs/c9-unclosed.md"]["status"] is None and rels["knowledge-logs/c9-unclosed.md"]["chapter"] is None
    assert rels["knowledge-logs/c9-nulls.md"]["title"] is None and rels["knowledge-logs/c9-nulls.md"]["depth_policy"] is None
    assert rels["knowledge-logs/c9-nulls.md"]["error_count"] == 0 and rels["knowledge-logs/c9-nulls.md"]["has_date_column"] is False
    assert len(inv["knowledge_logs"]) == 3
    assert inv["mistake_log_path"].endswith("mistake-log.md")
    assert inv["study_queue_path"].endswith("study-queue.tsv")

    summary = ktct_discovery.summarize_knowledge_logs(tmp_path)
    assert summary["total_logs"] == 3 and summary["verified_count"] == 2 and summary["total_errors"] == 1

    assert _classify_pdf("coursebook.pdf", "GIAO TRINH KINH TE CHINH TRI", pages=263, chars_per_page=1400) == "textbook"
    assert _classify_pdf("689.pdf", "Cau 1. Thuat ngu?\na. 1610", rel_path="mcqs/689.pdf") == "exam_bank"
    assert _classify_pdf("1-6.pdf", "Chuong 1\nCau 1. Kinh te?", rel_path="mcqs/1-6.pdf") == "exam_bank"

    text_only = tmp_path / "text_only"
    text_only.mkdir()
    _make_text_workspace(text_only)
    hits = search_course(text_only, "gia tri thang du", limit=5)
    assert len(hits) == 1
    assert hits[0]["rel_path"] == "notes/chuong3.md"


def test_render_pages_bounds_and_temp_isolation(tmp_path, monkeypatch):
    pdf_path = tmp_path / "course.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")

    class _FakePixmap:
        def save(self, out_file: str) -> None:
            Path(out_file).write_bytes(b"\x89PNG\r\n\x1a\n")

    class _FakePage:
        def get_pixmap(self, dpi: int = 150) -> _FakePixmap:
            assert dpi == 150
            return _FakePixmap()

    class _FakeDoc:
        def __len__(self) -> int:
            return 4

        def __getitem__(self, idx: int) -> _FakePage:
            return _FakePage()

        def close(self) -> None:
            pass

    class _FakePyMuPDF:
        @staticmethod
        def open(path: Path) -> _FakeDoc:
            return _FakeDoc()

    monkeypatch.setattr(ktct_discovery, "_open_pdf_backend", lambda: _FakePyMuPDF)

    res = render_pdf_pages(pdf_path, 2, 3)
    try:
        assert res["rendered_count"] == 2
        assert len(res["images"]) == 2
        for img in res["images"]:
            p = Path(img["image_path"])
            assert p.is_file()
            assert not p.is_relative_to(tmp_path)
    finally:
        shutil.rmtree(res["out_dir"], ignore_errors=True)

    with pytest.raises(ValueError, match="max_pages"):
        render_pdf_pages(pdf_path, 1, 4, max_pages=3)
    with pytest.raises(ValueError, match="1 <= start <= end"):
        render_pdf_pages(pdf_path, 3, 1)
    with pytest.raises(ValueError, match="dpi"):
        render_pdf_pages(pdf_path, 1, 1, dpi=600)
    with pytest.raises(FileNotFoundError):
        extract_pdf_pages(tmp_path / "missing.pdf", 1, 1)


def test_search_and_pages_validation_and_missing_backend(tmp_path, monkeypatch):
    (tmp_path / "broken.pdf").write_bytes(b"")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "notes.md").write_text("Gia tri thang du tuong doi va tuyet doi.\n", encoding="utf-8")

    with pytest.raises(ValueError, match="query"):
        search_course(tmp_path, "   ")
    with pytest.raises(ValueError, match="limit"):
        search_course(tmp_path, "tuong doi", limit=True)  # type: ignore[arg-type]

    monkeypatch.setattr(ktct_discovery, "_open_pdf_backend", lambda: None)
    inv = discover_course(tmp_path)
    assert inv["file_count"] == 2
    assert inv["pdf_backend"] is None
    with pytest.raises(RuntimeError, match="pymupdf"):
        search_course(tmp_path, "anything")
    with pytest.raises(RuntimeError, match="pymupdf"):
        render_pdf_pages(tmp_path / "broken.pdf", 1, 1)


def test_course_discovery_mocked_pdf_classification_and_pages(tmp_path, monkeypatch):
    (tmp_path / "coursebook.pdf").write_bytes(b"%PDF")
    (tmp_path / "mcqs").mkdir()
    (tmp_path / "mcqs" / "1-6.pdf").write_bytes(b"%PDF")

    class _FakePage:
        def __init__(self, txt: str, imgs: int = 0) -> None:
            self._txt = txt
            self._imgs = imgs

        def get_text(self, mode: str = "text") -> str:
            return self._txt

        def get_images(self) -> list[int]:
            return list(range(self._imgs))

    class _FakeDoc:
        def __init__(self, pages: list[_FakePage]) -> None:
            self._pages = pages

        def __len__(self) -> int:
            return len(self._pages)

        def __getitem__(self, idx: int) -> _FakePage:
            return self._pages[idx]

        def close(self) -> None:
            pass

    class _FakePyMuPDF:
        @staticmethod
        def open(path: Path) -> _FakeDoc:
            if path.name == "coursebook.pdf":
                return _FakeDoc([_FakePage(f"GIAO TRINH Trang {i + 1}", imgs=1 if i == 0 else 0) for i in range(90)])
            return _FakeDoc([_FakePage("Cau 1. Khai niem?\nA. A", imgs=2), _FakePage("Cau 2. Tiep?", imgs=0)])

    monkeypatch.setattr(ktct_discovery, "_open_pdf_backend", lambda: _FakePyMuPDF)

    inv = discover_course(tmp_path)
    by_rel = {item["rel_path"]: item for item in inv["files"]}
    assert by_rel["coursebook.pdf"]["category"] == "textbook"
    assert by_rel["mcqs/1-6.pdf"]["category"] == "exam_bank"
    assert "visual_key_advisory" in by_rel["mcqs/1-6.pdf"]

    pg = extract_pdf_pages(tmp_path / "mcqs" / "1-6.pdf", 1, 2, max_pages=5)
    assert pg["total_pages"] == 2
    assert pg["pages"][0]["image_count"] == 2
    assert "Cau 1" in pg["pages"][0]["text"]

    with pytest.raises(ValueError, match="max_pages"):
        extract_pdf_pages(tmp_path / "coursebook.pdf", 1, 11, max_pages=10)
    with pytest.raises(ValueError, match="start"):
        extract_pdf_pages(tmp_path / "coursebook.pdf", True, 2)  # type: ignore[arg-type]


def test_render_cleanup_and_file_filter_isolation(tmp_path, monkeypatch):
    temp_bucket = tmp_path / "temp_bucket"
    temp_bucket.mkdir()
    created_dirs: list[Path] = []

    def _fake_mkdtemp(prefix: str = "ktct_pages_") -> str:
        d = temp_bucket / f"{prefix}{len(created_dirs)}"
        d.mkdir()
        created_dirs.append(d)
        return str(d)

    monkeypatch.setattr(tempfile, "mkdtemp", _fake_mkdtemp)

    pdf_file = tmp_path / "short.pdf"
    pdf_file.write_bytes(b"%PDF")

    class _ShortDoc:
        def __len__(self) -> int:
            return 2

        def close(self) -> None:
            pass

    class _MockPyMuPDF:
        @staticmethod
        def open(path: Path) -> _ShortDoc:
            if "broken" in path.name:
                raise RuntimeError("corrupt pdf")
            return _ShortDoc()

    monkeypatch.setattr(ktct_discovery, "_open_pdf_backend", lambda: _MockPyMuPDF)
    with pytest.raises(ValueError, match="exceeds total pages"):
        render_pdf_pages(pdf_file, 5, 5)
    assert created_dirs == [] and list(temp_bucket.iterdir()) == []

    broken_pdf = tmp_path / "broken.pdf"
    broken_pdf.write_bytes(b"%PDF")
    with pytest.raises(RuntimeError):
        render_pdf_pages(broken_pdf, 1, 1)
    assert list(temp_bucket.iterdir()) == []

    (tmp_path / "a_coursebook.md").write_text("gia tri thang du o day\n", encoding="utf-8")
    (tmp_path / "mcqs").mkdir()
    (tmp_path / "mcqs" / "bank.md").write_text("Cau 1: gia tri thang du trong 689\n", encoding="utf-8")
    (tmp_path / "project.gdoc").write_text('{"doc":"gia tri thang du"}', encoding="utf-8")

    scoped_hits = search_course(tmp_path, "gia tri thang du", limit=1, file_filter="mcqs/bank.md")
    assert len(scoped_hits) == 1 and scoped_hits[0]["rel_path"] == "mcqs/bank.md"
    with pytest.raises(FileNotFoundError):
        search_course(tmp_path, "gia", file_filter="project.gdoc")


def test_discover_classifies_markdown_mcq_banks_separately_from_notes(tmp_path):
    (tmp_path / "mcqs" / "nqc").mkdir(parents=True)
    (tmp_path / "mcqs" / "nqc" / "chapter1.md").write_text(
        "---\nurl: https://azota.vn/de-thi/4th9xo\n---\n# Chuong 1\n\nCâu 1: Năm?\n*A. 1615\nB. 1610\n",
        encoding="utf-8",
    )
    (tmp_path / "coursebook").mkdir()
    (tmp_path / "coursebook" / "coursebook.md").write_text("# Giao trinh\n", encoding="utf-8")

    inv = discover_course(tmp_path)
    by_rel = {item["rel_path"]: item for item in inv["files"]}
    nqc = by_rel["mcqs/nqc/chapter1.md"]
    assert nqc["category"] == "exam_bank"
    assert nqc["format"] == "markdown_azota"
    assert nqc["key_encoding"] == "markdown_asterisk"
    assert "visual_key_advisory" not in nqc
    assert by_rel["coursebook/coursebook.md"]["category"] == "markdown_note"


def test_discover_and_summarize_chapter_level_logs(tmp_path):
    kdir = tmp_path / "knowledge-logs"
    kdir.mkdir()
    (kdir / "chapter2.md").write_text(
        "---\n"
        "chapter: 2\n"
        "title: \"Hàng hóa, thị trường\"\n"
        "status: in-progress\n"
        "verified_units: \"33/33 (Phần I: 18/18, Phần II: 15/15; Phần III chưa học)\"\n"
        "depth_policy: Deep Mastery\n"
        "last_reviewed: 2026-12-05\n"
        "---\n# Chương 2\n\n## 3. Nhật ký Lỗi, Từ khóa & Cặp bẫy\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi | Chuẩn | Nguồn |\n| --- | --- | --- | --- | --- | --- |\n"
        "| 2026-12-05 | P2-K2 | Keyword Trap | Sai | Đúng | C2 |\n\n"
        "### Cặp bẫy & So sánh\n\n| Bẫy | Bản chất |\n| --- | --- |\n| B1 | N1 |\n",
        encoding="utf-8",
    )
    (kdir / "chapter1.md").write_text(
        "---\n"
        "chapter: 1\n"
        "title: \"Đối tượng, phương pháp\"\n"
        "status: verified\n"
        "verified_units: \"28/28\"\n"
        "depth_policy: Deep Mastery\n"
        "last_reviewed: 2026-12-03\n"
        "---\n# Chương 1\n\n## 3. Nhật ký Lỗi, Từ khóa & Cặp bẫy\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi | Chuẩn | Nguồn |\n| --- | --- | --- | --- | --- | --- |\n"
        "| 2026-12-03 | P1-K3 | Keyword | A | B | C1 |\n"
        "| 2026-12-03 | P2-K4 | Concept | C | D | C1 |\n\n"
        "### Cặp bẫy & So sánh\n\n| Bẫy | Bản chất |\n| --- | --- |\n| B2 | N2 |\n",
        encoding="utf-8",
    )

    inv = discover_course(tmp_path)
    assert [item["rel_path"] for item in inv["knowledge_logs"]] == [
        "knowledge-logs/chapter1.md",
        "knowledge-logs/chapter2.md",
    ]
    assert inv["knowledge_logs"][0]["part"] is None
    assert inv["knowledge_logs"][1]["part"] is None

    summary = ktct_discovery.summarize_knowledge_logs(tmp_path)
    assert summary["total_logs"] == 2
    assert summary["verified_count"] == 1
    assert summary["in_progress_count"] == 1
    assert summary["total_errors"] == 3
    assert all(log["has_date_column"] is True for log in summary["logs"])


def verify_pdf_with_pymupdf() -> None:
    import pymupdf  # type: ignore[import-not-found]

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "project.gdoc").write_text('{"doc_id":"ignored"}', encoding="utf-8")
        (root / "mcqs").mkdir()

        cb = pymupdf.open()
        for i in range(85):
            cb.new_page().insert_text((72, 72), f"GIAO TRINH KINH TE CHINH TRI MAC - LENIN Trang {i + 1}")
        cb.save(root / "coursebook.pdf")
        cb.close()

        mcq = pymupdf.open()
        mcq.new_page().insert_text((72, 72), "Cau 1. Thuat ngu kinh te chinh tri?\na. 1610\nb. 1615")
        mcq.new_page().insert_text((72, 72), "Cau 2. Gia tri thang du?")
        mcq.save(root / "mcqs" / "689.pdf")
        mcq.close()

        inv = discover_course(root)
        by_rel = {f["rel_path"]: f for f in inv["files"]}
        assert "project.gdoc" not in by_rel
        assert by_rel["coursebook.pdf"]["category"] == "textbook"
        assert by_rel["mcqs/689.pdf"]["category"] == "exam_bank"
        assert "visual_key_advisory" in by_rel["mcqs/689.pdf"]

        hits = search_course(root, "Gia tri thang du", limit=5)
        assert len(hits) == 1 and hits[0]["rel_path"] == "mcqs/689.pdf"

        pages_res = extract_pdf_pages(root / "mcqs" / "689.pdf", 1, 2, max_pages=5)
        assert pages_res["total_pages"] == 2
        assert pages_res["pages"][0]["image_count"] == 0

        rnd = render_pdf_pages(root / "mcqs" / "689.pdf", 1, 2)
        try:
            assert rnd["rendered_count"] == 2
            assert all(Path(img["image_path"]).is_file() for img in rnd["images"])
        finally:
            shutil.rmtree(rnd["out_dir"], ignore_errors=True)


if __name__ == "__main__":
    verify_pdf_with_pymupdf()
    print("PyMuPDF real integration verification PASSED")
