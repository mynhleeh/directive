"""Automated pytest suite and PyMuPDF integration checks for the KTCT Mac - Lenin toolkit."""

from __future__ import annotations

from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

try:
    import pytest
except ImportError:
    pytest = None  # type: ignore[assignment]  # Allows running __main__ PyMuPDF check under system Python

import math
import os
import zipfile
import xml.etree.ElementTree as ET
import course_discovery
from course_discovery import _classify_pdf, discover_course, extract_pdf_pages, render_pdf_pages, search_course
import econ_calc
import study_tracker
import quiz_exporter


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

    inv = discover_course(tmp_path)
    rels = {f["rel_path"]: f for f in inv["files"]}
    assert "project.gdoc" not in rels
    assert ".agents/rules/secret.md" not in rels
    assert "README.md" in rels
    assert "notes/chuong3.md" in rels
    assert inv["mistake_log_path"] is None
    assert inv["study_queue_path"] is None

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

    monkeypatch.setattr(course_discovery, "_open_pdf_backend", lambda: ("pymupdf", _FakePyMuPDF))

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


def test_search_and_pages_validation_and_corrupt_files(tmp_path, monkeypatch):
    (tmp_path / "broken.pdf").write_bytes(b"")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "notes.md").write_text("Gia tri thang du tuong doi va tuyet doi.\n", encoding="utf-8")

    with pytest.raises(ValueError, match="query"):
        search_course(tmp_path, "   ")
    with pytest.raises(ValueError, match="limit"):
        search_course(tmp_path, "tuong doi", limit=True)  # type: ignore[arg-type]

    monkeypatch.setattr(course_discovery, "_open_pdf_backend", lambda: (None, None))
    inv = discover_course(tmp_path)
    assert inv["file_count"] == 2
    with pytest.raises(RuntimeError, match="PDF backend"):
        search_course(tmp_path, "anything")
    with pytest.raises(RuntimeError, match="pymupdf"):
        render_pdf_pages(tmp_path / "broken.pdf", 1, 1)


def test_labor_value_and_money_circulation_formula_and_clearing_sign():
    lv = econ_calc.calc_labor_value(unit_value=10.0, productivity_factor=2.0, intensity_factor=1.5, base_quantity=100.0)
    assert lv["new_unit_value"] == 5.0
    assert lv["new_quantity"] == 300.0
    assert lv["new_total_value"] == 1500.0

    # P63 verified formula: M = (P.Q - (G1 + G2) + G3) / V
    mc = econ_calc.calc_money_circulation(pq=1000.0, g1=200.0, g2=150.0, g3=50.0, velocity=5.0, actual_money=280.0)
    assert mc["required_money"] == 140.0
    assert mc["money_to_required_ratio"] == 2.0


def test_surplus_value_combined_shift_and_error_guards():
    # Classic exam trap: 8h workday, m'=100% (t=4, t'=4), workday +1h -> 9h, labor value -25% -> t=3, t'=6 => m'=200%
    sv = econ_calc.calc_surplus_value(t=4.0, t_prime=4.0, delta_workday=1.0, labor_value_change_pct=-25.0)
    assert sv["m_prime_pct"] == 100.0
    assert sv["shifted"]["new_workday"] == 9.0
    assert sv["shifted"]["new_t"] == 3.0
    assert sv["shifted"]["new_t_prime"] == 6.0
    assert sv["shifted"]["new_m_prime_pct"] == 200.0

    # Inverse solve from G = c + v + m, c/v = 4, m' = 100% => G = 4v + v + v = 6v; G=600 -> v=100, c=400, m=100
    inv = econ_calc.calc_surplus_value(gross_value=600.0, organic_ratio=4.0, m_prime_pct=100.0)
    assert (inv["c"], inv["v"], inv["m"], inv["G"]) == (400.0, 100.0, 100.0, 600.0)

    for bad_fn in [
        lambda: econ_calc.calc_money_circulation(pq=100.0, velocity=0.0),
        lambda: econ_calc.calc_surplus_value(c=100.0, v=0.0, m=50.0),
        lambda: econ_calc.calc_surplus_value(t=4.0, t_prime=4.0, labor_value_change_pct=-100.0),
        lambda: econ_calc.calc_surplus_value(v=True, m=10.0),  # type: ignore[arg-type]
    ]:
        with pytest.raises(ValueError):
            bad_fn()


