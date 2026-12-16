#!/usr/bin/env python3
"""CLI helper for the conversation-export skill.

Usage:
    python export-conversation.py < conversation.txt
    python export-conversation.py --stdin [--out <dir>] [--title "Session"] [--environment CLI]
    python export-conversation.py --file conversation.txt [--out <dir>] [--max-code-lines N]

Input format (plain text, one turn per block separated by blank lines):
    User: ...

    Agent: ...

Output:
    - <out>/conversation-export-YYYY-MM-DD.md   (Markdown Report)
    - Prints Context Prompt to stdout

Dependencies: Python standard library only.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import re
import sys
from typing import Optional

FILLER_PATTERNS = re.compile(
    r"^(thanks?|thank you|ok|okay|got it|sure|great|cool|sounds good|"
    r"perfect|alright|understood|noted|hi|hello|bye|goodbye)[\.\!]*$",
    re.IGNORECASE,
)

FENCE_LINE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def _escape_cell(text: str) -> str:
    """Flatten text into a single Markdown-table-safe line with escaped pipes."""
    flat = " ".join(part.strip() for part in text.splitlines() if part.strip())
    flat = re.sub(r" +", " ", flat).replace("\t", " ")
    flat = flat.replace("→", "->").replace("⇒", "->")
    return flat.replace("|", r"\|")


def _flatten_inline(text: str) -> str:
    """Flatten multiline text into a single clean prose line."""
    flat = " ".join(text.split())
    return flat.replace("→", "->").replace("⇒", "->")


# ---------------------------------------------------------------------------
# Phase 1 — Extract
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


def extract_turns(raw: str) -> list[dict]:
    """Parse raw text into classified turns."""
    turns: list[dict] = []
    blocks = _split_blocks(raw)

    for block in blocks:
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

        clow = content.lower()
        if FILLER_PATTERNS.match(content):
            category = "FILLER"
        elif any(is_code for is_code, _ in _split_fenced_segments(content)):
            category = "CODE"
        elif any(w in clow for w in ("goal:", "objective:", "i want", "i need", "i'm trying", "we should")):
            category = "GOAL"
        elif any(w in clow for w in ("decided", "we'll use", "let's use", "use ", "chosen", "agreed")):
            category = "DECISION"
        elif any(w in clow for w in ("must", "should not", "required", "constraint", "limit", "rule:")):
            category = "CONSTRAINT"
        else:
            category = "DECISION"

        turns.append({"role": role, "category": category, "content": content})

    return turns


# ---------------------------------------------------------------------------
# Phase 2 — Compress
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


def compress(turns: list[dict], max_code_lines: Optional[int] = None) -> dict:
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
# Phase 3 — Emit
# ---------------------------------------------------------------------------
def build_context_prompt(data: dict, title: str, session_date: str) -> str:
    """Build Artifact 1 (Context Prompt)."""
    clean_title = _flatten_inline(title) or "Exported Session"
    lines = ["[CONTEXT HANDOFF]", f"Session: {clean_title}", f"Date: {session_date}", ""]

    lines.append("## GOAL")
    if data["goals"]:
        for g in data["goals"][-3:]:
            lines.append(f"- {_flatten_inline(g)}")
    else:
        lines.append("- [Not explicitly stated]")

    lines.append("")
    lines.append("## CONTEXT")
    if data["constraints"]:
        for c in data["constraints"][:5]:
            lines.append(f"- {_flatten_inline(c)}")
    else:
        lines.append("- [No explicit constraints recorded]")

    lines.append("")
    lines.append("## DECISIONS")
    if data["decisions"]:
        for d in data["decisions"]:
            lines.append(f"- {_flatten_inline(d)}")
    else:
        lines.append("- None.")

    lines.append("")
    lines.append("## ARTIFACTS")
    if data["artifacts"]:
        for i, a in enumerate(data["artifacts"], 1):
            first_line = a.splitlines()[0].strip("`~").strip()
            lines.append(f"- artifact-{i}: {first_line or '[code block]'}")
    else:
        lines.append("- None.")

    lines.append("")
    lines.append("## OPEN ITEMS")
    lines.append("- [Review and fill in manually after export]")

    return "\n".join(lines)


def build_markdown_report(
    data: dict,
    turns: list[dict],
    title: str,
    session_date: str,
    compression_pct: int,
    environment: str = "CLI",
) -> str:
    """Build Artifact 2 (Markdown Report) conforming to compact Markdown hygiene."""
    clean_title = _flatten_inline(title) or "Exported Session"
    clean_env = _flatten_inline(environment) or "CLI"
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
        f"This session covered {len(data['decisions'])} decisions and produced "
        f"{len(data['artifacts'])} code/data artifacts. "
        "See sections below for details.",
        "",
        "## Goal",
        "",
    ]
    if data["goals"]:
        for g in data["goals"][-3:]:
            lines.append(f"- {_flatten_inline(g)}")
    else:
        lines.append("- [Not explicitly stated]")

    lines += [
        "",
        "## Key Decisions",
        "",
        "| # | Decision | Rationale |",
        "| --- | --- | --- |",
    ]
    if data["decisions"]:
        for i, d in enumerate(data["decisions"], 1):
            lines.append(f"| {i} | {_escape_cell(d)} |  |")
    else:
        lines.append("| 1 | None. |  |")

    lines += [
        "",
        "## Artifacts Produced",
        "",
        "| Artifact | Type | Description |",
        "| --- | --- | --- |",
    ]
    if data["artifacts"]:
        for i, a in enumerate(data["artifacts"], 1):
            lang = a.splitlines()[0].strip("`~").strip()
            short_lang = _escape_cell(lang[:40].rstrip())
            desc = f"Code block ({short_lang})" if short_lang else "Code block"
            lines.append(f"| artifact-{i} | code | {desc} |")
    else:
        lines.append("| None |  | No artifacts produced |")

    lines += [
        "",
        "## Constraints & Requirements",
        "",
    ]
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
# CLI
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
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
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Run the 3-phase conversation export CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_code_lines is not None and args.max_code_lines <= 0:
        parser.error("--max-code-lines must be a positive integer.")

    if args.file:
        raw = Path(args.file).read_text(encoding="utf-8")
    else:
        if sys.stdin.isatty():
            print("Reading from stdin (EOF to finish)...", file=sys.stderr)
        raw = sys.stdin.read()

    session_date = date.today().isoformat()
    turns = extract_turns(raw)
    raw_token_approx = len(raw.split()) * 133 // 100
    data = compress(turns, max_code_lines=args.max_code_lines)

    context_prompt = build_context_prompt(data, args.title, session_date)
    compressed_token_approx = len(context_prompt.split()) * 133 // 100
    compression_pct = (
        round(compressed_token_approx / raw_token_approx * 100) if raw_token_approx > 0 else 0
    )

    markdown_report = build_markdown_report(
        data, turns, args.title, session_date, compression_pct, environment=args.environment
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
