"""Sparse blobless Git checkout and safe skill installation."""

from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
from typing import Dict, Iterator, List, Optional, Sequence, Tuple
import uuid

from skills.scripts.skills_sync_lib.sources import SourceSpec

SKILL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\Z")
FULL_SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")


@dataclass(frozen=True)
class InstallResult:
    """Outcome of installing (or dry-running) one skill directory."""

    source_id: str
    skill_name: str
    dest_path: Path
    status: str  # "installed" | "would-install" | "would-overwrite" | "skipped-exists"
    commit: Optional[str] = None


def _remove_readonly(func, path, _exc_info) -> None:
    os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)
    func(path)


def _path_present(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _remove_backup_path(path: Path) -> None:
    if not _path_present(path):
        return
    if path.is_symlink() or not path.is_dir():
        path.unlink()
    else:
        rmtree_force(path)


def rmtree_force(path: Path) -> None:
    """Remove a directory tree, clearing read-only attributes used by Git packs on Windows."""
    if not path.exists() and not path.is_symlink():
        return
    if sys_has_onexc():
        shutil.rmtree(path, onexc=_remove_readonly)
    else:
        shutil.rmtree(path, onerror=_remove_readonly)


def sys_has_onexc() -> bool:
    import sys

    return sys.version_info >= (3, 12)


@contextmanager
def temp_workspace(prefix: str = "skills-sync-") -> Iterator[Path]:
    """Yield a temporary directory cleaned up reliably even on Windows read-only Git objects."""
    raw = tempfile.mkdtemp(prefix=prefix)
    tmp_path = Path(raw)
    try:
        yield tmp_path
    finally:
        rmtree_force(tmp_path)


def validate_skill_name(name: str) -> str:
    """Ensure a skill directory name is safe and cannot traverse outside dest."""
    if not name or name in (".", "..") or not SKILL_NAME_RE.fullmatch(name):
        raise ValueError(f"Unsafe or invalid skill name: {name!r}.")
    return name


def parse_target(target: str, sources: Dict[str, SourceSpec]) -> Tuple[str, Optional[str]]:
    """Parse '<source>' or '<source>/<skill>' against configured sources."""
    cleaned = target.strip()
    if not cleaned:
        raise ValueError("Install target cannot be empty.")
    if "\\" in cleaned or cleaned.startswith("/") or cleaned.endswith("/"):
        raise ValueError(f"Invalid install target '{target}'; use '<source>' or '<source>/<skill>'.")
    parts = cleaned.split("/")
    if len(parts) > 2:
        raise ValueError(f"Invalid install target '{target}'; expected '<source>' or '<source>/<skill>'.")
    source_id = parts[0]
    if source_id not in sources:
        raise ValueError(f"Unknown source '{source_id}'. Available: {sorted(sources.keys())}.")
    if len(parts) == 1:
        return source_id, None
    skill_name = validate_skill_name(parts[1])
    spec = sources[source_id]
    if spec.skill_root == "." and skill_name != spec.source_id:
        raise ValueError(
            f"Source '{spec.source_id}' is a standalone root skill; use '{spec.source_id}' or '{spec.source_id}/{spec.source_id}'."
        )
    return source_id, skill_name


GIT_TIMEOUT_SECONDS = 180


def _run_git(args: Sequence[str], cwd: Path, timeout: int = GIT_TIMEOUT_SECONDS) -> subprocess.CompletedProcess:
    cmd = ["git", *args]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Git command timed out after {timeout}s ({' '.join(cmd)}).") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"Git command failed ({' '.join(cmd)}): {detail}")
    return proc


def sparse_checkout_repo(
    url: str,
    patterns: Sequence[str],
    checkout_dir: Path,
    ref: str = "HEAD",
) -> str:
    """Fetch the latest HEAD commit (or an explicit commit SHA) with blobless sparse checkout and return its SHA."""
    if not patterns:
        raise ValueError("sparse_checkout_repo requires at least one sparse-checkout pattern.")
    if ref != "HEAD" and not FULL_SHA_RE.fullmatch(ref):
        raise ValueError(f"sparse_checkout_repo ref must be 'HEAD' or a 40-char lowercase hex commit SHA (got {ref!r}).")
    checkout_dir.mkdir(parents=True, exist_ok=True)
    _run_git(["init", "-q"], checkout_dir)
    _run_git(["config", "core.longpaths", "true"], checkout_dir)
    _run_git(["config", "http.version", "HTTP/1.1"], checkout_dir)
    _run_git(["config", "http.lowSpeedLimit", "1000"], checkout_dir)
    _run_git(["config", "http.lowSpeedTime", "30"], checkout_dir)
    _run_git(["remote", "add", "origin", url], checkout_dir)
    _run_git(["sparse-checkout", "init", "--no-cone"], checkout_dir)

    sparse_file = checkout_dir / ".git" / "info" / "sparse-checkout"
    sparse_file.parent.mkdir(parents=True, exist_ok=True)
    sparse_file.write_text("\n".join(patterns) + "\n", encoding="utf-8", newline="\n")

    _run_git(["fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", ref], checkout_dir)
    sha = _run_git(["rev-parse", "FETCH_HEAD"], checkout_dir).stdout.strip()
    if not FULL_SHA_RE.fullmatch(sha):
        raise RuntimeError(f"Resolved commit SHA from FETCH_HEAD is invalid: {sha!r}.")
    _run_git(["checkout", "-q", "FETCH_HEAD"], checkout_dir)
    return sha


def _build_exclude_patterns(excludes: Sequence[str]) -> List[str]:
    patterns: List[str] = []
    for rel in excludes:
        if rel == ".git":
            continue
        patterns.append(f"!/{rel}")
        patterns.append(f"!/{rel}/**")
    return patterns


def _is_excluded(rel_posix: str, excludes: Sequence[str]) -> bool:
    if rel_posix == ".git" or rel_posix.startswith(".git/"):
        return True
    for ex in excludes:
        if rel_posix == ex or rel_posix.startswith(ex + "/"):
            return True
    return False


def _copy_skill_tree(src_dir: Path, staged_dir: Path, excludes: Sequence[str] = ()) -> None:
    """Copy a skill directory safely, rejecting symlinks and skipping excluded paths."""
    staged_dir.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src_dir, followlinks=False):
        root_path = Path(root)
        rel_root = root_path.relative_to(src_dir)
        kept_dirs: List[str] = []
        for dname in sorted(dirs):
            candidate = root_path / dname
            rel_posix = (rel_root / dname).as_posix() if rel_root.parts else dname
            if _is_excluded(rel_posix, excludes):
                continue
            if candidate.is_symlink():
                raise ValueError(f"Refusing to copy symlink directory '{rel_posix}' from upstream skill.")
            kept_dirs.append(dname)
            (staged_dir / rel_posix).mkdir(parents=True, exist_ok=True)
        dirs[:] = kept_dirs

        for fname in sorted(files):
            candidate = root_path / fname
            rel_posix = (rel_root / fname).as_posix() if rel_root.parts else fname
            if _is_excluded(rel_posix, excludes):
                continue
            if candidate.is_symlink():
                raise ValueError(f"Refusing to copy symlink file '{rel_posix}' from upstream skill.")
            target = staged_dir / rel_posix
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(candidate, target)

    if not (staged_dir / "SKILL.md").is_file():
        raise ValueError(f"Copied skill directory is missing SKILL.md: {src_dir}")


