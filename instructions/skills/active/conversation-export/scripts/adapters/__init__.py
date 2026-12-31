"""Normalized conversation data model, filtering, and rendering helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any

from redact import redact_text, redact_value


@dataclass
class StepRecord:
    """One chronological conversation step normalized across adapters."""

    step_index: int | None
    role: str  # "user" | "assistant" | "system" | "tool"
    step_type: str = ""
    source: str = ""
    created_at: str = ""
    content: str = ""
    thinking: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""
    inherited_from: str = ""


@dataclass
class ConversationSummary:
    """Lightweight metadata row returned by list commands."""

    conversation_id: str
    title: str = ""
    source_name: str = ""
    step_count: int = 0
    last_modified: str = ""
    workspaces: list[str] = field(default_factory=list)
    parent_id: str = ""
    is_top_level: bool = True


@dataclass
class SearchHit:
    """One matching session hit returned by search commands."""

    conversation_id: str
    title: str = ""
    source_name: str = ""
    chunk_index: int | None = None
    first_step: int | None = None
    last_step: int | None = None
    snippet: str = ""


@dataclass
class ConversationRecord:
    """Complete or filtered conversation ready for rendering or handoff."""

    conversation_id: str
    title: str = ""
    source_name: str = ""
    fidelity: str = "full"  # "full" | "fts_fallback" | "plaintext"
    workspaces: list[str] = field(default_factory=list)
    steps: list[StepRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    redactions: int = 0
    truncated: bool = False


def filter_steps(
    steps: list[StepRecord],
    *,
    user_only: bool = False,
    min_step: int | None = None,
    max_step: int | None = None,
    include_thinking: bool = False,
    include_tools: bool = False,
) -> list[StepRecord]:
    """Filter step list by role, step index window, and optional sections."""
    out: list[StepRecord] = []
    for step in steps:
        if user_only and step.role != "user":
            continue
        if min_step is not None and (step.step_index is None or step.step_index < min_step):
            continue
        if max_step is not None and (step.step_index is None or step.step_index > max_step):
            continue
        out.append(
            StepRecord(
                step_index=step.step_index,
                role=step.role,
                step_type=step.step_type,
                source=step.source,
                created_at=step.created_at,
                content=step.content,
                thinking=step.thinking if include_thinking else "",
                tool_calls=list(step.tool_calls) if include_tools else [],
                error=step.error,
                inherited_from=step.inherited_from,
            )
        )
    return out


def redact_record(record: ConversationRecord) -> ConversationRecord:
    """Apply deterministic secret redaction across metadata and steps."""
    total = 0
    new_title, n = redact_text(record.title)
    total += n
    new_steps: list[StepRecord] = []
    for step in record.steps:
        content, nc = redact_text(step.content)
        thinking, nt = redact_text(step.thinking)
        error, ne = redact_text(step.error)
        tool_calls, ntc = redact_value(step.tool_calls)
        total += nc + nt + ne + ntc
        new_steps.append(
            StepRecord(
                step_index=step.step_index,
                role=step.role,
                step_type=step.step_type,
                source=step.source,
                created_at=step.created_at,
                content=content,
                thinking=thinking,
                tool_calls=tool_calls,
                error=error,
                inherited_from=step.inherited_from,
            )
        )
    warnings = list(record.warnings)
    if total > 0:
        warnings.append(f"Redacted {total} potential secret value(s).")
    return ConversationRecord(
        conversation_id=record.conversation_id,
        title=new_title,
        source_name=record.source_name,
        fidelity=record.fidelity,
        workspaces=list(record.workspaces),
        steps=new_steps,
        warnings=warnings,
        redactions=record.redactions + total,
        truncated=record.truncated,
    )


def render_step_markdown(step: StepRecord) -> str:
    """Format one StepRecord as clean Markdown."""
    idx_label = f"Step {step.step_index}" if step.step_index is not None else "Step ?"
    parts = [f"### {idx_label} [{step.role}"]
    if step.step_type:
        parts[-1] += f" / {step.step_type}"
    parts[-1] += "]"
    if step.inherited_from:
        parts[-1] += f" (inherited from {step.inherited_from})"
    if step.created_at:
        parts[-1] += f" {step.created_at}"

    if step.thinking:
        parts.append("")
        parts.append("[thinking]")
        parts.append(step.thinking.rstrip())
    if step.content:
        parts.append("")
        parts.append(step.content.rstrip())
    if step.tool_calls:
        for tc in step.tool_calls:
            name = tc.get("name", "tool") if isinstance(tc, dict) else "tool"
            args = tc.get("args", {}) if isinstance(tc, dict) else tc
            parts.append("")
            parts.append(f"[tool_call] {name}: {json.dumps(args, ensure_ascii=False)}")
    if step.error:
        parts.append("")
        parts.append(f"[error] {step.error.rstrip()}")
    return "\n".join(parts)


def _apply_max_chars(text: str, max_chars: int | None) -> tuple[str, bool]:
    if max_chars is None or len(text) <= max_chars:
        return text, False
    marker = f"\n\n[... truncated at {max_chars} chars; {len(text) - max_chars} chars omitted ...]\n"
    keep = max(0, max_chars - len(marker))
    return text[:keep].rstrip() + marker, True


def render_markdown(record: ConversationRecord, *, max_chars: int | None = None) -> str:
    """Render a ConversationRecord as clean UTF-8 LF Markdown."""
    title = " ".join(record.title.split()) or record.conversation_id
    lines = [
        f"# Conversation: {title}",
        "",
        f"**ID**: {record.conversation_id}",
        f"**Source**: {record.source_name or 'unknown'}",
        f"**Fidelity**: {record.fidelity}",
        f"**Steps**: {len(record.steps)}",
    ]
    if record.workspaces:
        lines.append(f"**Workspaces**: {', '.join(record.workspaces)}")
    if record.redactions:
        lines.append(f"**Redactions**: {record.redactions}")
    if record.warnings:
        lines.append("")
        lines.append("## Notes")
        lines.append("")
        for w in record.warnings:
            lines.append(f"- {w}")
    lines.append("")
    if record.steps:
        for i, step in enumerate(record.steps):
            if i > 0:
                lines.append("")
            lines.append(render_step_markdown(step))
    else:
        lines.append("No matching steps.")
    rendered = "\n".join(lines).rstrip() + "\n"
    rendered, truncated = _apply_max_chars(rendered, max_chars)
    if truncated:
        record.truncated = True
        if not rendered.endswith("\n"):
            rendered += "\n"
    return rendered


def render_json(record: ConversationRecord, *, max_chars: int | None = None) -> str:
    """Render a ConversationRecord as deterministic UTF-8 JSON."""
    steps_out: list[dict[str, Any]] = []
    used = 0
    truncated = record.truncated
    for step in record.steps:
        entry = {
            "step_index": step.step_index,
            "role": step.role,
            "step_type": step.step_type,
            "source": step.source,
            "created_at": step.created_at,
            "content": step.content,
            "thinking": step.thinking,
            "tool_calls": step.tool_calls,
            "error": step.error,
            "inherited_from": step.inherited_from,
        }
        entry_len = len(json.dumps(entry, ensure_ascii=False))
        if max_chars is not None and steps_out and used + entry_len > max_chars:
            truncated = True
            break
        steps_out.append(entry)
        used += entry_len
    record.truncated = truncated
    payload = {
        "conversation_id": record.conversation_id,
        "title": record.title,
        "source": record.source_name,
        "fidelity": record.fidelity,
        "workspaces": record.workspaces,
        "step_count": len(steps_out),
        "total_matching_steps": len(record.steps),
        "redactions": record.redactions,
        "truncated": truncated,
        "warnings": record.warnings,
        "steps": steps_out,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def record_to_plaintext(record: ConversationRecord) -> str:
    """Convert normalized steps into User:/Agent: blocks for handoff compression."""
    blocks: list[str] = []
    for step in record.steps:
        text = step.content.strip()
        if not text:
            continue
        if step.role == "user":
            blocks.append(f"User: {text}")
        elif step.role == "assistant":
            blocks.append(f"Agent: {text}")
    return "\n\n".join(blocks)
