"""Parse strict independent-review output from a complete transcript export."""

from __future__ import annotations

from collections.abc import Mapping
import json
from pathlib import Path
from typing import Any

from . import executor, exporter
from .runner import create_review_record


def parse_review_response(text: str) -> list[dict[str, Any]]:
    """Accept only a JSON object containing a non-empty verdicts array."""
    try:
        payload = json.loads(text)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("review response must be valid JSON") from exc
    verdicts = payload.get("verdicts") if isinstance(payload, Mapping) else None
    if not isinstance(verdicts, list) or not verdicts or any(not isinstance(item, Mapping) for item in verdicts):
        raise ValueError("review response must contain a non-empty verdicts array")
    return [dict(item) for item in verdicts]


def conduct_review(
    *,
    case: Mapping[str, Any],
    run_record: Mapping[str, Any],
    transcript_export: Mapping[str, Any],
    transcript_sha256: str,
    cwd: Path,
    export_dir: Path,
) -> dict[str, Any]:
    """Open and export a distinct reviewer conversation, then validate its verdicts."""
    review_record_input = dict(run_record)
    review_record_input.pop("observed_steps", None)
    prompt = """Review the test conversation transcript and evidence below independently.
Return only JSON: {\"verdicts\":[{\"assertion_id\":\"...\",\"status\":\"PASS|FAIL|BLOCKED\",\"evidence_refs\":[step_index],\"reason\":\"required for BLOCKED\"}]}.
Use exactly one verdict per assertion. PASS and FAIL must cite transcript step indices from the supplied test transcript. BLOCKED must explain missing evidence. Do not infer host auto-loading from a file read. Do not execute the case or modify any files.\n\n""" + json.dumps(
        {
            "case": case,
            "run_record": review_record_input,
            "test_transcript": transcript_export,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    host = case.get("host")
    if not isinstance(host, str):
        raise ValueError("case host is required for independent review")
    session = executor.run_turns([prompt], cwd=cwd, host=host)
    test_session = run_record.get("test_session")
    if not isinstance(test_session, Mapping):
        raise ValueError("run_record.test_session is required")
    if session.conversation_id == test_session.get("conversation_id"):
        raise ValueError("reviewer must use a different conversation from the test conversation")
    exported = exporter.export_session(session.conversation_id, output_dir=export_dir)
    verdicts = parse_review_response(final_assistant_text(exported.payload))
    return create_review_record(
        run_record=run_record,
        reviewer_conversation_id=session.conversation_id,
        transcript_export_sha256=transcript_sha256,
        verdicts=verdicts,
    )


def final_assistant_text(session_export: Mapping[str, Any]) -> str:
    """Return the last non-empty assistant step or fail closed."""
    steps = session_export.get("steps")
    if not isinstance(steps, list):
        raise ValueError("review export has no step list")
    for step in reversed(steps):
        if isinstance(step, Mapping) and step.get("role") == "assistant":
            content = step.get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()
    raise ValueError("review export has no non-empty assistant answer")
