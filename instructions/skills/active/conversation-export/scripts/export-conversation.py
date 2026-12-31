#!/usr/bin/env python3
"""Source-agnostic CLI for the conversation-export skill (v2).

Supports read-only discovery, search, full-fidelity read/export, and audit over
generic JSONL transcript directories (--root), plus compressed handoff export
from pulled sessions, plain-text files (--file), or stdin (--stdin).

Dependencies: Python standard library only.
"""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys
from typing import Any, Optional

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from adapters import (  # noqa: E402
    ConversationRecord,
    filter_steps,
    redact_record,
    render_json,
    render_markdown,
)
from adapters import plaintext as pt  # noqa: E402
from redact import redact_text  # noqa: E402

SUBCOMMANDS = frozenset({"list", "search", "read", "export", "handoff", "audit"})

FILLER_PATTERNS = re.compile(
    r"^(thanks?|thank you|ok|okay|got it|sure|great|cool|sounds good|"
    r"perfect|alright|understood|noted|hi|hello|bye|goodbye)[\.\!]*$",
    re.IGNORECASE,
)
FENCE_LINE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
SLUG_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _escape_cell(text: str) -> str:
    """Flatten text into a single Markdown-table-safe line with escaped pipes."""
    flat = " ".join(part.strip() for part in text.splitlines() if part.strip())
    flat = re.sub(r" +", " ", flat).replace("\t", " ")
    flat = flat.replace("\u2192", "->").replace("\u21d2", "->")
    return flat.replace("|", r"\|")


def _flatten_inline(text: str) -> str:
    """Flatten multiline text into a single clean prose line."""
    flat = " ".join(text.split())
    return flat.replace("\u2192", "->").replace("\u21d2", "->")


# ---------------------------------------------------------------------------
# Phase 1 - Extract (handoff compression)
# ---------------------------------------------------------------------------
def _fence_open(line: str) -> Optional[tuple[str, int]]:
    match = FENCE_LINE_RE.match(line)
    if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
        return (match.group(1)[0], len(match.group(1)))
    return None


def _fence_closes(line: str, fence: tuple[str, int]) -> bool:
    match = FENCE_LINE_RE.match(line)
    return bool(
        match
        and not match.group(2).strip()
        and match.group(1)[0] == fence[0]
        and len(match.group(1)) >= fence[1]
    )


def _split_fenced_segments(text: str) -> list[tuple[bool, str]]:
    """Split text into (is_code_block, content) segments for backtick and tilde fences."""
    segments: list[tuple[bool, str]] = []
    prose: list[str] = []
    code: list[str] = []
    fence: Optional[tuple[str, int]] = None
    for line in text.split("\n"):
        if fence is None:
            opened = _fence_open(line)
            if opened is not None:
                if prose:
                    segments.append((False, "\n".join(prose)))
                    prose = []
                fence = opened
                code = [line]
            else:
                prose.append(line)
        else:
            code.append(line)
            if _fence_closes(line, fence):
                segments.append((True, "\n".join(code)))
                code = []
                fence = None
    if code:
        prose.extend(code)
    if prose:
        segments.append((False, "\n".join(prose)))
    return segments


def _split_blocks(raw: str) -> list[str]:
    """Split normalized text on blank lines outside fenced code blocks."""
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    blocks: list[str] = []
    current: list[str] = []
    fence: Optional[tuple[str, int]] = None
    for line in normalized.split("\n"):
        if fence is None:
            if line.strip() == "":
                if current:
                    blocks.append("\n".join(current).strip())
                    current = []
                continue
            fence = _fence_open(line)
            current.append(line)
        else:
            current.append(line)
            if _fence_closes(line, fence):
                fence = None
    if current:
        blocks.append("\n".join(current).strip())
    return [b for b in blocks if b]


