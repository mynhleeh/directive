from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.grading import grade


def _case(kind: str = "must") -> dict:
    return {
        "case_id": "CASE-01",
        "assertions": [
            {"assertion_id": "A01", "kind": kind, "expected": "Expected behavior"}
        ],
    }


def _run_record(*, session_status: str = "COMPLETE", truncated: bool = False) -> dict:
    return {
        "run_id": "run-01",
        "case_id": "CASE-01",
        "test_session": {
            "session_status": session_status,
            "export_truncated": truncated,
        },
        "assertions": [{"assertion_id": "A01", "evidence_refs": [3]}],
    }


def _review(status: str = "PASS") -> dict:
    return {
        "run_id": "run-01",
        "case_id": "CASE-01",
        "verdicts": [
            {
                "assertion_id": "A01",
                "status": status,
                "evidence_refs": [3] if status != "BLOCKED" else [],
                "reason": "trace unavailable" if status == "BLOCKED" else "",
            }
        ],
    }


def test_grade_passes_only_when_required_assertions_pass() -> None:
    result = grade(_case(), _run_record(), _review())

    assert result["status"] == "PASS"
    assert result["assertions"] == [
        {"assertion_id": "A01", "status": "PASS", "evidence_refs": [3], "reason": ""}
    ]


def test_grade_fails_when_any_required_assertion_fails() -> None:
    result = grade(_case(), _run_record(), _review("FAIL"))

    assert result["status"] == "FAIL"


def test_grade_blocks_missing_review_or_incomplete_session() -> None:
    missing_review = grade(_case(), _run_record(), None)
    truncated = grade(_case(), _run_record(truncated=True), _review())

    assert missing_review["status"] == "BLOCKED"
    assert truncated["status"] == "BLOCKED"


def test_grade_blocks_rubric_without_explicit_approval() -> None:
    result = grade(_case("rubric"), _run_record(), _review())

    assert result["status"] == "BLOCKED"
    assert result["assertions"][0]["status"] == "BLOCKED"
    assert "rubric" in result["assertions"][0]["reason"].lower()


def test_grade_blocks_extra_or_missing_review_assertions() -> None:
    extra = _review()
    extra["verdicts"].append(
        {"assertion_id": "UNKNOWN", "status": "PASS", "evidence_refs": [3]}
    )
    missing = {"run_id": "run-01", "case_id": "CASE-01", "verdicts": []}

    assert grade(_case(), _run_record(), extra)["status"] == "BLOCKED"
    assert grade(_case(), _run_record(), missing)["status"] == "BLOCKED"
