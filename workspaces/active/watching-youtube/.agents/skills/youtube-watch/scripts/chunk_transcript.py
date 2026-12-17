"""Deterministic transcript parser, chapter-aware chunker, and visual-cue scanner."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

import yaml

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from video_common import (
    atomic_write_text,
    ensure_workspace_tmpdir,
    find_workspace_root,
    format_hms,
    parse_video_id,
    slugify_title,
    split_frontmatter,
)

Cue = dict[str, object]

_TRANSCRIPT_HEADING_RE: re.Pattern[str] = re.compile(r"^## Transcript\s*$")
_CLICKABLE_TS_RE: re.Pattern[str] = re.compile(
    r"^\s*\[(\d{1,3}:\d{2}(?::\d{2})?)\]\([^)]+\)\s*(.*)$"
)
_PLAIN_TS_RE: re.Pattern[str] = re.compile(
    r"^\s*\[(\d{1,3}:\d{2}(?::\d{2})?)\]\s*(.*)$"
)
_VISUAL_PHRASE_RE: re.Pattern[str] = re.compile(
    r"\b(?:"
    r"nhìn vào|trên màn hình|biểu đồ|bảng này|slides?|sơ đồ|code này|"
    r"như các bạn thấy|mình vẽ|hình này|"
    r"look at|on screen|as you can see|diagrams?|charts?|this table|this slide|this code"
    r")\b",
    re.IGNORECASE,
)
_REPEATED_TOKEN_RE: re.Pattern[str] = re.compile(
    r"\b([^\W\d_]+)(?:[\s,;.]+\1){3,}\b",
    re.IGNORECASE,
)
_DATE_RE: re.Pattern[str] = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _normalize_text(raw: object) -> str:
    if not isinstance(raw, str):
        raw = str(raw) if raw is not None else ""
    return re.sub(r"\s+", " ", raw).strip()


def _parse_timestamp_seconds(ts: str) -> float:
    parts = [int(part) for part in ts.split(":")]
    if len(parts) == 2:
        minutes, seconds = parts
        if seconds >= 60:
            raise ValueError(f"Invalid seconds in timestamp {ts!r}")
        return float(minutes * 60 + seconds)
    if len(parts) == 3:
        hours, minutes, seconds = parts
        if minutes >= 60 or seconds >= 60:
            raise ValueError(f"Invalid minutes/seconds in timestamp {ts!r}")
        return float(hours * 3600 + minutes * 60 + seconds)
    raise ValueError(f"Unsupported timestamp format: {ts!r}")


def _as_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _parse_json_transcript(text: str) -> tuple[list[Cue], dict[str, object]]:
    data = json.loads(text)
    cues: list[Cue] = []

    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                raise ValueError("JSON caption list entries must be objects")
            start = _as_number(item.get("start"))
            if start is None or start < 0:
                raise ValueError(f"Invalid cue start timestamp: {item.get('start')!r}")
            end = _as_number(item.get("end"))
            if end is None:
                duration = _as_number(item.get("duration"))
                if duration is not None:
                    end = start + max(0.0, duration)
            cue_text = _normalize_text(item.get("text", ""))
            if cue_text:
                cues.append({"start": start, "end": end, "text": cue_text})
        return cues, {}

    if isinstance(data, dict) and isinstance(data.get("segments"), list):
        meta: dict[str, object] = {k: v for k, v in data.items() if k != "segments"}
        for seg in data["segments"]:
            if not isinstance(seg, dict):
                raise ValueError("ASR transcript segment entries must be objects")
            start = _as_number(seg.get("start"))
            if start is None or start < 0:
                raise ValueError(f"Invalid segment start timestamp: {seg.get('start')!r}")
            end = _as_number(seg.get("end"))
            cue_text = _normalize_text(seg.get("text", ""))
            if cue_text:
                cues.append({"start": start, "end": end, "text": cue_text})
        return cues, meta

    raise ValueError("Unsupported JSON transcript structure")


def _parse_markdown_transcript(text: str) -> tuple[list[Cue], dict[str, object]]:
    normalized = text.replace("\r\n", "\n")
    lines = normalized.split("\n")
    if lines and lines[0] == "---":
        meta, body = split_frontmatter(normalized)
    else:
        meta, body = {}, normalized

    body_lines = body.split("\n")
    last_transcript_idx: int | None = None
    for idx, line in enumerate(body_lines):
        if _TRANSCRIPT_HEADING_RE.fullmatch(line):
            last_transcript_idx = idx

    target_lines = body_lines[last_transcript_idx + 1 :] if last_transcript_idx is not None else body_lines

    cues: list[Cue] = []
    saw_timestamp = False
    for line in target_lines:
        match = _CLICKABLE_TS_RE.match(line) or _PLAIN_TS_RE.match(line)
        if match:
            saw_timestamp = True
            secs = _parse_timestamp_seconds(match.group(1))
            cues.append({"start": secs, "end": None, "text": match.group(2).strip()})
            continue

        stripped = line.strip()
        if stripped and saw_timestamp and cues:
            prev_text = str(cues[-1]["text"])
            cues[-1]["text"] = f"{prev_text} {stripped}".strip()

    if not saw_timestamp:
        paragraph_text = "\n".join(target_lines).strip()
        if paragraph_text:
            for block in re.split(r"\n\s*\n", paragraph_text):
                norm_block = _normalize_text(block)
                if norm_block:
                    cues.append({"start": 0.0, "end": None, "text": norm_block})

    cleaned: list[Cue] = []
    for cue in cues:
        norm_text = _normalize_text(cue["text"])
        if norm_text:
            cleaned.append({"start": float(cue["start"]), "end": cue["end"], "text": norm_text})

    return cleaned, meta


def parse_transcript(path: Path) -> tuple[list[Cue], dict[str, object]]:
    """Parse Markdown, fetch_transcript JSON, or ASR JSON into normalized cues and metadata."""
    transcript_path = Path(path)
    raw_text = transcript_path.read_text(encoding="utf-8").lstrip("\ufeff")
    if transcript_path.suffix.lower() == ".json":
        return _parse_json_transcript(raw_text)
    return _parse_markdown_transcript(raw_text)


def scan_visual_cues(cues: list[Cue], gap_seconds: float = 8.0) -> list[dict[str, object]]:
    """Flag candidate visual-seeking timestamps from gaps, visual phrases, and repeated ASR tokens."""
    if gap_seconds <= 0:
        raise ValueError(f"gap_seconds must be > 0, got {gap_seconds!r}")

    findings: list[dict[str, object]] = []
    for idx, cue in enumerate(cues):
        start = float(cue["start"])
        text = str(cue["text"]).strip()

        if idx > 0:
            prev = cues[idx - 1]
            prev_end = float(prev["end"]) if prev.get("end") is not None else float(prev["start"])
            gap = start - prev_end
            if gap >= gap_seconds:
                cue_time = round((prev_end + start) / 2.0, 3)
                findings.append(
                    {
                        "time": cue_time,
                        "timestamp": format_hms(cue_time),
                        "reason": "gap",
                        "excerpt": f"Gap {gap:.1f}s before: {text[:90]}",
                    }
                )

        if _VISUAL_PHRASE_RE.search(text):
            findings.append(
                {
                    "time": start,
                    "timestamp": format_hms(start),
                    "reason": "visual_phrase",
                    "excerpt": text[:120],
                }
            )

        if _REPEATED_TOKEN_RE.search(text):
            findings.append(
                {
                    "time": start,
                    "timestamp": format_hms(start),
                    "reason": "repeated_token",
                    "excerpt": text[:120],
                }
            )

    findings.sort(key=lambda item: (float(item["time"]), str(item["reason"]), str(item["excerpt"])))
    return findings


def _normalize_chapters(chapters: list[dict[str, object]] | None) -> list[dict[str, object]]:
    if not chapters:
        return []
    normalized: list[dict[str, object]] = []
    for ch in chapters:
        if not isinstance(ch, dict):
            continue
        start_time = _as_number(ch.get("start_time"))
        if start_time is None:
            continue
        end_time = _as_number(ch.get("end_time"))
        title = str(ch.get("title") or "").strip()
        normalized.append({"title": title, "start_time": start_time, "end_time": end_time})
    normalized.sort(key=lambda item: float(item["start_time"]))
    return normalized


def _cue_chapter_title(start: float, chapters: list[dict[str, object]]) -> str | None:
    for idx, ch in enumerate(chapters):
        ch_start = float(ch["start_time"])
        ch_end = _as_number(ch.get("end_time"))
        if ch_end is None:
            ch_end = float(chapters[idx + 1]["start_time"]) if idx + 1 < len(chapters) else float("inf")
        if ch_start <= start < ch_end:
            return str(ch["title"]) if ch["title"] else None
    return None


def _group_cues_by_chapters(
    cues: list[Cue], chapters: list[dict[str, object]]
) -> list[tuple[str | None, list[Cue]]]:
    if not chapters:
        return [(None, list(cues))]

    groups: list[tuple[str | None, list[Cue]]] = []
    current_label: str | None = None
    current_cues: list[Cue] = []

    for cue in cues:
        label = _cue_chapter_title(float(cue["start"]), chapters)
        if not current_cues:
            current_label = label
            current_cues = [cue]
        elif label == current_label:
            current_cues.append(cue)
        else:
            groups.append((current_label, current_cues))
            current_label = label
            current_cues = [cue]

    if current_cues:
        groups.append((current_label, current_cues))
    return groups


def _cue_end(cue: Cue) -> float:
    return float(cue["end"]) if cue.get("end") is not None else float(cue["start"])


def _split_oversized_cue(
    cue: Cue, formatted_line: str, max_chars: int, chapter: str | None
) -> list[dict[str, object]]:
    prefix = f"[{format_hms(float(cue['start']))}] "
    start = float(cue["start"])
    end = _cue_end(cue)
    slices: list[dict[str, object]] = []

    if max_chars <= len(prefix):
        for offset in range(0, len(formatted_line), max_chars):
            piece = formatted_line[offset : offset + max_chars]
            slices.append(
                {"text": piece, "start": start, "end": end, "chars": len(piece), "chapter": chapter}
            )
        return slices

    body = formatted_line[len(prefix) :]
    step = max_chars - len(prefix)
    for offset in range(0, len(body), step):
        piece = f"{prefix}{body[offset : offset + step]}"
        slices.append(
            {"text": piece, "start": start, "end": end, "chars": len(piece), "chapter": chapter}
        )
    return slices


def build_chunks(
    cues: list[Cue],
    chapters: list[dict[str, object]],
    max_chars: int = 20000,
    overlap_chars: int = 500,
) -> list[dict[str, object]]:
    """Group cues by chapter when they fit in max_chars, else split on cue boundaries with overlap."""
    if max_chars <= 0:
        raise ValueError(f"max_chars must be > 0, got {max_chars!r}")
    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError(f"overlap_chars must satisfy 0 <= overlap_chars < max_chars ({max_chars})")
    if not cues:
        return []

    norm_chapters = _normalize_chapters(chapters)
    groups = _group_cues_by_chapters(cues, norm_chapters)
    chunks: list[dict[str, object]] = []

    for chapter_title, group_cues in groups:
        lines = [f"[{format_hms(float(c['start']))}] {str(c['text']).strip()}" for c in group_cues]
        full_text = "\n".join(lines)
        if len(full_text) <= max_chars:
            chunks.append(
                {
                    "text": full_text,
                    "start": float(group_cues[0]["start"]),
                    "end": _cue_end(group_cues[-1]),
                    "chars": len(full_text),
                    "chapter": chapter_title,
                }
            )
            continue

        idx = 0
        total = len(group_cues)
        while idx < total:
            if len(lines[idx]) > max_chars:
                chunks.extend(_split_oversized_cue(group_cues[idx], lines[idx], max_chars, chapter_title))
                idx += 1
                continue

            end_idx = idx
            cur_len = 0
            while end_idx < total:
                add_len = len(lines[end_idx]) + (1 if end_idx > idx else 0)
                if cur_len + add_len > max_chars:
                    break
                cur_len += add_len
                end_idx += 1

            chunk_text = "\n".join(lines[idx:end_idx])
            chunks.append(
                {
                    "text": chunk_text,
                    "start": float(group_cues[idx]["start"]),
                    "end": _cue_end(group_cues[end_idx - 1]),
                    "chars": len(chunk_text),
                    "chapter": chapter_title,
                }
            )

            if end_idx >= total:
                break

            if overlap_chars == 0:
                idx = end_idx
                continue

            next_new_len = len(lines[end_idx])
            overlap_idx = end_idx
            overlap_len = 0
            for cand in range(end_idx - 1, idx, -1):
                cand_len = len(lines[cand]) + (1 if overlap_idx < end_idx else 0)
                if overlap_len + cand_len + 1 + next_new_len > max_chars:
                    break
                overlap_len += cand_len
                overlap_idx = cand
                if overlap_len >= overlap_chars:
                    break

            idx = overlap_idx

    return chunks


def _validate_run_date(run_date: str | None) -> str:
    if run_date is None:
        return dt.date.today().isoformat()
    if not _DATE_RE.fullmatch(run_date):
        raise ValueError(f"Invalid --date format (expected YYYY-MM-DD): {run_date!r}")
    dt.date.fromisoformat(run_date)
    return run_date


def _resolve_video_id(
    meta: dict[str, object], transcript_meta: dict[str, object], out_dir: Path
) -> str:
    candidates = [
        meta.get("id"),
        meta.get("webpage_url"),
        meta.get("url"),
        transcript_meta.get("video_id"),
        transcript_meta.get("url"),
        out_dir.parent.name,
    ]
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip():
            try:
                return parse_video_id(candidate)
            except ValueError:
                continue
    return "unknown"


def _resolve_title(meta: dict[str, object], transcript_meta: dict[str, object]) -> str | None:
    for candidate in (meta.get("title"), transcript_meta.get("title")):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
    return None


def _resolve_duration_seconds(
    meta: dict[str, object], transcript_meta: dict[str, object], cues: list[Cue]
) -> float | None:
    meta_dur = _as_number(meta.get("duration"))
    if meta_dur is not None:
        return meta_dur
    asr_dur = _as_number(transcript_meta.get("duration_seconds"))
    if asr_dur is not None:
        return asr_dur
    if not cues:
        return None
    return max(_cue_end(cue) for cue in cues)


def run_chunker(
    transcript_path: Path,
    out_dir: Path,
    metadata_path: Path | None = None,
    run_date: str | None = None,
    max_chars: int = 20000,
    overlap_chars: int = 500,
    gap_seconds: float = 8.0,
) -> dict[str, object]:
    """Parse transcript, write chunk_NN.md + index.json atomically, and return the index dict."""
    if max_chars <= 0:
        raise ValueError(f"max_chars must be > 0, got {max_chars!r}")
    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError(f"overlap_chars must satisfy 0 <= overlap_chars < max_chars ({max_chars})")
    if gap_seconds <= 0:
        raise ValueError(f"gap_seconds must be > 0, got {gap_seconds!r}")
    date_str = _validate_run_date(run_date)

    t_path = Path(transcript_path)
    transcript_sha256 = hashlib.sha256(t_path.read_bytes()).hexdigest()
    cues, transcript_meta = parse_transcript(t_path)
    if not cues:
        raise ValueError(f"Transcript contains no spoken cues: {t_path}")

    meta: dict[str, object] = {}
    if metadata_path is not None:
        loaded = json.loads(Path(metadata_path).read_text(encoding="utf-8-sig"))
        if not isinstance(loaded, dict):
            raise ValueError("metadata.json must parse to a JSON object")
        meta = loaded

    raw_chapters = meta.get("chapters")
    chapters = _normalize_chapters(raw_chapters if isinstance(raw_chapters, list) else None)
    video_id = _resolve_video_id(meta, transcript_meta, Path(out_dir))
    title = _resolve_title(meta, transcript_meta)
    duration_seconds = _resolve_duration_seconds(meta, transcript_meta, cues)
    suggested_slug = slugify_title(title)
    output_filename = f"{date_str}_{suggested_slug}_{video_id}.md"
    total_chars = sum(len(str(cue["text"]).strip()) for cue in cues if str(cue["text"]).strip())

    built_chunks = build_chunks(cues, chapters, max_chars=max_chars, overlap_chars=overlap_chars)
    visual_cues = scan_visual_cues(cues, gap_seconds=gap_seconds)

    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    for stale in target_dir.glob("chunk_*.md"):
        if stale.is_file():
            stale.unlink()

    pad_width = max(2, len(str(len(built_chunks))))
    chunk_entries: list[dict[str, object]] = []
    for idx_num, chunk in enumerate(built_chunks, start=1):
        filename = f"chunk_{idx_num:0{pad_width}d}.md"
        atomic_write_text(target_dir / filename, f"{str(chunk['text']).rstrip()}\n")
        chunk_entries.append(
            {
                "file": filename,
                "start": chunk["start"],
                "end": chunk["end"],
                "chars": chunk["chars"],
                "chapter": chunk["chapter"],
            }
        )

    index_data: dict[str, object] = {
        "video_id": video_id,
        "duration_seconds": duration_seconds,
        "transcript_path": str(t_path),
        "transcript_sha256": transcript_sha256,
        "max_chars": max_chars,
        "overlap_chars": overlap_chars,
        "total_chars": total_chars,
        "chunk_count": len(chunk_entries),
        "chunks": chunk_entries,
        "chapters": chapters,
        "suggested_slug": suggested_slug,
        "output_filename": output_filename,
        "visual_cues": visual_cues,
    }
    atomic_write_text(
        target_dir / "index.json",
        json.dumps(index_data, ensure_ascii=False, indent=2) + "\n",
    )
    return index_data


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Chunk a transcript into bounded timestamped files and scan visual cues."
    )
    parser.add_argument("--transcript", required=True, type=Path, help="Path to transcript Markdown or JSON.")
    parser.add_argument("--metadata", default=None, type=Path, help="Optional yt-dlp metadata.json path.")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory for chunks and index.json.")
    parser.add_argument("--date", default=None, help="Run date YYYY-MM-DD (defaults to today's local date).")
    parser.add_argument("--max-chars", default=20000, type=int, help="Maximum characters per chunk.")
    parser.add_argument("--overlap-chars", default=500, type=int, help="Trailing overlap characters on split.")
    parser.add_argument("--gap-seconds", default=8.0, type=float, help="Minimum pause gap for visual cues.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for chunk_transcript.py."""
    ensure_workspace_tmpdir(find_workspace_root(Path(__file__)))
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    if args.max_chars <= 0:
        print("Error: --max-chars must be > 0", file=sys.stderr)
        return 2
    if args.overlap_chars < 0 or args.overlap_chars >= args.max_chars:
        print("Error: --overlap-chars must satisfy 0 <= overlap < max_chars", file=sys.stderr)
        return 2
    if args.gap_seconds <= 0:
        print("Error: --gap-seconds must be > 0", file=sys.stderr)
        return 2
    try:
        _validate_run_date(args.date)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    try:
        run_chunker(
            transcript_path=args.transcript,
            out_dir=args.out_dir,
            metadata_path=args.metadata,
            run_date=args.date,
            max_chars=args.max_chars,
            overlap_chars=args.overlap_chars,
            gap_seconds=args.gap_seconds,
        )
    except (OSError, ValueError, json.JSONDecodeError, yaml.YAMLError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
