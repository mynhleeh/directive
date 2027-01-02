"""Create isolated resource copies and deterministic fixture hash records."""

from __future__ import annotations

from collections.abc import Mapping
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil


def copy_resource_to_fixture(source_root: Path, resource_id: str, fixture_root: Path) -> Path:
    """Copy one contained resource into a fresh fixture directory without symlinks."""
    relative = PurePosixPath(resource_id.replace("\\", "/"))
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise ValueError("resource_id must be a non-empty relative path")
    root = source_root.resolve()
    candidate = root
    for part in relative.parts:
        candidate /= part
        if candidate.is_symlink():
            raise ValueError("fixture resources must not contain symlinks")
    source = candidate.resolve(strict=True)
    if not source.is_relative_to(root) or not (source.is_file() or source.is_dir()):
        raise ValueError("resource_id must resolve to a file or directory inside source_root")
    entries = [source, *source.rglob("*")] if source.is_dir() else [source]
    if any(entry.is_symlink() for entry in entries):
        raise ValueError("fixture resources must not contain symlinks")

    destination_root = fixture_root.resolve()
    destination = destination_root / Path(*relative.parts)
    if destination.exists():
        raise FileExistsError(destination)
    destination_root.mkdir(parents=True, exist_ok=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, destination, symlinks=False)
    else:
        shutil.copy2(source, destination)
    return destination


def snapshot_tree(root: Path, *, exclude: tuple[str, ...] = (".git",)) -> dict[str, str]:
    """Hash regular workspace files, excluding Git metadata by default."""
    base = root.resolve(strict=True)
    excluded = set(exclude)
    snapshot: dict[str, str] = {}
    for path in sorted(base.rglob("*")):
        relative = path.relative_to(base)
        if excluded.intersection(relative.parts):
            continue
        if path.is_symlink():
            raise ValueError("workspace snapshots do not follow symlinks")
        if path.is_file():
            snapshot[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return snapshot


def assert_only_allowed_changes(
    before: Mapping[str, str], after: Mapping[str, str], allowed_paths: list[str]
) -> None:
    """Raise when a changed file is outside an exact path or allowed directory."""
    allowed: list[str] = []
    for item in allowed_paths:
        relative = PurePosixPath(item.replace("\\", "/"))
        if not item.strip() or relative.is_absolute() or ".." in relative.parts:
            raise ValueError("allowed paths must be non-empty and relative")
        allowed.append(relative.as_posix().rstrip("/"))
    changed = {
        path
        for path in set(before) | set(after)
        if before.get(path) != after.get(path)
    }
    unexpected = sorted(
        path
        for path in changed
        if not any(path == prefix or path.startswith(prefix + "/") for prefix in allowed)
    )
    if unexpected:
        raise ValueError("workspace changes outside the allowed paths: " + ", ".join(unexpected))


def fixture_hashes(before: Mapping[str, str], after: Mapping[str, str]) -> dict[str, str]:
    """Hash sorted before/after snapshots and their canonical changed-path map."""
    def digest(value: object) -> str:
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    changed = {
        path: {"before": before.get(path), "after": after.get(path)}
        for path in sorted(set(before) | set(after))
        if before.get(path) != after.get(path)
    }
    return {
        "before_sha256": digest(dict(before)),
        "after_sha256": digest(dict(after)),
        "diff_sha256": digest(changed),
    }
