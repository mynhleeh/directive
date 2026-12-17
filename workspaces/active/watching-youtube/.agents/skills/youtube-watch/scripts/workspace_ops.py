"""Isolated subprocess runner, cleanup utility, and hard-gated atomic publisher."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from typing import Any, TypeVar
from uuid import uuid4

import yaml

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from run_state import (  # noqa: E402
    _default_video_state,
    mark_validated,
    render_task_md,
    sync_parent_after_publish,
    verify_publish_gate,
)
from validate_digest import validate_digest  # noqa: E402
from validate_playlist import validate_playlist  # noqa: E402
from video_common import (  # noqa: E402
    RESERVED_CACHE_DIRS,
    YOUTUBE_ID_RE,
    atomic_write_json,
    atomic_write_text,
    build_isolated_env,
    ensure_workspace_tmpdir,
    find_playlist_note,
    find_video_note,
    find_workspace_root,
    parse_playlist_id,
    parse_video_id,
    parse_youtube_input,
    sha256_file,
    slugify_title,
    split_frontmatter,
    ytdlp_prefix,
)

T = TypeVar("T")

BACKOFF_DELAYS: tuple[int, ...] = (5, 15, 45)
HARD_MAX_FRAMES = 60

_VISUALS_ACCESS_BOILERPLATE = (
    "Remote site refused anonymous access (login, bot check, or rate limit)."
)
_HMS_WORDS_RE = re.compile(
    r"^(?:(?P<h>\d+(?:\.\d+)?)h)?(?:(?P<m>\d+(?:\.\d+)?)m)?(?:(?P<s>\d+(?:\.\d+)?)s)?$",
    re.I,
)
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TASK_ID_RE = re.compile(r"^TASK-\d{4}-\d{2}-\d{2}-\d{3,}$")

_YTDLP_BLOCKED_RE = re.compile(
    r"\bRequestBlocked\b|\bIpBlocked\b|blocked requests from this network|too many requests from your IP",
    re.I,
)
_YTDLP_PERSISTENT_RE = re.compile(
    r"\bprivate\b|private video|private playlist|(?<!service )unavailable|has been removed|"
    r"video has been deleted|playlist does not exist|does not exist|not available|"
    r"login required|log ?in|sign in|age[- ]?restrict|members[- ]only|"
    r"registered users|HTTP Error 401|HTTP Error 404|cookies-from-browser|--cookies|"
    r"confirm you(?:'|\u2019)re not a bot|unsupported url|incomplete youtube id|not a valid url",
    re.I,
)
_YTDLP_TRANSIENT_RE = re.compile(
    r"HTTP Error 429|Too Many Requests|rate.?limit|timed? ?out|timeout|network|"
    r"connection|temporary failure|name resolution|HTTP Error 5\d\d|\b50[0234]\b|"
    r"Service Unavailable|Bad Gateway|Gateway Time-?out|EOF occurred|TLS|SSL|"
    r"unable to download",
    re.I,
)

_TRANSCRIPT_BLOCKED_RE = re.compile(
    r"YouTube blocked requests from this network|Stop retrying|\bRequestBlocked\b|\bIpBlocked\b",
    re.I,
)
_TRANSCRIPT_NO_CAPTIONS_RE = re.compile(
    r"Available:\s*none\b|YouTube did not expose accessible captions for this video|"
    r"YouTube returned empty captions|\bTranscriptsDisabled\b",
    re.I,
)
_TRANSCRIPT_NO_MATCHING_LANG_RE = re.compile(r"No captions match", re.I)
_TRANSCRIPT_PERSISTENT_RE = re.compile(
    r"This video is unavailable or access-restricted|"
    r"YouTube cannot translate this caption track|"
    r"\bAgeRestricted\b|\bVideoUnavailable\b|\bVideoUnplayable\b|"
    r"\bNotTranslatable\b|\bTranslationLanguageNotAvailable\b",
    re.I,
)
_TRANSCRIPT_TRANSIENT_RE = re.compile(
    r"YouTube request timed out|YouTube network request failed|"
    r"Caption retrieval failed|\bTimeout\b|\bRequestException\b|"
    r"timed? ?out|connection|HTTP Error 429|HTTP Error 5\d\d",
    re.I,
)

_VISUALS_MISSING_DEPS_RE = re.compile(r"missing required|dependencies|\binstall:\b|\bnot found\b", re.I)
_VISUALS_TRANSIENT_ACCESS_RE = re.compile(r"HTTP Error 403|HTTP Error 429|Too Many Requests|rate.?limit", re.I)
_VISUALS_PERSISTENT_ACCESS_RE = re.compile(
    r"login required|log ?in|sign in|--cookies|cookies-from-browser|\bprivate\b|"
    r"members[- ]only|registered users|authenticat|HTTP Error 401|age.?restrict|"
    r"content is not available|content isn['\u2019]t available|confirm you(?:'|\u2019)re not a bot",
    re.I,
)
_VISUALS_RETRYABLE_CATEGORIES: frozenset[str] = frozenset({"timeout", "network_or_transport"})

_CLEAN_STALE_DIRS = ("reviews", "chunks", "chunk_notes", "visuals", "staged_assets")
_CLEAN_STALE_FILES = (
    "raw_note.md", "metadata.json", "visual_notes.md", "digest.draft.md",
    "digest.incomplete.md", "digest.failed.md", "error.json",
    "asr_manifest.json", "asr_progress.json", "transcript_asr.md",
)


def _now_iso() -> str:
    return dt.datetime.now().astimezone().replace(microsecond=0).isoformat()


def _rel_posix(ws: Path, path: Path) -> str:
    root = Path(ws).resolve()
    target = Path(path)
    try:
        resolved = target.resolve() if target.is_absolute() else (root / target).resolve()
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return target.as_posix()


def _emit(payload: dict[str, object]) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def _err(message: str, **extra: object) -> None:
    print(f"Error: {message}", file=sys.stderr)
    _emit({"status": "error", "error": message, **extra})


def _validate_video_id(raw: str) -> str:
    if not isinstance(raw, str) or not YOUTUBE_ID_RE.fullmatch(raw) or raw in RESERVED_CACHE_DIRS:
        raise ValueError(f"Invalid or reserved video_id: {raw!r}")
    return raw


def _validate_date(raw: str | None) -> str:
    if raw is None:
        return dt.datetime.now().astimezone().date().isoformat()
    if not _DATE_RE.fullmatch(raw):
        raise ValueError(f"Invalid date (expected YYYY-MM-DD): {raw!r}")
    dt.date.fromisoformat(raw)
    return raw


def _validate_video_metrics(args: argparse.Namespace) -> tuple[str, int, float | None]:
    video_id = _validate_video_id(args.video_id)
    if args.transcript_chars < 0:
        raise ValueError(f"--transcript-chars must be >= 0, got {args.transcript_chars!r}")
    if args.duration_seconds is not None and (not math.isfinite(args.duration_seconds) or args.duration_seconds < 0):
        raise ValueError("--duration-seconds must be finite and >= 0")
    return video_id, args.transcript_chars, args.duration_seconds


def _read_json_dict(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _parse_json_stdout(raw: str) -> dict[str, Any] | None:
    """Parse a JSON object from stdout, tolerating leading/trailing non-JSON lines."""
    text = (raw or "").strip()
    if not text:
        return None
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except ValueError:
        pass

    decoder = json.JSONDecoder()
    idx = 0
    last_dict: dict[str, Any] | None = None
    while (pos := text.find("{", idx)) != -1:
        try:
            obj, end_idx = decoder.raw_decode(text, pos)
        except ValueError:
            idx = pos + 1
            continue
        if isinstance(obj, dict):
            last_dict = obj
            if not text[end_idx:].strip():
                return obj
            idx = max(pos + 1, end_idx)
        else:
            idx = pos + 1
    return last_dict


def _parse_timestamp_token(raw: str) -> float:
    """Parse SS, MM:SS, HH:MM:SS, or XhYmZs into finite non-negative seconds."""
    token = (raw or "").strip()
    if not token or token.startswith(("-", "+")):
        raise ValueError(f"Invalid timestamp {raw!r}")

    if ":" in token:
        parts = token.split(":")
        if len(parts) not in (2, 3):
            raise ValueError(f"Invalid timestamp {raw!r}")
        nums: list[float] = []
        for part in parts:
            stripped = part.strip()
            if not stripped or stripped.startswith(("-", "+")):
                raise ValueError(f"Invalid timestamp {raw!r}")
            val = float(stripped)
            if not math.isfinite(val) or val < 0:
                raise ValueError(f"Invalid timestamp {raw!r}")
            nums.append(val)
        if len(nums) == 2:
            if nums[1] >= 60:
                raise ValueError(f"Seconds must be < 60 in {raw!r}")
            return round(nums[0] * 60.0 + nums[1], 3)
        if nums[1] >= 60 or nums[2] >= 60:
            raise ValueError(f"Minutes and seconds must be < 60 in {raw!r}")
        return round(nums[0] * 3600.0 + nums[1] * 60.0 + nums[2], 3)

    match = _HMS_WORDS_RE.fullmatch(token)
    if match and any(match.group(k) is not None for k in ("h", "m", "s")):
        h = float(match.group("h") or 0.0)
        m = float(match.group("m") or 0.0)
        s = float(match.group("s") or 0.0)
        total = h * 3600.0 + m * 60.0 + s
        if not math.isfinite(total) or total < 0:
            raise ValueError(f"Invalid timestamp {raw!r}")
        return round(total, 3)

    val = float(token)
    if not math.isfinite(val) or val < 0:
        raise ValueError(f"Invalid timestamp {raw!r}")
    return round(val, 3)


def _parse_at_timestamps(values: list[str]) -> list[float]:
    parsed: list[float] = []
    for raw_arg in values:
        for part in raw_arg.split(","):
            cleaned = part.strip()
            if not cleaned:
                raise ValueError(f"Empty timestamp entry in --at={raw_arg!r}")
            parsed.append(_parse_timestamp_token(cleaned))
    unique_at = list(dict.fromkeys(round(t, 2) for t in parsed))
    if not unique_at:
        raise ValueError("No valid --at timestamps supplied")
    return unique_at


def run_with_backoff(
    fn: Callable[[], T],
    should_retry: Callable[[T], bool],
    delays: tuple[int, ...] = BACKOFF_DELAYS,
    sleep_fn: Callable[[float], None] = time.sleep,
    no_retry: bool = False,
) -> T:
    """Execute fn and retry with backoff delays while should_retry(result) holds."""
    result = fn()
    if no_retry or not should_retry(result):
        return result
    for delay in delays:
        sleep_fn(delay)
        result = fn()
        if not should_retry(result):
            return result
    return result


def classify_ytdlp_error(stderr: str) -> str:
    """Classify yt-dlp failure stderr into 'transient', 'blocked', or 'persistent'."""
    text = stderr or ""
    if _YTDLP_BLOCKED_RE.search(text):
        return "blocked"
    if _YTDLP_PERSISTENT_RE.search(text):
        return "persistent"
    if _YTDLP_TRANSIENT_RE.search(text):
        return "transient"
    return "transient"


def classify_fetch_transcript(returncode: int, stdout: str, stderr: str) -> str:
    """Classify fetch_transcript.py result into one of the 6 pipeline classes."""
    if returncode == 0:
        return "ok"
    if returncode in (2, 127):
        return "blocked"

    combined = f"{stderr or ''}\n{stdout or ''}"
    if _TRANSCRIPT_BLOCKED_RE.search(combined):
        return "blocked"
    if _TRANSCRIPT_NO_CAPTIONS_RE.search(combined):
        return "no_captions"
    if _TRANSCRIPT_NO_MATCHING_LANG_RE.search(combined):
        return "no_matching_lang"
    if _TRANSCRIPT_PERSISTENT_RE.search(combined):
        return "persistent"
    if _TRANSCRIPT_TRANSIENT_RE.search(combined):
        return "transient"
    return "transient"


def classify_fetch_visuals(returncode: int, stdout: str, stderr: str) -> tuple[str, bool, dict[str, object] | None]:
    """Classify fetch_visuals.py result -> (classification, retryable, blocker)."""
    manifest = _parse_json_stdout(stdout)
    raw_blocker = manifest.get("blocker") if isinstance(manifest, dict) else None
    blocker: dict[str, object] | None = dict(raw_blocker) if isinstance(raw_blocker, dict) else None

    if returncode == 0:
        return "ok", False, blocker
    if returncode == 127:
        return "missing_deps", False, blocker
    if returncode == 2:
        kind = "missing_deps" if _VISUALS_MISSING_DEPS_RE.search(stderr or "") else "invalid_args"
        return kind, False, blocker
    if returncode == 3:
        return "duplicate_skipped", False, blocker
    if returncode == 4:
        raw_details = str(blocker.get("details") or "") if blocker else ""
        stripped = raw_details.replace(_VISUALS_ACCESS_BOILERPLATE, "").strip()
        diag = f"{stripped}\n{stderr or ''}"
        retry = bool(_VISUALS_TRANSIENT_ACCESS_RE.search(diag)) and not bool(_VISUALS_PERSISTENT_ACCESS_RE.search(diag))
        return "access_blocked", retry, blocker

    if blocker and isinstance(blocker.get("category"), str) and blocker["category"].strip():
        cat = blocker["category"].strip()
        return cat, cat in _VISUALS_RETRYABLE_CATEGORIES, blocker
    if re.search(r"timed? ?out|timeout", stderr or "", re.I):
        return "timeout", True, blocker
    return "error", False, blocker


def _run_subprocess(ws: Path, cmd: list[str], *, timeout: float | None = 180.0) -> subprocess.CompletedProcess[str]:
    env = build_isolated_env(ws)
    try:
        return subprocess.run(
            cmd, cwd=str(ws), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(
            cmd, 1, stdout=exc.stdout if isinstance(exc.stdout, str) else "",
            stderr=f"Command timed out after {timeout}s",
        )
    except OSError as exc:
        return subprocess.CompletedProcess(cmd, 127, stdout="", stderr=f"Failed to execute subprocess: {exc}")


def _run_ytdlp_json(ws: Path, extra_args: list[str], *, no_retry: bool) -> tuple[subprocess.CompletedProcess[str], dict[str, Any] | None, str]:
    cmd = ytdlp_prefix() + ["--ignore-config", "--cache-dir", str((ws / "cache" / "yt-dlp").resolve()), *extra_args]

    def attempt() -> tuple[subprocess.CompletedProcess[str], dict[str, Any] | None]:
        proc = _run_subprocess(ws, cmd)
        return proc, (_parse_json_stdout(proc.stdout) if proc.returncode == 0 else None)

    def should_retry(res: tuple[subprocess.CompletedProcess[str], dict[str, Any] | None]) -> bool:
        proc, parsed = res
        if proc.returncode == 0:
            return parsed is None
        return proc.returncode != 127 and classify_ytdlp_error(proc.stderr) == "transient"

    proc, payload = run_with_backoff(attempt, should_retry, sleep_fn=time.sleep, no_retry=no_retry)
    if proc.returncode == 0 and payload is not None:
        return proc, payload, "ok"
    cls = "transient" if proc.returncode == 0 else ("persistent" if proc.returncode == 127 else classify_ytdlp_error(proc.stderr))
    return proc, None, cls


def _normalize_playlist_entry(idx: int, raw: object) -> dict[str, object]:
    if not isinstance(raw, dict):
        return {
            "index": idx, "video_id": None, "title": "[Unavailable video]",
            "url": None, "is_unavailable": True, "unavailable_reason": "Unavailable entry",
            "is_live": False, "live_status": None,
        }

    vid: str | None = None
    raw_id = raw.get("id")
    if isinstance(raw_id, str) and YOUTUBE_ID_RE.fullmatch(raw_id.strip()):
        vid = raw_id.strip()
    else:
        for url_key in ("url", "webpage_url"):
            candidate = raw.get(url_key)
            if isinstance(candidate, str) and candidate.strip():
                try:
                    vid = parse_video_id(candidate)
                    break
                except ValueError:
                    pass

    title = str(raw.get("title") or "").strip()
    lower_title = title.lower()
    availability = raw.get("availability")
    avail_lower = availability.lower() if isinstance(availability, str) else ""

    reason: str | None = None
    if "[private video]" in lower_title:
        reason = "Private video"
    elif "[deleted video]" in lower_title:
        reason = "Deleted video"
    elif "[unavailable video]" in lower_title:
        reason = "Unavailable video"
    elif avail_lower in {"private", "unavailable", "needs_auth", "subscriber_only", "premium_only"}:
        reason = str(availability)
    elif vid is None:
        reason = "Missing valid video_id"

    live_status = raw.get("live_status") if isinstance(raw.get("live_status"), str) else None
    is_live = bool(raw.get("is_live")) or (live_status in {"is_live", "is_upcoming"})
    return {
        "index": idx, "video_id": vid, "title": title,
        "url": f"https://youtu.be/{vid}" if vid else None,
        "is_unavailable": reason is not None, "unavailable_reason": reason,
        "is_live": is_live, "live_status": live_status,
    }


def _cmd_probe_video(ws: Path, args: argparse.Namespace) -> int:
    try:
        video_id = _validate_video_id(args.video_id)
    except ValueError as exc:
        _err(str(exc))
        return 2

    proc, metadata, cls = _run_ytdlp_json(
        ws, ["--dump-single-json", "--skip-download", "--no-playlist", "--", f"https://youtu.be/{video_id}"], no_retry=args.no_retry
    )
    if metadata is not None:
        meta_path = ws / "cache" / video_id / "metadata.json"
        atomic_write_json(meta_path, metadata)
        _emit({
            "status": "ok", "classification": "ok", "video_id": video_id,
            "metadata_path": _rel_posix(ws, meta_path), "title": metadata.get("title"),
            "channel": metadata.get("channel") or metadata.get("uploader"),
            "duration": metadata.get("duration"), "live_status": metadata.get("live_status"),
            "is_live": metadata.get("is_live"),
        })
        return 0

    _emit({"status": "error", "classification": cls, "video_id": video_id, "returncode": proc.returncode, "stderr": (proc.stderr or "").strip()})
    return 1


def _cmd_expand_playlist(ws: Path, args: argparse.Namespace) -> int:
    try:
        if args.list_id is not None:
            list_id = parse_playlist_id(args.list_id)
        else:
            parsed = parse_youtube_input(args.url, expand_watch_playlist=True)
            if parsed.get("kind") != "playlist" or not isinstance(parsed.get("list_id"), str):
                raise ValueError(f"URL is not a valid playlist URL: {args.url!r}")
            list_id = parsed["list_id"]
    except ValueError as exc:
        _err(str(exc))
        return 2

    playlist_url = f"https://www.youtube.com/playlist?list={list_id}"
    proc, raw_data, cls = _run_ytdlp_json(
        ws, ["--flat-playlist", "--yes-playlist", "--dump-single-json", "--skip-download", "--", playlist_url], no_retry=args.no_retry
    )
    if raw_data is not None:
        raw_entries = raw_data.get("entries")
        entries = [_normalize_playlist_entry(idx, item) for idx, item in enumerate(raw_entries if isinstance(raw_entries, list) else [], start=1)]
        manifest = {
            "list_id": list_id,
            "title": str(raw_data.get("title") or ""),
            "channel": str(raw_data.get("channel") or raw_data.get("uploader") or ""),
            "url": playlist_url,
            "entry_count": len(entries),
            "entries": entries,
        }
        manifest_path = ws / "cache" / "playlists" / list_id / "manifest.json"
        atomic_write_json(manifest_path, manifest)
        _emit({
            "status": "ok", "classification": "ok", "list_id": list_id,
            "manifest_path": _rel_posix(ws, manifest_path), "entry_count": len(entries),
            "unavailable_count": sum(1 for e in entries if e["is_unavailable"]),
        })
        return 0

    _emit({"status": "error", "classification": cls, "list_id": list_id, "returncode": proc.returncode, "stderr": (proc.stderr or "").strip()})
    return 1


def _cmd_fetch_transcript(ws: Path, args: argparse.Namespace) -> int:
    try:
        video_id = _validate_video_id(args.video_id)
    except ValueError as exc:
        _err(str(exc))
        return 2

    lang = (args.lang or "").strip()
    if not lang:
        _err("--lang must not be empty")
        return 2

    raw_note = ws / "cache" / video_id / "raw_note.md"
    raw_note.parent.mkdir(parents=True, exist_ok=True)
    script_path = ws / ".agents" / "skills" / "youtube-fetcher" / "scripts" / "fetch_transcript.py"
    cmd = [
        sys.executable, "-B", str(script_path), "--lang", lang,
        "--format", "markdown", "--timestamps", "--force", "-o", str(raw_note),
        "--", f"https://youtu.be/{video_id}",
    ]

    def attempt() -> tuple[subprocess.CompletedProcess[str], str]:
        proc = _run_subprocess(ws, cmd)
        return proc, classify_fetch_transcript(proc.returncode, proc.stdout, proc.stderr)

    proc, classification = run_with_backoff(attempt, lambda res: res[1] == "transient", sleep_fn=time.sleep, no_retry=args.no_retry)
    if classification == "ok":
        _emit({"status": "ok", "classification": "ok", "video_id": video_id, "lang": lang, "raw_note_path": _rel_posix(ws, raw_note)})
        return 0

    _emit({"status": "error", "classification": classification, "video_id": video_id, "lang": lang, "returncode": proc.returncode, "stderr": (proc.stderr or "").strip()})
    return 1


def _cmd_check_visual_deps(ws: Path, _args: argparse.Namespace) -> int:
    script_path = ws / ".agents" / "skills" / "youtube-fetcher" / "scripts" / "fetch_visuals.py"
    proc = _run_subprocess(ws, [sys.executable, "-B", str(script_path), "--check-deps"], timeout=60.0)
    available = proc.returncode == 0
    _emit({"available": available, "stdout": (proc.stdout or "").strip(), "stderr": (proc.stderr or "").strip()})
    return 0 if available else 1


def _cmd_fetch_visuals(ws: Path, args: argparse.Namespace) -> int:
    try:
        video_id = _validate_video_id(args.video_id)
        if args.pass_num < 1:
            raise ValueError(f"--pass must be >= 1, got {args.pass_num!r}")
        if args.step is not None and (not math.isfinite(args.step) or args.step <= 0):
            raise ValueError(f"--step must be finite and > 0, got {args.step!r}")
        if args.max_frames is not None and not (1 <= args.max_frames <= HARD_MAX_FRAMES):
            raise ValueError(f"--max-frames must be between 1 and {HARD_MAX_FRAMES}")
        unique_at: list[float] | None = None
        if args.at is not None:
            unique_at = _parse_at_timestamps(args.at)
            if len(unique_at) > HARD_MAX_FRAMES:
                raise ValueError(f"At most {HARD_MAX_FRAMES} unique --at timestamps allowed, got {len(unique_at)}")
            if args.max_frames is not None and len(unique_at) > args.max_frames:
                raise ValueError(f"{len(unique_at)} unique --at timestamps exceeds --max-frames={args.max_frames}")
        if args.window is not None and any(not w.strip() for w in args.window):
            raise ValueError("Empty --window value is not allowed")
    except ValueError as exc:
        _err(str(exc))
        return 2

    visuals_root = (ws / "cache" / video_id / "visuals").resolve()
    pass_dir = ws / "cache" / video_id / "visuals" / f"pass_{args.pass_num:02d}"
    if pass_dir.is_symlink() or (pass_dir / "manifest.json").is_symlink():
        _err(f"Refusing to operate on symlink pass directory: {pass_dir}")
        return 1
    if (pass_dir / "manifest.json").exists() and not args.force:
        _emit({"status": "duplicate_skipped", "classification": "duplicate_skipped", "video_id": video_id, "pass": args.pass_num, "pass_dir": _rel_posix(ws, pass_dir), "blocker": None})
        return 3

    if args.force and pass_dir.exists():
        if not pass_dir.resolve().is_relative_to(visuals_root):
            _err(f"Pass directory escapes visuals root: {pass_dir}")
            return 2
        shutil.rmtree(pass_dir)

    effective_max_frames = args.max_frames
    if unique_at is not None and effective_max_frames is None and 13 <= len(unique_at) <= HARD_MAX_FRAMES:
        effective_max_frames = len(unique_at)

    script_path = ws / ".agents" / "skills" / "youtube-fetcher" / "scripts" / "fetch_visuals.py"
    cmd = [sys.executable, "-B", str(script_path)]
    if unique_at is not None:
        cmd.extend(["--at", ",".join(str(t) for t in unique_at)])
    elif args.window is not None:
        for win in args.window:
            cmd.extend(["--window", win.strip()])
    elif args.overview:
        cmd.append("--overview")
    if args.step is not None:
        cmd.extend(["--step", str(args.step)])
    if effective_max_frames is not None:
        cmd.extend(["--max-frames", str(effective_max_frames)])
    cmd.extend(["--output", str(pass_dir)])
    if args.force:
        cmd.append("--force")
    cmd.extend(["--", f"https://youtu.be/{video_id}"])

    def attempt() -> tuple[subprocess.CompletedProcess[str], str, bool, dict[str, object] | None]:
        proc = _run_subprocess(ws, cmd, timeout=300.0)
        cls, retryable, blocker = classify_fetch_visuals(proc.returncode, proc.stdout, proc.stderr)
        return proc, cls, retryable, blocker

    proc, classification, _, blocker = run_with_backoff(attempt, lambda res: res[2], sleep_fn=time.sleep, no_retry=args.no_retry)
    manifest = _parse_json_stdout(proc.stdout)
    upstream_status = manifest.get("status") if isinstance(manifest, dict) else None

    if proc.returncode == 0:
        _emit({"status": upstream_status or "visual_evidence_available", "classification": "ok", "video_id": video_id, "pass": args.pass_num, "pass_dir": _rel_posix(ws, pass_dir), "blocker": blocker, "manifest": manifest})
        return 0
    if proc.returncode == 3:
        _emit({"status": "duplicate_skipped", "classification": "duplicate_skipped", "video_id": video_id, "pass": args.pass_num, "pass_dir": _rel_posix(ws, pass_dir), "blocker": blocker})
        return 3

    _emit({"status": upstream_status or "error", "classification": classification, "video_id": video_id, "pass": args.pass_num, "blocker": blocker, "returncode": proc.returncode, "stderr": (proc.stderr or "").strip()})
    return proc.returncode if proc.returncode in (2, 4) else 1


def _cmd_sleep(_ws: Path, args: argparse.Namespace) -> int:
    try:
        seconds = float(args.seconds)
    except ValueError:
        _err(f"Invalid --seconds value: {args.seconds!r}")
        return 2
    if not math.isfinite(seconds) or not (1.0 <= seconds <= 60.0):
        _err(f"--seconds must satisfy 1 <= seconds <= 60, got {args.seconds!r}")
        return 2
    time.sleep(seconds)
    _emit({"status": "ok", "slept_seconds": seconds})
    return 0


def _atomic_copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dst.parent / f".{dst.name}.{uuid4().hex}.tmp"
    try:
        with open(src, "rb") as src_h, open(tmp_path, "wb") as dst_h:
            shutil.copyfileobj(src_h, dst_h)
            dst_h.flush()
            os.fsync(dst_h.fileno())
        os.replace(tmp_path, dst)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def _cmd_stage_frame(ws: Path, args: argparse.Namespace) -> int:
    try:
        video_id = _validate_video_id(args.video_id)
    except ValueError as exc:
        _err(str(exc))
        return 2

    name = args.name
    if not name or name in {".", ".."} or "/" in name or "\\" in name or ".." in name or ":" in name or "\x00" in name or Path(name).name != name:
        _err(f"Invalid flat --name filename: {name!r}")
        return 2

    visuals_root = (ws / "cache" / video_id / "visuals").resolve()
    raw_src = Path(args.src)
    src_resolved = (raw_src if raw_src.is_absolute() else (ws / raw_src)).resolve(strict=False)
    if not src_resolved.is_relative_to(visuals_root) or src_resolved == visuals_root:
        _err(f"--src must resolve strictly inside {visuals_root}: {args.src!r}")
        return 2
    if not src_resolved.is_file():
        _err(f"Source frame file does not exist: {src_resolved}")
        return 1

    dest_path = ws / "cache" / video_id / "staged_assets" / video_id / name
    _atomic_copy_file(src_resolved, dest_path)
    _emit({"status": "ok", "video_id": video_id, "src": _rel_posix(ws, src_resolved), "staged_path": _rel_posix(ws, dest_path)})
    return 0


def _cmd_clear_staged_assets(ws: Path, args: argparse.Namespace) -> int:
    try:
        video_id = _validate_video_id(args.video_id)
    except ValueError as exc:
        _err(str(exc))
        return 2

    video_root = (ws / "cache" / video_id).resolve()
    staged_dir = ws / "cache" / video_id / "staged_assets" / video_id
    if staged_dir.is_symlink():
        _err(f"Refusing to clear symlink directory: {staged_dir}")
        return 2
    removed = 0
    if staged_dir.is_dir():
        if not staged_dir.resolve().is_relative_to(video_root):
            _err(f"Staged directory escapes video cache: {staged_dir}")
            return 2
        for entry in list(staged_dir.iterdir()):
            shutil.rmtree(entry) if (entry.is_dir() and not entry.is_symlink()) else entry.unlink()
            removed += 1
    _emit({"status": "ok", "video_id": video_id, "removed_count": removed})
    return 0


def _cmd_clean_video(ws: Path, args: argparse.Namespace) -> int:
    try:
        video_id = _validate_video_id(args.video_id)
    except ValueError as exc:
        _err(str(exc))
        return 2

    task_id = args.task_id.strip() if isinstance(args.task_id, str) else None
    if args.task_id is not None:
        if not task_id or not _TASK_ID_RE.fullmatch(task_id):
            _err(f"Invalid --task-id (expected TASK-YYYY-MM-DD-NNN): {args.task_id!r}")
            return 2

    cache_root = (ws / "cache").resolve()
    vdir = ws / "cache" / video_id
    if vdir.is_symlink() or vdir.resolve().parent != cache_root:
        _err(f"Refusing unsafe video cache directory: {vdir}")
        return 2

    task_data: dict[str, Any] | None = None
    task_md_path: Path | None = None
    if task_id:
        tasks_dir = (ws / "cache" / "tasks").resolve()
        task_json_path = ws / "cache" / "tasks" / f"{task_id}.json"
        if task_json_path.is_symlink() or task_json_path.resolve().parent != tasks_dir:
            _err(f"Unsafe task JSON path outside cache/tasks/: {task_json_path}")
            return 2
        task_data = _read_json_dict(task_json_path)
        if task_data is not None and "md_filename" in task_data and task_data["md_filename"] is not None:
            md_filename = task_data["md_filename"]
            if (
                not isinstance(md_filename, str)
                or not md_filename
                or md_filename in {".", ".."}
                or "/" in md_filename
                or "\\" in md_filename
                or Path(md_filename).drive != ""
                or Path(md_filename).parts != (md_filename,)
            ):
                _err(f"Unsafe task md_filename (expected flat basename): {md_filename!r}")
                return 2
            candidate_md = ws / "cache" / "tasks" / md_filename
            if candidate_md.is_symlink() or candidate_md.resolve().parent != tasks_dir:
                _err(f"Unsafe task md_filename path outside cache/tasks/: {md_filename!r}")
                return 2
            task_md_path = candidate_md

    removed: list[str] = []
    if vdir.is_dir():
        for dname in _CLEAN_STALE_DIRS:
            target = vdir / dname
            if target.is_symlink() or (target.exists() and not target.is_dir()):
                target.unlink()
                removed.append(dname)
            elif target.is_dir():
                shutil.rmtree(target)
                removed.append(dname)

        stale_files = [vdir / fn for fn in _CLEAN_STALE_FILES]
        if args.mode == "retranscribe":
            stale_files.extend([vdir / "transcript_asr.json", *sorted(vdir.glob("audio.*"))])
        for target in stale_files:
            if target.exists() or target.is_symlink():
                target.unlink()
                removed.append(target.name)

    state = _default_video_state(
        video_id, task_id=task_id, cleaned_for_task=task_id, stage="init",
        refresh=(args.mode == "refresh"), force_asr=(args.mode == "retranscribe"),
    )
    state_path = vdir / "state.json"
    atomic_write_json(state_path, state)

    if task_data is not None and task_md_path is not None:
        atomic_write_text(task_md_path, render_task_md(ws, task_data))

    _emit({"status": "ok", "video_id": video_id, "mode": args.mode, "task_id": task_id, "cleaned_for_task": task_id, "removed": removed, "state_path": _rel_posix(ws, state_path)})
    return 0


def _run_validator_and_record(
    ws: Path, target_type: str, target_id: str, round_num: int,
    draft_path: Path, reviews_dir: Path, result: dict[str, object], task_id: str | None,
) -> tuple[int, dict[str, object]]:
    id_key = "video_id" if target_type == "video" else "list_id"
    state_path = reviews_dir.parent / "state.json"
    review_round = 0
    if state_path.exists() or state_path.is_symlink():
        if state_path.is_symlink() or not state_path.is_file():
            return 2, {"status": "error", id_key: target_id, "round": round_num, "error": f"Corrupt state.json at {state_path}"}
        try:
            state_data = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            return 2, {"status": "error", id_key: target_id, "round": round_num, "error": f"Corrupt state.json at {state_path}"}
        if not isinstance(state_data, dict):
            return 2, {"status": "error", id_key: target_id, "round": round_num, "error": f"Corrupt state.json at {state_path}"}
        raw_round = state_data.get("review_round", 0)
        if raw_round is None:
            review_round = 0
        elif isinstance(raw_round, bool) or not isinstance(raw_round, int) or raw_round < 0:
            return 2, {
                "status": "error",
                id_key: target_id,
                "round": round_num,
                "error": f"Invalid review_round={raw_round!r} in {state_path}",
            }
        else:
            review_round = raw_round

    expected_round = int(review_round) + 1
    if round_num != expected_round:
        return 2, {
            "status": "error",
            id_key: target_id,
            "round": round_num,
            "expected_round": expected_round,
            "error": f"Validation round {round_num} != expected active round {expected_round} (review_round={review_round})",
        }

    draft_sha = sha256_file(draft_path) if draft_path.is_file() else None
    val_path = reviews_dir / f"validator_round_{round_num:02d}.json"
    atomic_write_json(val_path, {
        "round": round_num, "draft_sha256": draft_sha, "ok": bool(result["ok"]),
        "errors": result["errors"], "warnings": result["warnings"], "metrics": result["metrics"],
        "timestamp": _now_iso(),
    })

    payload: dict[str, object] = {
        "status": "ok" if result["ok"] else "failed", id_key: target_id,
        "round": round_num, "draft_sha256": draft_sha, "validator_path": _rel_posix(ws, val_path), **result,
    }
    if not result["ok"]:
        return 1, payload
    try:
        mark_validated(ws, target_type, target_id, round_num, task_id=task_id)
    except ValueError as exc:
        payload["status"] = "error"
        payload["error"] = str(exc)
        return 2, payload
    return 0, payload


def _cmd_validate_video(ws: Path, args: argparse.Namespace) -> int:
    try:
        video_id, transcript_chars, duration_seconds = _validate_video_metrics(args)
        if args.round_num < 1:
            raise ValueError(f"--round must be >= 1, got {args.round_num!r}")
    except ValueError as exc:
        _err(str(exc))
        return 2

    vdir = ws / "cache" / video_id
    draft_path = vdir / "digest.draft.md"
    result = validate_digest(
        draft_path, assets_root=vdir / "staged_assets",
        duration_seconds=duration_seconds, transcript_chars=transcript_chars, check_assets=True,
    )
    rc, payload = _run_validator_and_record(ws, "video", video_id, args.round_num, draft_path, vdir / "reviews", result, args.task_id)
    _emit(payload)
    return rc


def _cmd_validate_playlist(ws: Path, args: argparse.Namespace) -> int:
    try:
        list_id = parse_playlist_id(args.list_id)
        if args.round_num < 1:
            raise ValueError(f"--round must be >= 1, got {args.round_num!r}")
    except ValueError as exc:
        _err(str(exc))
        return 2

    pl_dir = ws / "cache" / "playlists" / list_id
    draft_path = pl_dir / "playlist_digest.draft.md"
    result = validate_playlist(draft_path, playlist_state_path=pl_dir / "state.json", notes_dir=ws / "notes")
    rc, payload = _run_validator_and_record(ws, "playlist", list_id, args.round_num, draft_path, pl_dir / "reviews", result, args.task_id)
    _emit(payload)
    return rc


def _read_note_meta(path: Path | None) -> tuple[str | None, str | None]:
    if path is None or not path.is_file():
        return None, None
    try:
        meta, _ = split_frontmatter(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError):
        return None, None
    status = meta.get("status") if isinstance(meta.get("status"), str) else None
    verdict = meta.get("verdict") if isinstance(meta.get("verdict"), str) else None
    return status, verdict


def _prepare_and_swap_assets(ws: Path, video_id: str) -> tuple[Path | None, Path | None, int]:
    staged_dir = ws / "cache" / video_id / "staged_assets" / video_id
    staged_files = [p for p in sorted(staged_dir.iterdir()) if p.is_file() and not p.is_symlink()] if staged_dir.is_dir() else []
    assets_root = ws / "notes" / "assets"
    live_dir = assets_root / video_id
    swap_id = uuid4().hex
    backup_dir = assets_root / f".{video_id}.backup.{swap_id}"

    if not staged_files:
        if live_dir.exists():
            os.replace(live_dir, backup_dir)
            return live_dir, backup_dir, 0
        return live_dir, None, 0

    assets_root.mkdir(parents=True, exist_ok=True)
    staging_dir = assets_root / f".{video_id}.staging.{swap_id}"
    staging_dir.mkdir(parents=True, exist_ok=False)
    try:
        for src_file in staged_files:
            _atomic_copy_file(src_file, staging_dir / src_file.name)
    except BaseException:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    moved_backup: Path | None = None
    if live_dir.exists():
        os.replace(live_dir, backup_dir)
        moved_backup = backup_dir

    try:
        os.replace(staging_dir, live_dir)
    except BaseException:
        if moved_backup is not None and moved_backup.exists() and not live_dir.exists():
            try:
                os.replace(moved_backup, live_dir)
            except OSError:
                pass
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    return live_dir, moved_backup, len(staged_files)


def _rollback_asset_swap(live_dir: Path | None, backup_dir: Path | None) -> None:
    if live_dir is not None and live_dir.exists():
        shutil.rmtree(live_dir, ignore_errors=True)
    if backup_dir is not None and backup_dir.exists() and live_dir is not None and not live_dir.exists():
        try:
            os.replace(backup_dir, live_dir)
        except OSError:
            pass


def _run_publish_gate(
    ws: Path, target_type: str, target_id: str, draft_path: Path, validate_fn: Callable[[], dict[str, object]],
) -> tuple[str, dict[str, object]] | None:
    if not draft_path.is_file():
        _emit({"status": "gate_failed", "stage": "draft", "reasons": [f"Missing draft {draft_path}"]})
        return None
    val_res = validate_fn()
    if not val_res["ok"]:
        _emit({"status": "gate_failed", "stage": "validation", "reasons": [str(e.get("message", "")) for e in val_res["errors"]], "validation": val_res})
        return None
    gate_ok, gate_reasons, _ = verify_publish_gate(ws, target_type, target_id, draft_path)
    if not gate_ok:
        _emit({"status": "gate_failed", "stage": "publish_gate", "reasons": gate_reasons})
        return None
    draft_text = draft_path.read_text(encoding="utf-8")
    draft_meta, _ = split_frontmatter(draft_text)
    return draft_text, draft_meta


def _commit_publish_state(
    ws: Path, target_type: str, target_id: str, state_path: Path, *,
    outcome: str, note_rel: str, verdict: str | None, digest_status: str | None,
    task_id: str | None, list_id: str | None = None,
) -> None:
    state_data = _read_json_dict(state_path) or {}
    if task_id:
        state_data["task_id"] = task_id
    state_data["stage"] = outcome
    state_data["published_path"] = note_rel
    state_data["review_slice_size"] = None
    state_data["updated_at"] = _now_iso()
    if target_type == "video":
        state_data["verdict"] = verdict
        state_data["digest_status"] = digest_status
        if outcome == "published":
            state_data["error"] = None
    atomic_write_json(state_path, state_data)

    if task_id or list_id or state_data.get("task_id"):
        sync_parent_after_publish(
            ws, target_type, target_id, outcome, note_rel,
            verdict if target_type == "video" else None, digest_status,
            task_id=task_id, list_id=list_id,
        )


def _preserve_existing_note(
    ws: Path, target_type: str, target_id: str, *,
    draft_path: Path, draft_text: str, existing_note: Path,
    existing_status: str, existing_verdict: str | None, draft_verdict: str | None,
    base_dir: Path, inc_filename: str, state_path: Path,
    task_id: str | None, list_id: str | None = None,
) -> int:
    preserved_rel = _rel_posix(ws, existing_note)
    atomic_write_text(base_dir / inc_filename, draft_text)
    id_key = "video_id" if target_type == "video" else "list_id"
    err_payload: dict[str, object] = {
        id_key: target_id, "outcome": "preserved_existing",
        "preserved_note": preserved_rel, "preserved_status": existing_status, "timestamp": _now_iso(),
    }
    if target_type == "video":
        err_payload["preserved_verdict"] = existing_verdict
        err_payload["draft_verdict"] = draft_verdict
    atomic_write_json(base_dir / "error.json", err_payload)
    draft_path.unlink()
    _commit_publish_state(
        ws, target_type, target_id, state_path, outcome="preserved_existing",
        note_rel=preserved_rel, verdict=existing_verdict, digest_status=existing_status,
        task_id=task_id, list_id=list_id,
    )
    out: dict[str, object] = {
        "status": "ok", "outcome": "preserved_existing", id_key: target_id,
        "published_path": preserved_rel, "digest_status": existing_status,
    }
    if target_type == "video":
        out["verdict"] = existing_verdict
    _emit(out)
    return 0


def _cmd_publish_video(ws: Path, args: argparse.Namespace) -> int:
    try:
        video_id, transcript_chars, duration_seconds = _validate_video_metrics(args)
        pub_date = _validate_date(args.date)
        list_id = parse_playlist_id(args.list_id) if args.list_id else None
    except ValueError as exc:
        _err(str(exc))
        return 2

    vdir = ws / "cache" / video_id
    draft_path = vdir / "digest.draft.md"
    gated = _run_publish_gate(
        ws, "video", video_id, draft_path,
        lambda: validate_digest(
            draft_path, assets_root=vdir / "staged_assets",
            duration_seconds=duration_seconds, transcript_chars=transcript_chars, check_assets=True,
        ),
    )
    if gated is None:
        return 1
    draft_text, draft_meta = gated
    draft_status = draft_meta.get("status") if isinstance(draft_meta.get("status"), str) else None
    draft_verdict = draft_meta.get("verdict") if isinstance(draft_meta.get("verdict"), str) else None

    notes_dir = ws / "notes"
    existing_note = find_video_note(notes_dir, video_id)
    existing_status, existing_verdict = _read_note_meta(existing_note)
    state_path = vdir / "state.json"

    if draft_status == "incomplete" and existing_note is not None and existing_status in {"complete", "partial"}:
        return _preserve_existing_note(
            ws, "video", video_id, draft_path=draft_path, draft_text=draft_text,
            existing_note=existing_note, existing_status=existing_status,
            existing_verdict=existing_verdict, draft_verdict=draft_verdict,
            base_dir=vdir, inc_filename="digest.incomplete.md", state_path=state_path,
            task_id=args.task_id, list_id=list_id,
        )

    slug = slugify_title(args.slug) if args.slug else "untitled"
    target_note = existing_note if existing_note is not None else (notes_dir / f"{pub_date}_{slug}_{video_id}.md")

    try:
        live_dir, backup_dir, assets_synced = _prepare_and_swap_assets(ws, video_id)
    except OSError as exc:
        _emit({"status": "error", "stage": "asset_swap", "error": str(exc)})
        return 1

    try:
        atomic_write_text(target_note, draft_text)
    except BaseException as exc:
        _rollback_asset_swap(live_dir, backup_dir)
        _emit({"status": "error", "stage": "note_write", "error": str(exc)})
        return 1

    if backup_dir is not None and backup_dir.exists():
        shutil.rmtree(backup_dir, ignore_errors=True)
    draft_path.unlink()

    note_rel = _rel_posix(ws, target_note)
    _commit_publish_state(
        ws, "video", video_id, state_path, outcome="published", note_rel=note_rel,
        verdict=draft_verdict, digest_status=draft_status, task_id=args.task_id, list_id=list_id,
    )
    _emit({
        "status": "ok", "outcome": "published", "video_id": video_id,
        "published_path": note_rel, "verdict": draft_verdict,
        "digest_status": draft_status, "assets_synced": assets_synced,
    })
    return 0


def _cmd_publish_playlist(ws: Path, args: argparse.Namespace) -> int:
    try:
        list_id = parse_playlist_id(args.list_id)
        pub_date = _validate_date(args.date)
    except ValueError as exc:
        _err(str(exc))
        return 2

    pl_dir = ws / "cache" / "playlists" / list_id
    pl_state_path = pl_dir / "state.json"
    draft_path = pl_dir / "playlist_digest.draft.md"
    notes_dir = ws / "notes"
    gated = _run_publish_gate(
        ws, "playlist", list_id, draft_path,
        lambda: validate_playlist(draft_path, playlist_state_path=pl_state_path, notes_dir=notes_dir),
    )
    if gated is None:
        return 1
    draft_text, draft_meta = gated
    draft_status = draft_meta.get("status") if isinstance(draft_meta.get("status"), str) else None

    existing_note = find_playlist_note(notes_dir, list_id)
    existing_status, _ = _read_note_meta(existing_note)

    if draft_status == "incomplete" and existing_note is not None and existing_status in {"complete", "partial"}:
        return _preserve_existing_note(
            ws, "playlist", list_id, draft_path=draft_path, draft_text=draft_text,
            existing_note=existing_note, existing_status=existing_status,
            existing_verdict=None, draft_verdict=None,
            base_dir=pl_dir, inc_filename="playlist_digest.incomplete.md",
            state_path=pl_state_path, task_id=args.task_id,
        )

    slug = slugify_title(args.slug) if args.slug else "untitled"
    target_note = existing_note if existing_note is not None else (notes_dir / f"{pub_date}_playlist_{slug}_{list_id}.md")
    atomic_write_text(target_note, draft_text)
    draft_path.unlink()

    note_rel = _rel_posix(ws, target_note)
    _commit_publish_state(
        ws, "playlist", list_id, pl_state_path, outcome="published",
        note_rel=note_rel, verdict=None, digest_status=draft_status, task_id=args.task_id,
    )
    _emit({"status": "ok", "outcome": "published", "list_id": list_id, "published_path": note_rel, "digest_status": draft_status})
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deterministic isolated runner, cleaner, validator, and gated publisher.")
    parser.add_argument("--workspace-root", type=Path, default=None, help="Override workspace root directory.")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_probe = sub.add_parser("probe-video", help="Probe YouTube video metadata atomically.")
    p_probe.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    p_probe.add_argument("--no-retry", action="store_true", help="Disable transient retries.")

    p_expand = sub.add_parser("expand-playlist", help="Expand playlist entries into manifest.json.")
    grp_expand = p_expand.add_mutually_exclusive_group(required=True)
    grp_expand.add_argument("--list-id", default=None, help="YouTube playlist ID.")
    grp_expand.add_argument("--url", default=None, help="YouTube playlist URL.")
    p_expand.add_argument("--no-retry", action="store_true", help="Disable transient retries.")

    p_tr = sub.add_parser("fetch-transcript", help="Fetch YouTube captions into raw_note.md.")
    p_tr.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    p_tr.add_argument("--lang", default="vi,en", help="Comma-separated language codes or 'auto'.")
    p_tr.add_argument("--no-retry", action="store_true", help="Disable transient retries.")

    sub.add_parser("check-visual-deps", help="Check visual extraction dependencies.")

    p_vis = sub.add_parser("fetch-visuals", help="Capture verified frames into pass_<NN>/.")
    p_vis.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    p_vis.add_argument("--pass", dest="pass_num", type=int, required=True, help="1-based pass number.")
    grp_vis = p_vis.add_mutually_exclusive_group(required=True)
    grp_vis.add_argument("--at", action="append", default=None, help="Timestamp list (repeatable/CSV).")
    grp_vis.add_argument("--window", action="append", default=None, help="Window START-END (repeatable/CSV).")
    grp_vis.add_argument("--overview", action="store_true", help="Coarse overview frame capture.")
    p_vis.add_argument("--step", type=float, default=None, help="Sampling step seconds for --window.")
    p_vis.add_argument("--max-frames", type=int, default=None, help="Maximum frames (1..60).")
    p_vis.add_argument("--force", action="store_true", help="Replace existing pass_<NN>/ directory.")
    p_vis.add_argument("--no-retry", action="store_true", help="Disable transient retries.")

    p_sleep = sub.add_parser("sleep", help="Bounded pause (1..60s) between verifier dispatch retries.")
    p_sleep.add_argument("--seconds", required=True, help="Pause duration in seconds (1..60).")

    p_stage = sub.add_parser("stage-frame", help="Copy a verified frame atomically into staged_assets/.")
    p_stage.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    p_stage.add_argument("--src", required=True, help="Source image inside cache/<id>/visuals/.")
    p_stage.add_argument("--name", required=True, help="Flat destination filename.")

    p_clr = sub.add_parser("clear-staged-assets", help="Empty cache/<id>/staged_assets/<id>/.")
    p_clr.add_argument("--video-id", required=True, help="11-character YouTube video ID.")

    p_clean = sub.add_parser("clean-video", help="Clean stale video cache artifacts and reset state.json.")
    p_clean.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    p_clean.add_argument("--mode", choices=("refresh", "retranscribe"), required=True, help="Cleanup mode.")
    p_clean.add_argument("--task-id", default=None, help="Task ID recorded in cleaned_for_task.")

    p_val_v = sub.add_parser("validate-video", help="Validate digest.draft.md and update state.json.")
    p_val_v.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    p_val_v.add_argument("--round", dest="round_num", type=int, required=True, help="Active review round >= 1.")
    p_val_v.add_argument("--transcript-chars", type=int, required=True, help="Transcript character count.")
    p_val_v.add_argument("--duration-seconds", type=float, default=None, help="Video duration in seconds.")
    p_val_v.add_argument("--task-id", default=None, help="Optional task ID for ADR dossier sync.")

    p_val_p = sub.add_parser("validate-playlist", help="Validate playlist_digest.draft.md and update state.json.")
    p_val_p.add_argument("--list-id", required=True, help="YouTube playlist ID.")
    p_val_p.add_argument("--round", dest="round_num", type=int, required=True, help="Active review round >= 1.")
    p_val_p.add_argument("--task-id", default=None, help="Optional task ID for ADR dossier sync.")

    p_pub_v = sub.add_parser("publish-video", help="Run hard publish gate and atomically publish video note.")
    p_pub_v.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    p_pub_v.add_argument("--transcript-chars", type=int, required=True, help="Transcript character count.")
    p_pub_v.add_argument("--duration-seconds", type=float, default=None, help="Video duration in seconds.")
    p_pub_v.add_argument("--date", default=None, help="Note filename date (YYYY-MM-DD, default today).")
    p_pub_v.add_argument("--slug", default=None, help="Note filename slug (default 'untitled').")
    p_pub_v.add_argument("--task-id", default=None, help="Optional task ID for parent sync.")
    p_pub_v.add_argument("--list-id", default=None, help="Optional playlist ID for parent sync.")

    p_pub_p = sub.add_parser("publish-playlist", help="Run hard publish gate and atomically publish playlist note.")
    p_pub_p.add_argument("--list-id", required=True, help="YouTube playlist ID.")
    p_pub_p.add_argument("--date", default=None, help="Note filename date (YYYY-MM-DD, default today).")
    p_pub_p.add_argument("--slug", default=None, help="Note filename slug (default 'untitled').")
    p_pub_p.add_argument("--task-id", default=None, help="Optional task ID for parent sync.")

    return parser


_DISPATCH: dict[str, Callable[[Path, argparse.Namespace], int]] = {
    "probe-video": _cmd_probe_video,
    "expand-playlist": _cmd_expand_playlist,
    "fetch-transcript": _cmd_fetch_transcript,
    "check-visual-deps": _cmd_check_visual_deps,
    "fetch-visuals": _cmd_fetch_visuals,
    "sleep": _cmd_sleep,
    "stage-frame": _cmd_stage_frame,
    "clear-staged-assets": _cmd_clear_staged_assets,
    "clean-video": _cmd_clean_video,
    "validate-video": _cmd_validate_video,
    "validate-playlist": _cmd_validate_playlist,
    "publish-video": _cmd_publish_video,
    "publish-playlist": _cmd_publish_playlist,
}


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for isolated youtube-watch workspace operations."""
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    ws = Path(args.workspace_root).resolve() if args.workspace_root is not None else find_workspace_root(Path(__file__))
    ensure_workspace_tmpdir(ws)
    return _DISPATCH[args.subcommand](ws, args)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
