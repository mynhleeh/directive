"""Shared utilities for youtube-watch pipeline scripts."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import tempfile
import unicodedata
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import yaml

OUTPUT_DIR_NAME: str = "output"
ISO_DATETIME_RE: re.Pattern[str] = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$"
)
_GENERATED_AT_LINE_RE: re.Pattern[str] = re.compile(r"^generated_at\s*:")
_WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
)
YOUTUBE_ID_RE: re.Pattern[str] = re.compile(r"^[A-Za-z0-9_-]{11}$")
PLAYLIST_ID_RE: re.Pattern[str] = re.compile(r"^[A-Za-z0-9_-]{10,}$")
RESERVED_CACHE_DIRS: frozenset[str] = frozenset(
    {
        "hf",
        "tasks",
        "playlists",
        "tmp",
        "uv",
        "uv-python",
        "xdg",
        "deno",
        "yt-dlp",
        "pytest",
    }
)
_RESERVED_PLAYLIST_IDS: frozenset[str] = frozenset({"LL", "WL", "LM", "HL"})

_ALLOWED_YOUTUBE_HOSTS: frozenset[str] = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "www.youtube-nocookie.com",
    }
)
_PATH_PREFIXES: frozenset[str] = frozenset({"shorts", "embed", "live", "v"})


def parse_video_id(raw: str) -> str:
    """Extract and validate an 11-character YouTube video ID from an ID or URL."""
    if not isinstance(raw, str):
        raise ValueError(f"Invalid YouTube video ID or URL: {raw!r}")

    candidate = raw.strip()
    if not candidate:
        raise ValueError("Empty YouTube video ID or URL")

    if YOUTUBE_ID_RE.fullmatch(candidate):
        return candidate

    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported URL scheme in {raw!r}")

    host = (parsed.hostname or "").lower()
    if host not in _ALLOWED_YOUTUBE_HOSTS:
        raise ValueError(f"Host {host!r} is not an allowlisted YouTube domain")

    video_id: str | None = None
    path_parts = [part for part in parsed.path.split("/") if part]

    if host == "youtu.be":
        if path_parts:
            video_id = path_parts[0]
    elif path_parts and path_parts[0] == "watch":
        values = parse_qs(parsed.query).get("v")
        if values:
            video_id = values[0]
    elif len(path_parts) >= 2 and path_parts[0] in _PATH_PREFIXES:
        video_id = path_parts[1]
    elif not path_parts:
        values = parse_qs(parsed.query).get("v")
        if values:
            video_id = values[0]

    if not video_id or not YOUTUBE_ID_RE.fullmatch(video_id):
        raise ValueError(f"Could not extract valid YouTube video ID from {raw!r}")

    return video_id


def parse_playlist_id(raw: str) -> str:
    """Validate a YouTube playlist ID, rejecting empty, Mix/Radio (RD*), and personal IDs."""
    if not isinstance(raw, str):
        raise ValueError(f"Invalid YouTube playlist ID: {raw!r}")

    token = raw.strip()
    if not token:
        raise ValueError("Empty YouTube playlist ID")
    if token in _RESERVED_PLAYLIST_IDS:
        raise ValueError(f"Reserved personal YouTube playlist ID is not supported: {token!r}")
    if token.startswith("RD"):
        raise ValueError(f"Mix/Radio YouTube playlist ID starting with 'RD' is not supported: {token!r}")
    if not PLAYLIST_ID_RE.fullmatch(token):
        raise ValueError(f"Invalid YouTube playlist ID: {raw!r}")
    return token


def parse_youtube_input(raw: str, expand_watch_playlist: bool = False) -> dict[str, object]:
    """Parse a bare YouTube video ID or URL into normalized video or playlist metadata."""
    if not isinstance(raw, str):
        raise ValueError(f"Invalid YouTube input: {raw!r}")

    candidate = raw.strip()
    if not candidate:
        raise ValueError("Empty YouTube input")

    if YOUTUBE_ID_RE.fullmatch(candidate):
        return {
            "kind": "video",
            "video_id": candidate,
            "list_id": None,
            "url": f"https://youtu.be/{candidate}",
        }

    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported URL scheme in {raw!r}")

    host = (parsed.hostname or "").lower()
    if host not in _ALLOWED_YOUTUBE_HOSTS:
        raise ValueError(f"Host {host!r} is not an allowlisted YouTube domain")

    path_parts = [part for part in parsed.path.split("/") if part]
    query = parse_qs(parsed.query)

    if host != "youtu.be" and path_parts == ["playlist"]:
        list_values = query.get("list")
        raw_list_id = list_values[0].strip() if list_values else ""
        if not raw_list_id:
            raise ValueError(f"Could not extract playlist ID from {raw!r}")
        list_id = parse_playlist_id(raw_list_id)
        return {
            "kind": "playlist",
            "list_id": list_id,
            "url": f"https://www.youtube.com/playlist?list={list_id}",
        }

    video_id = parse_video_id(candidate)
    is_watch_route = host != "youtu.be" and (
        (bool(path_parts) and path_parts[0] == "watch") or not path_parts
    )
    raw_list_id: str | None = None
    if is_watch_route:
        list_values = query.get("list")
        if list_values and list_values[0].strip():
            raw_list_id = list_values[0].strip()

    if raw_list_id is not None and expand_watch_playlist:
        list_id = parse_playlist_id(raw_list_id)
        return {
            "kind": "playlist",
            "list_id": list_id,
            "url": f"https://www.youtube.com/playlist?list={list_id}",
        }

    return {
        "kind": "video",
        "video_id": video_id,
        "list_id": raw_list_id,
        "url": f"https://youtu.be/{video_id}",
    }


def slugify_title(title: str | None, max_len: int = 60, sep: str = "-") -> str:
    """Convert an arbitrary title (including Vietnamese) into a safe ASCII slug."""
    if not sep:
        raise ValueError("sep must be non-empty")
    if not title:
        return "untitled"

    text = title.replace("đ", "d").replace("Đ", "D")
    normalized = (
        unicodedata.normalize("NFKD", text)
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )
    slug = re.sub(r"[^a-z0-9]+", sep, normalized).strip(sep)
    if max_len > 0:
        slug = slug[:max_len].rstrip(sep)
    else:
        slug = ""

    slug = slug or "untitled"
    if slug in _WINDOWS_RESERVED_NAMES:
        return f"{slug}{sep}1"
    return slug


def slugify_content_title(title: str | None, max_len: int = 60) -> str:
    """Convert a video or playlist title into a snake_case output bundle slug."""
    return slugify_title(title, max_len=max_len, sep="_")


def parse_iso_datetime(raw: str) -> dt.datetime:
    """Parse an ISO-8601 datetime with second precision and explicit UTC offset or Z."""
    if not isinstance(raw, str) or not ISO_DATETIME_RE.fullmatch(raw):
        raise ValueError(
            f"Invalid ISO-8601 datetime (expected YYYY-MM-DDTHH:MM:SS±HH:MM or Z): {raw!r}"
        )
    try:
        parsed = dt.datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid ISO-8601 datetime {raw!r}: {exc}") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"ISO-8601 datetime must include a timezone offset: {raw!r}")
    return parsed


def format_hms(seconds: float | int) -> str:
    """Format a non-negative duration in seconds as HH:MM:SS."""
    if seconds < 0:
        raise ValueError(f"Duration must be non-negative, got {seconds!r}")
    total_seconds = int(seconds)
    hours, rem = divmod(total_seconds, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def split_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Parse leading YAML frontmatter and return (metadata, body)."""
    normalized = text.replace("\r\n", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0] != "---":
        raise ValueError("Missing opening YAML frontmatter delimiter '---' on line 1")

    closing_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            closing_idx = idx
            break

    if closing_idx is None:
        raise ValueError("Missing closing YAML frontmatter delimiter '---'")

    yaml_text = "\n".join(lines[1:closing_idx])
    meta = yaml.safe_load(yaml_text)
    if not isinstance(meta, dict):
        raise ValueError("YAML frontmatter must parse to a mapping")

    body = "\n".join(lines[closing_idx + 1 :])
    return meta, body.lstrip("\n")