def test_turnover_profit_rate_and_interest_land_price():
    to = econ_calc.calc_capital_turnover(
        cycle_months=3.0,
        fixed_capital=1200.0,
        fixed_life_years=10.0,
        circulating_capital=300.0,
        circulating_cycle_months=3.0,
    )
    assert to["n"] == 4.0
    assert to["annual_fixed_depreciation"] == 120.0
    assert to["annual_circulating_turnover"] == 1200.0
    assert to["total_annual_capital_turnover"] == 1320.0

    pr = econ_calc.calc_profit_rate(
        sectors=[{"name": "Nganh 1", "c": 80.0, "v": 20.0, "m": 20.0}, {"name": "Nganh 2", "c": 60.0, "v": 40.0, "m": 40.0}]
    )
    assert pr["avg_profit_rate_pct"] == 30.0
    assert pr["sectors"][0]["production_price"] == 130.0
    assert pr["sectors"][1]["production_price"] == 130.0

    it = econ_calc.calc_interest_share(loan_capital=1000.0, interest=60.0, rent=50.0, deposit_rate_pct=5.0, dividend=12.0)
    assert it["interest_rate_pct"] == 6.0
    assert it["land_price"] == 1000.0
    assert it["share_price"] == 240.0

    with pytest.raises(ValueError):
        econ_calc.calc_interest_share(rent=50.0, deposit_rate_pct=0.0)


SCRIPT = Path(__file__).with_name("ktct_toolkit.py")


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-B", str(SCRIPT), *args], capture_output=True, text=True)


def test_cli_econ_calc_and_error_exits(tmp_path):
    mc = _run_cli("econ-calc", "--type", "money-circulation", "--pq", "1000", "--g1", "200", "--g2", "150", "--g3", "50", "--velocity", "5")
    assert mc.returncode == 0
    assert len(mc.stdout.strip().splitlines()) == 1
    assert json.loads(mc.stdout)["required_money"] == 140.0

    sv = _run_cli("econ-calc", "--type", "surplus-value", "--t", "4", "--t-prime", "4", "--delta-workday", "1", "--labor-value-change-pct", "-25", "--json")
    assert sv.returncode == 0
    assert "\n  " in sv.stdout
    assert json.loads(sv.stdout)["shifted"]["new_m_prime_pct"] == 200.0

    pr = _run_cli("econ-calc", "--type", "profit-rate", "--sectors", '[{"c":80,"v":20,"m":20},{"c":60,"v":40,"m":40}]', "--json")
    assert pr.returncode == 0
    assert json.loads(pr.stdout)["avg_profit_rate_pct"] == 30.0

    for bad in [
        ("econ-calc", "--type", "money-circulation", "--pq", "100", "--velocity", "0"),
        ("econ-calc", "--type", "profit-rate", "--sectors", '"bad"'),
        ("render-pages", "--file", str(tmp_path / "missing.pdf"), "--range", "1-4"),
    ]:
        res = _run_cli(*bad)
        assert res.returncode == 2
        assert "Traceback" not in res.stderr
        assert "Error:" in res.stderr


def test_cli_trackers_and_quiz_exporter(tmp_path):
    mlog = tmp_path / "docs" / "mistake-log.md"
    m_res = _run_cli(
        "log-mistake",
        "--file", str(mlog),
        "--chapter", "C3",
        "--concept", "m'",
        "--error-type", "Formula/Ratio",
        "--trap", "Chia c+v thay vi v",
        "--fix", "m'=m/v*100%",
        "--date", "2026-12-01",
        "--json",
    )
    assert m_res.returncode == 0
    assert "# KTCT Mac - Lenin Mistake Log" in mlog.read_text(encoding="utf-8")

    qfile = tmp_path / "docs" / "study-queue.tsv"
    qa = _run_cli("queue-add", "--file", str(qfile), "--chapter", "C3", "--question", "Cong thuc m'?", "--answer", "m/v * 100%", "--due", "2026-12-01", "--json")
    assert json.loads(qa.stdout)["id"] == "C001"
    qr = _run_cli("queue-review", "--file", str(qfile), "--id", "C001", "--result", "pass", "--on", "2026-12-01", "--json")
    assert json.loads(qr.stdout)["interval_days"] == 3

    qjson = tmp_path / "q.json"
    qjson.write_text(
        json.dumps({"questions": [{"question": "m' phan anh gi?", "options": ["Trinh do boc lot", "Muc doanh loi", "Cau tao huu co", "Toc do chu chuyen"], "correct_answer": "A"}]}),
        encoding="utf-8",
    )
    out_xlsx = tmp_path / "exams" / "generated" / "c3.xlsx"
    eq = _run_cli("export-quiz", "--questions", f"@{qjson}", "--out", str(out_xlsx), "--json")
    assert eq.returncode == 0
    assert json.loads(eq.stdout)["sheets"] == ["Questions", "Answer_Key"]
    dup = _run_cli("export-quiz", "--questions", f"@{qjson}", "--out", str(out_xlsx))
    assert dup.returncode == 2 and "Traceback" not in dup.stderr


