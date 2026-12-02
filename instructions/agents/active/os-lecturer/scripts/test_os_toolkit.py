import json
import os
from pathlib import Path
import subprocess
import sys

SCRIPT = Path(__file__).with_name("os_toolkit.py")


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *args],
        capture_output=True,
        text=True,
    )


def test_cli_solvers_roundtrip(tmp_path):
    procs_file = tmp_path / "procs.json"
    procs_file.write_text(
        json.dumps(
            [
                {"id": "P1", "arrival": 0, "burst": 8},
                {"id": "P2", "arrival": 2, "burst": 4},
            ]
        ),
        encoding="utf-8",
    )
    cpu_ok = _run_cli("cpu", "--algo", "srtf", "--processes", f"@{procs_file}", "--json")
    assert cpu_ok.returncode == 0
    assert json.loads(cpu_ok.stdout)["avg_waiting_time"] == 2.0

    page_ok = _run_cli("page", "--algo", "eclock", "--frames", "3", "--refs", "1,2,3,1,4", "--dirty", "0", "--json")
    assert page_ok.returncode == 0
    assert json.loads(page_ok.stdout)["total_faults"] == 4

    paging_ok = _run_cli(
        "paging",
        "--page-size", "1024",
        "--logical-pages", "4",
        "--frames", "8",
        "--page-table", '{"0":1,"1":null}',
        "--addrs", "1020,1500",
        "--json",
    )
    assert paging_ok.returncode == 0
    assert json.loads(paging_ok.stdout)["translations"][0]["physical_addr"] == 2044

    banker_ok = _run_cli(
        "banker",
        "--available", "3,3,4",
        "--alloc", "[[0,1,0],[2,0,0],[3,0,2],[2,1,1]]",
        "--max", "[[7,5,3],[3,2,2],[9,0,2],[2,2,2]]",
        "--request-pid", "3",
        "--request", "0,1,0",
        "--json",
    )
    assert banker_ok.returncode == 0
    assert json.loads(banker_ok.stdout)["request_granted"] is True

    disk_ok = _run_cli(
        "disk",
        "--algo", "sstf",
        "--head", "50",
        "--requests", "95,180,34,119,11,123,62,64",
        "--json",
    )
    assert disk_ok.returncode == 0
    assert json.loads(disk_ok.stdout)["total_seek_distance"] == 236


def test_cli_discovery_search_pages_and_trackers(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "summary.md").write_text("Thrashing occurs when frames are insufficient.\n", encoding="utf-8")

    disc = _run_cli("discover", "--root", str(tmp_path), "--json")
    assert disc.returncode == 0
    assert json.loads(disc.stdout)["file_count"] == 1

    srch = _run_cli("search", "--root", str(tmp_path), "--query", "thrashing", "--json")
    assert srch.returncode == 0
    assert len(json.loads(srch.stdout)) == 1

    mlog = tmp_path / "docs" / "mistake-log.md"
    m_res = _run_cli(
        "log-mistake",
        "--file", str(mlog),
        "--chapter", "C3-Memory",
        "--concept", "Clock U-bit",
        "--error-type", "Convention",
        "--trap", "Forgot U=1 on hit",
        "--fix", "Set U=1 on hit",
        "--date", "2026-11-24",
        "--json",
    )
    assert m_res.returncode == 0
    assert "| 2026-11-24 | C3-Memory |" in mlog.read_text(encoding="utf-8")

    qfile = tmp_path / "docs" / "study-queue.tsv"
    q_add = _run_cli(
        "queue-add",
        "--file", str(qfile),
        "--chapter", "C3-Memory",
        "--question", "Belady?",
        "--answer", "FIFO anomaly",
        "--due", "2026-11-24",
        "--json",
    )
    assert q_add.returncode == 0
    assert json.loads(q_add.stdout)["id"] == "C001"

    q_due = _run_cli("queue-due", "--file", str(qfile), "--on", "2026-11-24", "--json")
    assert q_due.returncode == 0
    assert [c["id"] for c in json.loads(q_due.stdout)] == ["C001"]

    q_rev = _run_cli("queue-review", "--file", str(qfile), "--id", "C001", "--result", "pass", "--on", "2026-11-24", "--json")
    assert q_rev.returncode == 0
    assert json.loads(q_rev.stdout)["interval_days"] == 3

    tsv_out = tmp_path / "anki.tsv"
    exp = _run_cli("export-tsv", "--file", str(qfile), "--out", str(tsv_out), "--json")
    assert exp.returncode == 0
    assert json.loads(exp.stdout)["exported"] == 1
    assert tsv_out.read_text(encoding="utf-8").strip() == "Belady?\tFIFO anomaly"

    pages_missing = _run_cli("pages", "--file", str(tmp_path / "absent.pdf"), "--range", "1-2")
    assert pages_missing.returncode == 2
    assert "Error:" in pages_missing.stderr