def stamp_generated_at(text: str, iso_ts: str) -> str:
    """Replace the single frontmatter generated_at line with iso_ts, preserving body bytes."""
    parse_iso_datetime(iso_ts)
    try:
        orig_meta, orig_body = split_frontmatter(text)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML frontmatter: {exc}") from exc
    normalized = text.replace("\r\n", "\n")
    lines = normalized.split("\n")
    closing_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            closing_idx = idx
            break
    if closing_idx is None:
        raise ValueError("Missing closing YAML frontmatter delimiter '---'")

    matches = [idx for idx in range(1, closing_idx) if _GENERATED_AT_LINE_RE.match(lines[idx])]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly 1 'generated_at:' line in frontmatter, found {len(matches)}"
        )

    lines[matches[0]] = f'generated_at: "{iso_ts}"'
    stamped = "\n".join(lines)
    try:
        new_meta, new_body = split_frontmatter(stamped)
    except yaml.YAMLError as exc:
        raise ValueError(f"Stamping generated_at produced invalid YAML frontmatter: {exc}") from exc
    if new_meta.get("generated_at") != iso_ts:
        raise ValueError("Stamped frontmatter generated_at did not parse to expected timestamp")
    expected_meta = dict(orig_meta)
    expected_meta["generated_at"] = iso_ts
    if new_meta != expected_meta or new_body != orig_body:
        raise ValueError("Stamping generated_at unexpectedly altered other frontmatter keys or body")
    return stamped