def _classify_turn_content(content: str) -> str:
    clow = content.lower()
    if FILLER_PATTERNS.match(content):
        return "FILLER"
    if any(is_code for is_code, _ in _split_fenced_segments(content)):
        return "CODE"
    if any(w in clow for w in ("goal:", "objective:", "i want", "i need", "i'm trying", "we should")):
        return "GOAL"
    if any(w in clow for w in ("decided", "we'll use", "let's use", "use ", "chosen", "agreed")):
        return "DECISION"
    if any(w in clow for w in ("must", "should not", "required", "constraint", "limit", "rule:")):
        return "CONSTRAINT"
    return "DECISION"


def extract_turns_from_record(record: ConversationRecord) -> list[dict[str, str]]:
    """Convert normalized user/assistant steps directly into turn dicts without re-splitting."""
    turns: list[dict[str, str]] = []
    for step in record.steps:
        if step.role not in ("user", "assistant"):
            continue
        content = step.content.replace("\r\n", "\n").replace("\r", "\n").strip()
        if not content:
            continue
        role = "user" if step.role == "user" else "agent"
        turns.append({"role": role, "category": _classify_turn_content(content), "content": content})
    return turns


def extract_turns(raw: str) -> list[dict[str, str]]:
    """Parse raw text into classified turns."""
    turns: list[dict[str, str]] = []
    for block in _split_blocks(raw):
        low = block.lower()
        if low.startswith("user:"):
            role = "user"
            content = block[5:].strip()
        elif low.startswith(("agent:", "assistant:", "ai:")):
            role = "agent"
            content = re.split(r"^(agent|assistant|ai):", block, maxsplit=1, flags=re.IGNORECASE)[-1].strip()
        else:
            role = "agent"
            content = block
        turns.append({"role": role, "category": _classify_turn_content(content), "content": content})
    return turns


