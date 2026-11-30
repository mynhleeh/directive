import pytest
from study_tracker import export_tsv, log_mistake, queue_add, queue_due, queue_review


def test_mistake_log_creation_escaping_and_trailing_blank_lines(tmp_path):
    mlog = tmp_path / "docs" / "mistake-log.md"
    log_mistake(mlog, "C3-Memory", "Clock U-bit", "Convention", "Forgot U=1 on hit", "Set U=1 on hit", date_str="2026-11-24")
    log_mistake(mlog, "C2-Process", "SRTF", "Arithmetic", "Missed preemption | t=45", "Compare remaining", date_str="2026-11-24")
    content = mlog.read_text(encoding="utf-8")
    assert content.count("| 2026-11-24 |") == 2
    assert r"Missed preemption \| t=45" in content

    # Minor #3: pre-existing table ending in trailing blank lines must not break Markdown table
    mlog.write_text(content.rstrip("\n") + "\n\n   \n", encoding="utf-8")
    log_mistake(mlog, "C4-Disk", "SCAN", "Boundary", "Double 0->0", "Skip edge if at edge", date_str="2026-11-25")
    updated_lines = mlog.read_text(encoding="utf-8").splitlines()
    table_lines = [ln for ln in updated_lines if ln.startswith("|")]
    assert len(table_lines) == 5  # header + separator + 3 data rows
    first_table_idx = next(i for i, ln in enumerate(updated_lines) if ln.startswith("|"))
    assert all(ln.startswith("|") for ln in updated_lines[first_table_idx:])

    # Existing prose file without table header gets table appended cleanly
    prose_log = tmp_path / "notes-log.md"
    prose_log.write_text("# Personal Notes\n\nKeep track of errors.\n\n", encoding="utf-8")
    log_mistake(prose_log, "C1-Intro", "Syscall", "Concept", "Confused mode switch", "Check trap bit", date_str="2026-11-24")
    prose_text = prose_log.read_text(encoding="utf-8")
    assert "| Date | Chapter |" in prose_text
    assert "| 2026-11-24 | C1-Intro |" in prose_text


def test_spaced_repetition_queue_and_export_tsv(tmp_path):
    qfile = tmp_path / "docs" / "study-queue.tsv"
    c1 = queue_add(qfile, "C3-Memory", "Belady anomaly?", "FIFO faults rise with more frames", due_date="2026-11-24")
    c2 = queue_add(qfile, "C2-Process", "PCB role?", "Holds process execution state", due_date="2026-11-30")
    assert c1["id"] == "C001"
    assert c2["id"] == "C002"
    assert [c["id"] for c in queue_due(qfile, on_date="2026-11-24")] == ["C001"]

    r1 = queue_review(qfile, "C001", "pass", on_date="2026-11-24")
    assert (r1["interval_days"], r1["due_date"], r1["reps"]) == (3, "2026-11-27", 1)
    r2 = queue_review(qfile, "C001", "pass", on_date="2026-11-27")
    assert (r2["interval_days"], r2["due_date"], r2["reps"]) == (7, "2026-12-04", 2)
    r3 = queue_review(qfile, "C001", "pass", on_date="2026-12-04")
    assert (r3["interval_days"], r3["due_date"], r3["reps"]) == (14, "2026-12-18", 3)
    r4 = queue_review(qfile, "C001", "fail", on_date="2026-12-18")
    assert (r4["interval_days"], r4["due_date"], r4["lapses"], r4["last_result"]) == (1, "2026-12-19", 1, "fail")

    tsv_out = tmp_path / "anki_export.csv"
    res = export_tsv(qfile, tsv_out)
    assert res["exported"] == 2
    lines = tsv_out.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "Belady anomaly?\tFIFO faults rise with more frames"
    assert lines[1] == "PCB role?\tHolds process execution state"

    empty_export = tmp_path / "empty.csv"
    res_empty = export_tsv(tmp_path / "nonexistent.tsv", empty_export)
    assert res_empty["exported"] == 0
    assert empty_export.read_text(encoding="utf-8") == ""


def test_study_tracker_validation(tmp_path):
    qfile = tmp_path / "study-queue.tsv"
    with pytest.raises(ValueError, match="integer"):
        queue_add(qfile, "C1", "Q", "A", interval_days=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="positive"):
        queue_add(qfile, "C1", "Q", "A", interval_days=0)
    queue_add(qfile, "C1", "Q", "A", due_date="2026-11-24")
    with pytest.raises(ValueError, match="result"):
        queue_review(qfile, "C001", "skip", on_date="2026-11-24")
    with pytest.raises(ValueError, match="not found"):
        queue_review(qfile, "C999", "pass", on_date="2026-11-24")
    with pytest.raises(ValueError):
        log_mistake(tmp_path / "m.md", "C1", "Topic", "Type", "Trap", "Fix", date_str="bad-date")
