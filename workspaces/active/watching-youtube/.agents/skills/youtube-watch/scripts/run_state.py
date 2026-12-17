"""Harness-agnostic atomic checkpoint state machine, windowed review gate, and ADR dossier renderer."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

import yaml

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from transcribe_audio import load_valid_asr_cache  # noqa: E402
from video_common import (  # noqa: E402
    OUTPUT_DIR_NAME,
    RESERVED_CACHE_DIRS,
    YOUTUBE_ID_RE,
    atomic_write_json,
    atomic_write_text,
    ensure_workspace_tmpdir,
    find_playlist_note,
    find_video_note,
    find_workspace_root,
    is_note_inside_bundle_dir,
    is_standalone_bundle_note,
    parse_playlist_id,
    parse_youtube_input,
    sha256_file,
    slice_filename,
    slugify_title,
    split_frontmatter,
)

SCHEMA_VERSION = 2

VIDEO_WINDOW_THRESHOLD = 6
VIDEO_DEFAULT_SLICE_SIZE = 5
PLAYLIST_WINDOW_THRESHOLD = 15
PLAYLIST_DEFAULT_SLICE_SIZE = 12

VIDEO_STAGES: frozenset[str] = frozenset(
    {
        "init",
        "metadata",
        "transcript",
        "chunked",
        "reading",
        "visuals",
        "staged",
        "validated",
        "verify_failed",
        "verified",
        "published",
        "skipped_existing",
        "preserved_existing",
        "failed",
    }
)
PLAYLIST_STAGES: frozenset[str] = frozenset(
    {
        "init",
        "expanded",
        "processing_videos",
        "staged",
        "validated",
        "verify_failed",
        "verified",
        "published",
        "preserved_existing",
    }
)
PLAYLIST_ENTRY_STATUSES: frozenset[str] = frozenset(
    {
        "pending",
        "in_progress",
        "awaiting_verification",
        "complete",
        "partial",
        "incomplete",
        "skipped",
        "failed",
        "unavailable_no_id",
    }
)
TASK_STATUSES: frozenset[str] = frozenset(
    {
        "in_progress",
        "completed",
        "completed_with_pending",
        "blocked",
        "superseded",
    }
)
UNFINISHED_TASK_STATUSES: frozenset[str] = frozenset(
    {
        "in_progress",
        "completed_with_pending",
        "blocked",
    }
)
TARGET_STATUSES: frozenset[str] = frozenset(
    {
        "pending",
        "in_progress",
        "awaiting_verification",
        "done",
        "skipped",
        "failed",
    }
)
FINISHED_VIDEO_STAGES: frozenset[str] = frozenset(
    {
        "published",
        "preserved_existing",
        "skipped_existing",
    }
)
FINISHED_PLAYLIST_ENTRY_STATUSES: frozenset[str] = frozenset(
    {
        "complete",
        "partial",
        "incomplete",
        "skipped",
        "unavailable_no_id",
    }
)

_TASK_FILE_RE = re.compile(r"^(TASK-\d{4}-\d{2}-\d{2}-\d{3,})\.json$")
_TASK_ID_RE = re.compile(r"^TASK-\d{4}-\d{2}-\d{2}-\d{3,}$")
_BACKUP_DIR_RE = re.compile(r"^\.(.+)\.backup\.[0-9a-f]{32}$")
_STAGING_DIR_RE = re.compile(r"^\.(.+)\.staging\.[0-9a-f]{32}$")
_ROUND_FILE_RE = re.compile(r"^round_(\d{2,})\.json$")
_PASS_DIR_RE = re.compile(r"^pass_(\d{2,})$")
_HTML_ENTITY_RE = re.compile(r"&(#\d+|#x[0-9a-fA-F]+|[A-Za-z]+);")
_PLAIN_NUM_RE = re.compile(
    r"^((<=|>=|==|!=|<|>|=)\s*)?(0|[1-9][\d,]*)(\.\d+)?"
    r"(%|[–-](0|[1-9][\d,]*)(\.\d+)?%?)?$"
)
_ISO_YEAR_MONTH_RE = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])$")
_DOUBLE_QUOTE_RE = re.compile(r'^"[^"]+"$|^\'[^\']+\'$')


def _now_iso() -> str:
    return dt.datetime.now().astimezone().replace(microsecond=0).isoformat()


def _today_date() -> str:
    return dt.datetime.now().astimezone().date().isoformat()


def _rel_posix(workspace_root: Path, path: Path) -> str:
    root = Path(workspace_root).resolve()
    target = Path(path)
    try:
        resolved = target.resolve() if target.is_absolute() else (root / target).resolve()
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return target.as_posix()


def _normalize_item_path(workspace_root: Path, raw_item: str) -> str:
    cleaned = raw_item.strip().replace("\\", "/")
    if not cleaned:
        raise ValueError("Item path must not be empty")
    candidate = Path(cleaned)
    if candidate.is_absolute():
        return _rel_posix(workspace_root, candidate)
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned


def _read_json_dict(path: Path) -> tuple[dict[str, Any] | None, bool]:
    """Return (parsed_dict, is_corrupt) without raising on missing or corrupt JSON."""
    target = Path(path)
    if not target.exists():
        return None, False
    if not target.is_file():
        return None, True
    try:
        raw = target.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, UnicodeDecodeError, ValueError):
        return None, True
    if not isinstance(data, dict):
        return None, True
    return data, False


def _validate_target_id(target_type: str, target_id: str) -> str:
    if target_type == "video":
        if not YOUTUBE_ID_RE.fullmatch(target_id) or target_id in RESERVED_CACHE_DIRS:
            raise ValueError(f"Invalid video_id: {target_id!r}")
        return target_id
    if target_type == "playlist":
        return parse_playlist_id(target_id)
    raise ValueError(f"Unsupported target_type: {target_type!r}")


def _target_paths(workspace_root: Path, target_type: str, target_id: str) -> tuple[Path, Path, Path, Path]:
    """Return (base_dir, state_path, reviews_dir, draft_path) for video or playlist."""
    root = Path(workspace_root).resolve()
    _validate_target_id(target_type, target_id)
    if target_type == "video":
        base = root / "cache" / target_id
        return base, base / "state.json", base / "reviews", base / "digest.draft.md"
    base = root / "cache" / "playlists" / target_id
    return base, base / "state.json", base / "reviews", base / "playlist_digest.draft.md"


def _default_video_state(
    video_id: str,
    *,
    task_id: str | None = None,
    cleaned_for_task: str | None = None,
    stage: str = "init",
    refresh: bool = False,
    force_asr: bool = False,
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "video_id": video_id,
        "task_id": task_id,
        "cleaned_for_task": cleaned_for_task,
        "stage": stage,
        "updated_at": _now_iso(),
        "refresh": refresh,
        "force_asr": force_asr,
        "completed_visual_passes": [],
        "review_round": 0,
        "review_slice_size": None,
        "last_review_path": None,
        "last_review_verdict": None,
        "last_review_draft_sha256": None,
        "last_validator_round": 0,
        "last_defect_signature": None,
        "stagnant_rounds": 0,
        "published_path": None,
        "verdict": None,
        "digest_status": None,
        "transcript_source": None,
        "error": None,
    }


def _default_playlist_state(
    list_id: str,
    *,
    task_id: str | None = None,
    expanded_for_task: str | None = None,
    stage: str = "init",
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "list_id": list_id,
        "task_id": task_id,
        "expanded_for_task": expanded_for_task,
        "title": "",
        "channel": "",
        "url": f"https://www.youtube.com/playlist?list={list_id}",
        "bundle_dir": None,
        "bundle_slug": None,
        "stage": stage,
        "updated_at": _now_iso(),
        "entries": [],
        "entries_changed": False,
        "review_round": 0,
        "review_slice_size": None,
        "last_validator_round": 0,
        "last_review_path": None,
        "last_review_verdict": None,
        "last_review_draft_sha256": None,
        "last_defect_signature": None,
        "stagnant_rounds": 0,
        "published_path": None,
    }


def _normalize_target_state(target_type: str, target_id: str, raw: dict[str, Any]) -> dict[str, Any]:
    merged = (
        _default_video_state(target_id)
        if target_type == "video"
        else _default_playlist_state(target_id)
    )
    merged.update(raw)
    merged["schema_version"] = SCHEMA_VERSION
    merged["video_id" if target_type == "video" else "list_id"] = target_id
    list_key = "completed_visual_passes" if target_type == "video" else "entries"
    if not isinstance(merged.get(list_key), list):
        merged[list_key] = []
    for int_key in ("review_round", "last_validator_round", "stagnant_rounds"):
        val = merged.get(int_key)
        if not isinstance(val, int) or isinstance(val, bool):
            merged[int_key] = 0
    return merged


def _load_target_state(
    workspace_root: Path,
    target_type: str,
    target_id: str,
    *,
    create_default: bool = False,
    reset_on_corrupt: bool = False,
    task_id: str | None = None,
) -> tuple[Path, dict[str, Any]]:
    _, state_path, _, _ = _target_paths(workspace_root, target_type, target_id)
    existing, corrupt = _read_json_dict(state_path)
    if corrupt and not reset_on_corrupt:
        raise ValueError(f"Corrupt state.json at {state_path}")
    if existing is None or (corrupt and reset_on_corrupt):
        if not create_default and not (corrupt and reset_on_corrupt):
            raise ValueError(f"Missing state.json for {target_type} {target_id}")
        state = (
            _default_video_state(target_id, task_id=task_id)
            if target_type == "video"
            else _default_playlist_state(target_id, task_id=task_id)
        )
    else:
        state = _normalize_target_state(target_type, target_id, existing)
    return state_path, state


def _resolve_playlist_entry_status(digest_status: object, verdict: object) -> str:
    if isinstance(digest_status, str) and digest_status in {"complete", "partial", "incomplete", "skipped"}:
        return digest_status
    return "complete" if verdict in {"WATCH", "READ_ONLY", "SKIP"} else "incomplete"


def _apply_child_to_playlist_entry(
    entry: dict[str, Any],
    *,
    note_path: object,
    verdict: object,
    digest_status: object,
    refresh_blocked: bool,
) -> None:
    entry["note_path"] = note_path
    entry["verdict"] = verdict
    entry["error"] = None
    entry["refresh_blocked"] = refresh_blocked
    entry["status"] = _resolve_playlist_entry_status(digest_status, verdict)


def _clear_child_slice_size_if_finished(state_path: Path, state_data: dict[str, Any]) -> None:
    if (
        state_data.get("stage") in {"published", "preserved_existing"}
        and state_data.get("review_slice_size") is not None
    ):
        state_data["review_slice_size"] = None
        state_data["updated_at"] = _now_iso()
        atomic_write_json(state_path, state_data)


def _tasks_dir(workspace_root: Path) -> Path:
    return Path(workspace_root).resolve() / "cache" / "tasks"


def _active_run_path(workspace_root: Path) -> Path:
    return Path(workspace_root).resolve() / "cache" / "active_run.json"


def _load_task_by_id(workspace_root: Path, task_id: str) -> dict[str, Any] | None:
    if not _TASK_ID_RE.fullmatch(task_id):
        return None
    data, corrupt = _read_json_dict(_tasks_dir(workspace_root) / f"{task_id}.json")
    if corrupt or data is None:
        return None
    return data


def _save_task_and_render(workspace_root: Path, task_data: dict[str, Any]) -> Path:
    tasks_dir = _tasks_dir(workspace_root)
    tasks_dir.mkdir(parents=True, exist_ok=True)
    task_id = str(task_data["task_id"])
    task_json = tasks_dir / f"{task_id}.json"
    task_md = tasks_dir / str(task_data["md_filename"])
    atomic_write_json(task_json, task_data)
    md_text = render_task_md(workspace_root, task_data)
    atomic_write_text(task_md, md_text)
    return task_md


def _append_task_event(task_data: dict[str, Any], item: str, event: str, detail: str) -> None:
    events = task_data.setdefault("events", [])
    if isinstance(events, list):
        events.append({"ts": _now_iso(), "item": item, "event": event, "detail": detail})
    task_data["updated_at"] = _now_iso()


def _sync_task_event_and_render(
    workspace_root: Path,
    task_id: str | None,
    item: str,
    event: str | None = None,
    detail: str = "",
    *,
    clear_awaiting: tuple[str, str] | None = None,
) -> None:
    if not task_id:
        return
    task_data = _load_task_by_id(workspace_root, task_id)
    if task_data is None:
        return
    if clear_awaiting is not None:
        t_kind, t_id = clear_awaiting
        for tgt in task_data.get("targets", []):
            if (
                isinstance(tgt, dict)
                and tgt.get("kind") == t_kind
                and tgt.get("id") == t_id
                and tgt.get("status") == "awaiting_verification"
            ):
                tgt["status"] = "in_progress"
    if event:
        _append_task_event(task_data, item, event, detail)
    _save_task_and_render(workspace_root, task_data)


def _load_active_run(workspace_root: Path) -> dict[str, Any]:
    data, corrupt = _read_json_dict(_active_run_path(workspace_root))
    if corrupt or data is None:
        return {
            "schema_version": SCHEMA_VERSION,
            "active_task_id": None,
            "active_task_md": None,
            "active_task_json": None,
            "last_completed_task_id": None,
            "updated_at": _now_iso(),
        }
    return data


def _update_active_run(
    workspace_root: Path,
    *,
    active_task_id: str | None,
    active_task_md: str | None,
    active_task_json: str | None,
    last_completed_task_id: str | None = None,
) -> dict[str, Any]:
    prev = _load_active_run(workspace_root)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "active_task_id": active_task_id,
        "active_task_md": active_task_md,
        "active_task_json": active_task_json,
        "last_completed_task_id": (
            last_completed_task_id
            if last_completed_task_id is not None
            else prev.get("last_completed_task_id")
        ),
        "updated_at": _now_iso(),
    }
    atomic_write_json(_active_run_path(workspace_root), payload)
    return payload


def _is_safe_bundle_name(name: str) -> bool:
    return (
        bool(name)
        and "/" not in name
        and "\\" not in name
        and "\x00" not in name
        and name not in {".", ".."}
        and not name.startswith(".")
    )


def _resolve_published_path_obj(root: Path, raw_path: object) -> Path | None:
    if not isinstance(raw_path, str) or not raw_path.strip() or "\x00" in raw_path:
        return None
    cleaned = raw_path.strip().replace("\\", "/")
    if ".." in cleaned.split("/"):
        return None
    cand = Path(cleaned)
    return cand if cand.is_absolute() else (root / cand)


def _is_depth3_bundle_note(output_dir: Path, note_path: Path) -> bool:
    out = Path(output_dir)
    if out.is_symlink():
        return False
    pl_dir = Path(note_path).parent.parent
    if pl_dir.is_symlink() or not _is_safe_bundle_name(pl_dir.name):
        return False
    if not is_note_inside_bundle_dir(pl_dir, note_path):
        return False
    try:
        return pl_dir.parent.resolve(strict=False) == out.resolve(strict=False)
    except OSError:
        return False


def _is_depth2_or_depth3_bundle_note(output_dir: Path, note_path: Path) -> bool:
    return is_standalone_bundle_note(output_dir, note_path) or _is_depth3_bundle_note(output_dir, note_path)


def _resolve_playlist_bundle_dir(
    root: Path,
    list_id: str,
    pl_state: dict[str, Any] | None,
) -> Path | None:
    """Read-only lookup of a playlist's bundle directory under output/ (never creates dirs)."""
    output_dir = Path(root).resolve() / OUTPUT_DIR_NAME
    if output_dir.is_symlink():
        return None
    if pl_state is not None and pl_state.get("bundle_dir") is not None:
        raw_bd = pl_state.get("bundle_dir")
        if (
            not isinstance(raw_bd, str)
            or not raw_bd
            or "\\" in raw_bd
            or raw_bd.startswith("/")
            or raw_bd.endswith("/")
            or re.match(r"^[A-Za-z]:", raw_bd)
        ):
            return None
        parts = raw_bd.split("/")
        if len(parts) != 2 or parts[0] != OUTPUT_DIR_NAME or not _is_safe_bundle_name(parts[1]):
            return None
        candidate = output_dir / parts[1]
        if candidate.is_symlink():
            return None
        return candidate

    pl_note = find_playlist_note(output_dir, list_id)
    if pl_note is not None and is_standalone_bundle_note(output_dir, pl_note):
        return pl_note.parent
    return None


def _load_playlist_bundle_dir_for_id(root: Path, list_id: str) -> Path | None:
    _, pl_state_path, _, _ = _target_paths(root, "playlist", list_id)
    pl_raw, pl_corrupt = _read_json_dict(pl_state_path)
    pl_state = None if (pl_corrupt or pl_raw is None) else _normalize_target_state("playlist", list_id, pl_raw)
    return _resolve_playlist_bundle_dir(root, list_id, pl_state)


def _read_note_frontmatter(note_path: Path | None) -> tuple[str | None, str | None]:
    if note_path is None or not note_path.is_file():
        return None, None
    try:
        meta, _ = split_frontmatter(note_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError):
        return None, None
    status = meta.get("status") if isinstance(meta.get("status"), str) else None
    verdict = meta.get("verdict") if isinstance(meta.get("verdict"), str) else None
    return status, verdict


def _window_limits(target_type: str) -> tuple[int, int]:
    if target_type == "video":
        return VIDEO_WINDOW_THRESHOLD, VIDEO_DEFAULT_SLICE_SIZE
    if target_type == "playlist":
        return PLAYLIST_WINDOW_THRESHOLD, PLAYLIST_DEFAULT_SLICE_SIZE
    raise ValueError(f"Unsupported target_type: {target_type!r}")


def _validate_slice_size_value(slice_size: int, max_size: int) -> int:
    if isinstance(slice_size, bool) or not isinstance(slice_size, int) or not (1 <= slice_size <= max_size):
        raise ValueError(f"slice_size must be an integer between 1 and {max_size}, got {slice_size!r}")
    return slice_size