# ---------------------------------------------------------------------------
# Phase 2 - Compress (handoff compression)
# ---------------------------------------------------------------------------
def compress_code_block(block: str, max_code_lines: Optional[int] = None) -> str:
    """Preserve a code block verbatim by default; truncate only when max_code_lines is set."""
    if max_code_lines is None:
        return block
    lines = block.splitlines()
    if len(lines) <= max_code_lines:
        return block
    head_n = min(20, max(1, max_code_lines // 2)) if max_code_lines < 30 else 20
    tail_n = min(10, max(0, max_code_lines - head_n)) if max_code_lines < 30 else 10
    head = lines[:head_n]
    tail = lines[-tail_n:] if tail_n > 0 else []
    omitted = len(lines) - len(head) - len(tail)
    marker = f"[... {omitted} lines omitted ...]"
    if tail:
        return "\n".join(head) + f"\n{marker}\n" + "\n".join(tail)
    return "\n".join(head) + f"\n{marker}"


def compress(turns: list[dict[str, str]], max_code_lines: Optional[int] = None) -> dict[str, list[str]]:
    """Compress extracted turns into structured sections."""
    goals: list[str] = []
    constraints: list[str] = []
    artifacts: list[str] = []
    seen_decisions: dict[str, str] = {}

    for t in turns:
        if t["category"] == "FILLER":
            continue
        content = t["content"]
        if t["category"] == "GOAL":
            goals.append(content)
        elif t["category"] == "DECISION":
            key = " ".join(content.split()[:8])
            seen_decisions[key] = content
        elif t["category"] == "CONSTRAINT":
            constraints.append(content)
        elif t["category"] == "CODE":
            prose_parts: list[str] = []
            for is_code, seg in _split_fenced_segments(content):
                if is_code:
                    artifacts.append(compress_code_block(seg, max_code_lines=max_code_lines))
                else:
                    prose_parts.append(seg)
            prose = "\n".join(prose_parts).strip()
            if prose:
                key = " ".join(prose.split()[:8])
                seen_decisions[key] = prose

    return {
        "goals": goals,
        "decisions": list(seen_decisions.values()),
        "constraints": constraints,
        "artifacts": artifacts,
    }


# ---------------------------------------------------------------------------
# Phase 3 - Emit (handoff compression)
# ---------------------------------------------------------------------------
def build_context_prompt(data: dict[str, list[str]], title: str, session_date: str) -> str:
    """Build Artifact 1 (Context Prompt)."""
    clean_title = _flatten_inline(title) or "Exported Session"
    lines = ["[CONTEXT HANDOFF]", f"Session: {clean_title}", f"Date: {session_date}", ""]

    lines.append("## GOAL")
    if data["goals"]:
        for g in data["goals"][-3:]:
            lines.append(f"- {_flatten_inline(g)}")
    else:
        lines.append("- [Not explicitly stated]")

    lines += ["", "## CONTEXT"]
    if data["constraints"]:
        for c in data["constraints"][:5]:
            lines.append(f"- {_flatten_inline(c)}")
    else:
        lines.append("- [No explicit constraints recorded]")

    lines += ["", "## DECISIONS"]
    if data["decisions"]:
        for d in data["decisions"]:
            lines.append(f"- {_flatten_inline(d)}")
    else:
        lines.append("- None.")

    lines += ["", "## ARTIFACTS"]
    if data["artifacts"]:
        for i, a in enumerate(data["artifacts"], 1):
            first_line = a.splitlines()[0].strip("`~").strip()
            lines.append(f"- artifact-{i}: {first_line or '[code block]'}")
    else:
        lines.append("- None.")

    lines += ["", "## OPEN ITEMS", "- [Review and fill in manually after export]"]
    return "\n".join(lines)


def build_markdown_report(
    data: dict[str, list[str]],
    turns: list[dict[str, str]],
    title: str,
    session_date: str,
    compression_pct: int,
    environment: str = "CLI",
    redactions: int = 0,
    notes: Optional[list[str]] = None,
) -> str:
    """Build Artifact 2 (Markdown Report) conforming to compact Markdown hygiene."""
    clean_title = _flatten_inline(title) or "Exported Session"
    clean_env = _flatten_inline(environment) or "CLI"
    summary_text = (
        f"This session covered {len(data['decisions'])} decisions and produced "
        f"{len(data['artifacts'])} code/data artifacts. "
        "See sections below for details."
    )
    if redactions > 0:
        summary_text += f" Redacted {redactions} potential secret value(s)."

    lines = [
        f"# Conversation Export: {clean_title}",
        "",
        f"**Date**: {session_date}",
        f"**Environment**: {clean_env}",
        f"**Session Length**: {len(turns)} turns",
        f"**Compression Ratio**: ~{compression_pct}% of original",
        "",
        "## Summary",
        "",
        summary_text,
        "",
    ]
    if notes:
        lines += ["## Notes", ""]
        for note in notes:
            lines.append(f"- {_flatten_inline(note)}")
        lines.append("")
    lines += [
        "## Goal",
        "",
    ]
    if data["goals"]:
        for g in data["goals"][-3:]:
            lines.append(f"- {_flatten_inline(g)}")
    else:
        lines.append("- [Not explicitly stated]")

    lines += ["", "## Key Decisions", "", "| # | Decision | Rationale |", "| --- | --- | --- |"]
    if data["decisions"]:
        for i, d in enumerate(data["decisions"], 1):
            lines.append(f"| {i} | {_escape_cell(d)} |  |")
    else:
        lines.append("| 1 | None. |  |")

    lines += ["", "## Artifacts Produced", "", "| Artifact | Type | Description |", "| --- | --- | --- |"]
    if data["artifacts"]:
        for i, a in enumerate(data["artifacts"], 1):
            lang = a.splitlines()[0].strip("`~").strip()
            short_lang = _escape_cell(lang[:40].rstrip())
            desc = f"Code block ({short_lang})" if short_lang else "Code block"
            lines.append(f"| artifact-{i} | code | {desc} |")
    else:
        lines.append("| None |  | No artifacts produced |")

    lines += ["", "## Constraints & Requirements", ""]
    if data["constraints"]:
        for c in data["constraints"]:
            lines.append(f"- {_flatten_inline(c)}")
    else:
        lines.append("- None.")

    lines += [
        "",
        "## Open Items / Next Steps",
        "",
        "- [Fill in manually after reviewing the session]",
        "",
        "## Raw Extraction Log",
        "",
        "<details>",
        "<summary>Click to expand extraction log</summary>",
        "",
    ]
    if turns:
        for i, t in enumerate(turns, 1):
            preview = _flatten_inline(t["content"])[:80].rstrip()
            header = f"- Turn {i} [{t['role'].upper()} / {t['category']}]"
            lines.append(f"{header}: {preview}" if preview else header)
    else:
        lines.append("- No turns extracted.")
    lines += ["", "</details>"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------
def _safe_slug(raw: str) -> str:
    cleaned = SLUG_SAFE_RE.sub("-", raw.strip()).strip(".-")
    return cleaned[:64] or "session"


def _apply_filters_and_redaction(record: ConversationRecord, args: argparse.Namespace) -> ConversationRecord:
    filtered = ConversationRecord(
        conversation_id=record.conversation_id,
        title=record.title,
        source_name=record.source_name,
        fidelity=record.fidelity,
        workspaces=list(record.workspaces),
        steps=filter_steps(
            record.steps,
            user_only=args.user_only,
            min_step=args.min_step,
            max_step=args.max_step,
            include_thinking=args.include_thinking,
            include_tools=args.include_tools,
        ),
        warnings=list(record.warnings),
        redactions=record.redactions,
        truncated=record.truncated,
    )
    return filtered if args.no_redact else redact_record(filtered)


def _add_read_filter_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", required=True, help="Root directory containing JSONL transcripts.")
    parser.add_argument("--user-only", action="store_true", help="Keep only user turns.")
    parser.add_argument("--min-step", type=int, default=None, help="Minimum step_index (inclusive).")
    parser.add_argument("--max-step", type=int, default=None, help="Maximum step_index (inclusive).")
    parser.add_argument("--max-chars", type=int, default=None, help="Soft character budget for rendered output.")
    parser.add_argument("--include-thinking", action="store_true", help="Include reasoning blocks.")
    parser.add_argument("--include-tools", action="store_true", help="Include tool call payloads.")
    parser.add_argument("--no-redact", action="store_true", help="Disable automatic secret redaction.")


def _cmd_list(args: argparse.Namespace) -> int:
    rows = pt.list_generic(Path(args.root), since=args.since, limit=args.limit)
    if args.format == "json":
        print(json.dumps([r.__dict__ for r in rows], ensure_ascii=False, indent=2))
        return 0
    for r in rows:
        print(f"{r.conversation_id} | {r.last_modified} | steps={r.step_count} | {r.source_name} | {r.title}")
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    hits = pt.search_generic(Path(args.root), args.query, since=args.since, limit=args.limit)
    if args.format == "json":
        print(json.dumps([h.__dict__ for h in hits], ensure_ascii=False, indent=2))
        return 0
    for h in hits:
        span = f"steps={h.first_step}..{h.last_step}" if h.first_step is not None else "steps=?"
        print(f"{h.conversation_id} | {h.source_name} | {span} | {h.title} | {h.snippet}")
    return 0


def _render_record(record: ConversationRecord, fmt: str, max_chars: int | None) -> str:
    if fmt == "json":
        return render_json(record, max_chars=max_chars)
    return render_markdown(record, max_chars=max_chars)


def _cmd_read(args: argparse.Namespace) -> int:
    if args.max_chars is not None and args.max_chars <= 0:
        raise SystemExit("--max-chars must be a positive integer.")
    record = _apply_filters_and_redaction(pt.read_generic(Path(args.root), args.conversation_id), args)
    out = _render_record(record, args.format, args.max_chars)
    for w in record.warnings:
        print(f"[note] {w}", file=sys.stderr)
    sys.stdout.write(out)
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    if args.max_chars is not None and args.max_chars <= 0:
        raise SystemExit("--max-chars must be a positive integer.")
    record = _apply_filters_and_redaction(pt.read_generic(Path(args.root), args.conversation_id), args)
    out = _render_record(record, args.format, args.max_chars)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = "json" if args.format == "json" else "md"
    target = out_dir / f"{_safe_slug(record.conversation_id)}-{date.today().isoformat()}.{ext}"
    with target.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(out)
    summary = {
        "output": str(target),
        "conversation_id": record.conversation_id,
        "fidelity": record.fidelity,
        "steps": len(record.steps),
        "redactions": record.redactions,
        "truncated": record.truncated,
        "warnings": record.warnings,
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    report: dict[str, Any] = pt.audit_generic(Path(args.root))
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    for k, v in report.items():
        print(f"{k}: {v}")
    return 0


def _run_handoff(args: argparse.Namespace) -> int:
    if args.max_code_lines is not None and args.max_code_lines <= 0:
        raise SystemExit("--max-code-lines must be a positive integer.")

    title = args.title
    redactions = 0
    notes: list[str] = []
    if getattr(args, "conversation_id", None):
        if not args.root:
            raise SystemExit("--root is required when using --conversation-id.")
        rec = pt.read_generic(Path(args.root), args.conversation_id)
        if not args.no_redact:
            rec = redact_record(rec)
            redactions += rec.redactions
        notes = [w for w in rec.warnings if not w.startswith("Redacted ")]
        for note in notes:
            print(f"[note] {note}", file=sys.stderr)
        turns = extract_turns_from_record(rec)
        raw = "\n\n".join(t["content"] for t in turns)
        if title == "Exported Session" and rec.title:
            title = rec.title
    elif args.file:
        raw = Path(args.file).read_text(encoding="utf-8")
        if not args.no_redact:
            raw, extra = redact_text(raw)
            redactions += extra
        turns = extract_turns(raw)
    else:
        if sys.stdin.isatty():
            print("Reading from stdin (EOF to finish)...", file=sys.stderr)
        raw = sys.stdin.read()
        if not args.no_redact:
            raw, extra = redact_text(raw)
            redactions += extra
        turns = extract_turns(raw)

    session_date = date.today().isoformat()
    raw_token_approx = len(raw.split()) * 133 // 100
    data = compress(turns, max_code_lines=args.max_code_lines)
    context_prompt = build_context_prompt(data, title, session_date)
    compressed_token_approx = len(context_prompt.split()) * 133 // 100
    compression_pct = (
        round(compressed_token_approx / raw_token_approx * 100) if raw_token_approx > 0 else 0
    )
    markdown_report = build_markdown_report(
        data,
        turns,
        title,
        session_date,
        compression_pct,
        environment=args.environment,
        redactions=redactions,
        notes=notes or None,
    )

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"conversation-export-{session_date}.md"
    with md_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(markdown_report)
    print(f"Markdown Report saved to: {md_path}", file=sys.stderr)

    print("=" * 60)
    print("ARTIFACT 1 - CONTEXT PROMPT (paste into new session)")
    print("=" * 60)
    print(context_prompt)
    print("=" * 60)
    print(f"Compression ratio: ~{compression_pct}%")
    print(f"Turns processed: {len(turns)}")
    if redactions > 0:
        print(f"Redactions applied: {redactions}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Construct legacy handoff parser (kept for backward compatibility)."""
    parser = argparse.ArgumentParser(description="Export and compress a conversation.")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--file", "-f", help="Input plain-text file. Defaults to stdin when omitted.")
    src.add_argument("--stdin", action="store_true", help="Read conversation text from stdin.")
    parser.add_argument("--out", "-o", default=".", help="Output directory for the Markdown report.")
    parser.add_argument("--title", "-t", default="Exported Session", help="Short session title.")
    parser.add_argument("--environment", default="CLI", help="Environment label for the report header.")
    parser.add_argument(
        "--max-code-lines",
        type=int,
        default=None,
        help="Optional opt-in maximum lines per code block before truncating (default: verbatim).",
    )
    parser.add_argument("--no-redact", action="store_true", help="Disable automatic secret redaction.")
    return parser


def build_subcommand_parser() -> argparse.ArgumentParser:
    """Construct the v2 subcommand parser."""
    parser = argparse.ArgumentParser(
        prog="export-conversation.py",
        description="Read, search, audit, export, and hand off conversations (stdlib only, read-only).",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List JSONL conversations under a root directory.")
    p_list.add_argument("--root", required=True)
    p_list.add_argument("--since", default="", help="Minimum YYYY-MM-DD date.")
    p_list.add_argument("--limit", type=int, default=20, help="0 for unlimited.")
    p_list.add_argument("--format", choices=("text", "json"), default="text")

    p_search = sub.add_parser("search", help="Search JSONL conversations by phrase.")
    p_search.add_argument("query")
    p_search.add_argument("--root", required=True)
    p_search.add_argument("--since", default="")
    p_search.add_argument("--limit", type=int, default=20, help="0 for unlimited.")
    p_search.add_argument("--format", choices=("text", "json"), default="text")

    p_read = sub.add_parser("read", help="Read one conversation to stdout.")
    p_read.add_argument("conversation_id")
    _add_read_filter_args(p_read)
    p_read.add_argument("--format", choices=("md", "json"), default="md")

    p_export = sub.add_parser("export", help="Export one conversation to Markdown or JSON.")
    p_export.add_argument("conversation_id")
    p_export.add_argument("--out", "-o", required=True, help="Output directory.")
    _add_read_filter_args(p_export)
    p_export.add_argument("--format", choices=("md", "json"), default="md")

    p_handoff = sub.add_parser("handoff", help="Compress a session into Context Prompt + Markdown Report.")
    src = p_handoff.add_mutually_exclusive_group()
    src.add_argument("--conversation-id", default=None, help="Pull session from --root before compressing.")
    src.add_argument("--file", "-f", help="Input plain-text file.")
    src.add_argument("--stdin", action="store_true", help="Read conversation text from stdin.")
    p_handoff.add_argument("--root", default=None)
    p_handoff.add_argument("--out", "-o", default=".", help="Output directory for the Markdown report.")
    p_handoff.add_argument("--title", "-t", default="Exported Session", help="Short session title.")
    p_handoff.add_argument("--environment", default="CLI", help="Environment label for the report header.")
    p_handoff.add_argument("--max-code-lines", type=int, default=None)
    p_handoff.add_argument("--no-redact", action="store_true")

    p_audit = sub.add_parser("audit", help="Audit JSONL transcript readability under a root directory.")
    p_audit.add_argument("--root", required=True)
    p_audit.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Dispatch v2 subcommands or backward-compatible handoff flags."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] in SUBCOMMANDS:
        parser = build_subcommand_parser()
        args = parser.parse_args(args_list)
        try:
            if args.cmd == "list":
                return _cmd_list(args)
            if args.cmd == "search":
                return _cmd_search(args)
            if args.cmd == "read":
                return _cmd_read(args)
            if args.cmd == "export":
                return _cmd_export(args)
            if args.cmd == "handoff":
                return _run_handoff(args)
            return _cmd_audit(args)
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    parser = build_parser()
    args = parser.parse_args(args_list)
    if args.max_code_lines is not None and args.max_code_lines <= 0:
        parser.error("--max-code-lines must be a positive integer.")
    try:
        return _run_handoff(args)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