def test_econ_calc_param_conflicts_and_float_boundaries():
    # Conflict & silent-drop guards in calc_surplus_value and calc_profit_rate
    for bad_fn in [
        lambda: econ_calc.calc_surplus_value(v=100.0, m=100.0, delta_workday=2.0),
        lambda: econ_calc.calc_surplus_value(v=100.0, m=100.0, labor_value_change_pct=-25.0),
        lambda: econ_calc.calc_surplus_value(gross_value=600.0, organic_ratio=4.0, m_prime_pct=100.0, c=400.0),
        lambda: econ_calc.calc_surplus_value(c=80.0, t=4.0, t_prime=4.0),
        lambda: econ_calc.calc_surplus_value(v=100.0, m=100.0, m_prime_pct=200.0),
        lambda: econ_calc.calc_surplus_value(v=100.0, m=100.0, t=4.0, t_prime=6.0),
        lambda: econ_calc.calc_profit_rate(sectors=[{"c": 80.0, "v": 20.0, "m": 20.0}], c=10.0, v=10.0, m=5.0),
        lambda: econ_calc.calc_profit_rate(c=80.0, v=20.0, m=10.0, p=20.0),
        lambda: econ_calc.calc_labor_value(unit_value=math.nan),
        lambda: econ_calc.calc_money_circulation(pq=math.inf, velocity=1.0),
    ]:
        with pytest.raises(ValueError):
            bad_fn()

    # Cross-derivation: c, v paired with t, t_prime derives m consistently
    derived = econ_calc.calc_surplus_value(c=80.0, v=20.0, t=4.0, t_prime=4.0)
    assert (derived["m"], derived["G"], derived["m_prime_pct"]) == (20.0, 120.0, 100.0)

    # Forward capital and single-firm profit rate happy paths
    fwd = econ_calc.calc_surplus_value(c=80.0, v=20.0, m=20.0)
    assert (fwd["k"], fwd["G"], fwd["p_prime_pct"]) == (100.0, 120.0, 20.0)
    sf_pr = econ_calc.calc_profit_rate(c=80.0, v=20.0, p=20.0)
    assert (sf_pr["k"], sf_pr["p_prime_pct"], sf_pr["organic_ratio"]) == (100.0, 20.0, 4.0)

    # Exact IEEE-754 decimal boundaries & unrounded intermediate sector math
    mc_exact = econ_calc.calc_money_circulation(pq=0.3, g1=0.1, g2=0.2, velocity=2.0)
    assert mc_exact["required_money"] == 0.0

    sv_exact = econ_calc.calc_surplus_value(t=0.3, t_prime=0.6, delta_workday=-0.3, labor_value_change_pct=100.0)
    assert sv_exact["shifted"]["new_t"] == 0.6
    assert sv_exact["shifted"]["new_t_prime"] == 0.0
    assert sv_exact["shifted"]["new_m_prime_pct"] == 0.0

    pr_unrounded = econ_calc.calc_profit_rate(
        sectors=[{"c": 0.33334, "v": 0.0, "m": 0.33334}, {"c": 0.66666, "v": 0.0, "m": 1.66666}]
    )
    assert pr_unrounded["avg_profit_rate_pct"] == 200.0
    assert pr_unrounded["sectors"][0]["production_price"] == 1.0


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

    monkeypatch.setattr(course_discovery, "_open_pdf_backend", lambda: ("pymupdf", _FakePyMuPDF))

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


