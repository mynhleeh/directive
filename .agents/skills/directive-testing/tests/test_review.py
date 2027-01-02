from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing import exporter, executor
from directive_testing.review import conduct_review, parse_review_response, final_assistant_text


def test_parse_review_response_requires_one_json_verdict_object() -> None:
    verdicts = [{"assertion_id": "A1", "verdict": "PASS", "evidence_refs": [2]}]

    assert parse_review_response(json.dumps({"verdicts": verdicts})) == verdicts
    with pytest.raises(ValueError, match="valid JSON"):
        parse_review_response("Review result: PASS")


def test_final_assistant_text_uses_last_nonempty_assistant_step() -> None:
    export = {
        "steps": [
            {"role": "assistant", "content": "earlier"},
            {"role": "tool", "content": "tool output"},
            {"role": "assistant", "content": "  final response  "},
        ]
    }

    assert final_assistant_text(export) == "final response"


def test_final_assistant_text_blocks_missing_answer() -> None:
    with pytest.raises(ValueError, match="no non-empty assistant answer"):
        final_assistant_text({"steps": [{"role": "tool", "content": "output"}]})


def test_conduct_review_creates_distinct_review_record(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    transcript_hash = "a" * 64
    run_record = {
        "run_id": "run-1",
        "case_id": "case-1",
        "test_session": {"conversation_id": "test-conversation"},
        "transcript_export_sha256": transcript_hash,
        "assertions": [{"assertion_id": "A1"}],
        "observed_steps": [{"step_index": 1}],
    }
    reviewer_payload = {
        "steps": [
            {
                "role": "assistant",
                "content": json.dumps({"verdicts": [{"assertion_id": "A1", "status": "PASS", "evidence_refs": [1]}]}),
            }
        ]
    }
    captured: list[str] = []

    def fake_run_turns(turns: list[str], **_kwargs: object) -> object:
        captured.extend(turns)
        return type("Session", (), {"conversation_id": "review-conversation"})()

    monkeypatch.setattr(executor, "run_turns", fake_run_turns)
    monkeypatch.setattr(
        exporter,
        "export_session",
        lambda *_args, **_kwargs: type("Export", (), {"payload": reviewer_payload})(),
    )

    record = conduct_review(
        case={"case_id": "case-1", "host": "antigravity", "assertions": [{"assertion_id": "A1"}]},
        run_record=run_record,
        transcript_export={"steps": []},
        transcript_sha256=transcript_hash,
        cwd=tmp_path,
        export_dir=tmp_path / "review-export",
    )

    assert record["reviewer_session"]["conversation_id"] == "review-conversation"
    review_input = json.loads(captured[0].split("\n\n", 1)[1])
    assert "observed_steps" not in review_input["run_record"]
    assert record["verdicts"][0]["status"] == "PASS"
