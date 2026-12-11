"""Unit tests for KTCT CSV quiz exporter and ktct_toolkit CLI integration."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

import ktct_quiz

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ktct_toolkit.py"


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_quiz_exporter_csv_and_validation(tmp_path):
    payload = {
        "title": "On tap C2",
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
        ],
    }
    csv_out = tmp_path / "quiz.csv"
    res = ktct_quiz.export_quiz(payload, csv_out, fmt="csv")
    assert res["exported"] == 1 and res["title"] == "On tap C2"
    raw_csv = csv_out.read_bytes()
    assert raw_csv.startswith(b"\xef\xbb\xbf")
    csv_text = raw_csv.decode("utf-8-sig")
    assert tuple(csv_text.splitlines()[0].split(",")) == ktct_quiz.QUIZ_COLUMNS
    assert "\x07" not in csv_text

    with pytest.raises(ValueError, match="xlsx"):
        ktct_quiz.export_quiz(payload, tmp_path / "quiz.xlsx")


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
        ("pages", "--file", str(tmp_path / "missing.pdf"), "--range", "1-2"),
    ]:
        res = _run_cli(*bad)
        assert res.returncode == 2
        assert "Traceback" not in res.stderr
        assert "Error:" in res.stderr


def test_cli_quiz_exporter_csv_and_xlsx_rejection(tmp_path):
    qjson = tmp_path / "q.json"
    qjson.write_text(
        json.dumps({"questions": [{"question": "m' phan anh gi?", "options": ["Trinh do boc lot", "Muc doanh loi", "Cau tao huu co", "Toc do chu chuyen"], "correct_answer": "A"}]}),
        encoding="utf-8",
    )
    out_csv = tmp_path / "exams" / "generated" / "c3.csv"
    eq = _run_cli("export-quiz", "--questions", f"@{qjson}", "--out", str(out_csv), "--json")
    assert eq.returncode == 0
    assert json.loads(eq.stdout)["format"] == "csv"

    dup = _run_cli("export-quiz", "--questions", f"@{qjson}", "--out", str(out_csv))
    assert dup.returncode == 2 and "Traceback" not in dup.stderr

    ow = _run_cli("export-quiz", "--questions", f"@{qjson}", "--out", str(out_csv), "--overwrite", "--json")
    assert ow.returncode == 0 and json.loads(ow.stdout)["exported"] == 1

    bad_xlsx = _run_cli("export-quiz", "--questions", f"@{qjson}", "--out", str(tmp_path / "c3.xlsx"))
    assert bad_xlsx.returncode == 2 and "xlsx" in bad_xlsx.stderr.lower()


def test_cli_discovery_remaining_calc_and_stdin_utf8(tmp_path):
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "ch2.md").write_text("Quy luat gia tri va NSLD.\n", encoding="utf-8")
    (tmp_path / "mcqs").mkdir()
    (tmp_path / "mcqs" / "bank.md").write_text("Cau 1: gia tri thang du trong 689\n", encoding="utf-8")

    (tmp_path / "knowledge-logs").mkdir()
    (tmp_path / "knowledge-logs" / "c2-p1.md").write_text(
        "---\nchapter: 2\npart: 1\nstatus: in-progress\nverified_units: \"3/8\"\nlast_reviewed: 2026-12-04\n---\n# Log\n",
        encoding="utf-8",
    )

    assert json.loads(_run_cli("discover", "--root", str(tmp_path)).stdout)["file_count"] == 3
    log_res = json.loads(_run_cli("log-status", "--root", str(tmp_path), "--json").stdout)
    assert log_res["total_logs"] == 1 and log_res["in_progress_count"] == 1
    missing_log_res = _run_cli("log-status", "--root", str(tmp_path / "does-not-exist"), "--json")
    assert missing_log_res.returncode != 0 and "Traceback" not in missing_log_res.stderr
    assert json.loads(_run_cli("search", "--root", str(tmp_path), "--query", "NSLD").stdout)[0]["rel_path"] == "notes/ch2.md"
    scoped = _run_cli("search", "--root", str(tmp_path), "--file", "mcqs/bank.md", "--query", "thang du")
    assert scoped.returncode == 0 and json.loads(scoped.stdout)[0]["rel_path"] == "mcqs/bank.md"

    assert json.loads(_run_cli("econ-calc", "--type", "labor-value", "--unit-value", "10", "--productivity-factor", "2").stdout)["new_unit_value"] == 5.0
    assert json.loads(_run_cli("econ-calc", "--type", "capital-turnover", "--cycle-months", "3").stdout)["n"] == 4.0
    assert json.loads(_run_cli("econ-calc", "--type", "interest-share", "--rent", "50", "--deposit-rate-pct", "5").stdout)["land_price"] == 1000.0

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
    stdin_csv = tmp_path / "stdin_quiz.csv"
    env = dict(os.environ)
    env["PYTHONUTF8"] = "0"
    res_stdin = subprocess.run(
        [sys.executable, "-B", str(SCRIPT), "export-quiz", "--questions", "@-", "--out", str(stdin_csv), "--json"],
        input=stdin_payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res_stdin.returncode == 0
    assert json.loads(res_stdin.stdout)["exported"] == 1
    assert "Giá trị thặng dư" in stdin_csv.read_text(encoding="utf-8-sig")


def test_cli_nqc_bank_and_error_exits(tmp_path):
    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir(parents=True)
    (nqc_dir / "chapter1.md").write_text(
        "---\nurl: https://azota.vn/de-thi/4th9xo\n---\n# Chương 1\n\n"
        "Câu 1: Quy luật kinh tế?\n*A. Khách quan\nB. Chủ quan\n\n"
        "Câu 2: Trừu tượng hóa?\n*A. Bền vững\nB. Ngẫu nhiên\n",
        encoding="utf-8",
    )

    ok = _run_cli("nqc-bank", "--root", str(tmp_path), "--chapter", "1", "--sample", "1", "--seed", "7", "--json")
    assert ok.returncode == 0
    payload = json.loads(ok.stdout)
    assert payload["matched_count"] == 2
    assert payload["returned_count"] == 1
    assert payload["questions"][0]["chapter"] == 1

    for bad in [
        ("nqc-bank", "--root", str(tmp_path), "--sample", "0"),
        ("nqc-bank", "--root", str(tmp_path), "--file", "mcqs/nqc/missing.md"),
        ("side-summary", "--session", "missing-id", "--brain-dir", str(tmp_path)),
    ]:
        res = _run_cli(*bad)
        assert res.returncode == 2
        assert "Traceback" not in res.stderr
        assert "Error:" in res.stderr


def test_cli_side_summary_by_session_id(tmp_path):
    brain = tmp_path / "brain"
    sid = "sess-42"
    tpath = brain / sid / ".system_generated" / "logs" / "transcript.jsonl"
    tpath.parent.mkdir(parents=True)
    tpath.write_text(
        "\n".join(
            [
                json.dumps({"type": "USER_INPUT", "content": "quiz C4 P1-K1"}),
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [
                            {
                                "name": "ask_question",
                                "args": {"questions": json.dumps([{"question": "Q1?"}])},
                            }
                        ],
                    }
                ),
                json.dumps({"type": "GENERIC", "content": "A1: Đáp án A"}),
                json.dumps({"type": "PLANNER_RESPONSE", "tool_calls": [], "content": "**Chuẩn xác ✅**"}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    ok = _run_cli("side-summary", "--session", sid, "--brain-dir", str(brain), "--json")
    assert ok.returncode == 0
    payload = json.loads(ok.stdout)
    assert payload["answered_count"] == 1
    assert payload["counts"]["correct"] == 1
    assert payload["ended_cleanly"] is True


def test_cli_mcq_bank_error_bank_and_review_queue(tmp_path):
    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir(parents=True)
    (nqc_dir / "chapter1.md").write_text(
        "# Chương 1\n\nCâu 1: Năm 1615?\n*A. Montchrétien\nB. Smith\n",
        encoding="utf-8",
    )
    mb = _run_cli("mcq-bank", "--root", str(tmp_path), "--sources", "nqc", "--chapter", "1", "--json")
    assert mb.returncode == 0
    assert json.loads(mb.stdout)["by_bank"]["nqc"] == 1

    bad_mb = _run_cli("mcq-bank", "--root", str(tmp_path), "--sources", "bogus")
    assert bad_mb.returncode == 2 and "Traceback" not in bad_mb.stderr

    kdir = tmp_path / "knowledge-logs"
    kdir.mkdir()
    (kdir / "chapter3.md").write_text(
        "---\nchapter: 3\n---\n## 3. Nhật ký Lỗi\n\n"
        "| Ngày | Đơn vị | Loại lỗi | Lỗi đã vấp | Chuẩn hóa | Nguồn |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| `2026-12-06` | `P2-K15` | `Keyword Trap` | Sót ý | Đủ ý | C3 |\n",
        encoding="utf-8",
    )
    eb = _run_cli("error-bank", "--root", str(tmp_path), "--chapter", "3", "--unit", "P2-K2", "--json")
    assert eb.returncode == 0
    eb_json = json.loads(eb.stdout)
    assert eb_json["matched_count"] == 1
    iid = eb_json["items"][0]["item_id"]

    rq_missing = _run_cli("review-queue", "due", "--root", str(tmp_path))
    assert rq_missing.returncode == 2 and "Traceback" not in rq_missing.stderr

    rq_init = _run_cli("review-queue", "init", "--root", str(tmp_path), "--json")
    assert rq_init.returncode == 0 and json.loads(rq_init.stdout)["total_items"] == 1

    rq_rec = _run_cli("review-queue", "record", "--root", str(tmp_path), "--id", iid, "--outcome", "correct", "--session", "s1", "--json")
    assert rq_rec.returncode == 0 and json.loads(rq_rec.stdout)["item"]["box"] == 2

    rq_due = _run_cli("review-queue", "due", "--root", str(tmp_path), "--json")
    assert rq_due.returncode == 0 and json.loads(rq_due.stdout)["due_count"] == 1

    rq_filtered = _run_cli(
        "review-queue",
        "due",
        "--root",
        str(tmp_path),
        "--unit",
        "P2-K2",
        "--error-type",
        "keyword",
        "--json",
    )
    assert rq_filtered.returncode == 0 and json.loads(rq_filtered.stdout)["due_count"] == 1

    rq_miss = _run_cli(
        "review-queue",
        "due",
        "--root",
        str(tmp_path),
        "--unit",
        "P1-K1",
        "--json",
    )
    assert rq_miss.returncode == 0 and json.loads(rq_miss.stdout)["due_count"] == 0


def test_cli_mcq_bank_unit_and_balanced(tmp_path):
    nqc_dir = tmp_path / "mcqs" / "nqc"
    nqc_dir.mkdir(parents=True)
    (nqc_dir / "chapter3.md").write_text(
        "# Chương 3\n\nCâu 1: Tư bản bất biến là gì?\n*A. c\nB. v\n\n"
        "Câu 2: Tư bản khả biến là gì?\nA. c\n*B. v\n",
        encoding="utf-8",
    )

    unit = _run_cli("mcq-bank", "--root", str(tmp_path), "--sources", "nqc", "--unit", "C3 P1-K5", "--json")
    assert unit.returncode == 0
    assert json.loads(unit.stdout)["matched_count"] == 2

    balanced = _run_cli(
        "mcq-bank",
        "--root",
        str(tmp_path),
        "--sources",
        "nqc",
        "--unit",
        "C3 P1-K5",
        "--balanced",
        "--sample",
        "2",
        "--seed",
        "1",
        "--json",
    )
    assert balanced.returncode == 0
    assert json.loads(balanced.stdout)["returned_count"] == 2

