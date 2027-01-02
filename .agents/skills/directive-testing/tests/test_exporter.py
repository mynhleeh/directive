from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.exporter import export_session


def test_export_session_uses_full_fidelity_cli_options(tmp_path: Path) -> None:
    session_id = "5757b005-8edf-4a4f-95e6-1050e72480e7"
    export_dir = tmp_path / "export"
    captured: list[list[str]] = []
    exporter = tmp_path / "export-conversation.py"
    exporter.write_text("# test stub", encoding="utf-8")

    def fake_run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        captured.append(command)
        export_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "conversation_id": session_id,
            "source": "antigravity:antigravity-cli",
            "fidelity": "full",
            "truncated": False,
            "warnings": [],
            "steps": [],
        }
        (export_dir / f"{session_id}-2027-01-02.json").write_text(json.dumps(payload), encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, json.dumps({"output": str(export_dir / f"{session_id}-2027-01-02.json")}), "")

    result = export_session(
        session_id,
        output_dir=export_dir,
        exporter=exporter,
        runner=fake_run,
    )

    assert result.payload["conversation_id"] == session_id
    assert result.payload["truncated"] is False
    assert "--surface" in captured[0] and "antigravity-cli" in captured[0]
    assert "--include-tools" in captured[0]
    assert "--no-fts-fallback" in captured[0]
    assert "--format" in captured[0] and "json" in captured[0]


def test_export_session_rejects_export_warnings(tmp_path: Path) -> None:
    session_id = "5757b005-8edf-4a4f-95e6-1050e72480e7"
    output_dir = tmp_path / "out"
    output_dir.mkdir()
    export_file = output_dir / "conversation.json"
    export_file.write_text(json.dumps({
        "conversation_id": session_id,
        "source": "antigravity:antigravity-cli",
        "fidelity": "full",
        "truncated": False,
        "warnings": ["some steps were omitted"],
        "steps": [],
    }), encoding="utf-8")
    exporter = tmp_path / "tool.py"
    exporter.write_text("# test stub", encoding="utf-8")

    def fake_run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 0, json.dumps({"output": str(export_file)}), "")

    with pytest.raises(ValueError, match="warnings"):
        export_session(session_id, output_dir=output_dir, exporter=exporter, runner=fake_run)


def test_discover_exporter_does_not_fallback_from_invalid_override(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("DIRECTIVE_CONVERSATION_EXPORTER", str(tmp_path / "missing.py"))
    monkeypatch.setattr("directive_testing.exporter.shutil.which", lambda _name: None)
    monkeypatch.setattr("directive_testing.exporter.Path.home", lambda: tmp_path / "home")

    with pytest.raises(FileNotFoundError, match="configured"):
        from directive_testing.exporter import discover_exporter
        discover_exporter()


def test_export_session_rejects_truncated_result(tmp_path: Path) -> None:
    session_id = "5757b005-8edf-4a4f-95e6-1050e72480e7"
    output_dir = tmp_path / "out"
    output_dir.mkdir()
    export_file = output_dir / "conversation.json"
    export_file.write_text(json.dumps({"conversation_id": session_id, "truncated": True}), encoding="utf-8")
    exporter = tmp_path / "tool.py"
    exporter.write_text("# test stub", encoding="utf-8")

    def fake_run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 0, json.dumps({"output": str(export_file)}), "")

    with pytest.raises(ValueError, match="complete full-fidelity"):
        export_session(session_id, output_dir=output_dir, exporter=exporter, runner=fake_run)
