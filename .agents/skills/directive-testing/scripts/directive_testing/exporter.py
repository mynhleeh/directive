"""Invoke the local full-fidelity conversation exporter without FTS fallback."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any


@dataclass(frozen=True)
class ExportResult:
    payload: Mapping[str, Any]
    path: Path
    sha256: str


def discover_exporter() -> Path:
    configured = os.environ.get("DIRECTIVE_CONVERSATION_EXPORTER")
    if configured:
        candidate = Path(configured).expanduser()
        if not candidate.is_file():
            raise FileNotFoundError(f"configured conversation exporter does not exist: {candidate}")
        return candidate.resolve()
    candidates: list[Path] = []
    on_path = shutil.which("export-conversation.py")
    if on_path:
        candidates.append(Path(on_path))
    candidates.append(Path.home() / ".agents" / "skills" / "conversation-export" / "scripts" / "export-conversation.py")
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise FileNotFoundError("conversation-export CLI was not found; set DIRECTIVE_CONVERSATION_EXPORTER")


def export_session(
    conversation_id: str,
    *,
    output_dir: Path,
    exporter: Path | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> ExportResult:
    """Export and validate a complete Antigravity CLI transcript as JSON."""
    if not conversation_id.strip():
        raise ValueError("conversation_id must be non-empty")
    tool = (exporter or discover_exporter()).resolve()
    if not tool.is_file():
        raise FileNotFoundError(f"conversation exporter not found: {tool}")
    output_dir.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        str(tool),
        "export",
        conversation_id,
        "--out",
        str(output_dir),
        "--surface",
        "antigravity-cli",
        "--format",
        "json",
        "--include-tools",
        "--no-fts-fallback",
    ]
    completed = runner(command, cwd=output_dir, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise RuntimeError(f"conversation export failed with exit code {completed.returncode}: {(completed.stderr or '').strip()}")
    try:
        summary = json.loads(completed.stdout)
        export_path = Path(summary["output"]).resolve()
        payload = json.loads(export_path.read_text(encoding="utf-8"))
    except (KeyError, TypeError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("conversation exporter returned an unreadable JSON export") from exc
    if not export_path.is_relative_to(output_dir.resolve()):
        raise ValueError("conversation exporter output escaped output_dir")
    if (
        not isinstance(payload, Mapping)
        or payload.get("conversation_id") != conversation_id
        or payload.get("source") != "antigravity:antigravity-cli"
        or payload.get("fidelity") != "full"
        or payload.get("truncated") is not False
        or not isinstance(payload.get("steps"), list)
        or not isinstance(payload.get("warnings", []), list)
    ):
        raise ValueError("conversation export is not complete full-fidelity evidence")
    if payload.get("warnings", []):
        raise ValueError("conversation export contains warnings and is not complete evidence")
    return ExportResult(payload, export_path, hashlib.sha256(export_path.read_bytes()).hexdigest())