def test_cli_emits_utf8_vietnamese_under_legacy_console_encoding(tmp_path):
    (tmp_path / "bi_tac.md").write_text("Điều kiện bế tắc: chờ đợi vòng tròn.\n", encoding="utf-8")
    env = dict(os.environ)
    env["PYTHONUTF8"] = "0"
    env["PYTHONIOENCODING"] = "cp1252"
    res = subprocess.run(
        [sys.executable, "-B", str(SCRIPT), "search", "--root", str(tmp_path), "--query", "bế tắc", "--json"],
        capture_output=True,
        env=env,
    )
    assert res.returncode == 0, res.stderr.decode("utf-8", errors="replace")
    assert "bế tắc" in json.loads(res.stdout.decode("utf-8"))[0]["snippet"]


def test_cli_json_formatting_flag_and_clean_exit_codes(tmp_path):
    # Minor #3: compact single-line JSON without --json vs pretty indent=2 with --json
    compact = _run_cli("disk", "--algo", "fcfs", "--head", "50", "--requests", "60,80")
    assert compact.returncode == 0
    compact_lines = compact.stdout.strip().splitlines()
    assert len(compact_lines) == 1
    assert json.loads(compact.stdout)["total_seek_distance"] == 30

    pretty = _run_cli("disk", "--algo", "fcfs", "--head", "50", "--requests", "60,80", "--json")
    assert pretty.returncode == 0
    assert "\n  " in pretty.stdout
    assert json.loads(pretty.stdout)["total_seek_distance"] == 30

    # Minor #1 & CLI safety: bad JSON shapes and missing flags must exit cleanly with code 2 (no traceback)
    bad_cases = [
        ("cpu", "--algo", "fcfs", "--processes", '{"id":"P1"}'),
        ("cpu", "--algo", "priority_np", "--processes", '[{"id":"P1","arrival":0,"burst":3,"priority":1}]'),
        ("cpu", "--algo", "fcfs", "--processes", f"@{tmp_path / 'does_not_exist.json'}"),
        ("cpu", "--algo", "fcfs", "--processes", f"@{tmp_path}"),
        ("paging", "--page-size", "1024", "--logical-pages", "4", "--frames", "8", "--page-table", "[1,2]"),
        ("banker", "--available", "3,3", "--alloc", '"bad"', "--max", "[[1,1]]"),
        ("banker", "--available", "3,3", "--alloc", "[[1,1]]", "--max", "[[2,2]]", "--request-pid", "0"),
        ("page", "--algo", "fifo", "--frames", "3", "--refs", "1,bad,2"),
    ]
    for args in bad_cases:
        res = _run_cli(*args)
        assert res.returncode == 2, f"Expected exit 2 for {args}, got {res.returncode}: {res.stderr}"
        assert "Traceback" not in res.stderr
        assert "Error:" in res.stderr


def test_cli_skills_discovery_and_selection(tmp_path):
    ws = tmp_path / "course_ws"
    ws_skills = ws / ".agents" / "skills"
    gbl_skills = tmp_path / "global_skills"

    for base, name, body in [
        (ws_skills, "doc-drill", "---\nname: doc-drill\ndescription: Adaptive document quiz drill.\ntags: [quiz]\n---\n"),
        (ws_skills, "study", "---\nname: study\ndescription: Conflicting study tracker.\n---\n~/Clawic/data/study/\n"),
        (gbl_skills, "doc-drill", "---\nname: doc-drill\ndescription: Global doc-drill copy.\n---\n"),
        (gbl_skills, "liteparse", "---\nname: liteparse\ndescription: Local PDF OCR and PNG rendering.\ntags: [pdf, ocr]\n---\n"),
    ]:
        p = base / name / "SKILL.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")

    disc = _run_cli("skills", "--workspace", str(ws), "--global-dir", str(gbl_skills), "--json")
    assert disc.returncode == 0
    disc_data = json.loads(disc.stdout)
    by_name = {s["name"]: s for s in disc_data["skills"]}
    assert set(by_name) == {"doc-drill", "liteparse"}
    assert by_name["doc-drill"]["scope"] == "workspace"
    assert disc_data["suppressed_count"] == 1

    sel = _run_cli("skills", "--workspace", str(ws), "--no-global", "--query", "tạo quiz tài liệu", "--json")
    assert sel.returncode == 0
    assert json.loads(sel.stdout)["candidates"][0]["name"] == "doc-drill"

    bad_limit = _run_cli("skills", "--workspace", str(ws), "--no-global", "--query", "quiz", "--limit", "0")
    assert bad_limit.returncode == 2
    assert "Error:" in bad_limit.stderr

    extra_dir = tmp_path / "extra_skills"
    p_ext = extra_dir / "md2latex-ptit" / "SKILL.md"
    p_ext.parent.mkdir(parents=True, exist_ok=True)
    p_ext.write_text("---\nname: md2latex-ptit\ndescription: Compile PTIT Markdown reports to LaTeX.\n---\n", encoding="utf-8")

    with_extra = _run_cli("skills", "--workspace", str(ws), "--extra-dir", str(extra_dir), "--no-global", "--query", "latex")
    assert with_extra.returncode == 0
    assert json.loads(with_extra.stdout)["candidates"][0]["scope"] == "extra"

    with_sup = _run_cli("skills", "--workspace", str(ws), "--no-global", "--query", "study", "--include-suppressed")
    assert with_sup.returncode == 0
    assert any(c["name"] == "study" for c in json.loads(with_sup.stdout)["candidates"])

    for bad_args in [
        ("skills", "--workspace", "", "--no-global"),
        ("skills", "--workspace", str(ws), "--no-global", "--query", ""),
    ]:
        bad_res = _run_cli(*bad_args)
        assert bad_res.returncode == 2
        assert "Error:" in bad_res.stderr


