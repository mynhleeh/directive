"""Unit and CLI tests for mastery_tracker.py."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import mastery_tracker as mt  # noqa: E402


def _valid_unit(**overrides: object) -> dict:
    base: dict[str, object] = {
        "order": 1,
        "box": 3,
        "status": "verified",
        "due_at_q": 30,
        "last_seen_q": 5,
        "last_outcome": "correct",
        "attempts": 3,
        "correct": 3,
        "incorrect": 0,
        "partial": 0,
        "unsure": 0,
        "streak": 3,
        "in_syllabus": True,
        "traps": [],
    }
    base.update(overrides)
    return base


def test_load_units_csv_txt_json_stdin_and_blank_segments(tmp_path: Path) -> None:
    assert mt.load_units("C1 P1-K1, , C1 P1-K2,", None, None, None) == ["C1 P1-K1", "C1 P1-K2"]

    txt = tmp_path / "units.txt"
    txt.write_text("# comment\n\nU1\n  U2  \n", encoding="utf-8-sig")
    assert mt.load_units(None, str(txt), None, None) == ["U1", "U2"]

    jf = tmp_path / "units.json"
    jf.write_text('["W1", "W2"]', encoding="utf-8")
    assert mt.load_units(None, str(jf), None, None) == ["W1", "W2"]

    assert mt.load_units(None, "-", None, None, stdin_text='["S1", "S2"]') == ["S1", "S2"]
    assert mt.load_units(None, "-", None, None, stdin_text="S1\n# skip\nS2\n") == ["S1", "S2"]


def test_load_units_markdown_escaped_pipe_and_outer_backticks(tmp_path: Path) -> None:
    md = tmp_path / "syllabus.md"
    md.write_text(
        "| File | Topic |\n"
        "| --- | --- |\n"
        "| `lecture/00.pdf` | Intro |\n\n"
        "| Notes | Unit ID | Extra |\n"
        "| :--- | :---: | --- |\n"
        "| a \\| b | `C1 P1-K1` | ok |\n"
        "| c | `C1 P1-K2` | `keep` |\n"
        "| short |\n",
        encoding="utf-8",
    )
    assert mt.load_units(None, str(md), 2, r"^C\d+\s+P\d+-K\d+$") == ["C1 P1-K1", "C1 P1-K2"]

    md2 = tmp_path / "inner.md"
    md2.write_text("| ID |\n| --- |\n| ``X1`` |\n", encoding="utf-8")
    assert mt.load_units(None, str(md2), 1, r".+") == ["`X1`"]


@pytest.mark.parametrize(
    "args",
    [
        (None, None, None, None),
        ("U1", "u.txt", None, None),
        ("U1", None, 1, r"^U\d+$"),
        (None, "u.md", 1, None),
        (None, "u.md", None, r"^U\d+$"),
        (None, "u.md", 0, r"^U\d+$"),
        (None, "u.md", -1, r"^U\d+$"),
        (None, "u.md", 1, r"[invalid"),
        ("U1, u1", None, None, None),
        ("C1  P1-K1, c1 p1-k1", None, None, None),
        (None, "missing.txt", None, None),
        (None, "bad.json", None, None),
        (None, "bad_item.json", None, None),
    ],
)
def test_load_units_invalid_inputs_raise_usage_error(tmp_path: Path, args: tuple) -> None:
    u_csv, u_file, col, pat = args
    if u_file in ("u.txt", "u.md"):
        p = tmp_path / u_file
        p.write_text("U1\n", encoding="utf-8")
        u_file = str(p)
    elif u_file == "bad.json":
        p = tmp_path / u_file
        p.write_text("[not json", encoding="utf-8")
        u_file = str(p)
    elif u_file == "bad_item.json":
        p = tmp_path / u_file
        p.write_text('["U1", "   "]', encoding="utf-8")
        u_file = str(p)
    elif u_file == "missing.txt":
        u_file = str(tmp_path / u_file)
    with pytest.raises(mt.UsageError):
        mt.load_units(u_csv, u_file, col, pat)


def test_parse_iso_date_rejects_non_hyphenated_python311_forms() -> None:
    assert mt.parse_iso_date("2026-12-17") == "2026-12-17"
    for bad in ("20261217", "2026-W50-1", "2026-12-17T10:00:00", "2026-02-30", "17-12-2026", 20261217):
        with pytest.raises(mt.UsageError):
            mt.parse_iso_date(bad, exc_cls=mt.UsageError)


def test_load_state_missing_is_readonly_and_heals_stale_status(tmp_path: Path) -> None:
    missing = tmp_path / "nested" / "study-state.json"
    st, init = mt.load_state(missing)
    assert init is False
    assert st == {
        "schema_version": 1,
        "q_count": 0,
        "due_streak_since_new": 0,
        "updated_at": None,
        "units": {},
    }
    assert not missing.parent.exists()

    raw = {
        "schema_version": 1,
        "q_count": 5,
        "due_streak_since_new": 1,
        "updated_at": "2026-12-17",
        "units": {"U1": _valid_unit(box=3, status="learning")},
    }
    missing.parent.mkdir()
    missing.write_bytes(b"\xef\xbb\xbf" + json.dumps(raw).encode("utf-8"))
    st2, init2 = mt.load_state(missing)
    assert init2 is True
    assert st2["units"]["U1"]["status"] == "verified"


@pytest.mark.parametrize(
    "mutator",
    [
        lambda d: d.update(schema_version=2),
        lambda d: d.update(schema_version=True),
        lambda d: d.update(q_count=-1),
        lambda d: d.update(q_count=False),
        lambda d: d.update(due_streak_since_new=-1),
        lambda d: d.update(due_streak_since_new=True),
        lambda d: d.update(updated_at="20261217"),
        lambda d: d.update(units=[]),
        lambda d: d["units"].update({"": _valid_unit()}),
        lambda d: d["units"].update({"u1": _valid_unit()}),
        lambda d: d["units"]["U1"].update(order=0),
        lambda d: d["units"]["U1"].update(order=True),
        lambda d: d["units"]["U1"].update(in_syllabus="yes"),
        lambda d: d["units"]["U1"].update(box=True),
        lambda d: d["units"]["U1"].update(box=5),
        lambda d: d["units"]["U1"].update(box=-1),
        lambda d: d["units"]["U1"].update(due_at_q=None),
        lambda d: d["units"]["U1"].update(box=None, due_at_q=3),
        lambda d: d["units"]["U1"].update(due_at_q=2),
        lambda d: d["units"]["U1"].update(due_at_q=True),
        lambda d: d["units"]["U1"].update(last_seen_q=6),
        lambda d: d["units"]["U1"].update(last_seen_q=0),
        lambda d: d["units"]["U1"].update(last_seen_q=True),
        lambda d: d["units"]["U1"].update(last_outcome="skip"),
        lambda d: d["units"]["U1"].update(attempts=2),
        lambda d: d["units"]["U1"].update(correct=True),
        lambda d: d["units"]["U1"].update(incorrect=-1),
        lambda d: d["units"]["U1"].update(streak=4),
        lambda d: d["units"]["U1"].update(
            box=None, due_at_q=None, attempts=1, correct=1, streak=1, last_seen_q=1, last_outcome="correct"
        ),
        lambda d: d["units"]["U1"].update(
            box=0, due_at_q=3, attempts=0, correct=0, streak=0, last_seen_q=None, last_outcome=None
        ),
        lambda d: d["units"]["U1"].update(traps="bad"),
        lambda d: d["units"]["U1"].update(
            traps=[{"q": 0, "date": "2026-12-17", "outcome": "incorrect", "note": "x"}]
        ),
        lambda d: d["units"]["U1"].update(
            traps=[{"q": True, "date": "2026-12-17", "outcome": "incorrect", "note": "x"}]
        ),
        lambda d: d["units"]["U1"].update(
            traps=[{"q": 1, "date": "20261217", "outcome": "incorrect", "note": "x"}]
        ),
        lambda d: d["units"]["U1"].update(
            traps=[{"q": 1, "date": "2026-12-17", "outcome": "skip", "note": "x"}]
        ),
        lambda d: d["units"]["U1"].update(
            traps=[{"q": 1, "date": "2026-12-17", "outcome": "incorrect", "note": "   "}]
        ),
    ],
)
def test_load_state_rejects_corrupt_invariants(tmp_path: Path, mutator) -> None:
    p = tmp_path / "s.json"
    doc = {
        "schema_version": 1,
        "q_count": 5,
        "due_streak_since_new": 0,
        "updated_at": None,
        "units": {"U1": _valid_unit()},
    }
    mutator(doc)
    p.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(mt.StateError):
        mt.load_state(p)


def test_load_state_rejects_invalid_json_non_object_and_directory(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{bad", encoding="utf-8")
    with pytest.raises(mt.StateError):
        mt.load_state(bad)
    arr = tmp_path / "arr.json"
    arr.write_text("[]", encoding="utf-8")
    with pytest.raises(mt.StateError):
        mt.load_state(arr)
    with pytest.raises(mt.StateError):
        mt.load_state(tmp_path)


def test_sync_units_preserves_archived_reactivates_updates_casing_and_saves_lf_no_bom(tmp_path: Path) -> None:
    st = {
        "schema_version": 1,
        "q_count": 5,
        "due_streak_since_new": 0,
        "updated_at": "2026-12-17",
        "units": {"c1 p1-k1": _valid_unit(order=1), "OLD": _valid_unit(order=2)},
    }
    active = mt.sync_units(st, ["C1 P1-K1", "C1 P1-K2"])
    assert active == {"c1 p1-k1": "C1 P1-K1", "c1 p1-k2": "C1 P1-K2"}
    assert "C1 P1-K1" in st["units"] and "c1 p1-k1" not in st["units"]
    assert st["units"]["C1 P1-K2"]["status"] == "untested" and st["units"]["C1 P1-K2"]["order"] == 2
    assert st["units"]["OLD"]["in_syllabus"] is False and st["units"]["OLD"]["order"] == 2

    mt.sync_units(st, ["C1 P1-K1", "OLD"])
    assert st["units"]["OLD"]["in_syllabus"] is True
    assert st["units"]["OLD"]["order"] == 2
    assert st["units"]["OLD"]["attempts"] == 3

    mt.sync_units(st, ["C1 P1-K1", "C1 P1-K2"])
    st["units"]["C1 P1-K1"]["status"] = "stale"
    out = tmp_path / "dir" / "state.json"
    mt.save_state_atomic(out, st)
    raw = out.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" not in raw
    assert raw.endswith(b"\n")
    loaded = json.loads(raw.decode("utf-8"))
    assert list(loaded["units"].keys()) == ["C1 P1-K1", "C1 P1-K2", "OLD"]
    assert loaded["units"]["C1 P1-K1"]["status"] == "verified"


def test_transitions_all_six_cells_and_off_by_one_spacing() -> None:
    st = mt.default_state()
    mt.sync_units(st, ["U1", "U2", "U3", "U4"])

    d1 = mt.apply_outcome(st, "U1", "correct", "2026-12-17")
    assert d1["classification"] == "new" and d1["box_before"] is None and d1["box_after"] == 1
    assert d1["status_before"] == "untested" and d1["status_after"] == "learning"
    assert d1["due_at_q_after"] == 6 and st["q_count"] == 1 and st["due_streak_since_new"] == 0
    assert st["units"]["U1"]["streak"] == 1 and st["units"]["U1"]["attempts"] == 1

    d2 = mt.apply_outcome(st, "U2", "incorrect", "2026-12-17")
    assert d2["classification"] == "new" and d2["box_after"] == 0 and d2["due_at_q_after"] == 4
    assert st["q_count"] == 2 and st["due_streak_since_new"] == 0 and st["units"]["U2"]["streak"] == 0

    # Early correct on U2 (q_before=2 < 4): keeps box 0, shifts due_at_q to 3+2=5, preserves due_streak
    d3 = mt.apply_outcome(st, "U2", "correct", "2026-12-17")
    assert d3["classification"] == "early" and d3["box_after"] == 0 and d3["due_at_q_after"] == 5
    assert st["due_streak_since_new"] == 0 and st["units"]["U2"]["streak"] == 1

    # 1st intervening other-unit question (U1 early correct, q_before=3 < 6)
    d4 = mt.apply_outcome(st, "U1", "correct", "2026-12-17")
    assert d4["classification"] == "early" and d4["box_after"] == 1 and d4["due_at_q_after"] == 9
    assert st["q_count"] == 4  # U2 is still 1 question short of due_at_q=5

    # 2nd intervening other-unit question (U3 new)
    mt.apply_outcome(st, "U3", "correct", "2026-12-17")
    assert st["q_count"] == 5  # U2 now has 2 intervening other-unit questions (q=4, q=5)

    # U2 due correct climbs 0 -> 1 -> 2 -> 3 -> 4 -> 4
    for expected_box, expected_status, expected_gap in [
        (1, "learning", 5),
        (2, "learning", 12),
        (3, "verified", 25),
        (4, "verified", 50),
        (4, "verified", 50),
    ]:
        st["q_count"] = st["units"]["U2"]["due_at_q"]
        prev_streak = st["due_streak_since_new"]
        delta = mt.apply_outcome(st, "U2", "correct", "2026-12-17")
        assert delta["classification"] == "due"
        assert delta["box_after"] == expected_box
        assert delta["status_after"] == expected_status
        assert delta["due_at_q_after"] == st["q_count"] + expected_gap
        assert st["due_streak_since_new"] == prev_streak + 1

    # Early partial resets box 4 -> 0 and leaves due_streak_since_new unchanged
    prev_ds = st["due_streak_since_new"]
    d_early_miss = mt.apply_outcome(st, "U2", "partial", "2026-12-17")
    assert d_early_miss["classification"] == "early" and d_early_miss["box_after"] == 0
    assert d_early_miss["status_after"] == "learning" and d_early_miss["due_at_q_after"] == st["q_count"] + 2
    assert st["due_streak_since_new"] == prev_ds and st["units"]["U2"]["streak"] == 0

    # Due unsure keeps box 0, increments due_streak_since_new
    st["q_count"] = st["units"]["U2"]["due_at_q"] + 5
    d_due_miss = mt.apply_outcome(st, "U2", "unsure", "2026-12-17")
    assert d_due_miss["classification"] == "due" and d_due_miss["box_after"] == 0
    assert d_due_miss["due_at_q_after"] == st["q_count"] + 2
    assert st["due_streak_since_new"] == prev_ds + 1

    u2 = st["units"]["U2"]
    assert u2["attempts"] == u2["correct"] + u2["incorrect"] + u2["partial"] + u2["unsure"] == 9
    assert st["updated_at"] == "2026-12-17"


def test_traps_ignore_blank_and_dedupe_normalized() -> None:
    st = mt.default_state()
    mt.sync_units(st, ["U1"])

    for blank in (None, "", "   \t  "):
        d = mt.apply_outcome(st, "U1", "incorrect", "2026-12-17", note=blank)
        assert d["trap_added"] is False and d["trap_updated"] is False
    assert st["units"]["U1"]["traps"] == []

    d_add = mt.apply_outcome(st, "U1", "incorrect", "2026-12-17", note="  Forgot * 8 ")
    assert d_add["trap_added"] is True and d_add["trap_updated"] is False
    assert st["units"]["U1"]["traps"] == [{"q": 4, "date": "2026-12-17", "outcome": "incorrect", "note": "Forgot * 8"}]

    d_upd = mt.apply_outcome(st, "U1", "partial", "2026-12-18", note="forgot   *   8")
    assert d_upd["trap_added"] is False and d_upd["trap_updated"] is True
    assert st["units"]["U1"]["traps"] == [{"q": 5, "date": "2026-12-18", "outcome": "partial", "note": "forgot   *   8"}]

    d_add2 = mt.apply_outcome(st, "U1", "unsure", "2026-12-18", note="Byte vs bit")
    assert d_add2["trap_added"] is True and len(st["units"]["U1"]["traps"]) == 2


def test_prefix_boundary_and_next_mixing_and_tiebreaks() -> None:
    for uid in ("C1", "C1 P1-K1", "C1-1", "C1.1", "C1_a", "C1/2", "C1:x", "c1 p2-k1"):
        assert mt.matches_prefix(uid, "C1") is True
    for uid in ("C10", "C10 P1-K1", "XC1", "C2 P1-K1"):
        assert mt.matches_prefix(uid, "C1") is False

    st = {
        "schema_version": 1,
        "q_count": 20,
        "due_streak_since_new": 2,
        "updated_at": "2026-12-17",
        "units": {
            "C1 P1-K1": _valid_unit(order=1, box=1, due_at_q=10, last_seen_q=5, incorrect=0),
            "C1 P1-K2": _valid_unit(order=2, box=0, due_at_q=18, last_seen_q=16, attempts=3, correct=2, incorrect=1, streak=0),
            "C1 P1-K3": _valid_unit(order=3, box=0, due_at_q=18, last_seen_q=16, attempts=3, correct=1, incorrect=2, streak=0),
            "C1 P1-K4": _valid_unit(order=4, box=0, due_at_q=15, last_seen_q=13, attempts=3, correct=2, incorrect=1, streak=0),
            "C10 P1-K1": _valid_unit(order=6, box=0, due_at_q=3, last_seen_q=1, attempts=3, correct=0, incorrect=3, streak=0),
            "OLD": _valid_unit(order=7, box=0, due_at_q=3, last_seen_q=1, in_syllabus=False),
        },
    }
    mt.sync_units(st, ["C1 P1-K1", "C1 P1-K2", "C1 P1-K3", "C1 P1-K4", "C1 P2-K1", "C10 P1-K1"])

    # Scoped to C1: excludes C10 and OLD. Due order: K4 (box 0, due 15), K3 (box 0, due 18, wrong 2), K2 (box 0, due 18, wrong 1), K1 (box 1)
    n1 = mt.select_next(st, True, prefix="C1")
    assert n1["reason"] == "due" and n1["unit"]["id"] == "C1 P1-K4"
    assert n1["unit"]["overdue_by"] == 5 and n1["unit"]["is_due"] is True and n1["unit"]["is_early"] is False
    assert n1["counts"] == {"total": 5, "untested": 1, "learning": 4, "verified": 0, "due": 4, "early": 0}

    # After 1 due review, due_streak_since_new hits 3 -> new_interleave picks C1 P2-K1
    mt.apply_outcome(st, "C1 P1-K4", "correct", "2026-12-17")
    assert st["due_streak_since_new"] == 3
    n2 = mt.select_next(st, True, prefix="C1")
    assert n2["reason"] == "new_interleave" and n2["unit"]["id"] == "C1 P2-K1"
    assert n2["unit"]["overdue_by"] is None and n2["unit"]["is_due"] is False and n2["unit"]["is_early"] is False

    # due_only bypasses interleave and picks K3 over K2 (wrong_total 2 > 1)
    n_due = mt.select_next(st, True, prefix="C1", due_only=True)
    assert n_due["reason"] == "due" and n_due["unit"]["id"] == "C1 P1-K3"

    # Archived and unknown unit -> empty_scope
    assert mt.select_next(st, True, unit="OLD")["reason"] == "empty_scope"
    assert mt.select_next(st, True, unit="NOPE")["reason"] == "empty_scope"
    assert mt.select_next(st, True, prefix="C9")["reason"] == "empty_scope"

    # All early -> early_fallback; due_only -> no_due
    st_early = {
        "schema_version": 1,
        "q_count": 5,
        "due_streak_since_new": 0,
        "updated_at": "2026-12-17",
        "units": {
            "A": _valid_unit(order=1, box=2, due_at_q=20),
            "B": _valid_unit(order=2, box=1, due_at_q=10),
            "C": _valid_unit(order=3, box=0, due_at_q=10),
        },
    }
    ne = mt.select_next(st_early, True)
    assert ne["reason"] == "early_fallback" and ne["unit"]["id"] == "C" and ne["unit"]["is_early"] is True
    assert mt.select_next(st_early, True, due_only=True) == {
        "initialized": True,
        "q_count": 5,
        "due_streak_since_new": 0,
        "counts": {"total": 3, "untested": 0, "learning": 3, "verified": 0, "due": 0, "early": 3},
        "reason": "no_due",
        "unit": None,
    }


def test_status_json_sort_priority_archived_counts_and_table(tmp_path: Path) -> None:
    st = {
        "schema_version": 1,
        "q_count": 10,
        "due_streak_since_new": 1,
        "updated_at": "2026-12-17",
        "units": {
            "A": _valid_unit(order=1, box=3, due_at_q=30),
            "C": _valid_unit(order=3, box=0, due_at_q=8, last_seen_q=6, attempts=2, correct=1, incorrect=1, streak=0),
            "OLD": _valid_unit(order=4, box=0, due_at_q=3, last_seen_q=1, in_syllabus=False),
        },
    }
    mt.sync_units(st, ["A", "B", "C"])
    sp = tmp_path / "state.json"

    s_ord = mt.build_status(st, sp, True)
    assert [u["id"] for u in s_ord["units"]] == ["A", "B", "C"]
    assert s_ord["counts"] == {"total": 3, "untested": 1, "learning": 1, "verified": 1, "due": 1, "early": 1, "archived": 1}
    assert s_ord["units"][0]["overdue_by"] is None and s_ord["units"][2]["overdue_by"] == 2

    s_pri = mt.build_status(st, sp, True, include_all=True, sort_by="priority")
    assert [u["id"] for u in s_pri["units"]] == ["C", "B", "A", "OLD"]
    assert s_pri["counts"]["total"] == 3 and s_pri["counts"]["archived"] == 1

    s_old_hide = mt.build_status(st, sp, True, unit="OLD", include_all=False)
    assert s_old_hide["units"] == [] and s_old_hide["counts"]["archived"] == 1 and s_old_hide["counts"]["total"] == 0
    s_old_show = mt.build_status(st, sp, True, unit="OLD", include_all=True)
    assert [u["id"] for u in s_old_show["units"]] == ["OLD"] and s_old_show["counts"]["archived"] == 1

    s_unk = mt.build_status(st, sp, True, unit="UNKNOWN")
    assert s_unk["units"] == [] and all(v == 0 for v in s_unk["counts"].values())

    tbl_no_all = mt.format_status_table(s_ord, include_all=False)
    assert tbl_no_all.splitlines()[0] == "Q: 10 | Due streak: 1/3 | Due: 1 | Untested: 1 | Learning: 1 | Verified: 1"
    assert "| Unit | Status | Box | Due@Q | Flag | Acc | Traps |" in tbl_no_all
    assert "due (+2)" in tbl_no_all and "early" in tbl_no_all and "new" in tbl_no_all and "archived" not in tbl_no_all

    tbl_all = mt.format_status_table(s_pri, include_all=True)
    assert tbl_all.splitlines()[0].endswith(" | Archived: 1")
    assert "archived" in tbl_all


def test_record_batch_order_skip_atomicity_and_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sp = tmp_path / "state.json"

    # Empty & all-skip on absent file without --init -> exit 0, written=False, no file created
    for payload in ("[]", '[{"unit": "OUT", "outcome": "skip", "date": "not-checked"}]'):
        bf = tmp_path / "batch.json"
        bf.write_text(payload, encoding="utf-8")
        rc = mt.main(["record-batch", "--state", str(sp), "--units", "U1,U2", "--input", str(bf)])
        assert rc == 0 and not sp.exists()
        out = json.loads(capsys.readouterr().out)
        assert out["written"] is False and out["initialized"] is False and out["recorded_count"] == 0

    # Malformed skip items -> exit 2
    for bad_payload in (
        '["skip"]',
        '[{"unit": "", "outcome": "skip"}]',
        '[{"unit": "X", "outcome": "skip", "note": 123}]',
        '[{"unit": "X", "outcome": "skip", "note": null}]',
        '[{"unit": "X", "outcome": "skip", "date": 123}]',
        '{"not": "list"}',
    ):
        bf = tmp_path / "bad.json"
        bf.write_text(bad_payload, encoding="utf-8")
        assert mt.main(["record-batch", "--state", str(sp), "--units", "U1", "--input", str(bf)]) == 2
        capsys.readouterr()

    # Non-empty batch on absent file without --init -> exit 1
    bf = tmp_path / "one.json"
    bf.write_text('[{"unit": "U1", "outcome": "correct"}]', encoding="utf-8")
    assert mt.main(["record-batch", "--state", str(sp), "--units", "U1", "--input", str(bf)]) == 1
    assert not sp.exists()
    capsys.readouterr()

    # Invalid item after valid item -> exit 2, atomic rollback (0 writes)
    bf_mix = tmp_path / "mix.json"
    bf_mix.write_text('[{"unit": "U1", "outcome": "correct"}, {"unit": "GHOST", "outcome": "correct"}]', encoding="utf-8")
    assert mt.main(["record-batch", "--state", str(sp), "--units", "U1", "--input", str(bf_mix), "--init"]) == 2
    assert not sp.exists()
    capsys.readouterr()

    # Invalid dates -> exit 2
    bf_date = tmp_path / "bdate.json"
    bf_date.write_text('[{"unit": "U1", "outcome": "correct", "date": "2026-W50-1"}]', encoding="utf-8")
    assert mt.main(["record-batch", "--state", str(sp), "--units", "U1", "--input", str(bf_date), "--init"]) == 2
    assert mt.main(["record", "--state", str(sp), "--units", "U1", "--unit", "U1", "--outcome", "correct", "--date", "20261217", "--init"]) == 2
    capsys.readouterr()

    # Double stdin -> exit 2
    assert mt.main(["record-batch", "--state", str(sp), "--units-file", "-", "--input", "-"]) == 2
    capsys.readouterr()

    # Empty unit source on record / record-batch -> exit 2
    assert mt.main(["record", "--state", str(sp), "--units", " , ", "--unit", "U1", "--outcome", "correct", "--init"]) == 2
    empty_bf = tmp_path / "empty.json"
    empty_bf.write_text("[]", encoding="utf-8")
    assert mt.main(["record-batch", "--state", str(sp), "--units", " , ", "--input", str(empty_bf)]) == 2
    capsys.readouterr()

    # Valid sequential batch with 2 items for U1 + 1 out-of-syllabus skip
    bf_ok = tmp_path / "ok.json"
    bf_ok.write_text(
        json.dumps([
            {"unit": "u1", "outcome": "correct"},
            {"unit": "A1", "outcome": "skip"},
            {"unit": "U1", "outcome": "incorrect", "note": "Missed edge"},
        ]),
        encoding="utf-8",
    )
    assert mt.main(["record-batch", "--state", str(sp), "--units", "U1,U2", "--input", str(bf_ok), "--date", "2026-12-17", "--init"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["written"] is True and res["recorded_count"] == 2 and res["skipped_count"] == 1
    assert res["q_count_before"] == 0 and res["q_count_after"] == 2
    assert res["deltas"][0]["box_after"] == 1 and res["deltas"][0]["due_at_q_after"] == 6
    assert res["deltas"][1]["box_after"] == 0 and res["deltas"][1]["due_at_q_after"] == 4
    assert res["deltas"][1]["classification"] == "early" and res["deltas"][1]["trap_added"] is True
    assert res["next"]["unit"]["id"] == "U2" and res["next"]["reason"] == "new_no_due"

    # Empty batch against corrupt state file -> exit 1
    sp.write_text("{corrupt", encoding="utf-8")
    assert mt.main(["record-batch", "--state", str(sp), "--units", "U1", "--input", str(empty_bf)]) == 1
    capsys.readouterr()


def test_cli_subprocess_init_guard_and_idempotency(tmp_path: Path) -> None:
    script = SCRIPTS_DIR / "mastery_tracker.py"
    sp = tmp_path / "sub" / "state.json"

    r_no_init = subprocess.run(
        [sys.executable, "-B", str(script), "record", "--state", str(sp), "--units", "C1 P1-K1,C1 P1-K2", "--unit", "C1 P1-K1", "--outcome", "correct"],
        capture_output=True, text=True, check=False,
    )
    assert r_no_init.returncode == 1 and r_no_init.stderr.strip() and not sp.exists()

    r_init = subprocess.run(
        [sys.executable, "-B", str(script), "record", "--state", str(sp), "--units", "C1 P1-K1,C1 P1-K2", "--unit", "C1 P1-K1", "--outcome", "correct", "--date", "2026-12-17", "--init"],
        capture_output=True, text=True, check=False,
    )
    assert r_init.returncode == 0
    j1 = json.loads(r_init.stdout)
    assert j1["written"] is True and j1["q_count"] == 1 and j1["next"]["unit"]["id"] == "C1 P1-K2"

    r_idem = subprocess.run(
        [sys.executable, "-B", str(script), "record", "--state", str(sp), "--units", "C1 P1-K1,C1 P1-K2", "--unit", "C1 P1-K2", "--outcome", "incorrect", "--date", "2026-12-17", "--init"],
        capture_output=True, text=True, check=False,
    )
    assert r_idem.returncode == 0 and json.loads(r_idem.stdout)["q_count"] == 2

    r_conflict = subprocess.run(
        [sys.executable, "-B", str(script), "record", "--state", str(sp), "--units", "C1 P1-K1", "--unit", "C1 P1-K1", "--outcome", "correct", "--prefix", "C1", "--scope-unit", "C1 P1-K1"],
        capture_output=True, text=True, check=False,
    )
    assert r_conflict.returncode == 2

    r_batch = subprocess.run(
        [sys.executable, "-B", str(script), "record-batch", "--state", str(sp), "--units", "C1 P1-K1,C1 P1-K2", "--input", "-", "--date", "2026-12-17"],
        input='[{"unit": "C1 P1-K1", "outcome": "correct"}]',
        capture_output=True, text=True, check=False,
    )
    assert r_batch.returncode == 0 and json.loads(r_batch.stdout)["q_count_after"] == 3

    r_tbl = subprocess.run(
        [sys.executable, "-B", str(script), "status", "--state", str(sp), "--units", "C1 P1-K1,C1 P1-K2", "--format", "table"],
        capture_output=True, text=True, check=False,
    )
    assert r_tbl.returncode == 0 and "Q: 3 |" in r_tbl.stdout


def test_review_utf8_bom_stdin_and_decode_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    script = SCRIPTS_DIR / "mastery_tracker.py"
    sp = tmp_path / "state.json"

    # UTF-8 with Vietnamese trap & BOM piped via stdin under strict cp1252 env (PYTHONUTF8=0, PYTHONIOENCODING=cp1252)
    env = {"PATH": str(Path(sys.executable).parent), "PYTHONUTF8": "0", "PYTHONIOENCODING": "cp1252"}
    batch_bytes = "\ufeff" + json.dumps(
        [{"unit": "C1 P1-K1", "outcome": "incorrect", "note": "Nhầm đổi byte sang bit"}],
        ensure_ascii=False,
    )
    r_utf8 = subprocess.run(
        [sys.executable, "-B", str(script), "record-batch", "--state", str(sp), "--units", "C1 P1-K1", "--input", "-", "--date", "2026-12-17", "--init"],
        input=batch_bytes.encode("utf-8"),
        capture_output=True,
        env=env,
        check=False,
    )
    assert r_utf8.returncode == 0, r_utf8.stderr.decode("utf-8", errors="replace")
    saved = json.loads(sp.read_text(encoding="utf-8"))
    assert saved["units"]["C1 P1-K1"]["traps"][0]["note"] == "Nhầm đổi byte sang bit"

    # BOM + Markdown table via stdin_text
    assert mt.load_units(None, "-", 1, r"^U\d+$", stdin_text="\ufeff| ID |\n| --- |\n| `U1` |\n") == ["U1"]

    # Non-CP1252 unit ID in status --format table under cp1252 stdout must not crash
    r_tbl = subprocess.run(
        [sys.executable, "-B", str(script), "status", "--state", str(tmp_path / "missing.json"), "--units", "Mạng-1", "--format", "table"],
        capture_output=True,
        env=env,
        check=False,
    )
    assert r_tbl.returncode == 0 and "Mạng-1" in r_tbl.stdout.decode("utf-8")

    # Non-CP1252 filename in stderr error under cp1252 must not crash
    bad_name = tmp_path / "thiếu-tệp.txt"
    r_err = subprocess.run(
        [sys.executable, "-B", str(script), "status", "--state", str(tmp_path / "missing.json"), "--units-file", str(bad_name)],
        capture_output=True,
        env=env,
        check=False,
    )
    assert r_err.returncode == 2 and r_err.stderr

    # UnicodeDecodeError (UTF-16 / invalid UTF-8 bytes) -> exit 1 for --state, exit 2 for --units-file and --input
    bad_bytes = tmp_path / "utf16.bin"
    bad_bytes.write_bytes(b"\xff\xfe\x00\xd8")
    assert mt.main(["status", "--state", str(bad_bytes), "--units", "U1"]) == 1
    assert mt.main(["status", "--state", str(tmp_path / "missing.json"), "--units-file", str(bad_bytes)]) == 2
    assert mt.main(["record-batch", "--state", str(tmp_path / "missing.json"), "--units", "U1", "--input", str(bad_bytes)]) == 2
    capsys.readouterr()


def test_review_markdown_double_backslash_fences_and_padded_backticks(tmp_path: Path) -> None:
    md = tmp_path / "complex.md"
    md.write_text(
        "| Note | Unit |\n"
        "| --- | --- |\n"
        "| C:\\dir\\\\| ` C1 P1-K1 ` |\n"
        "| a\\\\|\n"
        "```markdown\n"
        "| Note | Unit |\n"
        "| --- | --- |\n"
        "| fake | `C1 P1-K1` |\n"
        "| fake | `C9 P9-K9` |\n"
        "```\n"
        "~~~\n"
        "| Note | Unit |\n"
        "| --- | --- |\n"
        "| fake | `C8 P8-K8` |\n"
        "~~~\n"
        "| ok \\| here | `C1 P1-K2` |\n",
        encoding="utf-8",
    )
    assert mt.load_units(None, str(md), 2, r"^C\d+\s+P\d+-K\d+$") == ["C1 P1-K1", "C1 P1-K2"]
    assert mt.load_units(None, str(md), 1, r"^a\\\\$") == ["a\\\\"]


def test_review_status_validation_dup_keys_unicode_digits_and_blank_state(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Stored status missing or non-string -> StateError (exit 1); stale legacy string -> heals
    for bad_status in (123, True, None, [], {}):
        p = tmp_path / "bad_st.json"
        doc = {"schema_version": 1, "q_count": 5, "due_streak_since_new": 0, "updated_at": None, "units": {"U1": _valid_unit(status=bad_status)}}
        p.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(mt.StateError):
            mt.load_state(p)
    p_miss = tmp_path / "miss_st.json"
    u = _valid_unit()
    del u["status"]
    p_miss.write_text(json.dumps({"schema_version": 1, "q_count": 5, "due_streak_since_new": 0, "updated_at": None, "units": {"U1": u}}), encoding="utf-8")
    with pytest.raises(mt.StateError):
        mt.load_state(p_miss)
    p_legacy = tmp_path / "legacy_st.json"
    p_legacy.write_text(json.dumps({"schema_version": 1, "q_count": 5, "due_streak_since_new": 0, "updated_at": None, "units": {"U1": _valid_unit(box=1, status="spot-checked")}}), encoding="utf-8")
    st_leg, _ = mt.load_state(p_legacy)
    assert st_leg["units"]["U1"]["status"] == "learning"

    # Exact duplicate JSON keys -> StateError
    p_dup = tmp_path / "dup.json"
    raw_unit = json.dumps(_valid_unit())
    p_dup.write_text('{"schema_version": 1, "q_count": 5, "due_streak_since_new": 0, "updated_at": null, "units": {"U1": ' + raw_unit + ', "U1": ' + raw_unit + '}}', encoding="utf-8")
    with pytest.raises(mt.StateError):
        mt.load_state(p_dup)

    # Unicode digits rejected with YYYY-MM-DD message; 2026-W50-1 in stored state rejected
    with pytest.raises(mt.UsageError, match="YYYY-MM-DD"):
        mt.parse_iso_date("٢٠٢٦-١٢-١٧")
    p_wk = tmp_path / "wk.json"
    p_wk.write_text(json.dumps({"schema_version": 1, "q_count": 5, "due_streak_since_new": 0, "updated_at": "2026-W50-1", "units": {"U1": _valid_unit()}}), encoding="utf-8")
    with pytest.raises(mt.StateError):
        mt.load_state(p_wk)

    # Partial untouched-vs-touched mismatches -> StateError
    for overrides in (
        {"box": None, "due_at_q": None, "attempts": 0, "correct": 0, "streak": 0, "last_seen_q": 1, "last_outcome": None},
        {"box": None, "due_at_q": None, "attempts": 0, "correct": 0, "streak": 0, "last_seen_q": None, "last_outcome": "correct"},
        {"box": 1, "due_at_q": 6, "attempts": 1, "correct": 1, "streak": 1, "last_seen_q": None, "last_outcome": "correct"},
        {"box": 1, "due_at_q": 6, "attempts": 1, "correct": 1, "streak": 1, "last_seen_q": 1, "last_outcome": None},
    ):
        pm = tmp_path / "part.json"
        pm.write_text(json.dumps({"schema_version": 1, "q_count": 5, "due_streak_since_new": 0, "updated_at": None, "units": {"U1": _valid_unit(**overrides)}}), encoding="utf-8")
        with pytest.raises(mt.StateError):
            mt.load_state(pm)

    # Blank / whitespace --state -> exit 2 (not exit 1 directory error)
    for blank_state in ("", "   "):
        assert mt.main(["status", "--state", blank_state, "--units", "U1"]) == 2
        capsys.readouterr()


def test_review_record_validation_order_table_escape_and_remaining_gaps(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    corrupt = tmp_path / "corrupt.json"
    corrupt.write_text("{corrupt", encoding="utf-8")
    # record validates --outcome and --unit BEFORE loading corrupt state -> exit 2
    assert mt.main(["record", "--state", str(corrupt), "--units", "U1", "--unit", "U1", "--outcome", "bogus"]) == 2
    assert mt.main(["record", "--state", str(corrupt), "--units", "U1", "--unit", "GHOST", "--outcome", "correct"]) == 2
    assert mt.main(["record", "--state", str(tmp_path), "--units", "U1", "--unit", "GHOST", "--outcome", "correct"]) == 2
    capsys.readouterr()

    # Table pipe & newline escaping: a|b -> a\|b, a\|b -> a\\\|b, a\b unchanged, newlines collapsed
    st = mt.default_state()
    mt.sync_units(st, ["a|b", r"a\|b", r"a\b", "line1\nline2", "U5"])
    payload = mt.build_status(st, tmp_path / "s.json", False)
    tbl = mt.format_status_table(payload)
    assert "| a\\|b | untested | - | - | new | 0/0 | 0 |" in tbl
    assert "| a\\\\\\|b | untested | - | - | new | 0/0 | 0 |" in tbl
    assert "| a\\b | untested | - | - | new | 0/0 | 0 |" in tbl
    assert "| line1 line2 | untested | - | - | new | 0/0 | 0 |" in tbl

    # Deterministic archived tie-break on shared order under --sort priority
    st_arch = {
        "schema_version": 1, "q_count": 5, "due_streak_since_new": 0, "updated_at": None,
        "units": {"Z_OLD": _valid_unit(order=1, in_syllabus=False), "A_OLD": _valid_unit(order=1, in_syllabus=False)},
    }
    sp = tmp_path / "arch.json"
    res_pri = mt.build_status(st_arch, sp, True, include_all=True, sort_by="priority")
    assert [u["id"] for u in res_pri["units"]] == ["A_OLD", "Z_OLD"]

    # non_str.json unit source -> UsageError
    ns = tmp_path / "non_str.json"
    ns.write_text("[123]", encoding="utf-8")
    with pytest.raises(mt.UsageError):
        mt.load_units(None, str(ns), None, None)

    # All 10 keys of empty record-batch payload (with --init on absent file, and on existing valid file)
    absent = tmp_path / "absent.json"
    empty_bf = tmp_path / "empty.json"
    empty_bf.write_text("[]", encoding="utf-8")
    assert mt.main(["record-batch", "--state", str(absent), "--units", "U1", "--input", str(empty_bf), "--init"]) == 0
    assert not absent.exists()
    out_empty = json.loads(capsys.readouterr().out)
    assert set(out_empty.keys()) == {
        "state_path", "initialized", "written", "recorded_count", "skipped_count",
        "q_count_before", "q_count_after", "due_streak_since_new", "deltas", "next",
    }
    assert out_empty["initialized"] is False and out_empty["written"] is False and out_empty["deltas"] == []

    # Missing/invalid-JSON --input and double-stdin stderr
    assert mt.main(["record-batch", "--state", str(absent), "--units", "U1", "--input", str(tmp_path / "nope.json")]) == 2
    bad_bf = tmp_path / "bad_bf.json"
    bad_bf.write_text("{bad", encoding="utf-8")
    assert mt.main(["record-batch", "--state", str(absent), "--units", "U1", "--input", str(bad_bf)]) == 2
    capsys.readouterr()
    assert mt.main(["record-batch", "--state", str(absent), "--units-file", "-", "--input", "-"]) == 2
    assert capsys.readouterr().err.strip()

    # Empty batch on existing valid file preserves initialized=True and written=False
    valid_sp = tmp_path / "valid.json"
    assert mt.main(["record", "--state", str(valid_sp), "--units", "C1 P1-K1,C1 P1-K2,C2 P1-K1", "--unit", "C1 P1-K1", "--outcome", "correct", "--prefix", "C1", "--due-only", "--date", "2026-12-17", "--init"]) == 0
    rec_out = json.loads(capsys.readouterr().out)
    assert rec_out["next"]["reason"] == "no_due" and rec_out["next"]["counts"]["total"] == 2
    assert mt.main(["record", "--state", str(valid_sp), "--units", "C1 P1-K1,C1 P1-K2,C2 P1-K1", "--unit", "C1 P1-K2", "--outcome", "correct", "--scope-unit", "C1 P1-K1", "--date", "2026-12-17"]) == 0
    rec_scoped = json.loads(capsys.readouterr().out)
    assert rec_scoped["next"]["unit"]["id"] == "C1 P1-K1" and rec_scoped["next"]["counts"]["total"] == 1
    assert mt.main(["record-batch", "--state", str(valid_sp), "--units", "C1 P1-K1,C1 P1-K2,C2 P1-K1", "--input", str(empty_bf)]) == 0
    eb_out = json.loads(capsys.readouterr().out)
    assert eb_out["initialized"] is True and eb_out["written"] is False and eb_out["q_count_after"] == 2

    # partial/unsure contribute to wrong_total; order breaks ties on due and early_fallback
    st_tie = {
        "schema_version": 1, "q_count": 10, "due_streak_since_new": 0, "updated_at": None,
        "units": {
            "A": _valid_unit(order=1, box=0, due_at_q=5, attempts=2, correct=1, partial=1, streak=0),
            "B": _valid_unit(order=2, box=0, due_at_q=5, attempts=2, correct=1, unsure=1, streak=0),
            "C": _valid_unit(order=3, box=0, due_at_q=5, attempts=2, correct=0, partial=1, unsure=1, streak=0),
        },
    }
    assert mt.select_next(st_tie, True)["unit"]["id"] == "C"
    del st_tie["units"]["C"]
    assert mt.select_next(st_tie, True)["unit"]["id"] == "A"
    st_et = {
        "schema_version": 1, "q_count": 5, "due_streak_since_new": 0, "updated_at": None,
        "units": {"B": _valid_unit(order=2, box=1, due_at_q=10), "A": _valid_unit(order=1, box=1, due_at_q=10)},
    }
    assert mt.select_next(st_et, True)["unit"]["id"] == "A"