def atomic_write_text(path: Path, content: str) -> None:
    """Atomically write UTF-8 LF text to path via a hidden sibling temp file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    normalized = content.replace("\r\n", "\n")
    tmp_path = target.parent / f".{target.name}.{uuid4().hex}.tmp"

    try:
        with open(tmp_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(normalized)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def atomic_write_json(path: Path, payload: object) -> None:
    """Atomically serialize payload as UTF-8 LF JSON with a trailing newline."""
    atomic_write_text(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def sha256_file(path: Path) -> str:
    """Return lowercase hexadecimal SHA-256 digest of file contents."""
    digest = hashlib.sha256()
    with open(Path(path), "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _path_dedup_key(raw_entry: str) -> str:
    cleaned = raw_entry.strip().strip('"').strip()
    if not cleaned:
        return ""
    return os.path.normcase(os.path.normpath(cleaned))


def prepend_path_entries(current_path: str, entries: list[str]) -> str:
    """Prepend directory entries to a PATH string without duplicates or empty segments."""
    existing: list[str] = []
    seen: set[str] = set()
    for part in current_path.split(os.pathsep):
        if not part:
            continue
        key = _path_dedup_key(part)
        if not key:
            continue
        existing.append(part)
        seen.add(key)

    to_prepend: list[str] = []
    for entry in entries:
        if not entry:
            continue
        key = _path_dedup_key(entry)
        if not key or key in seen:
            continue
        seen.add(key)
        to_prepend.append(entry.strip().strip('"'))

    return os.pathsep.join([*to_prepend, *existing])


def ytdlp_prefix() -> list[str]:
    """Resolve yt-dlp inside the active interpreter Scripts directory if present."""
    exe_name = "yt-dlp.exe" if os.name == "nt" else "yt-dlp"
    venv_exe = Path(sys.executable).resolve().parent / exe_name
    if venv_exe.is_file():
        return [str(venv_exe)]
    return ["yt-dlp"]


def build_isolated_env(
    workspace_root: Path,
    base_env: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Return a copied env isolated to <workspace_root>/cache/{xdg,deno,hf,tmp}."""
    env = dict(os.environ if base_env is None else base_env)
    cache_root = Path(workspace_root).resolve() / "cache"

    xdg_dir = (cache_root / "xdg").resolve()
    deno_dir = (cache_root / "deno").resolve()
    hf_dir = (cache_root / "hf").resolve()
    tmp_dir = (cache_root / "tmp").resolve()
    for path in (xdg_dir, deno_dir, hf_dir, tmp_dir):
        path.mkdir(parents=True, exist_ok=True)

    tmp_str = str(tmp_dir)
    env["XDG_CACHE_HOME"] = str(xdg_dir)
    env["DENO_DIR"] = str(deno_dir)
    env["HF_HOME"] = str(hf_dir)
    env["TEMP"] = tmp_str
    env["TMP"] = tmp_str
    env["TMPDIR"] = tmp_str
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    scripts_dir = Path(sys.executable).resolve().parent
    if scripts_dir.is_dir():
        env["PATH"] = prepend_path_entries(env.get("PATH", ""), [str(scripts_dir)])

    return env


