"""Create auditable run and independent-review records for approved cases."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
import hashlib
import re
from pathlib import Path, PurePosixPath
from typing import Any

from .host_antigravity import inspect_session_evidence

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_VERDICTS = frozenset({"PASS", "FAIL", "BLOCKED"})


def _require_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _require_hash(value: Any, field: str) -> str:
    text = _require_text(value, field).lower()
    if not _SHA256_RE.fullmatch(text):
        raise ValueError(f"{field} must be a lowercase SHA-256 hex digest")
    return text


def _resource_file(resource_id: str, repo_root: Path) -> Path:
    relative = PurePosixPath(resource_id)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("resource_id must stay within repo_root")
    root = repo_root.resolve()
    path = (root / Path(*relative.parts)).resolve(strict=False)
    if not path.is_relative_to(root) or not (path.is_file() or path.is_dir()):
        raise ValueError("resource_id must resolve to a file or directory inside repo_root")
    return path


def _resource_digest(path: Path) -> str:
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()
    digest = hashlib.sha256()
    root = path.resolve()
    entries = sorted(path.rglob("*"), key=lambda item: item.relative_to(path).as_posix())
    for entry in entries:
        if entry.is_symlink():
            raise ValueError("resource directories must not contain symlinks")
        if not entry.is_file():
            continue
        resolved = entry.resolve()
        if not resolved.is_relative_to(root):
            raise ValueError("resource directory entry escapes repo_root")
        digest.update(entry.relative_to(path).as_posix().encode("utf-8"))
        digest.update(b"\\0")
        digest.update(entry.read_bytes())
        digest.update(b"\\0")
    return digest.hexdigest()


def _fixture_record(fixture: Mapping[str, Any]) -> dict[str, Any]:
    allowed = fixture.get("allowed_paths")
    if not isinstance(allowed, list) or not all(
        isinstance(path, str) and path.strip() for path in allowed
    ):
        raise ValueError("fixture.allowed_paths must be a list of non-empty paths")
    normalized_paths: list[str] = []
    for raw_path in allowed:
        path = PurePosixPath(raw_path.replace("\\", "/"))
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("fixture allowed paths must be relative and non-traversing")
        normalized_paths.append(path.as_posix())
    return {
        "allowed_paths": normalized_paths,
        "before_sha256": _require_hash(fixture.get("before_sha256"), "fixture.before_sha256"),
        "after_sha256": _require_hash(fixture.get("after_sha256"), "fixture.after_sha256"),
        "diff_sha256": _require_hash(fixture.get("diff_sha256"), "fixture.diff_sha256"),
    }


def create_run_record(
    *,
    case: Mapping[str, Any],
    run_id: str,
    casebook_sha256: str,
    session_export: Mapping[str, Any],
    transcript_export_sha256: str,
    repo_root: Path,
    observed_step_indices: Sequence[int],
    assertion_evidence: Mapping[str, Sequence[int]],
    fixture: Mapping[str, Any],
) -> dict[str, Any]:
    """Build a minimal run record sourced from a specific transcript export.

    The run record stores selected transcript events and their source indices,
    not the entire transcript. It records agent-observable reads separately
    from automatic host activation, which this export format does not expose.
    """
    case_id = _require_text(case.get("case_id"), "case_id")
    resource_id = _require_text(case.get("resource_id"), "resource_id")
    host = _require_text(case.get("host"), "host")
    run_id = _require_text(run_id, "run_id")
    case_digest = _require_hash(casebook_sha256, "casebook_sha256")
    transcript_digest = _require_hash(transcript_export_sha256, "transcript_export_sha256")
    resource_path = _resource_file(resource_id, repo_root)
    resource_digest = _resource_digest(resource_path)

    steps = session_export.get("steps")
    if not isinstance(steps, list):
        raise ValueError("session_export.steps must be a list")
    step_by_index: dict[int, Mapping[str, Any]] = {}
    for step in steps:
        index = step.get("step_index") if isinstance(step, Mapping) else None
        if type(index) is int:
            if index in step_by_index:
                raise ValueError("session_export.steps must have unique step_index values")
            step_by_index[index] = step
    if not observed_step_indices or any(
        type(index) is not int or index not in step_by_index for index in observed_step_indices
    ):
        raise ValueError("observed_step_indices must refer to existing transcript steps")
    if len(set(observed_step_indices)) != len(observed_step_indices):
        raise ValueError("observed_step_indices must be unique")

    observed_steps: list[dict[str, Any]] = []
    for index in observed_step_indices:
        step = step_by_index[index]
        event: dict[str, Any] = {
            "step_index": index,
            "role": step.get("role", ""),
            "step_type": step.get("step_type", ""),
            "content": step.get("content", ""),
        }
        if "tool_calls" in step:
            event["tool_calls"] = step["tool_calls"]
        if "error" in step and step["error"]:
            event["error"] = step["error"]
        observed_steps.append(event)

    case_turns = case.get("turns", [])
    if not isinstance(case_turns, list) or any(not isinstance(turn, str) for turn in case_turns):
        raise ValueError("case.turns must be an array of text")
    case_assertions = case.get("assertions")
    if not isinstance(case_assertions, list) or not case_assertions:
        raise ValueError("case.assertions must be a non-empty list")
    assertion_ids = [_require_text(item.get("assertion_id"), "assertion_id") for item in case_assertions if isinstance(item, Mapping)]
    if len(assertion_ids) != len(case_assertions) or len(set(assertion_ids)) != len(assertion_ids):
        raise ValueError("case.assertions must contain unique assertion IDs")
    if set(assertion_evidence) - set(assertion_ids):
        raise ValueError("assertion_evidence contains an unknown assertion_id")

    assertions: list[dict[str, Any]] = []
    selected_indices = set(observed_step_indices)
    for assertion_id in assertion_ids:
        refs = assertion_evidence.get(assertion_id, [])
        if not isinstance(refs, Sequence) or isinstance(refs, (str, bytes)):
            raise ValueError(f"evidence refs for {assertion_id} must be a sequence of step indices")
        if any(type(ref) is not int or ref not in selected_indices for ref in refs):
            raise ValueError(f"evidence refs for {assertion_id} must refer to selected transcript steps")
        assertions.append(
            {"assertion_id": assertion_id, "status": "NOT_REVIEWED", "evidence_refs": list(refs)}
        )

    evidence = inspect_session_evidence(case, session_export, repo_root)
    warnings = session_export.get("warnings", [])
    session_status = (
        "RUNNING"
        if isinstance(warnings, list)
        and any(isinstance(item, str) and "CASCADE_RUN_STATUS_RUNNING" in item for item in warnings)
        else "NOT_EXPOSED"
    )
    session_read_indices = list(evidence.read_step_indices)
    return {
        "schema_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "case_id": case_id,
        "casebook_sha256": case_digest,
        "test_session": {
            "host": host,
            "conversation_id": _require_text(session_export.get("conversation_id"), "conversation_id"),
            "session_status": session_status,
            "export_fidelity": session_export.get("fidelity", "unknown"),
            "export_truncated": session_export.get("truncated") is not False,
            "export_warnings": list(warnings) if isinstance(warnings, list) else [],
        },
        "resource": {
            "resource_id": resource_id,
            "sha256_at_run": resource_digest,
            "evidence_kind": "transcript_tool_read" if evidence.session_read else "unknown",
            "read_step_indices": session_read_indices,
            "host_autoload": "UNVERIFIED",
        },
        "case_prompt": case.get("prompt", ""),
        "case_turns": case_turns,
        "observed_steps": observed_steps,
        "fixture": _fixture_record(fixture),
        "assertions": assertions,
        "transcript_export_sha256": transcript_digest,
    }


def create_review_record(
    *,
    run_record: Mapping[str, Any],
    reviewer_conversation_id: str,
    transcript_export_sha256: str,
    verdicts: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build A/C's assertion-by-assertion review record for B's transcript."""
    run_id = _require_text(run_record.get("run_id"), "run_id")
    case_id = _require_text(run_record.get("case_id"), "case_id")
    test_session = run_record.get("test_session")
    if not isinstance(test_session, Mapping):
        raise ValueError("run_record.test_session is required")
    test_conversation_id = _require_text(test_session.get("conversation_id"), "test conversation_id")
    reviewer_conversation_id = _require_text(reviewer_conversation_id, "reviewer_conversation_id")
    if reviewer_conversation_id == test_conversation_id:
        raise ValueError("reviewer must use a different conversation from the test conversation")

    transcript_digest = _require_hash(transcript_export_sha256, "transcript_export_sha256")
    recorded_digest = _require_hash(run_record.get("transcript_export_sha256"), "run_record.transcript_export_sha256")
    if transcript_digest != recorded_digest:
        raise ValueError("review transcript hash does not match the run record transcript hash")

    assertions = run_record.get("assertions")
    if not isinstance(assertions, list):
        raise ValueError("run_record.assertions must be a list")
    expected_ids = {
        _require_text(item.get("assertion_id"), "run assertion_id")
        for item in assertions
        if isinstance(item, Mapping)
    }
    if len(expected_ids) != len(assertions):
        raise ValueError("run_record.assertions must contain valid assertion IDs")
    observed_steps = run_record.get("observed_steps")
    if not isinstance(observed_steps, list):
        raise ValueError("run_record.observed_steps must be a list")
    available_step_indices: set[int] = set()
    for step in observed_steps:
        if not isinstance(step, Mapping) or type(step.get("step_index")) is not int:
            raise ValueError("run_record.observed_steps must contain exact integer step indices")
        step_index = step["step_index"]
        if step_index in available_step_indices:
            raise ValueError("run_record.observed_steps step indices must be unique")
        available_step_indices.add(step_index)

    normalized_verdicts: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in verdicts:
        if not isinstance(item, Mapping):
            raise ValueError("each verdict must be an object")
        assertion_id = _require_text(item.get("assertion_id"), "verdict assertion_id")
        status = _require_text(item.get("status"), "verdict status").upper()
        if assertion_id not in expected_ids or assertion_id in seen:
            raise ValueError("verdict assertion IDs must match run assertions exactly once")
        if status not in _VERDICTS:
            raise ValueError(f"unsupported verdict status: {status}")
        evidence_refs = item.get("evidence_refs")
        if not isinstance(evidence_refs, list) or any(type(ref) is not int for ref in evidence_refs):
            raise ValueError(f"evidence_refs for {assertion_id} must be a list of step indices")
        if not set(evidence_refs).issubset(available_step_indices):
            raise ValueError(f"evidence refs for {assertion_id} must reference logged transcript steps")
        reason = item.get("reason", "")
        if status == "BLOCKED" and (not isinstance(reason, str) or not reason.strip()):
            raise ValueError(f"BLOCKED verdict {assertion_id} requires a non-empty reason")
        if status in {"PASS", "FAIL"} and not evidence_refs:
            raise ValueError(f"{status} verdict {assertion_id} requires evidence refs")
        normalized_verdicts.append(
            {"assertion_id": assertion_id, "status": status, "evidence_refs": evidence_refs, "reason": reason}
        )
        seen.add(assertion_id)
    if seen != expected_ids:
        raise ValueError("review must provide exactly one verdict for every run assertion")

    return {
        "schema_version": 1,
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "case_id": case_id,
        "test_conversation_id": test_conversation_id,
        "reviewer_session": {"conversation_id": reviewer_conversation_id},
        "reviewed_transcript_sha256": transcript_digest,
        "verdicts": normalized_verdicts,
    }
