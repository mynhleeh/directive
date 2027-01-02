"""Grade reviewed case assertions without promoting missing evidence to PASS."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def _blocked(assertion_id: str, reason: str) -> dict[str, Any]:
    return {
        "assertion_id": assertion_id,
        "status": "BLOCKED",
        "evidence_refs": [],
        "reason": reason,
    }


def grade(
    case: Mapping[str, Any],
    run_record: Mapping[str, Any],
    review_record: Mapping[str, Any] | None,
    *,
    approved_rubric_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Return per-assertion verdicts and a fail-closed case status.

    A known failed assertion remains FAIL even if another condition is blocked.
    A PASS requires a complete session and an explicit reviewer verdict for
    every assertion. Rubric assertions additionally require explicit approval.
    """
    case_id = case.get("case_id")
    assertions = case.get("assertions")
    if not isinstance(case_id, str) or not isinstance(assertions, list) or not assertions:
        return {"case_id": case_id, "run_id": run_record.get("run_id"), "status": "BLOCKED", "assertions": [], "reason": "Case identity or assertions are invalid."}

    run_id = run_record.get("run_id")
    session = run_record.get("test_session")
    session_complete = (
        isinstance(session, Mapping)
        and session.get("session_status") != "RUNNING"
        and session.get("export_truncated") is False
    )
    review_matches = (
        isinstance(review_record, Mapping)
        and review_record.get("case_id") == case_id
        and review_record.get("run_id") == run_id
    )
    verdicts_value = review_record.get("verdicts") if review_matches else None
    verdicts: dict[str, Mapping[str, Any]] = {}
    malformed_review = not isinstance(verdicts_value, list)
    if isinstance(verdicts_value, list):
        for verdict in verdicts_value:
            if not isinstance(verdict, Mapping) or not isinstance(verdict.get("assertion_id"), str):
                malformed_review = True
                continue
            assertion_id = verdict["assertion_id"]
            if assertion_id in verdicts:
                malformed_review = True
            verdicts[assertion_id] = verdict

    expected_ids = {
        assertion.get("assertion_id")
        for assertion in assertions
        if isinstance(assertion, Mapping) and isinstance(assertion.get("assertion_id"), str)
    }
    if set(verdicts) != expected_ids:
        malformed_review = True

    approved = approved_rubric_ids or set()
    results: list[dict[str, Any]] = []
    for assertion in assertions:
        if not isinstance(assertion, Mapping) or not isinstance(assertion.get("assertion_id"), str):
            results.append(_blocked("UNKNOWN", "Assertion record is malformed."))
            continue
        assertion_id = assertion["assertion_id"]
        verdict = verdicts.get(assertion_id)
        status = verdict.get("status") if verdict else None
        if status == "FAIL":
            results.append({
                "assertion_id": assertion_id,
                "status": "FAIL",
                "evidence_refs": verdict.get("evidence_refs", []),
                "reason": verdict.get("reason", ""),
            })
            continue
        if not session_complete:
            results.append(_blocked(assertion_id, "Session is running, truncated, or incomplete."))
            continue
        if malformed_review or not review_matches or not isinstance(verdict, Mapping):
            results.append(_blocked(assertion_id, "A complete matching review verdict is required."))
            continue
        if status == "BLOCKED":
            results.append(_blocked(assertion_id, str(verdict.get("reason") or "Reviewer marked assertion blocked.")))
            continue
        if status != "PASS":
            results.append(_blocked(assertion_id, "Reviewer verdict is missing or unsupported."))
            continue
        if assertion.get("kind") == "rubric" and assertion_id not in approved:
            results.append(_blocked(assertion_id, "Rubric approval is missing."))
            continue
        evidence_refs = verdict.get("evidence_refs")
        if not isinstance(evidence_refs, Sequence) or isinstance(evidence_refs, (str, bytes)) or not evidence_refs:
            results.append(_blocked(assertion_id, "PASS verdict has no evidence references."))
            continue
        results.append({
            "assertion_id": assertion_id,
            "status": "PASS",
            "evidence_refs": list(evidence_refs),
            "reason": verdict.get("reason", ""),
        })

    statuses = {item["status"] for item in results}
    overall = "FAIL" if "FAIL" in statuses else "BLOCKED" if "BLOCKED" in statuses else "PASS"
    return {"case_id": case_id, "run_id": run_id, "status": overall, "assertions": results}