def _iter_non_hidden_dirs(parent: Path) -> Iterator[Path]:
    if parent.is_symlink() or not parent.is_dir():
        return
    for entry in sorted(parent.iterdir(), key=lambda p: p.name):
        if entry.name.startswith(".") or entry.is_symlink():
            continue
        if entry.is_dir():
            yield entry


def _iter_non_hidden_md(parent: Path) -> Iterator[Path]:
    if parent.is_symlink() or not parent.is_dir():
        return
    for entry in sorted(parent.iterdir(), key=lambda p: p.name):
        if entry.name.startswith(".") or not entry.name.endswith(".md") or entry.is_symlink():
            continue
        if entry.is_file():
            yield entry


def _read_matching_frontmatter(
    candidate: Path,
    required_key: str,
    expected_value: str,
    forbidden_key: str,
) -> dict[str, object] | None:
    try:
        meta, _ = split_frontmatter(candidate.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError):
        return None
    if meta.get(required_key) == expected_value and forbidden_key not in meta:
        return meta
    return None


def _is_direct_bundle_note(base_dir: Path, note_path: Path) -> bool:
    base = Path(base_dir)
    candidate = Path(note_path)
    if (
        "\x00" in str(base)
        or "\x00" in str(candidate)
        or ".." in base.parts
        or ".." in candidate.parts
    ):
        return False
    if (
        base.is_symlink()
        or candidate.is_symlink()
        or candidate.parent.is_symlink()
        or candidate.parent.parent.is_symlink()
    ):
        return False
    if (
        not candidate.name
        or candidate.name.startswith(".")
        or not candidate.name.endswith(".md")
        or not candidate.parent.name
        or candidate.parent.name.startswith(".")
    ):
        return False
    try:
        return candidate.parent.parent.resolve(strict=False) == base.resolve(strict=False)
    except OSError:
        return False


def is_standalone_bundle_note(output_dir: Path, note_path: Path) -> bool:
    """Return True iff note_path is a non-hidden, non-symlink depth-2 .md directly under output_dir."""
    return _is_direct_bundle_note(output_dir, note_path)


def is_note_inside_bundle_dir(bundle_dir: Path, note_path: Path) -> bool:
    """Return True iff note_path is a non-hidden, non-symlink depth-2 .md directly under bundle_dir."""
    return _is_direct_bundle_note(bundle_dir, note_path)