def _load_video_expected_items(workspace_root: Path, video_id: str) -> list[str]:
    vdir = Path(workspace_root).resolve() / "cache" / video_id
    index_path = vdir / "chunks" / "index.json"
    if not index_path.exists():
        return []
    index_data, corrupt = _read_json_dict(index_path)
    if corrupt or index_data is None:
        raise ValueError(f"Corrupt chunks index at {index_path}")
    chunks = index_data.get("chunks")
    chunk_count = index_data.get("chunk_count")
    if not isinstance(chunks, list) or isinstance(chunk_count, bool) or not isinstance(chunk_count, int):
        raise ValueError(f"Invalid chunks/index.json schema for {video_id}")
    if chunk_count != len(chunks):
        raise ValueError(
            f"chunks/index.json chunk_count ({chunk_count}) disagrees with chunks length ({len(chunks)})"
        )
    items: list[str] = []
    for entry in chunks:
        if not isinstance(entry, dict) or not isinstance(entry.get("file"), str):
            raise ValueError(f"Invalid chunk entry in {index_path}")
        fname = entry["file"].strip()
        if not fname or "/" in fname or "\\" in fname or ".." in fname:
            raise ValueError(f"Invalid chunk filename {fname!r} in {index_path}")
        items.append(f"cache/{video_id}/chunks/{fname}")
    return items


def _load_playlist_expected_items(workspace_root: Path, list_id: str) -> list[str]:
    pl_state_path = Path(workspace_root).resolve() / "cache" / "playlists" / list_id / "state.json"
    pl_data, corrupt = _read_json_dict(pl_state_path)
    if corrupt:
        raise ValueError(f"Corrupt playlist state at {pl_state_path}")
    if pl_data is None:
        return []
    entries = pl_data.get("entries")
    if not isinstance(entries, list):
        raise ValueError(f"Invalid playlist entries in {pl_state_path}")
    items: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        note_path = entry.get("note_path")
        if isinstance(note_path, str) and note_path.strip():
            items.append(_normalize_item_path(workspace_root, note_path))
    return list(dict.fromkeys(items))


def _validate_slice_file(
    workspace_root: Path,
    s_path: Path,
    round_num: int,
    draft_sha256: str,
    *,
    expected_slice: int | None = None,
    expected_total_slices: int | None = None,
    require_zero_defects: bool = False,
) -> tuple[dict[str, Any] | None, list[str], list[str], list[dict[str, Any]]]:
    """Validate one slice JSON file; return (slice_dict, reasons, normalized_items, defects)."""
    fname = s_path.name
    s_data, corrupt = _read_json_dict(s_path)
    if s_data is None:
        return None, [f"Corrupt slice {fname}" if corrupt else f"Missing slice {fname}"], [], []

    reasons: list[str] = []
    s_round = s_data.get("round")
    s_num = s_data.get("slice")
    s_total = s_data.get("total_slices")
    if (
        isinstance(s_round, bool)
        or not isinstance(s_round, int)
        or s_round != round_num
        or isinstance(s_num, bool)
        or not isinstance(s_num, int)
        or s_num < 1
        or (expected_slice is not None and s_num != expected_slice)
    ):
        reasons.append(f"Slice {fname} has mismatched round/slice metadata")
    if (
        isinstance(s_total, bool)
        or not isinstance(s_total, int)
        or s_total < 1
        or (isinstance(s_num, int) and not isinstance(s_num, bool) and s_num > s_total)
        or (expected_total_slices is not None and s_total != expected_total_slices)
    ):
        reasons.append(f"Slice {fname} total_slices={s_total} invalid or mismatched")
    if s_data.get("draft_sha256") != draft_sha256:
        reasons.append(f"Slice {fname} draft_sha256 does not match current draft")

    norm_items: list[str] = []
    raw_items = s_data.get("items")
    if not isinstance(raw_items, list) or not all(isinstance(x, str) for x in raw_items):
        reasons.append(f"Slice {fname} has invalid items list")
    else:
        for raw_item in raw_items:
            try:
                norm_items.append(_normalize_item_path(workspace_root, raw_item))
            except ValueError:
                reasons.append(f"Slice {fname} contains empty/invalid item path")

    defects: list[dict[str, Any]] = []
    raw_defects = s_data.get("defects")
    if not isinstance(raw_defects, list) or not all(isinstance(d, dict) for d in raw_defects):
        reasons.append(f"Slice {fname} has invalid defects list")
    else:
        if require_zero_defects and raw_defects:
            reasons.append(f"Slice {fname} contains {len(raw_defects)} unresolved defect(s)")
        defects = list(raw_defects)

    return (s_data if not reasons else None), reasons, norm_items, defects


def _has_intact_active_slices(
    workspace_root: Path,
    reviews_dir: Path,
    round_num: int,
    draft_path: Path,
) -> bool:
    if not reviews_dir.is_dir() or not draft_path.is_file():
        return False
    draft_sha = sha256_file(draft_path)
    prefix = f"round_{round_num:02d}_slice_"
    for candidate in sorted(reviews_dir.iterdir()):
        if not candidate.is_file() or not candidate.name.startswith(prefix) or candidate.suffix != ".json":
            continue
        parsed, reasons, _, _ = _validate_slice_file(workspace_root, candidate, round_num, draft_sha)
        if parsed is not None and not reasons:
            return True
    return False


def compute_review_expectation(
    workspace_root: Path,
    target_type: str,
    target_id: str,
    slice_size: int | None = None,
) -> tuple[list[str], int, int]:
    """Compute (expected_items, expected_total_slices, effective_slice_size)."""
    root = Path(workspace_root).resolve()
    _validate_target_id(target_type, target_id)
    threshold, default_size = _window_limits(target_type)
    _, state_path, reviews_dir, draft_path = _target_paths(root, target_type, target_id)

    if slice_size is not None:
        _validate_slice_size_value(slice_size, default_size)

    state_data, corrupt = _read_json_dict(state_path)
    persisted: int | None = None
    active_round = 1
    if not corrupt and state_data is not None:
        raw_persisted = state_data.get("review_slice_size")
        if not isinstance(raw_persisted, bool) and isinstance(raw_persisted, int) and 1 <= raw_persisted <= default_size:
            persisted = raw_persisted
        raw_round = state_data.get("review_round")
        if not isinstance(raw_round, bool) and isinstance(raw_round, int) and raw_round >= 0:
            active_round = raw_round if state_data.get("stage") == "verified" else raw_round + 1

    baseline_size = persisted if persisted is not None else default_size
    if slice_size is None:
        effective_slice_size = baseline_size
    else:
        if slice_size != baseline_size and _has_intact_active_slices(root, reviews_dir, active_round, draft_path):
            raise ValueError(
                f"Conflicting slice_size={slice_size} mid-round; active round {active_round} already has intact slices with slice_size={baseline_size}"
            )
        effective_slice_size = slice_size

    expected_items = (
        _load_video_expected_items(root, target_id)
        if target_type == "video"
        else _load_playlist_expected_items(root, target_id)
    )
    if len(expected_items) <= threshold:
        return expected_items, 1, effective_slice_size
    expected_total_slices = math.ceil(len(expected_items) / effective_slice_size)
    return expected_items, expected_total_slices, effective_slice_size


def _validate_validator_json(
    reviews_dir: Path,
    round_num: int,
    draft_sha256: str,
) -> tuple[bool, list[str], dict[str, Any] | None]:
    validator_path = reviews_dir / f"validator_round_{round_num:02d}.json"
    v_data, corrupt = _read_json_dict(validator_path)
    if v_data is None:
        msg = (
            f"Corrupt validator record at {validator_path.name}"
            if corrupt
            else f"Missing validator record {validator_path.name}"
        )
        return False, [msg], None
    reasons: list[str] = []
    if v_data.get("ok") is not True:
        reasons.append(f"{validator_path.name} has ok != True")
    if v_data.get("draft_sha256") != draft_sha256:
        reasons.append(f"{validator_path.name} draft_sha256 does not match current draft")
    if "round" in v_data and v_data.get("round") != round_num:
        reasons.append(f"{validator_path.name} round {v_data.get('round')} != {round_num}")
    return len(reasons) == 0, reasons, v_data


def _collect_and_check_slices(
    workspace_root: Path,
    reviews_dir: Path,
    round_num: int,
    expected_items: list[str],
    expected_total_slices: int,
    draft_sha256: str,
    *,
    require_zero_defects: bool,
) -> tuple[bool, list[str], list[dict[str, Any]]]:
    """Validate all slices 1..expected_total_slices for a windowed round."""
    reasons: list[str] = []
    collected_defects: list[dict[str, Any]] = []
    seen_items: list[str] = []

    for slice_num in range(1, expected_total_slices + 1):
        s_path = reviews_dir / slice_filename(round_num, slice_num, expected_total_slices)
        _, s_reasons, s_items, s_defects = _validate_slice_file(
            workspace_root,
            s_path,
            round_num,
            draft_sha256,
            expected_slice=slice_num,
            expected_total_slices=expected_total_slices,
            require_zero_defects=require_zero_defects,
        )
        reasons.extend(s_reasons)
        seen_items.extend(s_items)
        collected_defects.extend(s_defects)

    if len(reasons) == 0:
        if len(seen_items) != len(set(seen_items)):
            reasons.append("Windowed slices contain duplicate audited items")
        if set(seen_items) != set(expected_items):
            missing_cnt = len(set(expected_items) - set(seen_items))
            extra_cnt = len(set(seen_items) - set(expected_items))
            reasons.append(
                f"Windowed slices item coverage mismatch (missing={missing_cnt}, unexpected={extra_cnt})"
            )

    return len(reasons) == 0, reasons, collected_defects


def _defect_key(defect: dict[str, Any]) -> tuple[str, str, str]:
    category = " ".join(str(defect.get("category", "")).split())
    location = " ".join(str(defect.get("location", "")).split())
    claim = " ".join(str(defect.get("claim", "")).split())
    return category, location, claim


