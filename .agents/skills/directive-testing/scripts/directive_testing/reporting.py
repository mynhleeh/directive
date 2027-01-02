"""Render compact Markdown from structured grading results."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def _plain(value: Any) -> str:
    text = str(value).replace("\r", " ").replace("\n", " ")
    return text.replace("|", r"\|")


def render(result: Mapping[str, Any]) -> str:
    """Render statuses and evidence references, never transcript bodies."""
    lines = [
        f"# Case {_plain(result.get('case_id', 'UNKNOWN'))}",
        "",
        f"- Run: {_plain(result.get('run_id', 'UNKNOWN'))}",
        f"- Status: **{_plain(result.get('status', 'BLOCKED'))}**",
        "",
        "## Assertions",
        "",
    ]
    assertions = result.get("assertions")
    if not isinstance(assertions, list) or not assertions:
        lines.append("No assertion results were recorded.")
    else:
        for assertion in assertions:
            if not isinstance(assertion, Mapping):
                lines.append("- BLOCKED — malformed assertion result.")
                continue
            assertion_id = _plain(assertion.get("assertion_id", "UNKNOWN"))
            status = _plain(assertion.get("status", "BLOCKED"))
            refs = assertion.get("evidence_refs", [])
            if not isinstance(refs, list):
                refs = []
            refs_text = ", ".join(_plain(ref) for ref in refs) or "none"
            reason = _plain(assertion.get("reason", ""))
            lines.append(f"- **{assertion_id} — {status}**; evidence steps: {refs_text}.")
            if reason:
                lines.append(f"  - Reason: {reason}")
    return "\n".join(lines) + "\n"
