"""Inspect exported Antigravity session JSON without claiming automatic skill loading."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


@dataclass(frozen=True)
class CapabilityEvidence:
    """Evidence of a resource read in a session, separate from host auto-loading."""

    conversation_id: str
    session_read: bool
    read_step_indices: tuple[int, ...]
    host_autoload: str
    blocked_reason: str | None


def _resolve_resource_path(raw_path: str, repo_root: Path) -> Path | None:
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = repo_root / candidate
    try:
        return candidate.resolve(strict=False)
    except (OSError, RuntimeError):
        return None


def _read_file_call_matches(
    call: Mapping[str, Any], expected_path: Path, repo_root: Path
) -> bool:
    if call.get("name") != "read_file":
        return False
    arguments = call.get("args")
    if not isinstance(arguments, Mapping):
        return False
    raw_path = arguments.get("Path")
    if not isinstance(raw_path, str) or not raw_path.strip():
        return False
    resolved = _resolve_resource_path(raw_path, repo_root)
    return resolved == expected_path


def inspect_session_evidence(
    case: Mapping[str, Any], export: Mapping[str, Any], repo_root: Path
) -> CapabilityEvidence:
    """Verify an exact read_file event in a complete Antigravity session export.

    A matching tool call and following tool result support the claim that the
    session read the resource. Conversation exports do not expose a dedicated
    host auto-load event, so this function never upgrades that claim to
    automatic host activation.
    """
    conversation_id = export.get("conversation_id")
    if not isinstance(conversation_id, str) or not conversation_id.strip():
        return CapabilityEvidence("", False, (), "UNVERIFIED", "Missing conversation_id.")

    if export.get("source") not in {"antigravity:antigravity", "antigravity:antigravity-cli"}:
        return CapabilityEvidence(
            conversation_id, False, (), "UNVERIFIED", "Export is not from Antigravity."
        )
    if export.get("fidelity") != "full":
        return CapabilityEvidence(
            conversation_id, False, (), "UNVERIFIED", "Session export is not full-fidelity."
        )
    if export.get("truncated") is not False:
        return CapabilityEvidence(
            conversation_id, False, (), "UNVERIFIED", "Session export is truncated or its completeness is unknown."
        )
    warnings = export.get("warnings", [])
    if not isinstance(warnings, list):
        return CapabilityEvidence(
            conversation_id, False, (), "UNVERIFIED", "Malformed session warnings."
        )
    if any(isinstance(warning, str) and "CASCADE_RUN_STATUS_RUNNING" in warning for warning in warnings):
        return CapabilityEvidence(
            conversation_id, False, (), "UNVERIFIED", "Session was still running when exported."
        )

    resource_id = case.get("resource_id")
    if not isinstance(resource_id, str) or not resource_id.strip():
        return CapabilityEvidence(
            conversation_id, False, (), "UNVERIFIED", "Case has no resource_id."
        )
    expected_path = _resolve_resource_path(resource_id, repo_root)
    if expected_path is None or not expected_path.is_file():
        return CapabilityEvidence(
            conversation_id, False, (), "UNVERIFIED", "Case resource does not resolve to a file."
        )

    steps = export.get("steps")
    if not isinstance(steps, list):
        return CapabilityEvidence(
            conversation_id, False, (), "UNVERIFIED", "Session export has no step list."
        )

    read_pairs: list[tuple[int, int]] = []
    for index, step in enumerate(steps):
        if not isinstance(step, Mapping) or step.get("role") != "assistant":
            continue
        calls = step.get("tool_calls", [])
        if not isinstance(calls, list):
            continue
        matching_calls = [
            call
            for call in calls
            if isinstance(call, Mapping) and _read_file_call_matches(call, expected_path, repo_root)
        ]
        if len(matching_calls) != 1 or len(calls) != 1:
            continue
        if index + 1 >= len(steps):
            continue
        result = steps[index + 1]
        if not isinstance(result, Mapping) or result.get("role") != "tool":
            continue
        if not isinstance(result.get("content"), str) or not result["content"].strip():
            continue
        call_step = step.get("step_index")
        result_step = result.get("step_index")
        if isinstance(call_step, int) and isinstance(result_step, int):
            read_pairs.append((call_step, result_step))

    if read_pairs:
        return CapabilityEvidence(
            conversation_id,
            True,
            tuple(step_index for pair in read_pairs for step_index in pair),
            "UNVERIFIED",
            None,
        )
    return CapabilityEvidence(
        conversation_id,
        False,
        (),
        "UNVERIFIED",
        "No exact read_file call with an adjacent non-empty tool result was found.",
    )