def _atomic_install_dir(src_dir: Path, dest_path: Path, force: bool, excludes: Sequence[str]) -> str:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    existed = _path_present(dest_path)
    if existed and not force:
        return "skipped-exists"

    token = uuid.uuid4().hex[:10]
    staged = dest_path.parent / f".tmp-{dest_path.name}-{token}"
    backup = dest_path.parent / f".bak-{dest_path.name}-{token}"
    try:
        _copy_skill_tree(src_dir, staged, excludes=excludes)
        if existed:
            os.replace(dest_path, backup)
        try:
            os.replace(staged, dest_path)
        except Exception:
            if existed and _path_present(backup) and not _path_present(dest_path):
                os.replace(backup, dest_path)
            raise
        if _path_present(backup):
            _remove_backup_path(backup)
    finally:
        if _path_present(staged):
            rmtree_force(staged)
    return "installed"


def _load_cached_skill_names(cache_path: Optional[Path], source_id: str) -> List[str]:
    if not cache_path or not cache_path.is_file():
        return []
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, dict):
        return []
    skills = data.get("skills", [])
    if not isinstance(skills, list):
        return []
    names = sorted({item["skill"] for item in skills if isinstance(item, dict) and item.get("source") == source_id and isinstance(item.get("skill"), str)})
    return names


def _resolve_checkout_patterns(spec: SourceSpec, skill_names: Optional[Sequence[str]]) -> List[str]:
    if spec.skill_root == ".":
        return ["/*", *_build_exclude_patterns(spec.install_exclude)]

    if skill_names is None:
        return [f"/{spec.skill_root}/**", *_build_exclude_patterns(spec.install_exclude)]
    return [f"/{spec.skill_root}/{name}/**" for name in skill_names] + _build_exclude_patterns(spec.install_exclude)