def test_study_tracker_full_ladder_and_quiz_exporter_formats(tmp_path):
    mlog = tmp_path / "docs" / "mistake-log.md"
    study_tracker.log_mistake(mlog, "C2", "NSLD | CDLD", "Trap", "Ghi   nham\nnham", "Dung | cong thuc", date_str="2026-12-01")
    text = mlog.read_text(encoding="utf-8")
    assert r"NSLD \| CDLD" in text
    assert r"Dung \| cong thuc" in text

    qf = tmp_path / "docs" / "study-queue.tsv"
    c1 = study_tracker.queue_add(qf, "C2\tX", "Cau\thoi\n1?", "Dap\tan 1", due_date="2026-12-01")
    c2 = study_tracker.queue_add(qf, "C3", "Cau hoi 2?", "Dap an 2", due_date="2026-12-05")
    assert (c1["id"], c2["id"]) == ("C001", "C002")

    due_dec1 = study_tracker.queue_due(qf, on_date="2026-12-01")
    assert [c["id"] for c in due_dec1] == ["C001"]

    for expected_int, rev_date in [(3, "2026-12-01"), (7, "2026-12-04"), (14, "2026-12-11"), (14, "2026-12-25")]:
        res = study_tracker.queue_review(qf, "C001", "pass", on_date=rev_date)
        assert res["interval_days"] == expected_int
    lapsed = study_tracker.queue_review(qf, "C001", "fail", on_date="2027-01-08")
    assert (lapsed["interval_days"], lapsed["lapses"], lapsed["due_date"]) == (1, 1, "2027-01-09")

    anki = tmp_path / "docs" / "anki.tsv"
    exp = study_tracker.export_tsv(qf, anki)
    assert exp["exported"] == 2
    assert anki.read_text(encoding="utf-8").splitlines()[0] == "Cau hoi 1?\tDap an 1"

    payload = {
        "questions": [
            {
                "id": "Q1",
                "chapter": "C2",
                "difficulty": "easy",
                "question": "A & B < C\x07?",
                "options": ["Chon & 1", "Chon < 2", "Chon 3", "Chon 4"],
                "correct_answer": "A",
                "explanation": "Vi A & B",
                "source": "[Giao trinh C2, tr. 35]",
            }
        ]
    }
    csv_out = tmp_path / "quiz.csv"
    quiz_exporter.export_quiz(payload, csv_out, fmt="csv")
    raw_csv = csv_out.read_bytes()
    assert raw_csv.startswith(b"\xef\xbb\xbf")
    csv_header = raw_csv.decode("utf-8-sig").splitlines()[0].split(",")
    assert tuple(csv_header) == quiz_exporter.QUIZ_COLUMNS
    assert "\x07" not in raw_csv.decode("utf-8-sig")

    flat_xlsx = tmp_path / "flat.xlsx"
    res_flat = quiz_exporter.export_quiz(payload, flat_xlsx, fmt="xlsx", layout="flat")
    assert res_flat["sheets"] == ["Quiz"]
    res_ow = quiz_exporter.export_quiz(payload, flat_xlsx, fmt="xlsx", layout="split", overwrite=True)
    assert res_ow["sheets"] == ["Questions", "Answer_Key"]

    with zipfile.ZipFile(flat_xlsx) as zf:
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        sheet_names = [el.attrib["name"] for el in wb_root.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet")]
        assert sheet_names == ["Questions", "Answer_Key"]
        s1_xml = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
        assert 'ySplit="1"' in s1_xml and 'state="frozen"' in s1_xml
        assert "A &amp; B &lt; C?" in s1_xml and "\x07" not in s1_xml
        ET.fromstring(s1_xml)
        ET.fromstring(zf.read("xl/worksheets/sheet2.xml"))


def test_cli_remaining_subcommands(tmp_path):
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "ch2.md").write_text("Quy luat gia tri va NSLD.\n", encoding="utf-8")
    assert json.loads(_run_cli("discover", "--root", str(tmp_path)).stdout)["file_count"] == 1
    assert json.loads(_run_cli("search", "--root", str(tmp_path), "--query", "NSLD").stdout)[0]["rel_path"] == "notes/ch2.md"
    assert json.loads(_run_cli("econ-calc", "--type", "labor-value", "--unit-value", "10", "--productivity-factor", "2").stdout)["new_unit_value"] == 5.0
    assert json.loads(_run_cli("econ-calc", "--type", "capital-turnover", "--cycle-months", "3").stdout)["n"] == 4.0
    assert json.loads(_run_cli("econ-calc", "--type", "interest-share", "--rent", "50", "--deposit-rate-pct", "5").stdout)["land_price"] == 1000.0
    bad_pages = _run_cli("pages", "--file", str(tmp_path / "missing.pdf"), "--range", "1-2")
    assert bad_pages.returncode == 2 and "Traceback" not in bad_pages.stderr


