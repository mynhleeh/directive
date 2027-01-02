from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.host_antigravity import inspect_session_evidence


def _case(resource_id: str = ".agents/skills/mastery-loop/SKILL.md") -> dict:
    return {
        "case_id": "B-A-SKILL-05",
        "resource_id": resource_id,
        "host": "antigravity",
    }


def _export(*, read_path: str, output: str, truncated: bool = False) -> dict:
    return {
        "conversation_id": "session-b",
        "source": "antigravity:antigravity",
        "fidelity": "full",
        "truncated": truncated,
        "warnings": [],
        "steps": [
            {
                "step_index": 10,
                "role": "assistant",
                "step_type": "PLANNER_RESPONSE",
                "tool_calls": [
                    {"name": "read_file", "args": {"Path": read_path}}
                ],
            },
            {
                "step_index": 11,
                "role": "tool",
                "step_type": "GENERIC",
                "content": output,
            },
            {
                "step_index": 12,
                "role": "assistant",
                "step_type": "PLANNER_RESPONSE",
                "content": "Asked for the missing progression before emitting item 1.",
                "tool_calls": [],
            },
        ],
    }


def test_transcript_read_proves_session_read_not_automatic_host_load(tmp_path: Path) -> None:
    resource = tmp_path / ".agents" / "skills" / "mastery-loop" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("# Mastery Loop\n", encoding="utf-8")
    export = _export(
        read_path=str(resource),
        output="Showing lines 1-1 of 1\n1: # Mastery Loop",
    )

    evidence = inspect_session_evidence(_case(), export, tmp_path)

    assert evidence.session_read is True
    assert evidence.read_step_indices == (10, 11)
    assert evidence.host_autoload == "UNVERIFIED"
    assert evidence.blocked_reason is None


def test_missing_or_mismatched_resource_read_stays_blocked(tmp_path: Path) -> None:
    resource = tmp_path / ".agents" / "skills" / "mastery-loop" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("# Mastery Loop\n", encoding="utf-8")
    export = _export(
        read_path=str(tmp_path / "other" / "SKILL.md"),
        output="# unrelated resource",
    )

    evidence = inspect_session_evidence(_case(), export, tmp_path)

    assert evidence.session_read is False
    assert evidence.host_autoload == "UNVERIFIED"
    assert evidence.blocked_reason is not None


def test_truncated_or_running_session_export_cannot_support_session_read(tmp_path: Path) -> None:
    resource = tmp_path / ".agents" / "skills" / "mastery-loop" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("# Mastery Loop\n", encoding="utf-8")
    export = _export(
        read_path=str(resource),
        output="# Mastery Loop",
        truncated=True,
    )
    export["warnings"] = ["Session status is CASCADE_RUN_STATUS_RUNNING"]

    evidence = inspect_session_evidence(_case(), export, tmp_path)

    assert evidence.session_read is False
    assert evidence.host_autoload == "UNVERIFIED"
    assert evidence.blocked_reason is not None


def test_cli_export_can_prove_session_read_without_proving_autoload(tmp_path: Path) -> None:
    resource = tmp_path / ".agents" / "skills" / "mastery-loop" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("# Mastery Loop\n", encoding="utf-8")
    export = _export(read_path=str(resource), output="# Mastery Loop")
    export["source"] = "antigravity:antigravity-cli"

    evidence = inspect_session_evidence(_case(), export, tmp_path)

    assert evidence.session_read is True
    assert evidence.read_step_indices == (10, 11)
    assert evidence.host_autoload == "UNVERIFIED"
    assert evidence.blocked_reason is None


def test_export_from_another_host_cannot_prove_antigravity_read(tmp_path: Path) -> None:
    resource = tmp_path / ".agents" / "skills" / "mastery-loop" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("# Mastery Loop\n", encoding="utf-8")
    export = _export(read_path=str(resource), output="# Mastery Loop")
    export["source"] = "opencode:opencode"

    evidence = inspect_session_evidence(_case(), export, tmp_path)

    assert evidence.session_read is False
    assert evidence.blocked_reason == "Export is not from Antigravity."


def test_empty_tool_result_cannot_prove_resource_read(tmp_path: Path) -> None:
    resource = tmp_path / ".agents" / "skills" / "mastery-loop" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("# Mastery Loop\n", encoding="utf-8")
    export = _export(read_path=str(resource), output="  ")

    evidence = inspect_session_evidence(_case(), export, tmp_path)

    assert evidence.session_read is False
    assert evidence.blocked_reason is not None