def _discover_fetched_skills(
    spec: SourceSpec,
    checkout_dir: Path,
    skill_names: Optional[Sequence[str]],
    commit: str,
) -> List[Tuple[str, Path]]:
    if spec.skill_root == ".":
        if not (checkout_dir / "SKILL.md").is_file() or (checkout_dir / "SKILL.md").is_symlink():
            raise FileNotFoundError(f"Root SKILL.md not found (or is a symlink) in '{spec.source_id}' at {commit}.")
        return [(spec.source_id, checkout_dir)]

    root_dir = checkout_dir / spec.skill_root
    if root_dir.is_symlink():
        raise ValueError(f"Refusing to traverse symlink skill_root '{spec.skill_root}' in '{spec.source_id}'.")
    if skill_names is not None:
        selected: List[Tuple[str, Path]] = []
        for skill_name in skill_names:
            candidate = root_dir / skill_name
            if candidate.is_symlink():
                raise ValueError(f"Refusing to install symlink skill directory '{skill_name}' from '{spec.source_id}'.")
            if not (candidate / "SKILL.md").is_file():
                raise FileNotFoundError(
                    f"Skill '{skill_name}' not found under '{spec.skill_root}' in '{spec.source_id}' at {commit}."
                )
            selected.append((skill_name, candidate))
        return selected

    if not root_dir.is_dir():
        raise FileNotFoundError(
            f"Configured skill_root '{spec.skill_root}' not found in '{spec.source_id}' at {commit}."
        )
    found: List[Tuple[str, Path]] = []
    for child in sorted(root_dir.iterdir()):
        if child.is_symlink():
            raise ValueError(f"Refusing to install symlink skill directory '{child.name}' from '{spec.source_id}'.")
        if not child.is_dir():
            continue
        rel_posix = child.relative_to(checkout_dir).as_posix()
        if _is_excluded(rel_posix, spec.install_exclude):
            continue
        if (child / "SKILL.md").is_file():
            found.append((validate_skill_name(child.name), child))
    if not found:
        raise FileNotFoundError(
            f"No skills with SKILL.md found under '{spec.skill_root}' in '{spec.source_id}' at {commit}."
        )
    return found


def install_targets(
    targets: Sequence[str],
    sources: Dict[str, SourceSpec],
    dest_dir: Path,
    force: bool = False,
    dry_run: bool = False,
    cache_path: Optional[Path] = None,
) -> List[InstallResult]:
    """Install one or more '<source>' or '<source>/<skill>' targets into dest_dir."""
    if not targets:
        raise ValueError("Provide at least one install target ('<source>' or '<source>/<skill>').")

    grouped: Dict[str, List[Optional[str]]] = {}
    for target in targets:
        source_id, skill_name = parse_target(target, sources)
        grouped.setdefault(source_id, [])
        if skill_name is None:
            grouped[source_id] = [None]
        elif grouped[source_id] != [None] and skill_name not in grouped[source_id]:
            grouped[source_id].append(skill_name)

    results: List[InstallResult] = []
    for source_id, requested_skills in grouped.items():
        spec = sources[source_id]
        if dry_run:
            if requested_skills == [None]:
                names = [spec.source_id] if spec.skill_root == "." else _load_cached_skill_names(cache_path, source_id)
                if not names:
                    names = ["*"]
            else:
                names = [s for s in requested_skills if s is not None]
            for name in names:
                if name == "*":
                    results.append(InstallResult(source_id, "*", dest_dir / f"<{source_id}-skills>", "would-install"))
                    continue
                target_path = dest_dir / name
                present = _path_present(target_path)
                status = "would-overwrite" if (present and force) else ("skipped-exists" if present else "would-install")
                results.append(InstallResult(source_id, name, target_path, status))
            continue

        if requested_skills == [None]:
            if spec.skill_root == "." and not force and _path_present(dest_dir / spec.source_id):
                results.append(InstallResult(source_id, spec.source_id, dest_dir / spec.source_id, "skipped-exists"))
                continue
            patterns = _resolve_checkout_patterns(spec, None)
            with temp_workspace(f"skills-sync-{source_id}-") as tmp_dir:
                commit = sparse_checkout_repo(spec.url, patterns, tmp_dir)
                discovered = _discover_fetched_skills(spec, tmp_dir, None, commit)
                excludes = spec.install_exclude if spec.skill_root == "." else ()
                for name, src_dir in discovered:
                    status = _atomic_install_dir(src_dir, dest_dir / name, force=force, excludes=excludes)
                    results.append(
                        InstallResult(source_id, name, dest_dir / name, status, commit=commit if status == "installed" else None)
                    )
        else:
            pending_skills: List[str] = []
            for skill_name in requested_skills:
                assert skill_name is not None
                target_path = dest_dir / skill_name
                if _path_present(target_path) and not force:
                    results.append(InstallResult(source_id, skill_name, target_path, "skipped-exists"))
                    continue
                pending_skills.append(skill_name)
            if not pending_skills:
                continue
            patterns = _resolve_checkout_patterns(spec, pending_skills)
            with temp_workspace(f"skills-sync-{source_id}-") as tmp_dir:
                commit = sparse_checkout_repo(spec.url, patterns, tmp_dir)
                discovered = _discover_fetched_skills(spec, tmp_dir, pending_skills, commit)
                excludes = spec.install_exclude if spec.skill_root == "." else ()
                for name, src_dir in discovered:
                    status = _atomic_install_dir(src_dir, dest_dir / name, force=force, excludes=excludes)
                    results.append(
                        InstallResult(source_id, name, dest_dir / name, status, commit=commit if status == "installed" else None)
                    )
    return results
