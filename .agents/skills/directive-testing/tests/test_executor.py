from __future__ import annotations

from pathlib import Path
import json
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.executor import extract_conversation_id, run_turns


def test_extract_conversation_id_uses_structured_events_only() -> None:
    session_id = "5757b005-8edf-4a4f-95e6-1050e72480e7"
    echoed_id = "11111111-2222-3333-4444-555555555555"
    output = "\n".join(
        json.dumps(event)
        for event in (
            {"event": "init", "conversation_id": session_id},
            {"event": "result", "conversation_id": session_id, "response": f"example {echoed_id}"},
        )
    )

    assert extract_conversation_id(output) == session_id
    with pytest.raises(ValueError, match="valid JSON event stream"):
        extract_conversation_id("No JSON events")
    with pytest.raises(ValueError, match="exactly one conversation"):
        extract_conversation_id(json.dumps({"event": "init"}))
    with pytest.raises(ValueError, match="one conversation"):
        extract_conversation_id(
            json.dumps({"event": "init", "conversation_id": session_id})
            + "\n"
            + json.dumps({"event": "result", "conversation_id": echoed_id})
        )


def test_run_turns_requires_result_events_to_match_the_single_conversation_id(tmp_path: Path) -> None:
    session_id = "5757b005-8edf-4a4f-95e6-1050e72480e7"
    other_id = "11111111-2222-3333-4444-555555555555"

    def fake_run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        output = "\n".join(json.dumps(event) for event in (
            {"event": "init", "conversation_id": session_id},
            {"event": "result", "conversation_id": other_id, "response": "done"},
        ))
        return subprocess.CompletedProcess(command, 0, output, "")

    with pytest.raises(ValueError, match="exactly one conversation"):
        run_turns(["Prompt"], cwd=tmp_path, host="antigravity", runner=fake_run)


def test_run_turns_rejects_unsupported_host_without_invoking_cli(tmp_path: Path) -> None:
    def unexpected_run(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[str]:
        pytest.fail("unsupported host must be rejected before CLI execution")

    with pytest.raises(ValueError, match="unsupported host"):
        run_turns(["Prompt"], cwd=tmp_path, host="opencode", runner=unexpected_run)


def test_run_turns_rejects_empty_turns(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="at least one"):
        run_turns([], cwd=tmp_path, host="antigravity")


def test_run_turns_surfaces_cli_failure(tmp_path: Path) -> None:
    def fake_run(command: list[str], *, cwd: Path, **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 2, "", "permission denied")

    with pytest.raises(RuntimeError, match="permission denied"):
        run_turns(["Prompt"], cwd=tmp_path, host="antigravity", runner=fake_run)


def test_run_turns_uses_one_streaming_process_for_all_turns(tmp_path: Path) -> None:
    session_id = "5757b005-8edf-4a4f-95e6-1050e72480e7"
    calls: list[tuple[list[str], dict[str, object]]] = []

    def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append((command, kwargs))
        output = "\n".join(
            json.dumps(event)
            for event in (
                {"event": "init", "conversation_id": session_id},
                {"event": "result", "conversation_id": session_id, "response": "Turn one"},
                {"event": "result", "conversation_id": session_id, "response": "Turn two"},
            )
        )
        return subprocess.CompletedProcess(command, 0, output, "")

    result = run_turns(["First prompt", "Second prompt"], cwd=tmp_path, host="antigravity", runner=fake_run)

    assert result.conversation_id == session_id
    assert result.responses == ("Turn one", "Turn two")
    assert len(calls) == 1
    command, kwargs = calls[0]
    assert command == ["agy", "--input-format", "stream-json", "--output-format", "stream-json"]
    assert kwargs["cwd"] == tmp_path
    assert kwargs["encoding"] == "utf-8"
    assert [json.loads(line) for line in kwargs["input"].splitlines()] == [
        {"event": "user", "prompt": "First prompt"},
        {"event": "user", "prompt": "Second prompt"},
    ]
    assert "--dangerously-skip-permissions" not in command