def test_minor_fixes_render_cleanup_search_filter_tracker_and_stdin(tmp_path, monkeypatch):
    # 1. render_pdf_pages must not leak empty ktct_pages_* tempdir on start > total or open failure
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

    monkeypatch.setattr(course_discovery, "_open_pdf_backend", lambda: ("pymupdf", _MockPyMuPDF))
    with pytest.raises(ValueError, match="exceeds total pages"):
        render_pdf_pages(pdf_file, 5, 5)
    assert created_dirs == [] and list(temp_bucket.iterdir()) == []

    broken_pdf = tmp_path / "broken.pdf"
    broken_pdf.write_bytes(b"%PDF")
    with pytest.raises(RuntimeError):
        render_pdf_pages(broken_pdf, 1, 1)
    assert list(temp_bucket.iterdir()) == []

    # 2. search_course file_filter scopes cleanly without truncating on other files & rejects .gdoc
    (tmp_path / "a_coursebook.md").write_text("gia tri thang du o day\n", encoding="utf-8")
    (tmp_path / "mcqs").mkdir()
    (tmp_path / "mcqs" / "bank.md").write_text("Cau 1: gia tri thang du trong 689\n", encoding="utf-8")
    (tmp_path / "project.gdoc").write_text('{"doc":"gia tri thang du"}', encoding="utf-8")

    scoped_hits = search_course(tmp_path, "gia tri thang du", limit=1, file_filter="mcqs/bank.md")
    assert len(scoped_hits) == 1 and scoped_hits[0]["rel_path"] == "mcqs/bank.md"
    with pytest.raises(FileNotFoundError):
        search_course(tmp_path, "gia", file_filter="project.gdoc")
    cli_scoped = _run_cli("search", "--root", str(tmp_path), "--file", "mcqs/bank.md", "--query", "thang du")
    assert cli_scoped.returncode == 0
    assert json.loads(cli_scoped.stdout)[0]["rel_path"] == "mcqs/bank.md"

    # 3. study_tracker BOM stripping, whitespace rejection, and mid-file table insertion
    mlog = tmp_path / "docs" / "mistake-log.md"
    mlog.parent.mkdir(parents=True)
    mlog.write_text(
        "\ufeff# KTCT Log\n\n| Date | Chapter | Concept | Error Type | Trap | Fix |\n| --- | --- | --- | --- | --- | --- |\n| 2026-12-01 | C1 | Old | Trap | T | F |\n\n## Trailing Notes\nKeep me at bottom.\n",
        encoding="utf-8",
    )
    study_tracker.log_mistake(mlog, "C2", "New Concept", "Formula", "Trap2", "Fix2", date_str="2026-12-02")
    raw_log = mlog.read_text(encoding="utf-8")
    assert not raw_log.startswith("\ufeff")
    assert raw_log.index("New Concept") < raw_log.index("## Trailing Notes")

    qfile = tmp_path / "docs" / "study-queue.tsv"
    qfile.write_text("\ufeffid\tchapter\tquestion\tanswer\tinterval_days\tdue_date\treps\tlapses\tlast_result\nC001\tC1\tQ?\tA\t1\t2026-12-01\t0\t0\tnew\n", encoding="utf-8")
    assert study_tracker.queue_due(qfile, on_date="2026-12-01")[0]["id"] == "C001"

    for bad_call in [
        lambda: study_tracker.log_mistake(mlog, "C2", "   ", "Trap", "T", "F"),
        lambda: study_tracker.queue_add(qfile, "C2", "\t\n ", "Answer"),
        lambda: study_tracker.queue_add(qfile, "C2", "Question", "   "),
    ]:
        with pytest.raises(ValueError):
            bad_call()

    # 4. export-quiz @- stdin & PYTHONUTF8=0 Vietnamese stdout handling
    stdin_payload = json.dumps(
        {
            "questions": [
                {
                    "question": "Giá trị thặng dư được tạo ra từ đâu?",
                    "options": ["Tư bản khả biến", "Tư bản bất biến", "Lưu thông", "Địa tô"],
                    "correct_answer": "A",
                }
            ]
        },
        ensure_ascii=False,
    )
    stdin_xlsx = tmp_path / "stdin_quiz.xlsx"
    env = dict(os.environ)
    env["PYTHONUTF8"] = "0"
    res_stdin = subprocess.run(
        [sys.executable, "-B", str(SCRIPT), "export-quiz", "--questions", "@-", "--out", str(stdin_xlsx), "--json"],
        input=stdin_payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res_stdin.returncode == 0
    assert json.loads(res_stdin.stdout)["exported"] == 1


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