def find_video_note(
    search_dir: Path,
    video_id: str,
    *,
    scope: Literal["standalone", "direct", "any"] = "standalone",
    bundles_only: bool = False,
) -> Path | None:
    """Return a matching single-video note verified by frontmatter video_id (excluding list_id)."""
    if scope not in {"standalone", "direct", "any"}:
        raise ValueError(f"Invalid find_video_note scope: {scope!r}")
    root = Path(search_dir)
    if not video_id or root.is_symlink() or not root.is_dir():
        return None

    def _candidates() -> Iterator[Path]:
        for sub in _iter_non_hidden_dirs(root):
            yield from _iter_non_hidden_md(sub)
        if scope in {"standalone", "any"} and not bundles_only:
            yield from _iter_non_hidden_md(root)
        if scope == "any":
            for pl_sub in _iter_non_hidden_dirs(root):
                for vid_sub in _iter_non_hidden_dirs(pl_sub):
                    yield from _iter_non_hidden_md(vid_sub)

    fallback: Path | None = None
    for candidate in _candidates():
        meta = _read_matching_frontmatter(candidate, "video_id", video_id, "list_id")
        if meta is None:
            continue
        if scope != "any":
            return candidate
        if meta.get("status") in {"complete", "partial"}:
            return candidate
        if fallback is None:
            fallback = candidate
    return fallback


def find_playlist_note(output_dir: Path, list_id: str) -> Path | None:
    """Return a matching playlist note verified by frontmatter list_id (excluding video_id)."""
    root = Path(output_dir)
    if not list_id or root.is_symlink() or not root.is_dir():
        return None

    for sub in _iter_non_hidden_dirs(root):
        for candidate in _iter_non_hidden_md(sub):
            if _read_matching_frontmatter(candidate, "list_id", list_id, "video_id") is not None:
                return candidate
    for candidate in _iter_non_hidden_md(root):
        if _read_matching_frontmatter(candidate, "list_id", list_id, "video_id") is not None:
            return candidate
    return None


def slice_filename(round_num: int, slice_num: int, total_slices: int) -> str:
    """Format zero-padded windowed review slice filename."""
    if round_num < 1 or slice_num < 1 or total_slices < 1:
        raise ValueError(
            f"round_num, slice_num, and total_slices must be >= 1, got {(round_num, slice_num, total_slices)!r}"
        )
    pad_width = max(2, len(str(total_slices)))
    return f"round_{round_num:02d}_slice_{slice_num:0{pad_width}d}.json"


def ensure_workspace_tmpdir(workspace_root: Path) -> Path:
    """Direct process temp directories into <workspace_root>/cache/tmp."""
    tmpdir = Path(workspace_root).resolve() / "cache" / "tmp"
    tmpdir.mkdir(parents=True, exist_ok=True)
    tmp_str = str(tmpdir)
    os.environ["TEMP"] = tmp_str
    os.environ["TMP"] = tmp_str
    os.environ["TMPDIR"] = tmp_str
    tempfile.tempdir = tmp_str
    return tmpdir


def find_workspace_root(start: Path) -> Path:
    """Walk start and its parents for pyproject.toml or .agents."""
    resolved = Path(start).resolve()
    search_dir = resolved if resolved.is_dir() else resolved.parent

    for candidate in (search_dir, *search_dir.parents):
        if (candidate / "pyproject.toml").exists() or (candidate / ".agents").exists():
            return candidate

    return search_dir


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for shared video utilities."""
    parser = argparse.ArgumentParser(description="Shared utilities for youtube-watch scripts.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--parse-id",
        help="YouTube video ID or URL to validate and normalize.",
    )
    group.add_argument(
        "--parse-input",
        help="YouTube video/playlist ID or URL to normalize as JSON.",
    )
    parser.add_argument(
        "--expand-watch-playlist",
        action="store_true",
        help="Treat a watch URL carrying both v= and list= as a playlist input.",
    )
    args = parser.parse_args(argv)

    try:
        if args.parse_id is not None:
            print(parse_video_id(args.parse_id))
        else:
            parsed = parse_youtube_input(
                args.parse_input,
                expand_watch_playlist=args.expand_watch_playlist,
            )
            print(json.dumps(parsed, ensure_ascii=False))
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