def _merge_and_deduplicate_defects(defects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for defect in defects:
        key = _defect_key(defect)
        if key in seen:
            continue
        seen.add(key)
        merged.append(defect)
    return merged


def _compute_defect_signature(defects: list[dict[str, Any]]) -> str:
    keys = sorted({_defect_key(d) for d in defects})
    canonical = json.dumps(keys, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_publish_gate(
    workspace_root: Path,
    target_type: str,
    target_id: str,
    draft_path: Path,
) -> tuple[bool, list[str], dict[str, object] | None]:
    """Verify state, validator, review round, draft hash, and windowed slice completeness."""
    root = Path(workspace_root).resolve()
    reasons: list[str] = []
    review_data: dict[str, object] | None = None

    try:
        _validate_target_id(target_type, target_id)
        _, state_path, reviews_dir, _ = _target_paths(root, target_type, target_id)
    except ValueError as exc:
        return False, [str(exc)], None

    draft_file = Path(draft_path)
    if not draft_file.is_file():
        return False, [f"Draft file does not exist: {draft_file}"], None
    current_sha = sha256_file(draft_file)

    state_data, state_corrupt = _read_json_dict(state_path)
    if state_data is None:
        reasons.append(f"Corrupt state.json for {target_id}" if state_corrupt else f"Missing state.json for {target_id}")
        return False, reasons, None

    if state_data.get("stage") != "verified":
        reasons.append(f"Stage is {state_data.get('stage')!r}, expected 'verified'")
    if state_data.get("last_review_verdict") != "PASS":
        reasons.append(f"last_review_verdict is {state_data.get('last_review_verdict')!r}, expected 'PASS'")
    if state_data.get("last_review_draft_sha256") != current_sha:
        reasons.append("state.json last_review_draft_sha256 does not match current draft")

    raw_review_rel = state_data.get("last_review_path")
    if not isinstance(raw_review_rel, str) or not raw_review_rel.strip():
        reasons.append("state.json last_review_path is missing")
    else:
        r_candidate = Path(raw_review_rel)
        r_path = (r_candidate if r_candidate.is_absolute() else root / r_candidate).resolve()
        try:
            r_path.relative_to(reviews_dir.resolve())
        except ValueError:
            reasons.append(f"last_review_path escapes reviews directory: {raw_review_rel!r}")
            r_path = None
        if r_path is not None:
            loaded_rev, rev_corrupt = _read_json_dict(r_path)
            if loaded_rev is None:
                reasons.append(f"Corrupt review file {r_path.name}" if rev_corrupt else f"Missing review file {r_path.name}")
            else:
                review_data = loaded_rev
                if loaded_rev.get("verdict") != "PASS":
                    reasons.append(f"Review verdict is {loaded_rev.get('verdict')!r}, expected 'PASS'")
                if loaded_rev.get("validator_ok") is not True:
                    reasons.append("Review validator_ok is not True")
                if loaded_rev.get("defects") != []:
                    reasons.append("Review defects list must be empty for PASS")
                if loaded_rev.get("draft_sha256") != current_sha:
                    reasons.append("Review draft_sha256 does not match current draft")
                rev_round = loaded_rev.get("round")
                state_round = state_data.get("review_round")
                if (
                    isinstance(rev_round, bool)
                    or not isinstance(rev_round, int)
                    or rev_round < 1
                    or rev_round != state_round
                ):
                    reasons.append(f"Review round {rev_round!r} does not match state review_round {state_round!r}")
                else:
                    val_ok, val_reasons, _ = _validate_validator_json(reviews_dir, rev_round, current_sha)
                    if not val_ok:
                        reasons.extend(val_reasons)
                    try:
                        expected_items, expected_total_slices, _ = compute_review_expectation(
                            root, target_type, target_id
                        )
                    except ValueError as exc:
                        reasons.append(str(exc))
                    else:
                        if expected_total_slices > 1:
                            if loaded_rev.get("total_slices") != expected_total_slices:
                                reasons.append(
                                    f"Review total_slices={loaded_rev.get('total_slices')} != expected {expected_total_slices}"
                                )
                            slices_ok, slice_reasons, _ = _collect_and_check_slices(
                                root,
                                reviews_dir,
                                rev_round,
                                expected_items,
                                expected_total_slices,
                                current_sha,
                                require_zero_defects=True,
                            )
                            if not slices_ok:
                                reasons.extend(slice_reasons)
                        elif loaded_rev.get("total_slices") not in {0, 1}:
                            reasons.append(
                                f"Single-call review total_slices={loaded_rev.get('total_slices')} must be 0 or 1"
                            )

    return len(reasons) == 0, reasons, review_data


def mark_validated(
    workspace_root: Path,
    target_type: str,
    target_id: str,
    round_num: int,
    task_id: str | None = None,
) -> dict[str, object]:
    """Record deterministic validation success for active round without advancing review_round."""
    root = Path(workspace_root).resolve()
    if isinstance(round_num, bool) or not isinstance(round_num, int) or round_num < 1:
        raise ValueError(f"round_num must be >= 1, got {round_num!r}")
    state_path, state = _load_target_state(root, target_type, target_id, create_default=True, task_id=task_id)

    expected_round = int(state["review_round"]) + 1
    if round_num != expected_round:
        raise ValueError(
            f"Validation round {round_num} != expected active round {expected_round} (review_round={state['review_round']})"
        )

    if task_id:
        state["task_id"] = task_id
    state["last_validator_round"] = round_num
    state["stage"] = "validated"
    state["updated_at"] = _now_iso()
    atomic_write_json(state_path, state)

    effective_task_id = task_id or (state.get("task_id") if isinstance(state.get("task_id"), str) else None)
    _sync_task_event_and_render(root, effective_task_id, target_id)
    return state


def sync_parent_after_publish(
    workspace_root: Path,
    target_type: str,
    target_id: str,
    outcome: str,
    note_path: str | None,
    verdict: str | None,
    digest_status: str | None,
    task_id: str | None = None,
    list_id: str | None = None,
    *,
    refresh_blocked: bool | None = None,
) -> None:
    """Sync parent playlist entry and/or task.json target after publish and reset child review_slice_size."""
    root = Path(workspace_root).resolve()
    _validate_target_id(target_type, target_id)
    if outcome not in {"published", "preserved_existing", "copied_existing"}:
        raise ValueError(f"Unsupported publish outcome: {outcome!r}")
    if outcome == "copied_existing" and target_type == "playlist":
        raise ValueError("Outcome 'copied_existing' is only supported for target_type='video'")
    norm_note = _normalize_item_path(root, note_path) if note_path else None
    effective_refresh_blocked = (
        (outcome == "preserved_existing") if refresh_blocked is None else bool(refresh_blocked)
    )

    is_playlist_copy = target_type == "video" and bool(list_id) and outcome == "copied_existing"
    effective_task_id = task_id
    if not is_playlist_copy:
        _, child_state_path, _, _ = _target_paths(root, target_type, target_id)
        if target_type == "video" and not list_id and outcome == "copied_existing":
            _, child_state = _load_target_state(
                root,
                "video",
                target_id,
                create_default=True,
                reset_on_corrupt=True,
                task_id=effective_task_id,
            )
            if not effective_task_id and isinstance(child_state.get("task_id"), str):
                effective_task_id = child_state["task_id"]
            child_state["stage"] = "skipped_existing"
            child_state["task_id"] = effective_task_id
            child_state["published_path"] = norm_note
            child_state["verdict"] = verdict
            child_state["digest_status"] = digest_status
            child_state["review_slice_size"] = None
            child_state["error"] = None
            child_state["updated_at"] = _now_iso()
            atomic_write_json(child_state_path, child_state)
        else:
            child_data, child_corrupt = _read_json_dict(child_state_path)
            if not child_corrupt and child_data is not None:
                if not effective_task_id and isinstance(child_data.get("task_id"), str):
                    effective_task_id = child_data["task_id"]
                _clear_child_slice_size_if_finished(child_state_path, child_data)

    if target_type == "video" and list_id:
        parse_playlist_id(list_id)
        _, pl_state_path, _, _ = _target_paths(root, "playlist", list_id)
        pl_raw, pl_corrupt = _read_json_dict(pl_state_path)
        if not pl_corrupt and pl_raw is not None:
            pl_state = _normalize_target_state("playlist", list_id, pl_raw)
            if not effective_task_id and isinstance(pl_state.get("task_id"), str):
                effective_task_id = pl_state["task_id"]
            entry_digest_status = "skipped" if outcome == "copied_existing" else digest_status
            for entry in pl_state["entries"]:
                if isinstance(entry, dict) and entry.get("video_id") == target_id:
                    _apply_child_to_playlist_entry(
                        entry,
                        note_path=norm_note,
                        verdict=verdict,
                        digest_status=entry_digest_status,
                        refresh_blocked=effective_refresh_blocked,
                    )
            pl_state["updated_at"] = _now_iso()
            atomic_write_json(pl_state_path, pl_state)

    if effective_task_id:
        task_data = _load_task_by_id(root, effective_task_id)
        if task_data is not None:
            if not (target_type == "video" and list_id):
                new_tgt_status = "skipped" if (target_type == "video" and outcome == "copied_existing") else "done"
                for tgt in task_data.get("targets", []):
                    if isinstance(tgt, dict) and tgt.get("kind") == target_type and tgt.get("id") == target_id:
                        tgt["status"] = new_tgt_status
                        tgt["note_path"] = norm_note
                        tgt["error"] = None
            rb_suffix = " (refresh_blocked=true)" if effective_refresh_blocked else ""
            detail = (
                f"{outcome}: {verdict or digest_status or 'ok'} ({norm_note}){rb_suffix}."
                if norm_note
                else f"{outcome}: {verdict or digest_status or 'ok'}{rb_suffix}."
            )
            _append_task_event(task_data, target_id, outcome, detail)
            _save_task_and_render(root, task_data)


def record_review_slice(
    workspace_root: Path,
    target_type: str,
    target_id: str,
    slice_num: int,
    *,
    round_num: int | None = None,
    total_slices: int | None = None,
    slice_size: int | None = None,
    items: list[str] | None = None,
    defects: list[dict[str, Any]] | None = None,
    summary: str = "",
    task_id: str | None = None,
) -> dict[str, Any]:
    """Validate and atomically record one windowed digest-verifier slice."""
    root = Path(workspace_root).resolve()
    _, _, reviews_dir, draft_path = _target_paths(root, target_type, target_id)
    state_path, state = _load_target_state(root, target_type, target_id)

    expected_round = int(state["review_round"]) + 1
    if round_num is not None and round_num != expected_round:
        raise ValueError(f"Supplied round={round_num} != active round {expected_round}")
    active_round = expected_round

    if not draft_path.is_file():
        raise ValueError(f"Missing draft file: {draft_path}")
    draft_sha = sha256_file(draft_path)

    val_ok, val_reasons, _ = _validate_validator_json(reviews_dir, active_round, draft_sha)
    if not val_ok:
        raise ValueError("; ".join(val_reasons))

    expected_items, expected_total_slices, effective_slice_size = compute_review_expectation(
        root, target_type, target_id, slice_size=slice_size
    )
    if total_slices is not None and total_slices != expected_total_slices:
        raise ValueError(f"Supplied total_slices={total_slices} != expected {expected_total_slices}")
    if isinstance(slice_num, bool) or not isinstance(slice_num, int) or not (1 <= slice_num <= expected_total_slices):
        raise ValueError(f"slice={slice_num!r} must be within 1..{expected_total_slices}")

    if slice_size is not None and state.get("review_slice_size") != slice_size:
        state["review_slice_size"] = slice_size

    if items is None:
        start_idx = (slice_num - 1) * effective_slice_size
        slice_items = expected_items[start_idx : start_idx + effective_slice_size]
    else:
        if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
            raise ValueError("items must be a list of strings")
        slice_items = [_normalize_item_path(root, x) for x in items]

    norm_defects = [] if defects is None else list(defects)
    if not all(isinstance(d, dict) for d in norm_defects):
        raise ValueError("defects must be a list of objects")

    payload: dict[str, Any] = {
        "round": active_round,
        "slice": slice_num,
        "total_slices": expected_total_slices,
        "timestamp": _now_iso(),
        "draft_sha256": draft_sha,
        "items": slice_items,
        "defects": norm_defects,
        "summary": summary,
    }
    reviews_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(reviews_dir / slice_filename(active_round, slice_num, expected_total_slices), payload)

    state["updated_at"] = _now_iso()
    atomic_write_json(state_path, state)

    effective_task_id = task_id or (state.get("task_id") if isinstance(state.get("task_id"), str) else None)
    _sync_task_event_and_render(
        root,
        effective_task_id,
        target_id,
        "review_slice",
        f"round {active_round} slice {slice_num}/{expected_total_slices} ({len(norm_defects)} defects).",
    )
    return payload


def record_review(
    workspace_root: Path,
    target_type: str,
    target_id: str,
    verdict: str,
    *,
    round_num: int | None = None,
    total_slices: int | None = None,
    slice_size: int | None = None,
    defects: list[dict[str, Any]] | None = None,
    summary: str = "",
    task_id: str | None = None,
) -> dict[str, Any]:
    """Verify round integrity, slice coverage, and record round_<NN>.json + state transition."""
    root = Path(workspace_root).resolve()
    if verdict not in {"PASS", "FAIL"}:
        raise ValueError(f"verdict must be 'PASS' or 'FAIL', got {verdict!r}")

    _, _, reviews_dir, draft_path = _target_paths(root, target_type, target_id)
    state_path, state = _load_target_state(root, target_type, target_id)

    expected_round = int(state["review_round"]) + 1
    if round_num is not None and round_num != expected_round:
        raise ValueError(f"Supplied round={round_num} != active round {expected_round}")
    active_round = expected_round

    if not draft_path.is_file():
        raise ValueError(f"Missing draft file: {draft_path}")
    draft_sha = sha256_file(draft_path)

    val_ok, val_reasons, val_data = _validate_validator_json(reviews_dir, active_round, draft_sha)
    if not val_ok or val_data is None:
        raise ValueError("; ".join(val_reasons))

    threshold, _ = _window_limits(target_type)
    expected_items, expected_total_slices, _ = compute_review_expectation(
        root, target_type, target_id, slice_size=slice_size
    )
    is_windowed = len(expected_items) > threshold

    if total_slices is not None:
        if is_windowed and total_slices != expected_total_slices:
            raise ValueError(
                f"Supplied total_slices={total_slices} != expected {expected_total_slices} for {len(expected_items)} items"
            )
        if not is_windowed and total_slices not in {0, 1}:
            raise ValueError(f"Single-call round expects total_slices of 0 or 1, got {total_slices}")
        recorded_total_slices = total_slices
    else:
        recorded_total_slices = expected_total_slices

    caller_defects = [] if defects is None else list(defects)
    if not all(isinstance(d, dict) for d in caller_defects):
        raise ValueError("defects must be a list of objects")

    slice_defects: list[dict[str, Any]] = []
    if is_windowed:
        slices_ok, slice_reasons, slice_defects = _collect_and_check_slices(
            root,
            reviews_dir,
            active_round,
            expected_items,
            expected_total_slices,
            draft_sha,
            require_zero_defects=(verdict == "PASS"),
        )
        if not slices_ok:
            raise ValueError("; ".join(slice_reasons))

    if verdict == "PASS":
        if caller_defects or slice_defects:
            raise ValueError("Cannot record PASS review when defects are non-empty")
        merged_defects: list[dict[str, Any]] = []
        defect_signature = ""
        stagnant_rounds = 0
        last_defect_signature: str | None = None
        new_stage = "verified"
        if slice_size is not None:
            state["review_slice_size"] = slice_size
    else:
        merged_defects = _merge_and_deduplicate_defects([*slice_defects, *caller_defects])
        defect_signature = _compute_defect_signature(merged_defects)
        prev_sig = state.get("last_defect_signature")
        stagnant_rounds = int(state["stagnant_rounds"]) + 1 if isinstance(prev_sig, str) and prev_sig == defect_signature else 0
        last_defect_signature = defect_signature
        new_stage = "verify_failed"
        state["review_slice_size"] = None

    round_file = reviews_dir / f"round_{active_round:02d}.json"
    raw_val_round = val_data.get("round", state.get("last_validator_round", active_round))
    val_round_int = raw_val_round if isinstance(raw_val_round, int) and not isinstance(raw_val_round, bool) else active_round
    round_record: dict[str, Any] = {
        "round": active_round,
        "timestamp": _now_iso(),
        "draft_sha256": draft_sha,
        "validator_round": val_round_int,
        "validator_ok": True,
        "total_slices": recorded_total_slices,
        "verdict": verdict,
        "defects": merged_defects,
        "defect_signature": defect_signature,
        "summary": summary,
    }
    reviews_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(round_file, round_record)

    state["stage"] = new_stage
    state["review_round"] = active_round
    state["last_review_path"] = _rel_posix(root, round_file)
    state["last_review_verdict"] = verdict
    state["last_review_draft_sha256"] = draft_sha
    state["last_defect_signature"] = last_defect_signature
    state["stagnant_rounds"] = stagnant_rounds
    state["updated_at"] = _now_iso()
    atomic_write_json(state_path, state)

    effective_task_id = task_id or (state.get("task_id") if isinstance(state.get("task_id"), str) else None)
    event_name = "review_pass" if verdict == "PASS" else "review_fail"
    event_detail = (
        f"round {active_round} passed digest-verifier (slices={recorded_total_slices})."
        if verdict == "PASS"
        else f"round {active_round} flagged {len(merged_defects)} defects (stagnant_rounds={stagnant_rounds})."
    )
    _sync_task_event_and_render(
        root,
        effective_task_id,
        target_id,
        event_name,
        event_detail,
        clear_awaiting=(target_type, target_id),
    )
    return {"round_record": round_record, "state": state}


def _find_matching_transcript_sha(
    video_dir: Path,
    recorded_sha: str,
    *,
    has_raw_note: bool,
    allow_asr_promotion: bool,
) -> bool:
    candidates: list[Path] = []
    raw_note = video_dir / "raw_note.md"
    if has_raw_note and raw_note.is_file():
        candidates.append(raw_note)
    if allow_asr_promotion:
        for asr_name in ("transcript_asr.md", "transcript_asr.json"):
            asr_file = video_dir / asr_name
            if asr_file.is_file() and asr_file.stat().st_size > 0:
                candidates.append(asr_file)
    for cand in candidates:
        if sha256_file(cand) == recorded_sha:
            return True
    return False


def _verify_chunks_on_disk(
    video_dir: Path,
    *,
    has_raw_note: bool,
    allow_asr_promotion: bool,
) -> bool:
    chunks_dir = video_dir / "chunks"
    index_data, corrupt = _read_json_dict(chunks_dir / "index.json")
    if corrupt or index_data is None:
        return False
    t_sha = index_data.get("transcript_sha256")
    chunk_count = index_data.get("chunk_count")
    chunks = index_data.get("chunks")
    if (
        not isinstance(t_sha, str)
        or not t_sha
        or isinstance(chunk_count, bool)
        or not isinstance(chunk_count, int)
        or chunk_count < 1
        or not isinstance(chunks, list)
        or len(chunks) != chunk_count
    ):
        return False
    if not _find_matching_transcript_sha(
        video_dir, t_sha, has_raw_note=has_raw_note, allow_asr_promotion=allow_asr_promotion
    ):
        return False
    for entry in chunks:
        if not isinstance(entry, dict) or not isinstance(entry.get("file"), str):
            return False
        fname = entry["file"].strip()
        if not fname or "/" in fname or "\\" in fname or ".." in fname:
            return False
        if not (chunks_dir / fname).is_file():
            return False
    return True


def _scan_completed_visual_passes(video_dir: Path) -> list[int]:
    visuals_dir = video_dir / "visuals"
    if not visuals_dir.is_dir():
        return []
    passes: list[int] = []
    for entry in sorted(visuals_dir.iterdir()):
        if not entry.is_dir():
            continue
        match = _PASS_DIR_RE.fullmatch(entry.name)
        if not match:
            continue
        if any(p.is_file() for p in entry.iterdir()):
            passes.append(int(match.group(1)))
    return passes


def _scan_latest_intact_round(reviews_dir: Path) -> tuple[int, dict[str, Any] | None]:
    if not reviews_dir.is_dir():
        return 0, None
    best_num = 0
    best_data: dict[str, Any] | None = None
    for entry in reviews_dir.iterdir():
        if not entry.is_file():
            continue
        match = _ROUND_FILE_RE.fullmatch(entry.name)
        if not match:
            continue
        r_num = int(match.group(1))
        data, corrupt = _read_json_dict(entry)
        if corrupt or data is None or r_num <= best_num:
            continue
        best_num = r_num
        best_data = data
    return best_num, best_data


def reconstruct_video_state(
    workspace_root: Path,
    video_id: str,
    *,
    refresh: bool = False,
    force_asr: bool = False,
    incomplete_retry: bool = False,
    task_id: str | None = None,
    cleaned_for_task: str | None = None,
    review_slice_size: int | None = None,
    search_dir: Path | None = None,
    scope: Literal["standalone", "direct", "any"] = "standalone",
    list_id: str | None = None,
) -> dict[str, object]:
    """Reconstruct the highest verified video state from disk artifacts."""
    root = Path(workspace_root).resolve()
    _validate_target_id("video", video_id)
    vdir = root / "cache" / video_id
    state = _default_video_state(
        video_id,
        task_id=task_id,
        cleaned_for_task=cleaned_for_task,
        refresh=refresh,
        force_asr=force_asr,
    )
    state["review_slice_size"] = review_slice_size
    state["completed_visual_passes"] = _scan_completed_visual_passes(vdir)

    if not refresh and not force_asr and not incomplete_retry:
        existing_note: Path | None = None
        if list_id is not None and search_dir is None:
            pl_bundle_dir = _load_playlist_bundle_dir_for_id(root, list_id)
            if pl_bundle_dir is not None:
                existing_note = find_video_note(pl_bundle_dir, video_id, scope="direct")
        else:
            eff_dir = Path(search_dir) if search_dir is not None else (root / OUTPUT_DIR_NAME)
            eff_scope: Literal["standalone", "direct", "any"] = (
                "direct" if (list_id is not None and scope == "standalone") else scope
            )
            existing_note = find_video_note(eff_dir, video_id, scope=eff_scope)
        note_status, note_verdict = _read_note_frontmatter(existing_note)
        if existing_note is not None and note_status in {"complete", "partial"}:
            state["stage"] = "published"
            state["published_path"] = _rel_posix(root, existing_note)
            state["verdict"] = note_verdict
            state["digest_status"] = note_status
            return state

    meta_data, meta_corrupt = _read_json_dict(vdir / "metadata.json")
    if meta_corrupt or meta_data is None or not meta_data:
        return state
    if isinstance(meta_data.get("id"), str) and meta_data["id"] != video_id:
        return state

    stage = "metadata"
    raw_note_path = vdir / "raw_note.md"
    has_raw_note = False
    if raw_note_path.is_file():
        try:
            has_raw_note = bool(raw_note_path.read_text(encoding="utf-8", errors="replace").strip())
        except OSError:
            has_raw_note = False

    has_valid_asr = load_valid_asr_cache(vdir / "transcript_asr.json") is not None
    allow_asr_promotion = (not refresh and not incomplete_retry) or force_asr

    if has_raw_note:
        stage = "transcript"
    elif has_valid_asr and allow_asr_promotion:
        stage = "transcript"
        state["transcript_source"] = "faster-whisper"

    if stage == "transcript" and _verify_chunks_on_disk(
        vdir, has_raw_note=has_raw_note, allow_asr_promotion=allow_asr_promotion
    ):
        stage = "chunked"

    reviews_dir = vdir / "reviews"
    max_round, max_round_data = _scan_latest_intact_round(reviews_dir)
    state["review_round"] = max_round

    draft_path = vdir / "digest.draft.md"
    if draft_path.is_file():
        draft_sha = sha256_file(draft_path)
        stage = "staged"
        if max_round >= 1 and max_round_data is not None:
            verdict = max_round_data.get("verdict")
            if verdict == "PASS":
                val_ok, _, _ = _validate_validator_json(reviews_dir, max_round, draft_sha)
                slices_ok = True
                try:
                    expected_items, expected_total_slices, _ = compute_review_expectation(
                        root, "video", video_id, slice_size=review_slice_size
                    )
                except ValueError:
                    expected_items, expected_total_slices = [], 1
                    slices_ok = False
                if slices_ok and expected_total_slices > 1:
                    slices_ok, _, _ = _collect_and_check_slices(
                        root,
                        reviews_dir,
                        max_round,
                        expected_items,
                        expected_total_slices,
                        draft_sha,
                        require_zero_defects=True,
                    )
                    if max_round_data.get("total_slices") != expected_total_slices:
                        slices_ok = False
                if (
                    val_ok
                    and slices_ok
                    and max_round_data.get("validator_ok") is True
                    and max_round_data.get("defects") == []
                    and max_round_data.get("draft_sha256") == draft_sha
                ):
                    stage = "verified"
                    state["last_review_path"] = _rel_posix(root, reviews_dir / f"round_{max_round:02d}.json")
                    state["last_review_verdict"] = "PASS"
                    state["last_review_draft_sha256"] = draft_sha
                else:
                    val_next_ok, _, _ = _validate_validator_json(reviews_dir, max_round + 1, draft_sha)
                    if val_next_ok:
                        stage = "validated"
                        state["last_validator_round"] = max_round + 1
            elif verdict == "FAIL":
                state["last_review_path"] = _rel_posix(root, reviews_dir / f"round_{max_round:02d}.json")
                state["last_review_verdict"] = "FAIL"
                raw_sha = max_round_data.get("draft_sha256")
                state["last_review_draft_sha256"] = raw_sha if isinstance(raw_sha, str) else None
                raw_sig = max_round_data.get("defect_signature")
                state["last_defect_signature"] = raw_sig if isinstance(raw_sig, str) else None
                val_next_ok, _, _ = _validate_validator_json(reviews_dir, max_round + 1, draft_sha)
                if val_next_ok:
                    stage = "validated"
                    state["last_validator_round"] = max_round + 1
                else:
                    stage = "verify_failed"
        else:
            val_ok, _, _ = _validate_validator_json(reviews_dir, 1, draft_sha)
            if val_ok:
                stage = "validated"
                state["last_validator_round"] = 1

    state["stage"] = stage
    return state


def _cleanup_crash_artifacts(workspace_root: Path) -> list[str]:
    """Remove orphan cache temp files (except hf/uv) and recover mid-swap note assets."""
    root = Path(workspace_root).resolve()
    recovered: list[str] = []

    cache_dir = root / "cache"
    if cache_dir.is_dir():
        protected_roots = {cache_dir / "hf", cache_dir / "uv"}
        for dirpath, dirnames, filenames in os.walk(cache_dir):
            cur = Path(dirpath)
            if cur == cache_dir:
                dirnames[:] = [d for d in dirnames if (cur / d) not in protected_roots]
            for fname in filenames:
                if fname.endswith(".tmp"):
                    target = cur / fname
                    try:
                        target.unlink()
                        recovered.append(f"Removed orphan temp file: {_rel_posix(root, target)}")
                    except OSError:
                        pass

    def _recover_swap_dir(parent: Path) -> None:
        if parent.is_symlink() or not parent.is_dir():
            return
        for entry in sorted(parent.iterdir(), key=lambda p: p.name):
            b_match = _BACKUP_DIR_RE.fullmatch(entry.name)
            if b_match:
                target_name = b_match.group(1)
                if not _is_safe_bundle_name(target_name):
                    continue
                if entry.is_symlink():
                    entry.unlink(missing_ok=True)
                    recovered.append(f"Removed symlink backup: {_rel_posix(root, entry)}")
                    continue
                live_dir = parent / target_name
                if not live_dir.exists() and not live_dir.is_symlink():
                    os.replace(entry, live_dir)
                    recovered.append(f"Restored {_rel_posix(root, live_dir)} from {entry.name}")
                else:
                    if not entry.is_symlink() and entry.is_dir():
                        shutil.rmtree(entry, ignore_errors=True)
                    else:
                        entry.unlink(missing_ok=True)
                    recovered.append(f"Removed leftover backup: {_rel_posix(root, entry)}")
                continue
            s_match = _STAGING_DIR_RE.fullmatch(entry.name)
            if s_match:
                if not _is_safe_bundle_name(s_match.group(1)):
                    continue
                if not entry.is_symlink() and entry.is_dir():
                    shutil.rmtree(entry, ignore_errors=True)
                else:
                    entry.unlink(missing_ok=True)
                recovered.append(f"Removed orphan staging: {_rel_posix(root, entry)}")

    output_dir = root / OUTPUT_DIR_NAME
    if not output_dir.is_symlink() and output_dir.is_dir():
        _recover_swap_dir(output_dir)
        for sub in sorted(output_dir.iterdir(), key=lambda p: p.name):
            if sub.name.startswith(".") or sub.is_symlink() or not sub.is_dir():
                continue
            _recover_swap_dir(sub)

    return recovered


def _reconcile_parent_children(workspace_root: Path, task_data: dict[str, Any], recovered: list[str]) -> bool:
    """Reconcile pending/in_progress/awaiting_verification parent entries from child state.json."""
    root = Path(workspace_root).resolve()
    output_dir = root / OUTPUT_DIR_NAME
    task_id = str(task_data["task_id"])
    task_changed = False

    for tgt in task_data.get("targets", []):
        if not isinstance(tgt, dict):
            continue
        kind = tgt.get("kind")
        tid = tgt.get("id")
        if not isinstance(kind, str) or not isinstance(tid, str):
            continue

        if tgt.get("status") in {"pending", "in_progress", "awaiting_verification"}:
            _, child_state_path, _, _ = _target_paths(root, kind, tid)
            child_data, corrupt = _read_json_dict(child_state_path)
            if (
                not corrupt
                and child_data is not None
                and child_data.get("task_id") == task_id
                and child_data.get("stage") in {"published", "preserved_existing"}
            ):
                pub_obj = _resolve_published_path_obj(root, child_data.get("published_path"))
                scope_ok = kind != "video" or (
                    pub_obj is not None and is_standalone_bundle_note(output_dir, pub_obj)
                )
                if scope_ok:
                    tgt["status"] = "done"
                    tgt["note_path"] = child_data.get("published_path")
                    tgt["error"] = None
                    if child_data.get("review_slice_size") is not None:
                        child_data["review_slice_size"] = None
                        child_data["updated_at"] = _now_iso()
                        atomic_write_json(child_state_path, child_data)
                    msg = f"Reconciled {kind} target {tid} from child state ({child_data.get('stage')})."
                    recovered.append(msg)
                    _append_task_event(task_data, tid, "reconciled", msg)
                    task_changed = True

        if kind == "playlist":
            _, pl_state_path, _, _ = _target_paths(root, "playlist", tid)
            pl_raw, pl_corrupt = _read_json_dict(pl_state_path)
            if not pl_corrupt and pl_raw is not None:
                pl_state = _normalize_target_state("playlist", tid, pl_raw)
                pl_bundle_dir = _resolve_playlist_bundle_dir(root, tid, pl_state)
                if pl_bundle_dir is None:
                    continue
                pl_changed = False
                for entry in pl_state["entries"]:
                    if not isinstance(entry, dict):
                        continue
                    vid = entry.get("video_id")
                    if not isinstance(vid, str) or entry.get("status") not in {
                        "pending",
                        "in_progress",
                        "awaiting_verification",
                    }:
                        continue
                    _, v_state_path, _, _ = _target_paths(root, "video", vid)
                    v_data, v_corrupt = _read_json_dict(v_state_path)
                    if (
                        not v_corrupt
                        and v_data is not None
                        and v_data.get("task_id") == task_id
                        and v_data.get("stage") in {"published", "preserved_existing"}
                    ):
                        v_pub_obj = _resolve_published_path_obj(root, v_data.get("published_path"))
                        if v_pub_obj is None or not is_note_inside_bundle_dir(pl_bundle_dir, v_pub_obj):
                            continue
                        _apply_child_to_playlist_entry(
                            entry,
                            note_path=v_data.get("published_path"),
                            verdict=v_data.get("verdict"),
                            digest_status=v_data.get("digest_status"),
                            refresh_blocked=(v_data.get("stage") == "preserved_existing"),
                        )
                        _clear_child_slice_size_if_finished(v_state_path, v_data)
                        msg = f"Reconciled playlist {tid} entry {vid} from child state ({v_data.get('stage')})."
                        recovered.append(msg)
                        _append_task_event(task_data, vid, "reconciled", msg)
                        pl_changed = True
                        task_changed = True
                if pl_changed:
                    pl_state["updated_at"] = _now_iso()
                    atomic_write_json(pl_state_path, pl_state)

    return task_changed


def _evaluate_review_stage_plan(
    workspace_root: Path,
    target_type: str,
    target_id: str,
    state: dict[str, Any],
    *,
    slice_size: int | None,
    list_id: str | None = None,
    mutate: bool = False,
    recovered: list[str] | None = None,
) -> dict[str, Any]:
    """Inspect staged/validated/verify_failed/verified target state and return next_action dict."""
    root = Path(workspace_root).resolve()
    _, state_path, reviews_dir, draft_path = _target_paths(root, target_type, target_id)
    stage = str(state.get("stage", "init"))
    review_round = int(state.get("review_round", 0))
    prefix = "video" if target_type == "video" else "playlist"

    def _base(action: str, **extra: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "next_action": action,
            "target_type": target_type,
            "target_id": target_id,
            "stage": stage,
        }
        if list_id is not None:
            payload["list_id"] = list_id
        payload.update(extra)
        return payload

    if stage == "staged":
        if not draft_path.is_file():
            fallback = "process_video" if target_type == "video" else "draft_playlist"
            return _base(fallback)
        return _base(f"validate_{prefix}", round=review_round + 1)

    if stage == "verify_failed":
        return _base(
            f"repair_{prefix}",
            round=review_round + 1,
            review_path=state.get("last_review_path"),
        )

    if stage == "verified":
        if draft_path.is_file():
            gate_ok, _, _ = verify_publish_gate(root, target_type, target_id, draft_path)
            if gate_ok:
                return _base(f"publish_{prefix}", round=review_round)
            if mutate:
                state["stage"] = "staged"
                state["updated_at"] = _now_iso()
                atomic_write_json(state_path, state)
                if recovered is not None:
                    recovered.append(f"Invalidated stale verified state for {target_id}; routing to validate_{prefix}.")
            return _base(f"validate_{prefix}", round=review_round + 1)
        return _base("process_video" if target_type == "video" else "draft_playlist")

    # stage == "validated"
    if not draft_path.is_file():
        return _base("process_video" if target_type == "video" else "draft_playlist")

    active_round = review_round + 1
    draft_sha = sha256_file(draft_path)
    val_ok, _, _ = _validate_validator_json(reviews_dir, active_round, draft_sha)
    if not val_ok:
        if recovered is not None:
            recovered.append(f"Draft changed or validator missing for {target_id} round {active_round}; re-validating.")
        return _base(f"validate_{prefix}", round=active_round)

    expected_items, expected_total_slices, effective_slice_size = compute_review_expectation(
        root, target_type, target_id, slice_size=slice_size
    )
    if mutate and slice_size is not None and state.get("review_slice_size") != slice_size:
        state["review_slice_size"] = slice_size
        state["updated_at"] = _now_iso()
        atomic_write_json(state_path, state)

    if expected_total_slices <= 1:
        return _base(
            f"verify_{prefix}",
            round=active_round,
            total_slices=1,
            slice_size=effective_slice_size,
            slice_files=[],
        )

    slice_files: list[str] = []
    for s_num in range(1, expected_total_slices + 1):
        s_path = reviews_dir / slice_filename(active_round, s_num, expected_total_slices)
        parsed, s_reasons, _, _ = _validate_slice_file(
            root,
            s_path,
            active_round,
            draft_sha,
            expected_slice=s_num,
            expected_total_slices=expected_total_slices,
        )
        if parsed is None or s_reasons:
            if s_path.exists() and recovered is not None:
                recovered.append(f"Detected invalid/corrupt slice {s_path.name}; rescheduling slice {s_num}.")
            start_idx = (s_num - 1) * effective_slice_size
            return _base(
                f"verify_{prefix}_slice",
                round=active_round,
                slice=s_num,
                total_slices=expected_total_slices,
                slice_size=effective_slice_size,
                slice_items=expected_items[start_idx : start_idx + effective_slice_size],
            )
        slice_files.append(_rel_posix(root, s_path))

    # All slices intact with matching hash; double-check combined item coverage
    slices_ok, _, _ = _collect_and_check_slices(
        root,
        reviews_dir,
        active_round,
        expected_items,
        expected_total_slices,
        draft_sha,
        require_zero_defects=False,
    )
    if not slices_ok:
        return _base(
            f"verify_{prefix}_slice",
            round=active_round,
            slice=1,
            total_slices=expected_total_slices,
            slice_size=effective_slice_size,
            slice_items=expected_items[0:effective_slice_size],
        )

    return _base(
        f"verify_{prefix}",
        round=active_round,
        total_slices=expected_total_slices,
        slice_size=effective_slice_size,
        slice_files=slice_files,
    )


def _evaluate_video_target(
    workspace_root: Path,
    task_data: dict[str, Any],
    video_id: str,
    *,
    slice_size: int | None,
    list_id: str | None = None,
    mutate: bool = False,
    recovered: list[str] | None = None,
) -> dict[str, Any] | None:
    """Return next_action dict for a video target, or None if already done/skipped."""
    root = Path(workspace_root).resolve()
    output_dir = root / OUTPUT_DIR_NAME
    task_id = str(task_data["task_id"])
    options = task_data.get("options", {})
    refresh = bool(options.get("refresh")) if isinstance(options, dict) else False
    force_asr = bool(options.get("force_asr")) if isinstance(options, dict) else False

    pl_bundle_dir = _load_playlist_bundle_dir_for_id(root, list_id) if list_id is not None else None
    if list_id is not None:
        existing_note = find_video_note(pl_bundle_dir, video_id, scope="direct") if pl_bundle_dir is not None else None
    else:
        existing_note = find_video_note(output_dir, video_id, scope="standalone")
    note_status, note_verdict = _read_note_frontmatter(existing_note)
    incomplete_retry = note_status == "incomplete"
    needs_clean = refresh or force_asr or incomplete_retry

    _, state_path, _, _ = _target_paths(root, "video", video_id)
    raw_state, corrupt = _read_json_dict(state_path)
    state = None if (corrupt or raw_state is None) else _normalize_target_state("video", video_id, raw_state)

    stale_finished_state = False
    if state is not None and state.get("task_id") == task_id and state.get("stage") in FINISHED_VIDEO_STAGES:
        pub_obj = _resolve_published_path_obj(root, state.get("published_path"))
        in_scope = (
            pub_obj is not None
            and not pub_obj.is_symlink()
            and pub_obj.is_file()
            and (
                (pl_bundle_dir is not None and is_note_inside_bundle_dir(pl_bundle_dir, pub_obj))
                if list_id is not None
                else is_standalone_bundle_note(output_dir, pub_obj)
            )
        )
        if in_scope:
            return None
        stale_finished_state = True
        if (
            list_id is None
            and (refresh or force_asr)
            and state.get("cleaned_for_task") == task_id
            and pub_obj is not None
            and not pub_obj.is_symlink()
            and pub_obj.is_file()
            and _is_depth3_bundle_note(output_dir, pub_obj)
        ):
            st_stage = str(state.get("stage"))
            st_digest_status = state.get("digest_status")
            if st_stage == "preserved_existing" and existing_note is not None and note_status in {"complete", "partial"}:
                note_rel = _rel_posix(root, existing_note)
                if mutate:
                    new_state = dict(state)
                    new_state["stage"] = "preserved_existing"
                    new_state["task_id"] = task_id
                    new_state["published_path"] = note_rel
                    new_state["verdict"] = note_verdict
                    new_state["digest_status"] = note_status
                    new_state["review_slice_size"] = None
                    new_state["error"] = None
                    new_state["updated_at"] = _now_iso()
                    atomic_write_json(state_path, new_state)
                return {
                    "next_action": "_preserved_existing",
                    "target_type": "video",
                    "target_id": video_id,
                    "note_path": note_rel,
                    "verdict": note_verdict,
                    "digest_status": note_status,
                }
            if st_digest_status in {"complete", "partial"}:
                return {
                    "next_action": "copy_existing_video",
                    "target_type": "video",
                    "target_id": video_id,
                    "list_id": None,
                    "source_note_path": _rel_posix(root, pub_obj),
                    "overwrite": bool(existing_note is not None and existing_note.parent != output_dir),
                    "refresh_blocked": (st_stage == "preserved_existing"),
                }

    if existing_note is not None and note_status in {"complete", "partial"} and not refresh and not force_asr:
        note_rel = _rel_posix(root, existing_note)
        if mutate:
            new_state = (
                _default_video_state(video_id, task_id=task_id)
                if state is None
                else dict(state)
            )
            new_state["task_id"] = task_id
            new_state["stage"] = "skipped_existing"
            new_state["published_path"] = note_rel
            new_state["verdict"] = note_verdict
            new_state["digest_status"] = note_status
            new_state["error"] = None
            new_state["updated_at"] = _now_iso()
            atomic_write_json(state_path, new_state)
        return {
            "next_action": "_skipped_existing",
            "target_type": "video",
            "target_id": video_id,
            "note_path": note_rel,
            "verdict": note_verdict,
            "digest_status": note_status,
        }

    if list_id is None and not refresh and not force_asr:
        ext_note = find_video_note(output_dir, video_id, scope="any", bundles_only=True)
        ext_status, _ = _read_note_frontmatter(ext_note)
        if (
            ext_note is not None
            and ext_status in {"complete", "partial"}
            and not is_standalone_bundle_note(output_dir, ext_note)
        ):
            return {
                "next_action": "copy_existing_video",
                "target_type": "video",
                "target_id": video_id,
                "list_id": None,
                "source_note_path": _rel_posix(root, ext_note),
                "overwrite": bool(existing_note is not None and existing_note.parent != output_dir),
                "refresh_blocked": False,
            }

    if needs_clean:
        if state is None or state.get("cleaned_for_task") != task_id:
            if slice_size is not None:
                _validate_slice_size_value(slice_size, VIDEO_DEFAULT_SLICE_SIZE)
            mode = "retranscribe" if force_asr else "refresh"
            payload: dict[str, Any] = {
                "next_action": "clean_video",
                "target_type": "video",
                "target_id": video_id,
                "mode": mode,
                "stage": state.get("stage") if state else "init",
            }
            if list_id is not None:
                payload["list_id"] = list_id
            return payload

    if (
        state is None
        or state.get("stage") == "failed"
        or stale_finished_state
        or state.get("stage") in FINISHED_VIDEO_STAGES
    ):
        kept_slice_size = state.get("review_slice_size") if state else None
        kept_cleaned = state.get("cleaned_for_task") if state else None
        rebuilt = reconstruct_video_state(
            root,
            video_id,
            refresh=refresh,
            force_asr=force_asr,
            incomplete_retry=incomplete_retry,
            task_id=task_id,
            cleaned_for_task=kept_cleaned,
            review_slice_size=kept_slice_size if isinstance(kept_slice_size, int) else None,
            list_id=list_id,
            scope="direct" if list_id is not None else "standalone",
        )
        if mutate:
            atomic_write_json(state_path, rebuilt)
            if recovered is not None:
                note = (
                    f"Reconstructed corrupt state.json for {video_id} at stage={rebuilt['stage']}"
                    if corrupt
                    else f"Reconstructed missing/failed state.json for {video_id} at stage={rebuilt['stage']}"
                )
                recovered.append(note)
        state = rebuilt
        if state["stage"] in FINISHED_VIDEO_STAGES:
            return None

    if mutate and slice_size is not None and state.get("stage") not in {"staged", "validated", "verify_failed", "verified"}:
        _validate_slice_size_value(slice_size, VIDEO_DEFAULT_SLICE_SIZE)
        if state.get("review_slice_size") != slice_size:
            state["review_slice_size"] = slice_size
            state["updated_at"] = _now_iso()
            atomic_write_json(state_path, state)

    stage = str(state.get("stage", "init"))
    if stage in {"init", "metadata", "transcript", "chunked", "reading", "visuals"}:
        if slice_size is not None:
            _validate_slice_size_value(slice_size, VIDEO_DEFAULT_SLICE_SIZE)
        payload = {
            "next_action": "process_video",
            "target_type": "video",
            "target_id": video_id,
            "stage": stage,
        }
        if list_id is not None:
            payload["list_id"] = list_id
        return payload

    return _evaluate_review_stage_plan(
        root,
        "video",
        video_id,
        state,
        slice_size=slice_size,
        list_id=list_id,
        mutate=mutate,
        recovered=recovered,
    )


def _evaluate_playlist_target(
    workspace_root: Path,
    task_data: dict[str, Any],
    list_id: str,
    *,
    slice_size: int | None,
    mutate: bool = False,
    recovered: list[str] | None = None,
) -> dict[str, Any] | None:
    """Return next_action dict for a playlist target or its pending child videos."""
    root = Path(workspace_root).resolve()
    task_id = str(task_data["task_id"])
    _, pl_state_path, _, _ = _target_paths(root, "playlist", list_id)
    pl_raw, corrupt = _read_json_dict(pl_state_path)
    if corrupt or pl_raw is None:
        return {
            "next_action": "expand_playlist",
            "target_type": "playlist",
            "target_id": list_id,
            "stage": "init",
        }
    pl_state = _normalize_target_state("playlist", list_id, pl_raw)
    if pl_state.get("expanded_for_task") != task_id or pl_state.get("stage") == "init":
        return {
            "next_action": "expand_playlist",
            "target_type": "playlist",
            "target_id": list_id,
            "stage": str(pl_state.get("stage", "init")),
        }

    if pl_state.get("stage") in {"published", "preserved_existing"}:
        return None

    output_dir = root / OUTPUT_DIR_NAME
    pl_bundle_dir = _resolve_playlist_bundle_dir(root, list_id, pl_state)
    options = task_data.get("options", {})
    refresh = bool(options.get("refresh")) if isinstance(options, dict) else False
    force_asr = bool(options.get("force_asr")) if isinstance(options, dict) else False

    entries = pl_state.get("entries", [])
    pl_dirty = False
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        vid = entry.get("video_id")
        status = entry.get("status")
        if status in FINISHED_PLAYLIST_ENTRY_STATUSES or not isinstance(vid, str) or not vid:
            continue
        if status not in {"pending", "in_progress", "awaiting_verification", "failed"}:
            continue
        if status == "failed":
            continue

        in_pl_note = find_video_note(pl_bundle_dir, vid, scope="direct") if pl_bundle_dir is not None else None
        in_pl_status, in_pl_verdict = _read_note_frontmatter(in_pl_note)

        _, v_state_path, _, _ = _target_paths(root, "video", vid)
        v_data, v_corrupt = _read_json_dict(v_state_path)
        v_pub_obj = (
            _resolve_published_path_obj(root, v_data.get("published_path"))
            if (not v_corrupt and v_data is not None)
            else None
        )
        v_same_task_finished = (
            not v_corrupt
            and v_data is not None
            and v_data.get("task_id") == task_id
            and v_data.get("stage") in FINISHED_VIDEO_STAGES
        )
        v_pub_in_pl = (
            pl_bundle_dir is not None
            and v_pub_obj is not None
            and not v_pub_obj.is_symlink()
            and v_pub_obj.is_file()
            and is_note_inside_bundle_dir(pl_bundle_dir, v_pub_obj)
        )

        if v_same_task_finished and v_pub_in_pl and v_data is not None:
            if mutate:
                _apply_child_to_playlist_entry(
                    entry,
                    note_path=v_data.get("published_path"),
                    verdict=v_data.get("verdict"),
                    digest_status=v_data.get("digest_status"),
                    refresh_blocked=(v_data.get("stage") == "preserved_existing"),
                )
                pl_dirty = True
            continue

        if not refresh and not force_asr:
            if in_pl_note is not None and in_pl_status in {"complete", "partial"}:
                if mutate:
                    _apply_child_to_playlist_entry(
                        entry,
                        note_path=_rel_posix(root, in_pl_note),
                        verdict=in_pl_verdict,
                        digest_status="skipped",
                        refresh_blocked=False,
                    )
                    pl_dirty = True
                continue
            ext_note = find_video_note(output_dir, vid, scope="any", bundles_only=True)
            ext_status, _ = _read_note_frontmatter(ext_note)
            ext_in_pl = (
                pl_bundle_dir is not None
                and ext_note is not None
                and is_note_inside_bundle_dir(pl_bundle_dir, ext_note)
            )
            if ext_note is not None and ext_status in {"complete", "partial"} and not ext_in_pl:
                if pl_dirty and mutate:
                    pl_state["updated_at"] = _now_iso()
                    atomic_write_json(pl_state_path, pl_state)
                return {
                    "next_action": "copy_existing_video",
                    "target_type": "video",
                    "target_id": vid,
                    "list_id": list_id,
                    "source_note_path": _rel_posix(root, ext_note),
                    "overwrite": (in_pl_note is not None),
                    "refresh_blocked": False,
                }

        if (
            v_same_task_finished
            and v_data is not None
            and v_data.get("digest_status") in {"complete", "partial"}
            and v_pub_obj is not None
            and not v_pub_obj.is_symlink()
            and v_pub_obj.is_file()
            and _is_depth2_or_depth3_bundle_note(output_dir, v_pub_obj)
            and not v_pub_in_pl
        ):
            if (
                v_data.get("stage") == "preserved_existing"
                and in_pl_note is not None
                and in_pl_status in {"complete", "partial"}
            ):
                if mutate:
                    _apply_child_to_playlist_entry(
                        entry,
                        note_path=_rel_posix(root, in_pl_note),
                        verdict=in_pl_verdict,
                        digest_status=in_pl_status,
                        refresh_blocked=True,
                    )
                    pl_dirty = True
                continue
            if pl_dirty and mutate:
                pl_state["updated_at"] = _now_iso()
                atomic_write_json(pl_state_path, pl_state)
            return {
                "next_action": "copy_existing_video",
                "target_type": "video",
                "target_id": vid,
                "list_id": list_id,
                "source_note_path": _rel_posix(root, v_pub_obj),
                "overwrite": (in_pl_note is not None),
                "refresh_blocked": (v_data.get("stage") == "preserved_existing"),
            }

        video_plan = _evaluate_video_target(
            root,
            task_data,
            vid,
            slice_size=slice_size,
            list_id=list_id,
            mutate=mutate,
            recovered=recovered,
        )
        if video_plan is None:
            _, v_state_path, _, _ = _target_paths(root, "video", vid)
            v_data, v_corrupt = _read_json_dict(v_state_path)
            if mutate and not v_corrupt and v_data is not None:
                _apply_child_to_playlist_entry(
                    entry,
                    note_path=v_data.get("published_path"),
                    verdict=v_data.get("verdict"),
                    digest_status=v_data.get("digest_status"),
                    refresh_blocked=(v_data.get("stage") == "preserved_existing"),
                )
                pl_dirty = True
            continue

        if video_plan["next_action"] == "_skipped_existing":
            if mutate:
                _apply_child_to_playlist_entry(
                    entry,
                    note_path=video_plan["note_path"],
                    verdict=video_plan["verdict"],
                    digest_status="skipped",
                    refresh_blocked=False,
                )
                pl_dirty = True
            continue

        if pl_dirty and mutate:
            pl_state["updated_at"] = _now_iso()
            atomic_write_json(pl_state_path, pl_state)
        return video_plan

    if pl_dirty and mutate:
        pl_state["updated_at"] = _now_iso()
        atomic_write_json(pl_state_path, pl_state)

    # Check if any entry still awaits verification or work before drafting playlist
    blocking_statuses = {"pending", "in_progress", "awaiting_verification"}
    if any(isinstance(e, dict) and e.get("status") in blocking_statuses for e in entries):
        return {
            "next_action": "finalize_task",
            "target_type": "playlist",
            "target_id": list_id,
            "stage": str(pl_state.get("stage")),
        }

    pl_stage = str(pl_state.get("stage", "expanded"))
    if pl_stage in {"expanded", "processing_videos"}:
        if slice_size is not None:
            _validate_slice_size_value(slice_size, PLAYLIST_DEFAULT_SLICE_SIZE)
            if mutate and pl_state.get("review_slice_size") != slice_size:
                pl_state["review_slice_size"] = slice_size
                pl_state["updated_at"] = _now_iso()
                atomic_write_json(pl_state_path, pl_state)
        return {
            "next_action": "draft_playlist",
            "target_type": "playlist",
            "target_id": list_id,
            "stage": pl_stage,
        }

    return _evaluate_review_stage_plan(
        root,
        "playlist",
        list_id,
        pl_state,
        slice_size=slice_size,
        mutate=mutate,
        recovered=recovered,
    )


def _inspect_task_next_step(
    workspace_root: Path,
    task_data: dict[str, Any],
    *,
    slice_size: int | None = None,
    mutate: bool = False,
    recovered: list[str] | None = None,
) -> dict[str, Any]:
    """Compute exact next_action plan for task_data (optionally persisting state updates)."""
    root = Path(workspace_root).resolve()
    task_status = str(task_data.get("status", "in_progress"))
    task_id = str(task_data["task_id"])

    if task_status == "completed":
        return {"next_action": "already_completed", "target_type": None, "target_id": None, "stage": "completed"}
    if task_status == "superseded":
        return {"next_action": "no_active_task", "target_type": None, "target_id": None, "stage": "superseded"}
    if task_status == "blocked":
        reason = task_data.get("blocked_reason")
        if not isinstance(reason, str) or not reason.strip():
            reason = "Task is blocked."
            for ev in reversed(task_data.get("events", [])):
                if isinstance(ev, dict) and ev.get("event") in {"blocked", "error"} and ev.get("detail"):
                    reason = str(ev["detail"])
                    break
        return {
            "next_action": "blocked_task",
            "target_type": None,
            "target_id": task_id,
            "stage": "blocked",
            "blocked_reason": reason,
        }

    task_dirty = False
    raw_targets = [t for t in task_data.get("targets", []) if isinstance(t, dict)]
    ordered_targets = [
        *[t for t in raw_targets if t.get("kind") == "video"],
        *[t for t in raw_targets if t.get("kind") == "playlist"],
    ]
    for tgt in ordered_targets:
        t_status = tgt.get("status")
        kind = tgt.get("kind")
        tid = tgt.get("id")
        if t_status in {"done", "skipped", "failed"} or not isinstance(kind, str) or not isinstance(tid, str):
            continue

        if kind == "video":
            plan = _evaluate_video_target(
                root,
                task_data,
                tid,
                slice_size=slice_size,
                mutate=mutate,
                recovered=recovered,
            )
            if plan is None:
                _, v_state_path, _, _ = _target_paths(root, "video", tid)
                v_data, v_corrupt = _read_json_dict(v_state_path)
                if mutate and not v_corrupt and v_data is not None:
                    tgt["status"] = "skipped" if v_data.get("stage") == "skipped_existing" else "done"
                    tgt["note_path"] = v_data.get("published_path")
                    tgt["error"] = None
                    task_dirty = True
                continue
            if plan["next_action"] == "_skipped_existing":
                if mutate:
                    tgt["status"] = "skipped"
                    tgt["note_path"] = plan["note_path"]
                    tgt["error"] = None
                    task_dirty = True
                continue
            if plan["next_action"] == "_preserved_existing":
                if mutate:
                    tgt["status"] = "done"
                    tgt["note_path"] = plan["note_path"]
                    tgt["error"] = None
                    _append_task_event(
                        task_data,
                        tid,
                        "preserved_existing",
                        f"preserved_existing: {plan.get('verdict') or plan.get('digest_status') or 'ok'} ({plan['note_path']}) (refresh_blocked=true).",
                    )
                    task_dirty = True
                continue
            if task_dirty and mutate:
                task_data["updated_at"] = _now_iso()
                _save_task_and_render(root, task_data)
            return plan

        if kind == "playlist":
            plan = _evaluate_playlist_target(
                root,
                task_data,
                tid,
                slice_size=slice_size,
                mutate=mutate,
                recovered=recovered,
            )
            if plan is None:
                _, pl_state_path, _, _ = _target_paths(root, "playlist", tid)
                pl_data, pl_corrupt = _read_json_dict(pl_state_path)
                if mutate and not pl_corrupt and pl_data is not None:
                    tgt["status"] = "done"
                    tgt["note_path"] = pl_data.get("published_path")
                    tgt["error"] = None
                    task_dirty = True
                continue
            if task_dirty and mutate:
                task_data["updated_at"] = _now_iso()
                _save_task_and_render(root, task_data)
            return plan

    if task_dirty and mutate:
        task_data["updated_at"] = _now_iso()
        _save_task_and_render(root, task_data)

    return {"next_action": "finalize_task", "target_type": None, "target_id": task_id, "stage": task_status}


def _reactivate_pending_and_failed(workspace_root: Path, task_data: dict[str, Any], *, event_name: str) -> bool:
    """Reset failed targets/entries to pending when resuming completed_with_pending or blocked."""
    root = Path(workspace_root).resolve()
    changed = False
    if task_data.get("status") != "in_progress":
        task_data["status"] = "in_progress"
        task_data["blocked_reason"] = None
        changed = True

    unresolved_entry_statuses = {"pending", "in_progress", "awaiting_verification", "failed"}
    for tgt in task_data.get("targets", []):
        if not isinstance(tgt, dict):
            continue
        if tgt.get("status") == "failed":
            tgt["status"] = "pending"
            tgt["error"] = None
            changed = True
        if tgt.get("kind") == "playlist" and isinstance(tgt.get("id"), str):
            _, pl_state_path, _, _ = _target_paths(root, "playlist", tgt["id"])
            pl_raw, pl_corrupt = _read_json_dict(pl_state_path)
            if not pl_corrupt and pl_raw is not None:
                pl_state = _normalize_target_state("playlist", tgt["id"], pl_raw)
                pl_changed = False
                for entry in pl_state["entries"]:
                    if isinstance(entry, dict) and entry.get("status") == "failed":
                        entry["status"] = "pending"
                        entry["error"] = None
                        pl_changed = True
                if pl_changed:
                    if pl_state.get("stage") in {"published", "preserved_existing", "staged", "validated", "verify_failed", "verified"}:
                        pl_state["stage"] = "processing_videos"
                        pl_state["review_slice_size"] = None
                    pl_state["updated_at"] = _now_iso()
                    atomic_write_json(pl_state_path, pl_state)
                    changed = True
                has_unresolved = any(
                    isinstance(e, dict) and e.get("status") in unresolved_entry_statuses
                    for e in pl_state["entries"]
                )
                if (
                    pl_changed
                    or has_unresolved
                    or pl_state.get("stage") not in {"published", "preserved_existing"}
                ) and tgt.get("status") != "in_progress":
                    tgt["status"] = "in_progress"
                    tgt["error"] = None
                    changed = True

    if changed:
        _append_task_event(task_data, str(task_data["task_id"]), event_name, f"Resumed task ({event_name}).")
        _save_task_and_render(root, task_data)
    return changed


def _find_all_tasks(workspace_root: Path) -> list[dict[str, Any]]:
    tasks_dir = _tasks_dir(workspace_root)
    if not tasks_dir.is_dir():
        return []
    tasks: list[dict[str, Any]] = []
    for entry in sorted(tasks_dir.iterdir()):
        if not entry.is_file() or not _TASK_FILE_RE.fullmatch(entry.name):
            continue
        data, corrupt = _read_json_dict(entry)
        if not corrupt and data is not None and isinstance(data.get("task_id"), str):
            tasks.append(data)
    return tasks


def _resolve_task_by_ref(workspace_root: Path, task_ref: str) -> dict[str, Any] | None:
    root = Path(workspace_root).resolve()
    tasks_dir = _tasks_dir(root)
    ref = task_ref.strip()
    if ref.startswith("@[") and ref.endswith("]"):
        ref = ref[2:-1].strip()
    if not ref:
        return None

    candidate = Path(ref)
    paths_to_check = [candidate] if candidate.is_absolute() else [root / candidate, tasks_dir / candidate.name]
    for path in paths_to_check:
        if path.is_file():
            if path.suffix.lower() == ".json":
                data, corrupt = _read_json_dict(path)
                if (
                    corrupt
                    or not isinstance(data, dict)
                    or not isinstance(data.get("task_id"), str)
                    or not data["task_id"].strip()
                    or not isinstance(data.get("md_filename"), str)
                    or not data["md_filename"].strip()
                ):
                    raise ValueError(f"Invalid or corrupt task JSON file: {path}")
                return data
            elif path.suffix.lower() == ".md":
                match = re.match(r"^(TASK-\d{4}-\d{2}-\d{2}-\d{3,})", path.name)
                if match:
                    found = _load_task_by_id(root, match.group(1))
                    if found is not None:
                        return found

    if _TASK_ID_RE.fullmatch(ref):
        return _load_task_by_id(root, ref)

    all_tasks = _find_all_tasks(root)
    prefix_matches = [
        t
        for t in all_tasks
        if str(t.get("task_id", "")).startswith(ref) or str(t.get("md_filename", "")).startswith(ref)
    ]
    if len(prefix_matches) == 1:
        return prefix_matches[0]
    if len(prefix_matches) > 1:
        prefix_matches.sort(key=lambda t: (str(t.get("updated_at", "")), str(t.get("task_id", ""))), reverse=True)
        return prefix_matches[0]
    return None


def _resolve_task_by_input(workspace_root: Path, input_ref: str) -> dict[str, Any] | None:
    parsed = parse_youtube_input(input_ref, expand_watch_playlist=False)
    candidates: list[tuple[str, str]] = []
    if parsed["kind"] == "playlist":
        candidates.append(("playlist", str(parsed["list_id"])))
    else:
        candidates.append(("video", str(parsed["video_id"])))
        if parsed.get("list_id"):
            try:
                candidates.append(("playlist", parse_playlist_id(str(parsed["list_id"]))))
            except ValueError:
                pass

    unfinished = [
        t for t in _find_all_tasks(workspace_root) if t.get("status") in UNFINISHED_TASK_STATUSES
    ]
    unfinished.sort(key=lambda t: (str(t.get("updated_at", "")), str(t.get("task_id", ""))), reverse=True)

    for kind, tid in candidates:
        for task in unfinished:
            for tgt in task.get("targets", []):
                if isinstance(tgt, dict) and tgt.get("kind") == kind and tgt.get("id") == tid:
                    return task
    return None


def resolve_resume(
    workspace_root: Path,
    task_ref: str | None = None,
    input_ref: str | None = None,
    slice_size: int | None = None,
    retry_blocked: bool = False,
) -> dict[str, object]:
    """Recover from crashes/temp files and compute exact deterministic next_action."""
    root = Path(workspace_root).resolve()
    if slice_size is not None:
        _validate_slice_size_value(slice_size, PLAYLIST_DEFAULT_SLICE_SIZE)

    recovered = _cleanup_crash_artifacts(root)

    task_data: dict[str, Any] | None = None
    if task_ref is not None and task_ref.strip():
        task_data = _resolve_task_by_ref(root, task_ref)
    elif input_ref is not None and input_ref.strip():
        task_data = _resolve_task_by_input(root, input_ref)
    else:
        active_run = _load_active_run(root)
        active_id = active_run.get("active_task_id")
        if isinstance(active_id, str) and active_id.strip():
            task_data = _load_task_by_id(root, active_id.strip())

    if task_data is None:
        return {
            "task_id": None,
            "task_md": None,
            "status": None,
            "recovered_notes": recovered,
            "next_action": "no_active_task",
        }

    task_id = str(task_data["task_id"])
    task_md_rel = f"cache/tasks/{task_data['md_filename']}"
    task_json_rel = f"cache/tasks/{task_id}.json"

    if task_data.get("status") == "blocked":
        if retry_blocked:
            _reactivate_pending_and_failed(root, task_data, event_name="retry_blocked")
            _update_active_run(
                root,
                active_task_id=task_id,
                active_task_md=task_md_rel,
                active_task_json=task_json_rel,
            )
            recovered.append(f"Unblocked task {task_id} via --retry-blocked.")
        else:
            plan = _inspect_task_next_step(root, task_data, slice_size=slice_size, mutate=False, recovered=recovered)
            return {
                "task_id": task_id,
                "task_md": task_md_rel,
                "status": "blocked",
                "recovered_notes": recovered,
                **plan,
            }

    if task_data.get("status") == "completed_with_pending":
        _reactivate_pending_and_failed(root, task_data, event_name="resume_pending")
        recovered.append(f"Resumed completed_with_pending task {task_id}.")

    if _reconcile_parent_children(root, task_data, recovered):
        _save_task_and_render(root, task_data)

    plan = _inspect_task_next_step(
        root,
        task_data,
        slice_size=slice_size,
        mutate=True,
        recovered=recovered,
    )
    return {
        "task_id": task_id,
        "task_md": task_md_rel,
        "status": task_data.get("status"),
        "recovered_notes": recovered,
        **plan,
    }


def _md_sanitize(text: object, *, is_table_cell: bool = False) -> str:
    cleaned = str(text if text is not None else "")
    cleaned = cleaned.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    cleaned = cleaned.replace("→", "->").replace("⇒", "->")
    cleaned = _HTML_ENTITY_RE.sub(r"& \1;", cleaned)
    while "---" in cleaned:
        cleaned = cleaned.replace("---", "--")
    cleaned = " ".join(cleaned.split())
    if is_table_cell:
        cleaned = cleaned.replace("|", "\\|")
    return cleaned


def _md_code(val: object, *, is_table_cell: bool = False) -> str:
    cleaned = _md_sanitize(val, is_table_cell=is_table_cell)
    if not cleaned:
        return ""
    if (
        (not _ISO_YEAR_MONTH_RE.fullmatch(cleaned) and _PLAIN_NUM_RE.fullmatch(cleaned))
        or _DOUBLE_QUOTE_RE.fullmatch(cleaned)
        or "`" in cleaned
    ):
        return cleaned
    return f"`{cleaned}`"


def _md_cell(val: object, *, code: bool = False) -> str:
    rendered = _md_code(val, is_table_cell=True) if code else _md_sanitize(val, is_table_cell=True)
    if not rendered:
        return "  "
    return f" {rendered} "


def _describe_next_step(plan: dict[str, Any]) -> tuple[str, str]:
    action = str(plan.get("next_action", "no_active_task"))
    tid = plan.get("target_id")
    tid_tok = _md_code(tid) or "none"
    if action == "clean_video":
        return action, f"Target: {tid_tok} (run `clean-video --mode={plan.get('mode', 'refresh')}`)"
    if action == "expand_playlist":
        return action, f"Target: {tid_tok} (run `expand-playlist` then `playlist-sync`)"
    if action == "process_video":
        return action, f"Target: {tid_tok} (resume video processing from stage {_md_code(plan.get('stage'))})"
    if action in {"validate_video", "validate_playlist"}:
        return action, f"Target: {tid_tok} (run deterministic validator round {plan.get('round', 1)})"
    if action in {"verify_video_slice", "verify_playlist_slice"}:
        return (
            action,
            f"Target: {tid_tok} (dispatch `digest-verifier` round {plan.get('round')} slice {plan.get('slice')}/{plan.get('total_slices')})",
        )
    if action in {"verify_video", "verify_playlist"}:
        return action, f"Target: {tid_tok} (dispatch final `digest-verifier` round {plan.get('round')} and call `record-review`)"
    if action in {"repair_video", "repair_playlist"}:
        rev_path = _md_code(plan.get("review_path") or "reviews/")
        return (
            action,
            f"Target: {tid_tok} (fix defects in {rev_path}, re-run validator, then dispatch `digest-verifier` round {plan.get('round')})",
        )
    if action == "copy_existing_video":
        src_tok = _md_code(plan.get("source_note_path") or "output/")
        return action, f"Target: {tid_tok} (copy existing bundle {src_tok} via `copy-video-bundle`)"
    if action in {"publish_video", "publish_playlist"}:
        return action, f"Target: {tid_tok} (publish verified round {plan.get('round')} to `output/`)"
    if action == "draft_playlist":
        return action, f"Target: {tid_tok} (stage `playlist_digest.draft.md`)"
    if action == "finalize_task":
        return action, f"Target: {tid_tok} (run `finalize-task`)"
    if action == "blocked_task":
        return action, f"Detail: {_md_sanitize(plan.get('blocked_reason') or 'Task is blocked.')}"
    if action == "already_completed":
        return action, "Detail: All targets finished."
    return action, "Detail: No active action pending."


def _build_playlist_rows(workspace_root: Path, list_id: str) -> list[str]:
    root = Path(workspace_root).resolve()
    _, pl_state_path, _, _ = _target_paths(root, "playlist", list_id)
    pl_raw, corrupt = _read_json_dict(pl_state_path)
    rows: list[str] = []
    if corrupt or pl_raw is None:
        rows.append(f"| P |{_md_cell(list_id, code=True)}|{_md_cell('init', code=True)}|  | 0 |  |")
        return rows

    pl_state = _normalize_target_state("playlist", list_id, pl_raw)
    for entry in pl_state.get("entries", []):
        if not isinstance(entry, dict):
            continue
        idx = entry.get("index", "?")
        vid = entry.get("video_id")
        item_label = vid if isinstance(vid, str) and vid else f"unavailable_{idx}"
        entry_status = str(entry.get("status", "pending"))
        verdict = entry.get("verdict")
        output = entry.get("note_path")
        review_round = 0

        if isinstance(vid, str) and vid:
            _, v_state_path, _, _ = _target_paths(root, "video", vid)
            v_data, v_corrupt = _read_json_dict(v_state_path)
            if not v_corrupt and v_data is not None:
                raw_rr = v_data.get("review_round", 0)
                if isinstance(raw_rr, int) and not isinstance(raw_rr, bool):
                    review_round = raw_rr
                if entry_status in {"pending", "in_progress", "awaiting_verification"}:
                    entry_status = str(v_data.get("stage", entry_status))
                if not output and isinstance(v_data.get("last_review_path"), str):
                    output = v_data["last_review_path"]

        rows.append(
            f"|{_md_cell(idx)}|{_md_cell(item_label, code=True)}|{_md_cell(entry_status, code=True)}|{_md_cell(verdict, code=bool(verdict))}|{_md_cell(review_round)}|{_md_cell(output, code=bool(output))}|"
        )

    pl_stage = str(pl_state.get("stage", "init"))
    pl_rr = pl_state.get("review_round", 0)
    pl_out = pl_state.get("published_path") or pl_state.get("last_review_path")
    rows.append(
        f"| P |{_md_cell(list_id, code=True)}|{_md_cell(pl_stage, code=True)}|  |{_md_cell(pl_rr)}|{_md_cell(pl_out, code=bool(pl_out))}|"
    )
    return rows


def render_task_md(workspace_root: Path, task_data: dict[str, object]) -> str:
    """Render deterministic ADR-style Markdown task dossier passing strict Markdown lint."""
    root = Path(workspace_root).resolve()
    task_id = str(task_data["task_id"])
    kind = str(task_data.get("kind", "video"))
    status = str(task_data.get("status", "in_progress"))
    created_at = str(task_data.get("created_at", _now_iso()))
    updated_at = str(task_data.get("updated_at", _now_iso()))
    options = task_data.get("options", {})
    if not isinstance(options, dict):
        options = {}
    refresh = "true" if options.get("refresh") else "false"
    force_asr = "true" if options.get("force_asr") else "false"
    expand_pl = "true" if options.get("expand_watch_playlist") else "false"
    max_dur = int(options.get("max_duration_seconds", 0) or 0)

    plan = _inspect_task_next_step(root, dict(task_data), mutate=False)
    active_item = str(plan.get("target_id") or "none")
    active_stage = str(plan.get("stage") or status)
    state_file = f"cache/tasks/{task_id}.json"

    title = _md_sanitize(task_data.get("title")) or _md_sanitize(task_data.get("slug")) or _md_sanitize(task_id)

    def _yaml_quote(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    h1_line = f"# Task {task_id}: {title}" if title and title != _md_sanitize(task_id) else f"# Task {task_id}"
    lines: list[str] = [
        "---",
        f"task_id: {_yaml_quote(task_id)}",
        f"kind: {_yaml_quote(kind)}",
        f"status: {_yaml_quote(status)}",
        f"created_at: {_yaml_quote(created_at)}",
        f"updated_at: {_yaml_quote(updated_at)}",
        f"refresh: {_yaml_quote(refresh)}",
        f"force_asr: {_yaml_quote(force_asr)}",
        f"active_item: {_yaml_quote(active_item)}",
        f"active_stage: {_yaml_quote(active_stage)}",
        f"state_file: {_yaml_quote(state_file)}",
        "---",
        "",
        h1_line,
        "",
        f'Attach this file (or mention `{task_id}`) and send "tiếp tục" in either harness to resume from the exact checkpoint below.',
        "",
        "## 1. Context & Inputs",
        "",
    ]

    raw_inputs = task_data.get("raw_inputs", [])
    if isinstance(raw_inputs, list) and raw_inputs:
        for idx, raw_in in enumerate(raw_inputs, start=1):
            label = "Source input" if len(raw_inputs) == 1 else f"Source input {idx}"
            in_tok = _md_code(raw_in) or "empty"
            lines.append(f"- {label}: {in_tok}")
    else:
        lines.append("- Source input: none")

    invalid_inputs = task_data.get("invalid_inputs", [])
    if isinstance(invalid_inputs, list):
        for bad in invalid_inputs:
            if isinstance(bad, dict):
                bad_tok = _md_code(bad.get("input", "")) or "empty"
                err_msg = _md_sanitize(bad.get("error", ""))
                lines.append(f"- Invalid input: {bad_tok} ({err_msg})" if err_msg else f"- Invalid input: {bad_tok}")

    lines.append(
        f"- Options: refresh `{refresh}`, force_asr `{force_asr}`, expand_watch_playlist `{expand_pl}`, max_duration_seconds {max_dur}"
    )
    lines.extend(
        [
            "",
            "## 2. Progress Checklist",
            "",
            "| # | Item | Stage | Verdict | Review Round | Output |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )

    row_counter = 0
    targets = task_data.get("targets", [])
    if isinstance(targets, list) and targets:
        for tgt in targets:
            if not isinstance(tgt, dict):
                continue
            t_kind = tgt.get("kind")
            tid = str(tgt.get("id", ""))
            if t_kind == "playlist":
                lines.extend(_build_playlist_rows(root, tid))
                continue

            row_counter += 1
            _, v_state_path, _, _ = _target_paths(root, "video", tid)
            v_data, v_corrupt = _read_json_dict(v_state_path)
            stage_val = str(tgt.get("status", "pending"))
            verdict_val: object = None
            rr_val = 0
            out_val: object = tgt.get("note_path")
            if not v_corrupt and v_data is not None:
                stage_val = str(v_data.get("stage", stage_val))
                verdict_val = v_data.get("verdict")
                raw_rr = v_data.get("review_round", 0)
                if isinstance(raw_rr, int) and not isinstance(raw_rr, bool):
                    rr_val = raw_rr
                if not out_val:
                    out_val = v_data.get("published_path") or v_data.get("last_review_path")
            lines.append(
                f"|{_md_cell(row_counter)}|{_md_cell(tid, code=True)}|{_md_cell(stage_val, code=True)}|{_md_cell(verdict_val, code=bool(verdict_val))}|{_md_cell(rr_val)}|{_md_cell(out_val, code=bool(out_val))}|"
            )
    else:
        lines.append("| 1 |  | `none` |  | 0 |  |")

    action_token, detail_line = _describe_next_step(plan)
    lines.extend(
        [
            "",
            "## 3. Exact Next Step (Auto-Generated)",
            "",
            f"- Action: {_md_code(action_token)}",
            f"- {detail_line}",
            "",
            "## 4. Decisions & Event Log (ADR)",
            "",
        ]
    )

    events = task_data.get("events", [])
    if isinstance(events, list) and events:
        for ev in events:
            if not isinstance(ev, dict):
                continue
            ts = _md_code(ev.get("ts", "")) or "unknown"
            item = _md_code(ev.get("item", "")) or "none"
            ev_name = _md_code(ev.get("event", "")) or "event"
            ev_detail = _md_sanitize(ev.get("detail", ""))
            prefix = f"- {ts} [{item}] {ev_name}"
            lines.append(f"{prefix}: {ev_detail}" if ev_detail else prefix)
    else:
        lines.append("- No events recorded yet.")

    return "\n".join(lines).rstrip("\n") + "\n"


def _next_task_id(workspace_root: Path, date_str: str) -> str:
    tasks_dir = _tasks_dir(workspace_root)
    pattern = re.compile(rf"^TASK-{re.escape(date_str)}-(\d{{3,}})\.json$")
    max_seq = 0
    if tasks_dir.is_dir():
        for entry in tasks_dir.iterdir():
            match = pattern.fullmatch(entry.name)
            if match:
                max_seq = max(max_seq, int(match.group(1)))
    return f"TASK-{date_str}-{max_seq + 1:03d}"


def init_task(
    workspace_root: Path,
    raw_inputs: list[str],
    *,
    refresh: bool = False,
    force_asr: bool = False,
    expand_watch_playlist: bool = False,
    max_duration_seconds: int = 0,
    title: str | None = None,
) -> tuple[int, dict[str, Any]]:
    """Create or reuse/supersede an atomic task and update active_run.json."""
    root = Path(workspace_root).resolve()
    if max_duration_seconds < 0:
        raise ValueError(f"max_duration_seconds must be >= 0, got {max_duration_seconds}")

    options: dict[str, Any] = {
        "refresh": bool(refresh),
        "force_asr": bool(force_asr),
        "expand_watch_playlist": bool(expand_watch_playlist),
        "max_duration_seconds": int(max_duration_seconds),
    }

    targets: list[dict[str, Any]] = []
    invalid_inputs: list[dict[str, str]] = []
    seen_keys: set[tuple[str, str]] = set()

    for raw in raw_inputs:
        try:
            parsed = parse_youtube_input(raw, expand_watch_playlist=bool(expand_watch_playlist))
        except ValueError as exc:
            invalid_inputs.append({"input": raw, "error": str(exc)})
            continue
        p_kind = str(parsed["kind"])
        tid = str(parsed["video_id"] if p_kind == "video" else parsed["list_id"])
        key = (p_kind, tid)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        targets.append(
            {
                "kind": p_kind,
                "id": tid,
                "url": str(parsed["url"]),
                "status": "pending",
                "note_path": None,
                "error": None,
            }
        )

    if not targets:
        return 2, {"status": "invalid_input", "invalid_inputs": invalid_inputs, "task_id": None}

    if len(targets) == 1 and targets[0]["kind"] == "playlist":
        kind = "playlist"
        default_slug = f"playlist-{slugify_title(str(targets[0]['id']))}"
        default_title = f"Playlist {targets[0]['id']}"
    elif len(targets) == 1:
        kind = "video"
        default_slug = slugify_title(str(targets[0]["id"]))
        default_title = f"Video {targets[0]['id']}"
    else:
        kind = "batch"
        default_slug = f"batch-{len(targets)}-items"
        default_title = f"Batch ({len(targets)} targets)"

    target_set = {(str(t["kind"]), str(t["id"])) for t in targets}
    matching_unfinished = [
        t
        for t in _find_all_tasks(root)
        if t.get("status") in UNFINISHED_TASK_STATUSES
        and {(str(x.get("kind")), str(x.get("id"))) for x in t.get("targets", []) if isinstance(x, dict)} == target_set
    ]
    matching_unfinished.sort(key=lambda t: (str(t.get("updated_at", "")), str(t.get("task_id", ""))), reverse=True)

    for candidate in matching_unfinished:
        if candidate.get("options") == options:
            cid = str(candidate["task_id"])
            md_rel = f"cache/tasks/{candidate['md_filename']}"
            json_rel = f"cache/tasks/{cid}.json"
            _save_task_and_render(root, candidate)
            _update_active_run(root, active_task_id=cid, active_task_md=md_rel, active_task_json=json_rel)
            return 0, {
                "status": candidate["status"],
                "task_id": cid,
                "task_json": json_rel,
                "task_md": md_rel,
                "kind": candidate["kind"],
                "reused": True,
                "superseded_task_ids": [],
                "targets": candidate["targets"],
                "invalid_inputs": candidate.get("invalid_inputs", []),
            }

    superseded_ids: list[str] = []
    for candidate in matching_unfinished:
        if candidate.get("options") != options:
            cid = str(candidate["task_id"])
            candidate["status"] = "superseded"
            _append_task_event(candidate, cid, "superseded", "Superseded by new task with updated options.")
            _save_task_and_render(root, candidate)
            superseded_ids.append(cid)

    date_str = _today_date()
    task_id = _next_task_id(root, date_str)
    clean_title = _md_sanitize(title) if title is not None else ""
    slug = slugify_title(clean_title) if clean_title else default_slug
    now = _now_iso()
    md_filename = f"{task_id}_{slug}.md"

    task_data: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "task_id": task_id,
        "slug": slug,
        "title": clean_title or default_title,
        "md_filename": md_filename,
        "kind": kind,
        "status": "in_progress",
        "created_at": now,
        "updated_at": now,
        "options": options,
        "raw_inputs": list(raw_inputs),
        "invalid_inputs": invalid_inputs,
        "targets": targets,
        "blocked_reason": None,
        "events": [
            {
                "ts": now,
                "item": task_id,
                "event": "created",
                "detail": f"Initialized {kind} task with {len(targets)} target(s).",
            }
        ],
    }
    _save_task_and_render(root, task_data)
    md_rel = f"cache/tasks/{md_filename}"
    json_rel = f"cache/tasks/{task_id}.json"
    _update_active_run(
        root,
        active_task_id=task_id,
        active_task_md=md_rel,
        active_task_json=json_rel,
    )
    return 0, {
        "status": "in_progress",
        "task_id": task_id,
        "task_json": json_rel,
        "task_md": md_rel,
        "kind": kind,
        "reused": False,
        "superseded_task_ids": superseded_ids,
        "targets": targets,
        "invalid_inputs": invalid_inputs,
    }


def _playlist_sync(
    workspace_root: Path,
    list_id: str,
    *,
    manifest_path: Path | None = None,
    task_id: str | None = None,
    explicit_stage: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace_root).resolve()
    parse_playlist_id(list_id)
    if explicit_stage is not None and explicit_stage not in PLAYLIST_STAGES:
        raise ValueError(f"Invalid playlist stage: {explicit_stage!r}")

    m_path = manifest_path or (root / "cache" / "playlists" / list_id / "manifest.json")
    manifest, m_corrupt = _read_json_dict(m_path)
    if m_corrupt or manifest is None:
        raise ValueError(f"Missing or corrupt playlist manifest at {m_path}")
    manifest_entries = manifest.get("entries")
    if not isinstance(manifest_entries, list):
        raise ValueError(f"Manifest missing entries list at {m_path}")

    pl_state_path, pl_state = _load_target_state(
        root,
        "playlist",
        list_id,
        create_default=True,
        reset_on_corrupt=True,
        task_id=task_id,
    )
    old_entries = [e for e in pl_state.get("entries", []) if isinstance(e, dict)]
    old_by_vid = {str(e["video_id"]): e for e in old_entries if isinstance(e.get("video_id"), str)}

    refresh = False
    force_asr = False
    if task_id:
        t_data = _load_task_by_id(root, task_id)
        if t_data is not None and isinstance(t_data.get("options"), dict):
            refresh = bool(t_data["options"].get("refresh"))
            force_asr = bool(t_data["options"].get("force_asr"))

    if not old_entries:
        entries_changed = (
            bool(manifest_entries)
            if pl_state.get("stage") in {"published", "preserved_existing"}
            else False
        )
    else:
        old_vids = {str(e["video_id"]) for e in old_entries if isinstance(e.get("video_id"), str)}
        new_vids = {
            str(e["video_id"])
            for e in manifest_entries
            if isinstance(e, dict) and isinstance(e.get("video_id"), str) and YOUTUBE_ID_RE.fullmatch(str(e["video_id"]))
        }
        entries_changed = (new_vids != old_vids) or (len(manifest_entries) != len(old_entries))

    def _entry_row(
        idx: Any,
        vid: str | None,
        title: str,
        url: str | None,
        status: str,
        *,
        verdict: Any = None,
        note_path: Any = None,
        error: Any = None,
        refresh_blocked: bool = False,
    ) -> dict[str, Any]:
        return {
            "index": idx,
            "video_id": vid,
            "title": title,
            "url": url,
            "status": status,
            "verdict": verdict,
            "note_path": note_path,
            "error": error,
            "refresh_blocked": refresh_blocked,
        }

    pl_bundle_dir = _resolve_playlist_bundle_dir(root, list_id, pl_state)
    merged_entries: list[dict[str, Any]] = []
    unavailable_count = 0
    for pos, raw_entry in enumerate(manifest_entries, start=1):
        if not isinstance(raw_entry, dict):
            continue
        idx = raw_entry.get("index", pos)
        raw_vid = raw_entry.get("video_id")
        vid = str(raw_vid) if isinstance(raw_vid, str) and YOUTUBE_ID_RE.fullmatch(raw_vid) else None
        title = str(raw_entry.get("title") or "")
        url = str(raw_entry.get("url") or (f"https://youtu.be/{vid}" if vid else "")) or None

        if vid is None:
            unavailable_count += 1
            merged_entries.append(_entry_row(idx, None, title, url, "unavailable_no_id", error=raw_entry.get("unavailable_reason")))
            continue

        old_e = old_by_vid.get(vid)
        existing_note = find_video_note(pl_bundle_dir, vid, scope="direct") if pl_bundle_dir is not None else None
        note_status, note_verdict = _read_note_frontmatter(existing_note)

        if refresh or force_asr:
            merged_entries.append(_entry_row(idx, vid, title, url, "pending"))
        elif old_e is not None and old_e.get("status") == "awaiting_verification":
            old_np_obj = _resolve_published_path_obj(root, old_e.get("note_path"))
            kept_np = (
                old_e.get("note_path")
                if (
                    pl_bundle_dir is not None
                    and old_np_obj is not None
                    and is_note_inside_bundle_dir(pl_bundle_dir, old_np_obj)
                    and old_np_obj.is_file()
                )
                else None
            )
            merged_entries.append(
                _entry_row(
                    idx,
                    vid,
                    title or str(old_e.get("title") or ""),
                    url or old_e.get("url"),
                    "awaiting_verification",
                    verdict=old_e.get("verdict"),
                    note_path=kept_np,
                    error=old_e.get("error"),
                    refresh_blocked=bool(old_e.get("refresh_blocked", False)),
                )
            )
        elif old_e is not None and old_e.get("status") in {"complete", "partial", "skipped"} and (
            pl_bundle_dir is not None
            and (old_np_obj := _resolve_published_path_obj(root, old_e.get("note_path"))) is not None
            and is_note_inside_bundle_dir(pl_bundle_dir, old_np_obj)
            and not old_np_obj.is_symlink()
            and old_np_obj.is_file()
        ):
            merged_entries.append(
                _entry_row(
                    idx,
                    vid,
                    title or str(old_e.get("title") or ""),
                    url or old_e.get("url"),
                    str(old_e["status"]),
                    verdict=old_e.get("verdict"),
                    note_path=old_e.get("note_path"),
                    error=old_e.get("error"),
                    refresh_blocked=bool(old_e.get("refresh_blocked", False)),
                )
            )
        elif existing_note is not None and note_status in {"complete", "partial"}:
            merged_entries.append(
                _entry_row(idx, vid, title, url, "skipped", verdict=note_verdict, note_path=_rel_posix(root, existing_note))
            )
        else:
            merged_entries.append(_entry_row(idx, vid, title, url, "pending"))

    has_unfinished = any(
        e["status"] in {"pending", "in_progress", "awaiting_verification", "failed"} for e in merged_entries
    )
    if explicit_stage is not None:
        new_stage = explicit_stage
    elif entries_changed or refresh or force_asr or has_unfinished:
        new_stage = "processing_videos" if (entries_changed or refresh or force_asr) else "expanded"
        if entries_changed or refresh or force_asr:
            pl_state["review_slice_size"] = None
    elif pl_state.get("stage") in {"published", "preserved_existing"}:
        new_stage = str(pl_state["stage"])
    else:
        new_stage = "expanded"

    if pl_state.get("bundle_dir") is None and pl_bundle_dir is not None:
        pl_state["bundle_dir"] = _rel_posix(root, pl_bundle_dir)
    if task_id:
        pl_state["task_id"] = task_id
        pl_state["expanded_for_task"] = task_id
    pl_state["title"] = str(manifest.get("title") or pl_state.get("title") or "")
    pl_state["channel"] = str(manifest.get("channel") or pl_state.get("channel") or "")
    pl_state["url"] = str(manifest.get("url") or pl_state.get("url") or f"https://www.youtube.com/playlist?list={list_id}")
    pl_state["stage"] = new_stage
    pl_state["entries"] = merged_entries
    pl_state["entries_changed"] = entries_changed
    pl_state["updated_at"] = _now_iso()
    atomic_write_json(pl_state_path, pl_state)

    effective_task_id = task_id or (pl_state.get("task_id") if isinstance(pl_state.get("task_id"), str) else None)
    _sync_task_event_and_render(
        root,
        effective_task_id,
        list_id,
        "expanded",
        f"{len(merged_entries)} entries found; {unavailable_count} unavailable; entries_changed={str(entries_changed).lower()}.",
    )
    return pl_state


def _finalize_task(
    workspace_root: Path,
    task_id: str,
    *,
    explicit_status: str | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace_root).resolve()
    task_data = _load_task_by_id(root, task_id)
    if task_data is None:
        raise ValueError(f"Task {task_id!r} not found")

    has_pending = False
    for tgt in task_data.get("targets", []):
        if not isinstance(tgt, dict):
            continue
        if tgt.get("status") in {"pending", "in_progress", "awaiting_verification", "failed"}:
            has_pending = True
        if tgt.get("kind") == "playlist" and isinstance(tgt.get("id"), str):
            _, pl_state_path, _, _ = _target_paths(root, "playlist", tgt["id"])
            pl_raw, pl_corrupt = _read_json_dict(pl_state_path)
            if pl_corrupt or pl_raw is None:
                has_pending = True
            else:
                if pl_raw.get("stage") not in {"published", "preserved_existing"}:
                    has_pending = True
                for entry in pl_raw.get("entries", []):
                    if isinstance(entry, dict) and entry.get("status") in {
                        "pending",
                        "in_progress",
                        "awaiting_verification",
                        "failed",
                    }:
                        has_pending = True

    if explicit_status is not None:
        if explicit_status not in {"completed", "completed_with_pending", "blocked"}:
            raise ValueError(f"Unsupported finalize status: {explicit_status!r}")
        if explicit_status == "completed" and has_pending:
            raise ValueError("Cannot finalize task as 'completed' while pending/failed/awaiting_verification targets remain")
        final_status = explicit_status
    else:
        final_status = "completed_with_pending" if has_pending else "completed"

    task_data["status"] = final_status
    task_data["blocked_reason"] = reason if final_status == "blocked" else None
    detail = reason if reason else f"Task finalized as {final_status}."
    _append_task_event(task_data, task_id, final_status, detail)
    _save_task_and_render(root, task_data)

    md_rel = f"cache/tasks/{task_data['md_filename']}"
    json_rel = f"cache/tasks/{task_id}.json"
    if final_status == "completed":
        current_active = _load_active_run(root)
        current_active_id = current_active.get("active_task_id")
        if current_active_id in (None, "", task_id):
            active_run = _update_active_run(
                root,
                active_task_id=None,
                active_task_md=None,
                active_task_json=None,
                last_completed_task_id=task_id,
            )
        else:
            active_run = _update_active_run(
                root,
                active_task_id=str(current_active_id),
                active_task_md=(
                    current_active.get("active_task_md")
                    if isinstance(current_active.get("active_task_md"), str)
                    else None
                ),
                active_task_json=(
                    current_active.get("active_task_json")
                    if isinstance(current_active.get("active_task_json"), str)
                    else None
                ),
                last_completed_task_id=task_id,
            )
    else:
        active_run = _update_active_run(
            root,
            active_task_id=task_id,
            active_task_md=md_rel,
            active_task_json=json_rel,
        )

    return {"task_id": task_id, "status": final_status, "task_md": md_rel, "active_run": active_run}


# ---------------------------------------------------------------------------
# CLI subcommands
# ---------------------------------------------------------------------------


def _parse_json_or_stdin(raw: str, label: str) -> Any:
    text = sys.stdin.read() if raw == "-" else raw
    try:
        return json.loads(text)
    except ValueError as exc:
        raise ValueError(f"Invalid JSON for {label}: {exc}") from exc


def _resolve_items_arg(args: argparse.Namespace) -> list[str] | None:
    if getattr(args, "items_json", None) is not None:
        parsed = _parse_json_or_stdin(args.items_json, "--items-json")
    elif getattr(args, "items_file", None) is not None:
        parsed = _parse_json_or_stdin(Path(args.items_file).read_text(encoding="utf-8"), "--items-file")
    elif getattr(args, "items", None) is not None:
        raw = str(args.items).strip()
        return [part.strip() for part in raw.split(",") if part.strip()] if raw else []
    else:
        return None
    if not isinstance(parsed, list) or not all(isinstance(x, str) for x in parsed):
        raise ValueError("items payload must be a JSON array of strings")
    return parsed


def _resolve_defects_arg(args: argparse.Namespace) -> list[dict[str, Any]]:
    if getattr(args, "defects_json", None) is not None:
        parsed = _parse_json_or_stdin(args.defects_json, "--defects-json")
    elif getattr(args, "defects_file", None) is not None:
        parsed = _parse_json_or_stdin(Path(args.defects_file).read_text(encoding="utf-8"), "--defects-file")
    else:
        return []
    if not isinstance(parsed, list) or not all(isinstance(x, dict) for x in parsed):
        raise ValueError("defects payload must be a JSON array of objects")
    return parsed


def _resolve_target_pair(args: argparse.Namespace) -> tuple[str, str]:
    video_id = getattr(args, "video_id", None)
    list_id = getattr(args, "list_id", None)
    target_id = getattr(args, "target_id", None)
    target_type = getattr(args, "target_type", None)

    if video_id and list_id:
        raise ValueError("Cannot pass both --video-id and --list-id")
    if video_id:
        if target_type == "playlist" or (target_id and target_id != video_id):
            raise ValueError("--video-id conflicts with --target-type/--target-id")
        return "video", _validate_target_id("video", video_id)
    if list_id:
        if target_type == "video" or (target_id and target_id != list_id):
            raise ValueError("--list-id conflicts with --target-type/--target-id")
        return "playlist", _validate_target_id("playlist", list_id)

    resolved_type = target_type or "video"
    if not target_id:
        raise ValueError("Missing target ID (--target-id, --video-id, or --list-id)")
    return resolved_type, _validate_target_id(resolved_type, target_id)


def _cmd_init_task(ws: Path, args: argparse.Namespace) -> int:
    code, payload = init_task(
        ws,
        args.input,
        refresh=args.refresh,
        force_asr=args.force_asr,
        expand_watch_playlist=args.expand_watch_playlist,
        max_duration_seconds=args.max_duration_seconds,
        title=args.title,
    )
    print(json.dumps(payload, ensure_ascii=False))
    return code


def _cmd_resolve_resume(ws: Path, args: argparse.Namespace) -> int:
    payload = resolve_resume(
        ws,
        task_ref=args.task,
        input_ref=args.input,
        slice_size=args.slice_size,
        retry_blocked=args.retry_blocked,
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def _cmd_video_status(ws: Path, args: argparse.Namespace) -> int:
    vid = _validate_target_id("video", args.video_id)
    _, state_path, _, _ = _target_paths(ws, "video", vid)
    data, corrupt = _read_json_dict(state_path)
    if corrupt:
        print(json.dumps({"exists": True, "corrupt": True, "video_id": vid}, ensure_ascii=False))
        return 1
    if data is None:
        print(json.dumps({"exists": False, "corrupt": False, "video_id": vid, "stage": None}, ensure_ascii=False))
        return 0
    print(json.dumps({"exists": True, "corrupt": False, **data}, ensure_ascii=False))
    return 0


def _cmd_video_set(ws: Path, args: argparse.Namespace) -> int:
    vid = _validate_target_id("video", args.video_id)
    if args.stage is not None and args.stage not in VIDEO_STAGES:
        raise ValueError(f"Invalid video stage: {args.stage!r}")
    state_path, state = _load_target_state(ws, "video", vid, create_default=True, task_id=args.task_id)
    if args.stage is not None:
        state["stage"] = args.stage
        if args.stage in {"published", "preserved_existing"}:
            state["review_slice_size"] = None
    if args.task_id is not None:
        state["task_id"] = args.task_id
    if args.cleaned_for_task is not None:
        state["cleaned_for_task"] = args.cleaned_for_task
    if args.refresh is not None:
        state["refresh"] = args.refresh
    if args.force_asr is not None:
        state["force_asr"] = args.force_asr
    if args.add_visual_pass is not None:
        if args.add_visual_pass < 1:
            raise ValueError("--add-visual-pass must be >= 1")
        passes = set(state["completed_visual_passes"])
        passes.add(args.add_visual_pass)
        state["completed_visual_passes"] = sorted(passes)
    if args.transcript_source is not None:
        state["transcript_source"] = args.transcript_source
    if args.published_path is not None:
        state["published_path"] = _normalize_item_path(ws, args.published_path)
    if args.verdict is not None:
        state["verdict"] = args.verdict
    if args.digest_status is not None:
        state["digest_status"] = args.digest_status
    if args.error is not None:
        state["error"] = args.error or None
    state["updated_at"] = _now_iso()
    atomic_write_json(state_path, state)

    effective_task_id = args.task_id or (state.get("task_id") if isinstance(state.get("task_id"), str) else None)
    ev_name = args.event or ("failed" if args.stage == "failed" else None)
    ev_detail = args.detail or (state.get("error") or "Video failed." if args.stage == "failed" else f"Stage={state['stage']}.")
    _sync_task_event_and_render(ws, effective_task_id, vid, ev_name, ev_detail)
    print(json.dumps(state, ensure_ascii=False))
    return 0


def _cmd_playlist_sync(ws: Path, args: argparse.Namespace) -> int:
    payload = _playlist_sync(
        ws,
        args.list_id,
        manifest_path=args.manifest,
        task_id=args.task_id,
        explicit_stage=args.stage,
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def _cmd_playlist_update_item(ws: Path, args: argparse.Namespace) -> int:
    list_id = parse_playlist_id(args.list_id)
    pl_state_path, pl_state = _load_target_state(ws, "playlist", list_id)

    if args.status is not None and args.status not in PLAYLIST_ENTRY_STATUSES:
        raise ValueError(f"Invalid playlist entry status: {args.status!r}")
    if args.stage is not None and args.stage not in PLAYLIST_STAGES:
        raise ValueError(f"Invalid playlist stage: {args.stage!r}")

    if args.video_id is not None or args.index is not None:
        matches: list[dict[str, Any]] = []
        for entry in pl_state["entries"]:
            if not isinstance(entry, dict):
                continue
            if args.index is not None and entry.get("index") != args.index:
                continue
            if args.video_id is not None and entry.get("video_id") != args.video_id:
                continue
            matches.append(entry)
        if not matches:
            raise ValueError(f"No matching entry found in playlist {list_id}")
        norm_note = (
            (_normalize_item_path(ws, args.note_path) if args.note_path else None)
            if args.note_path is not None
            else None
        )
        for matched in matches:
            if args.status is not None:
                matched["status"] = args.status
            if args.verdict is not None:
                matched["verdict"] = args.verdict
            if args.note_path is not None:
                matched["note_path"] = norm_note
            if args.error is not None:
                matched["error"] = args.error or None
            if args.refresh_blocked is not None:
                matched["refresh_blocked"] = args.refresh_blocked

    if args.stage is not None:
        pl_state["stage"] = args.stage
        if args.stage in {"published", "preserved_existing"}:
            pl_state["review_slice_size"] = None
    if args.published_path is not None:
        pl_state["published_path"] = _normalize_item_path(ws, args.published_path) if args.published_path else None
    pl_state["updated_at"] = _now_iso()
    atomic_write_json(pl_state_path, pl_state)

    effective_task_id = args.task_id or (pl_state.get("task_id") if isinstance(pl_state.get("task_id"), str) else None)
    item_label = args.video_id or (f"index_{args.index}" if args.index is not None else list_id)
    ev_name = args.status if args.status in {"failed", "awaiting_verification"} else None
    ev_detail = args.error or f"Playlist entry marked {args.status}."
    _sync_task_event_and_render(ws, effective_task_id, item_label, ev_name, ev_detail)
    print(json.dumps(pl_state, ensure_ascii=False))
    return 0


def _cmd_target_set(ws: Path, args: argparse.Namespace) -> int:
    if args.status not in TARGET_STATUSES:
        raise ValueError(f"Invalid target status: {args.status!r}")
    task_data = _load_task_by_id(ws, args.task_id)
    if task_data is None:
        raise ValueError(f"Task {args.task_id!r} not found")
    _validate_target_id(args.target_type, args.target_id)
    matched: dict[str, Any] | None = None
    for tgt in task_data.get("targets", []):
        if isinstance(tgt, dict) and tgt.get("kind") == args.target_type and tgt.get("id") == args.target_id:
            matched = tgt
            break
    if matched is None:
        raise ValueError(f"Target {(args.target_type, args.target_id)} not found in {args.task_id}")

    matched["status"] = args.status
    if args.note_path is not None:
        matched["note_path"] = _normalize_item_path(ws, args.note_path) if args.note_path else None
    if args.error is not None:
        matched["error"] = args.error or None
    if args.event:
        _append_task_event(task_data, args.target_id, args.event, args.detail or f"Target status={args.status}.")
    elif args.status in {"failed", "awaiting_verification"}:
        _append_task_event(
            task_data,
            args.target_id,
            args.status,
            args.detail or matched.get("error") or f"Target marked {args.status}.",
        )
    else:
        task_data["updated_at"] = _now_iso()
    _save_task_and_render(ws, task_data)
    print(json.dumps(task_data, ensure_ascii=False))
    return 0


def _cmd_record_review_slice(ws: Path, args: argparse.Namespace) -> int:
    target_type, target_id = _resolve_target_pair(args)
    items = _resolve_items_arg(args)
    defects = _resolve_defects_arg(args)
    payload = record_review_slice(
        ws,
        target_type,
        target_id,
        args.slice,
        round_num=args.round,
        total_slices=args.total_slices,
        slice_size=args.slice_size,
        items=items,
        defects=defects,
        summary=args.summary,
        task_id=args.task_id,
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def _cmd_record_review(ws: Path, args: argparse.Namespace) -> int:
    target_type, target_id = _resolve_target_pair(args)
    defects = _resolve_defects_arg(args)
    payload = record_review(
        ws,
        target_type,
        target_id,
        args.verdict,
        round_num=args.round,
        total_slices=args.total_slices,
        slice_size=args.slice_size,
        defects=defects,
        summary=args.summary,
        task_id=args.task_id,
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def _cmd_log_event(ws: Path, args: argparse.Namespace) -> int:
    task_data = _load_task_by_id(ws, args.task_id)
    if task_data is None:
        raise ValueError(f"Task {args.task_id!r} not found")
    _append_task_event(task_data, args.item, args.event, args.detail)
    _save_task_and_render(ws, task_data)
    print(json.dumps({"task_id": args.task_id, "event": task_data["events"][-1]}, ensure_ascii=False))
    return 0


def _cmd_finalize_task(ws: Path, args: argparse.Namespace) -> int:
    payload = _finalize_task(
        ws,
        args.task_id,
        explicit_status=args.status,
        reason=args.reason,
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def _cmd_list_tasks(ws: Path, args: argparse.Namespace) -> int:
    tasks = _find_all_tasks(ws)
    if args.status is not None:
        tasks = [t for t in tasks if t.get("status") == args.status]
    active_run = _load_active_run(ws)
    summary_list = [
        {
            "task_id": t["task_id"],
            "kind": t.get("kind"),
            "status": t.get("status"),
            "slug": t.get("slug"),
            "md_path": f"cache/tasks/{t.get('md_filename')}",
            "json_path": f"cache/tasks/{t['task_id']}.json",
            "created_at": t.get("created_at"),
            "updated_at": t.get("updated_at"),
            "targets_count": len(t.get("targets", [])) if isinstance(t.get("targets"), list) else 0,
        }
        for t in tasks
    ]
    print(json.dumps({"active_run": active_run, "tasks": summary_list}, ensure_ascii=False))
    return 0


_DISPATCH: dict[str, Callable[[Path, argparse.Namespace], int]] = {
    "init-task": _cmd_init_task,
    "resolve-resume": _cmd_resolve_resume,
    "video-status": _cmd_video_status,
    "video-set": _cmd_video_set,
    "playlist-sync": _cmd_playlist_sync,
    "playlist-update-item": _cmd_playlist_update_item,
    "target-set": _cmd_target_set,
    "record-review-slice": _cmd_record_review_slice,
    "record-review": _cmd_record_review,
    "log-event": _cmd_log_event,
    "finalize-task": _cmd_finalize_task,
    "list-tasks": _cmd_list_tasks,
}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Atomic checkpoint state machine and ADR dossier CLI.")
    parser.add_argument(
        "--workspace-root",
        type=Path,
        default=None,
        help="Optional workspace root override (defaults to discovered workspace root).",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_init = sub.add_parser("init-task", help="Initialize or reuse a video/playlist/batch task.")
    p_init.add_argument("--input", action="append", required=True, help="YouTube URL or ID (repeatable).")
    p_init.add_argument("--refresh", action="store_true", help="Refresh existing complete/partial notes.")
    p_init.add_argument("--force-asr", action="store_true", help="Force ASR retranscribe from audio.")
    p_init.add_argument("--expand-watch-playlist", action="store_true", help="Expand watch URLs with list= as playlists.")
    p_init.add_argument("--max-duration-seconds", type=int, default=0, help="Duration cap in seconds (0 = unlimited).")
    p_init.add_argument("--title", default=None, help="Optional human-readable task title.")

    p_res = sub.add_parser("resolve-resume", help="Recover crash artifacts and compute exact next_action.")
    p_res.add_argument("--task", default=None, help="Explicit task JSON/MD path, basename, ID, or prefix.")
    p_res.add_argument("--input", default=None, help="YouTube URL or ID matching an unfinished task.")
    p_res.add_argument("--slice-size", type=int, default=None, help="Optional bounded review slice size.")
    p_res.add_argument("--retry-blocked", action="store_true", help="Unblock and resume a blocked task.")

    p_vs = sub.add_parser("video-status", help="Inspect per-video state.json.")
    p_vs.add_argument("--video-id", required=True, help="11-character YouTube video ID.")

    p_vset = sub.add_parser("video-set", help="Atomically update per-video state.json.")
    p_vset.add_argument("--video-id", required=True, help="11-character YouTube video ID.")
    p_vset.add_argument("--stage", default=None, help="Video stage.")
    p_vset.add_argument("--task-id", default=None, help="Owning TASK-... ID.")
    p_vset.add_argument("--cleaned-for-task", default=None, help="TASK-... ID that cleaned this video.")
    p_vset.add_argument("--refresh", action=argparse.BooleanOptionalAction, default=None)
    p_vset.add_argument("--force-asr", action=argparse.BooleanOptionalAction, default=None)
    p_vset.add_argument("--add-visual-pass", type=int, default=None, help="Completed visual pass number.")
    p_vset.add_argument("--transcript-source", default=None, help="Transcript source label.")
    p_vset.add_argument("--published-path", default=None, help="Published note path.")
    p_vset.add_argument("--verdict", default=None, help="Digest verdict.")
    p_vset.add_argument("--digest-status", default=None, help="Digest status.")
    p_vset.add_argument("--error", default=None, help="Error string (empty string clears).")
    p_vset.add_argument("--event", default=None, help="Optional ADR event name.")
    p_vset.add_argument("--detail", default=None, help="Optional ADR event detail.")

    p_ps = sub.add_parser("playlist-sync", help="Merge manifest.json into playlist state.json.")
    p_ps.add_argument("--list-id", required=True, help="YouTube playlist ID.")
    p_ps.add_argument("--manifest", type=Path, default=None, help="Optional manifest.json path.")
    p_ps.add_argument("--task-id", default=None, help="Owning TASK-... ID.")
    p_ps.add_argument("--stage", default=None, help="Optional explicit playlist stage.")

    p_pu = sub.add_parser("playlist-update-item", help="Update a playlist entry or stage.")
    p_pu.add_argument("--list-id", required=True, help="YouTube playlist ID.")
    p_pu.add_argument("--video-id", default=None, help="Entry video ID.")
    p_pu.add_argument("--index", type=int, default=None, help="Entry 1-based index.")
    p_pu.add_argument("--status", default=None, help="Playlist entry status.")
    p_pu.add_argument("--verdict", default=None, help="Entry verdict.")
    p_pu.add_argument("--note-path", default=None, help="Entry published note path.")
    p_pu.add_argument("--error", default=None, help="Entry error string (empty clears).")
    p_pu.add_argument("--refresh-blocked", action=argparse.BooleanOptionalAction, default=None)
    p_pu.add_argument("--stage", default=None, help="Playlist-level stage.")
    p_pu.add_argument("--published-path", default=None, help="Playlist published note path.")
    p_pu.add_argument("--task-id", default=None, help="Owning TASK-... ID.")

    p_ts = sub.add_parser("target-set", help="Update a target entry inside task.json.")
    p_ts.add_argument("--task-id", required=True, help="TASK-... ID.")
    p_ts.add_argument("--target-type", choices=("video", "playlist"), required=True)
    p_ts.add_argument("--target-id", required=True, help="Target video or playlist ID.")
    p_ts.add_argument("--status", required=True, help="Target status.")
    p_ts.add_argument("--note-path", default=None, help="Target note path.")
    p_ts.add_argument("--error", default=None, help="Target error (empty clears).")
    p_ts.add_argument("--event", default=None, help="Optional ADR event name.")
    p_ts.add_argument("--detail", default=None, help="Optional ADR event detail.")

    p_rs = sub.add_parser("record-review-slice", help="Record one windowed digest-verifier slice.")
    p_rs.add_argument("--target-type", choices=("video", "playlist"), default=None)
    p_rs.add_argument("--target-id", default=None)
    p_rs.add_argument("--video-id", default=None)
    p_rs.add_argument("--list-id", default=None)
    p_rs.add_argument("--slice", type=int, required=True)
    p_rs.add_argument("--round", type=int, default=None)
    p_rs.add_argument("--total-slices", type=int, default=None)
    p_rs.add_argument("--slice-size", type=int, default=None)
    items_grp = p_rs.add_mutually_exclusive_group()
    items_grp.add_argument("--items", default=None, help="Comma-separated audited item paths.")
    items_grp.add_argument("--items-json", default=None, help="JSON array of item paths (or '-').")
    items_grp.add_argument("--items-file", type=Path, default=None, help="Path to JSON array of item paths.")
    defects_rs = p_rs.add_mutually_exclusive_group()
    defects_rs.add_argument("--defects-json", default=None, help="JSON array of defect objects (or '-').")
    defects_rs.add_argument("--defects-file", type=Path, default=None, help="Path to JSON array of defect objects.")
    p_rs.add_argument("--summary", default="", help="Slice review summary.")
    p_rs.add_argument("--task-id", default=None, help="Optional owning TASK-... ID.")

    p_rr = sub.add_parser("record-review", help="Record final round_<NN>.json review verdict.")
    p_rr.add_argument("--target-type", choices=("video", "playlist"), default=None)
    p_rr.add_argument("--target-id", default=None)
    p_rr.add_argument("--video-id", default=None)
    p_rr.add_argument("--list-id", default=None)
    p_rr.add_argument("--verdict", choices=("PASS", "FAIL"), required=True)
    p_rr.add_argument("--round", type=int, default=None)
    p_rr.add_argument("--total-slices", type=int, default=None)
    p_rr.add_argument("--slice-size", type=int, default=None)
    defects_rr = p_rr.add_mutually_exclusive_group()
    defects_rr.add_argument("--defects-json", default=None, help="JSON array of defect objects (or '-').")
    defects_rr.add_argument("--defects-file", type=Path, default=None, help="Path to JSON array of defect objects.")
    p_rr.add_argument("--summary", default="", help="Final round review summary.")
    p_rr.add_argument("--task-id", default=None, help="Optional owning TASK-... ID.")

    p_log = sub.add_parser("log-event", help="Append an ADR event to task.json and re-render .md.")
    p_log.add_argument("--task-id", required=True)
    p_log.add_argument("--item", required=True)
    p_log.add_argument("--event", required=True)
    p_log.add_argument("--detail", required=True)

    p_fin = sub.add_parser("finalize-task", help="Finalize task status and update active_run.json.")
    p_fin.add_argument("--task-id", required=True)
    p_fin.add_argument("--status", choices=("completed", "completed_with_pending", "blocked"), default=None)
    p_fin.add_argument("--reason", default=None, help="Optional reason (stored when blocked).")

    p_list = sub.add_parser("list-tasks", help="List tasks and active_run.json summary.")
    p_list.add_argument("--status", choices=sorted(TASK_STATUSES), default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for run_state.py."""
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    ws = (
        Path(args.workspace_root).resolve()
        if args.workspace_root is not None
        else find_workspace_root(Path(__file__))
    )
    ensure_workspace_tmpdir(ws)

    handler = _DISPATCH[args.subcommand]
    try:
        return handler(ws, args)
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