def test_cli_export_quiz_csv_xlsx_discovery_and_error_guards(tmp_path):
    quiz_json = tmp_path / "quiz_input.json"
    quiz_json.write_text(
        json.dumps(
            {
                "title": "PTIT OS C2 Quiz",
                "questions": [
                    {
                        "chapter": "C2-Process",
                        "difficulty": "easy",
                        "question": "Which state occurs when waiting for I/O completion?",
                        "options": ["Ready", "Running", "Blocked", "Terminated"],
                        "correct_answer": "C",
                        "explanation": "Waiting/Blocked holds processes awaiting I/O or events.",
                        "source": "[Textbook Ch2]",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    xlsx_out = tmp_path / "exams" / "generated" / "c2_quiz.xlsx"
    csv_out = tmp_path / "exams" / "generated" / "c2_quiz.csv"

    res_xlsx = _run_cli("export-quiz", "--questions", f"@{quiz_json}", "--out", str(xlsx_out), "--json")
    assert res_xlsx.returncode == 0, res_xlsx.stderr
    xlsx_meta = json.loads(res_xlsx.stdout)
    assert xlsx_meta["exported"] == 1
    assert xlsx_meta["format"] == "xlsx"
    assert xlsx_meta["layout"] == "split"
    assert xlsx_meta["sheets"] == ["Questions", "Answer_Key"]

    res_csv = _run_cli("export-quiz", "--questions", f"@{quiz_json}", "--out", str(csv_out), "--json")
    assert res_csv.returncode == 0, res_csv.stderr
    assert json.loads(res_csv.stdout)["format"] == "csv"

    # Existing output without --overwrite must exit 2 with no traceback
    dup_res = _run_cli("export-quiz", "--questions", f"@{quiz_json}", "--out", str(xlsx_out))
    assert dup_res.returncode == 2
    assert "Traceback" not in dup_res.stderr
    assert "Error:" in dup_res.stderr

    # With --overwrite and --layout flat succeeds
    ow_res = _run_cli("export-quiz", "--questions", f"@{quiz_json}", "--out", str(xlsx_out), "--layout", "flat", "--overwrite", "--json")
    assert ow_res.returncode == 0, ow_res.stderr
    assert json.loads(ow_res.stdout)["sheets"] == ["Quiz"]

    # Bad layout on csv and bad JSON file both fail cleanly with code 2
    for bad_args in [
        ("export-quiz", "--questions", f"@{quiz_json}", "--out", str(tmp_path / "bad.csv"), "--layout", "split"),
        ("export-quiz", "--questions", f"@{tmp_path / 'missing.json'}", "--out", str(tmp_path / "x.csv")),
    ]:
        bad_res = _run_cli(*bad_args)
        assert bad_res.returncode == 2
        assert "Traceback" not in bad_res.stderr
        assert "Error:" in bad_res.stderr

    # Roundtrip discover + search on generated files
    disc = _run_cli("discover", "--root", str(tmp_path), "--json")
    assert disc.returncode == 0
    by_rel = {f["rel_path"]: f for f in json.loads(disc.stdout)["files"]}
    assert by_rel["exams/generated/c2_quiz.xlsx"]["category"] == "quiz_xlsx"
    assert by_rel["exams/generated/c2_quiz.csv"]["category"] == "quiz_csv"

    srch = _run_cli("search", "--root", str(tmp_path), "--query", "Blocked", "--json")
    assert srch.returncode == 0
    assert {h["rel_path"] for h in json.loads(srch.stdout)} >= {
        "exams/generated/c2_quiz.xlsx",
        "exams/generated/c2_quiz.csv",
    }
