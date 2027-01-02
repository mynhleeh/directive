"""Run ordered Antigravity CLI turns in one structured streaming conversation."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess

_CONVERSATION_ID = re.compile(r"(?i)^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_SUPPORTED_HOSTS = {"antigravity", "antigravity:antigravity-cli"}


@dataclass(frozen=True)
class TurnResult:
    conversation_id: str
    responses: tuple[str, ...]


def _events(output: str) -> list[Mapping[str, object]]:
    events: list[Mapping[str, object]] = []
    try:
        for line in output.splitlines():
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, Mapping):
                    raise ValueError("stream events must be JSON objects")
                events.append(value)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("agy output is not a valid JSON event stream") from exc
    if not events:
        raise ValueError("agy returned no structured stream events")
    return events


def extract_conversation_id(output: str) -> str:
    """Read one explicit conversation ID from structured CLI events only."""
    ids = {
        value.lower()
        for event in _events(output)
        if isinstance((value := event.get("conversation_id")), str)
        and _CONVERSATION_ID.fullmatch(value)
    }
    if len(ids) != 1:
        raise ValueError("stream must contain exactly one conversation ID")
    return ids.pop()


def _result_text(event: Mapping[str, object]) -> str:
    value = event.get("response")
    if isinstance(value, str) and value.strip():
        return value
    nested = event.get("result")
    if isinstance(nested, Mapping):
        for key in ("response", "output"):
            value = nested.get(key)
            if isinstance(value, str) and value.strip():
                return value
    raise ValueError("agy result event has no response text")


def run_turns(
    turns: Sequence[str],
    *,
    cwd: Path,
    host: str,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> TurnResult:
    """Send all turns via stream-json stdin and keep them in one CLI conversation."""
    if host not in _SUPPORTED_HOSTS:
        raise ValueError(f"unsupported host for CLI execution: {host}")
    if not turns:
        raise ValueError("at least one turn is required")
    if any(not isinstance(turn, str) or not turn.strip() for turn in turns):
        raise ValueError("turns must contain non-empty text")

    command = ["agy", "--input-format", "stream-json", "--output-format", "stream-json"]
    payload = "".join(
        json.dumps({"event": "user", "prompt": turn}, ensure_ascii=False) + "\n"
        for turn in turns
    )
    try:
        completed = runner(
            command,
            cwd=cwd,
            input=payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=600,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("agy CLI exceeded the 600-second turn limit") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise RuntimeError(f"agy CLI failed with exit code {completed.returncode}: {detail}")

    events = _events(completed.stdout or "")
    conversation_id = extract_conversation_id(completed.stdout or "")
    results = [event for event in events if event.get("event") == "result"]
    if len(results) != len(turns):
        raise ValueError("agy stream did not return exactly one result per turn")
    responses = tuple(_result_text(event) for event in results)
    return TurnResult(conversation_id=conversation_id, responses=responses)
