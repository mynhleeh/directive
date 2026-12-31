"""Source-agnostic plain-text and JSONL directory adapter."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

from . import ConversationRecord, ConversationSummary, SearchHit, StepRecord


_TOOL_STEP_TYPES = frozenset({"GENERIC", "RUN_COMMAND", "COMMAND_STATUS", "TOOL_RESULT"})
_SYSTEM_STEP_TYPES = frozenset(
    {"SYSTEM_MESSAGE", "CHECKPOINT", "CONVERSATION_HISTORY", "KNOWLEDGE_ARTIFACTS", "ERROR_MESSAGE"}
)
_USER_ROLE_RE = re.compile(r"(?:^|[^a-z0-9])user(?:$|[^a-z0-9])")
_ASSISTANT_ROLE_RE = re.compile(r"(?:^|[^a-z0-9])(?:assistant|model|agent|ai)(?:$|[^a-z0-9])")
_TOOL_ROLE_RE = re.compile(r"(?:^|[^a-z0-9])tool(?:$|[^a-z0-9])")


def _normalize_role(raw_role: Any, raw_source: Any, raw_type: Any = "") -> str:
    step_type = str(raw_type or "").upper()
    if step_type in _TOOL_STEP_TYPES:
        return "tool"
    if step_type in _SYSTEM_STEP_TYPES:
        return "system"
    val = str(raw_role or raw_source or "").lower()
    if _USER_ROLE_RE.search(val):
        return "user"
    if _ASSISTANT_ROLE_RE.search(val):
        return "assistant"
    if _TOOL_ROLE_RE.search(val):
        return "tool"
    return "system"


def read_jsonl_file(path: Path) -> tuple[list[StepRecord], int]:
    """Read a JSONL transcript defensively, counting malformed lines."""
    steps: list[StepRecord] = []
    malformed = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line_no, raw in enumerate(fh):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                malformed += 1
                continue
            if not isinstance(obj, dict):
                malformed += 1
                continue
            idx = obj.get("step_index")
            step_index = idx if isinstance(idx, int) else line_no
            content = obj.get("content")
            if content is None:
                content = ""
            elif not isinstance(content, str):
                content = json.dumps(content, ensure_ascii=False)
            thinking = obj.get("thinking")
            if thinking is None:
                thinking = ""
            elif not isinstance(thinking, str):
                thinking = json.dumps(thinking, ensure_ascii=False)
            err = obj.get("error", "")
            if err and not isinstance(err, str):
                err = json.dumps(err, ensure_ascii=False)
            raw_tc = obj.get("tool_calls")
            tool_calls = [tc for tc in raw_tc if isinstance(tc, dict)] if isinstance(raw_tc, list) else []
            steps.append(
                StepRecord(
                    step_index=step_index,
                    role=_normalize_role(obj.get("role"), obj.get("source"), obj.get("type")),
                    step_type=str(obj.get("type", "")),
                    source=str(obj.get("source", obj.get("role", ""))),
                    created_at=str(obj.get("created_at", obj.get("timestamp", ""))),
                    content=content,
                    thinking=thinking,
                    tool_calls=tool_calls,
                    error=err or "",
                )
            )
    return steps, malformed


def _iter_jsonl_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(
        (p for p in root.rglob("*.jsonl") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def _file_mtime_iso(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()


def list_generic(
    root: Path,
    *,
    since: str = "",
    limit: int = 20,
) -> list[ConversationSummary]:
    """List JSONL transcript files under a root directory."""
    out: list[ConversationSummary] = []
    for path in _iter_jsonl_files(root):
        mtime_iso = _file_mtime_iso(path)
        if since and mtime_iso[:10] < since:
            continue
        steps, _ = read_jsonl_file(path)
        cid = path.stem
        out.append(
            ConversationSummary(
                conversation_id=cid,
                title=path.relative_to(root).as_posix(),
                source_name="jsonl",
                step_count=len(steps),
                last_modified=mtime_iso,
            )
        )
        if limit > 0 and len(out) >= limit:
            break
    return out


def search_generic(
    root: Path,
    query: str,
    *,
    since: str = "",
    limit: int = 20,
) -> list[SearchHit]:
    """Case-insensitive substring search across JSONL transcripts under root."""
    needle = query.strip().lower()
    if not needle:
        raise ValueError("Search query must not be empty.")
    hits: list[SearchHit] = []
    for path in _iter_jsonl_files(root):
        if since and _file_mtime_iso(path)[:10] < since:
            continue
        steps, _ = read_jsonl_file(path)
        for step in steps:
            if needle in step.content.lower():
                pos = step.content.lower().find(needle)
                start = max(0, pos - 40)
                snippet = " ".join(step.content[start : pos + len(needle) + 80].split())
                hits.append(
                    SearchHit(
                        conversation_id=path.stem,
                        title=path.relative_to(root).as_posix(),
                        source_name="jsonl",
                        first_step=step.step_index,
                        last_step=step.step_index,
                        snippet=snippet,
                    )
                )
                break
        if limit > 0 and len(hits) >= limit:
            break
    return hits


def read_generic(root: Path, conversation_id: str) -> ConversationRecord:
    """Read a JSONL transcript matching conversation_id (stem or relative path)."""
    root_resolved = root.resolve()
    candidate = (root / conversation_id).resolve()
    target: Path | None = (
        candidate if candidate.is_relative_to(root_resolved) and candidate.is_file() else None
    )
    if target is None:
        cid_l = conversation_id.lower()
        for path in _iter_jsonl_files(root):
            resolved = path.resolve()
            if not resolved.is_relative_to(root_resolved):
                continue
            if path.stem.lower() == cid_l or path.name.lower() == cid_l:
                target = resolved
                break
    if target is None:
        raise FileNotFoundError(f"Transcript not found for {conversation_id} in {root}")
    steps, malformed = read_jsonl_file(target)
    warnings = [f"Skipped {malformed} malformed JSONL line(s) in {target.name}."] if malformed else []
    return ConversationRecord(
        conversation_id=target.stem,
        title=target.relative_to(root_resolved).as_posix(),
        source_name="jsonl",
        fidelity="full",
        steps=steps,
        warnings=warnings,
    )


def audit_generic(root: Path) -> dict[str, Any]:
    """Audit JSONL transcript readability under a generic root directory."""
    files = _iter_jsonl_files(root)
    readable = 0
    malformed_files = 0
    total_malformed_lines = 0
    empty_files = 0
    for path in files:
        steps, bad = read_jsonl_file(path)
        if bad:
            malformed_files += 1
            total_malformed_lines += bad
        elif not steps:
            empty_files += 1
        else:
            readable += 1
    return {
        "root": str(root),
        "total_files": len(files),
        "content_complete": readable,
        "non_content_or_stale": empty_files,
        "real_gaps": malformed_files,
        "malformed_lines": total_malformed_lines,
    }
