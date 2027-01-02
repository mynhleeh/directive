"""Build and search the gitignored external skill catalog cache."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import time
from typing import Any, Callable, Dict, List, Optional, Sequence

from skills.scripts.generate_skill_index import parse_frontmatter
from skills.scripts.skills_sync_lib.fetcher import (
    FULL_SHA_RE,
    _build_exclude_patterns,
    discover_skill_dirs,
    install_leaf_name,
    sparse_checkout_repo,
    temp_workspace,
)
from skills.scripts.skills_sync_lib.sources import SourceSpec

CATALOG_SCHEMA_VERSION = 3


def _normalize_desc(desc: Optional[str]) -> str:
    if not desc:
        return ""
    return re.sub(r"\s+", " ", desc).strip()


def _catalog_patterns(spec: SourceSpec) -> List[str]:
    if spec.skill_root == ".":
        return ["/SKILL.md"]
    return [f"/{spec.skill_root}" + "/*" * spec.skill_depth + "/SKILL.md", *_build_exclude_patterns(spec.install_exclude)]


def _extract_source_skills(spec: SourceSpec, checkout_dir: Path, commit: str) -> List[Dict[str, str]]:
    entries: List[Dict[str, str]] = []
    for skill_rel, skill_dir in discover_skill_dirs(spec, checkout_dir, commit):
        skill_md = skill_dir / "SKILL.md"
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        yaml_name, desc = parse_frontmatter(text)
        default_name = spec.source_id if spec.skill_root == "." else install_leaf_name(skill_rel)
        entries.append(
            {
                "source": spec.source_id,
                "skill": skill_rel,
                "name": yaml_name or default_name,
                "path": skill_md.relative_to(checkout_dir).as_posix(),
                "description": _normalize_desc(desc),
            }
        )
    return entries


def load_catalog(cache_path: Path) -> Dict[str, Any]:
    """Load an existing catalog cache file."""
    if not cache_path.is_file():
        raise FileNotFoundError(
            f"Catalog cache not found at {cache_path}. Run 'python skills/scripts/skills_sync.py catalog' first."
        )
    data = json.loads(cache_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(
            f"Invalid catalog cache schema in {cache_path}. Re-run 'python skills/scripts/skills_sync.py catalog'."
        )
    version = data.get("schema_version")
    if isinstance(version, bool) or version != CATALOG_SCHEMA_VERSION:
        raise ValueError(
            f"Invalid catalog cache schema in {cache_path}. Re-run 'python skills/scripts/skills_sync.py catalog'."
        )
    if not isinstance(data.get("sources"), dict) or not isinstance(data.get("skills"), list):
        raise ValueError(
            f"Invalid catalog cache schema in {cache_path}. Re-run 'python skills/scripts/skills_sync.py catalog'."
        )
    for source_id, info in data["sources"].items():
        if not isinstance(info, dict):
            raise ValueError(
                f"Invalid source entry '{source_id}' in {cache_path}. Re-run 'python skills/scripts/skills_sync.py catalog'."
            )
        commit = info.get("commit")
        if not isinstance(commit, str) or not FULL_SHA_RE.fullmatch(commit):
            raise ValueError(
                f"Invalid 'commit' for source '{source_id}' in {cache_path}. "
                "Re-run 'python skills/scripts/skills_sync.py catalog'."
            )
        skill_root = info.get("skill_root")
        skill_depth = info.get("skill_depth")
        install_exclude = info.get("install_exclude")
        skill_count = info.get("skill_count")
        if (
            not isinstance(skill_root, str)
            or not skill_root
            or isinstance(skill_depth, bool)
            or not isinstance(skill_depth, int)
            or skill_depth < 1
            or (skill_root == "." and skill_depth != 1)
            or not isinstance(install_exclude, list)
            or not all(isinstance(item, str) for item in install_exclude)
            or isinstance(skill_count, bool)
            or not isinstance(skill_count, int)
            or skill_count < 0
        ):
            raise ValueError(
                f"Invalid metadata for source '{source_id}' in {cache_path}. "
                "Re-run 'python skills/scripts/skills_sync.py catalog'."
            )
    return data


def _write_catalog_atomic(cache_path: Path, payload: Dict[str, Any]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(cache_path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp_path, cache_path)


def needs_catalog_refresh(
    cache_path: Path,
    installed_commits: Dict[str, str],
    sources: Optional[Dict[str, SourceSpec]] = None,
) -> List[str]:
    """Return sorted source IDs whose cached commit or source settings differ from current state."""
    if not installed_commits:
        return []
    if not cache_path.is_file():
        return sorted(installed_commits.keys())
    data = load_catalog(cache_path)
    existing_sources = data["sources"]
    stale: List[str] = []
    for source_id in sorted(installed_commits.keys()):
        entry = existing_sources.get(source_id)
        if entry is None or entry["commit"] != installed_commits[source_id]:
            stale.append(source_id)
            continue
        if sources and source_id in sources:
            spec = sources[source_id]
            if (
                entry["skill_root"] != spec.skill_root
                or entry["skill_depth"] != spec.skill_depth
                or entry["install_exclude"] != list(spec.install_exclude)
            ):
                stale.append(source_id)
    return stale


def build_catalog(
    sources: Dict[str, SourceSpec],
    cache_path: Path,
    selected_sources: Optional[Sequence[str]] = None,
    on_progress: Optional[Callable[[str], None]] = None,
    commit_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Refresh catalog entries for all or selected sources and save cache_path atomically."""
    if selected_sources:
        unknown = sorted(set(selected_sources) - set(sources.keys()))
        if unknown:
            raise ValueError(f"Unknown source(s): {unknown}. Available: {sorted(sources.keys())}.")
        targets = sorted(set(selected_sources))
    else:
        targets = sorted(sources.keys())

    existing_sources: Dict[str, Dict[str, Any]] = {}
    existing_skills: List[Dict[str, str]] = []
    if selected_sources and cache_path.is_file():
        old = load_catalog(cache_path)
        existing_sources = {
            k: v for k, v in old.get("sources", {}).items() if k in sources and k not in targets
        }
        existing_skills = [
            item
            for item in old.get("skills", [])
            if isinstance(item, dict) and item.get("source") in sources and item.get("source") not in targets
        ]

    merged_sources = dict(existing_sources)
    merged_skills = list(existing_skills)

    total_targets = len(targets)
    for idx, source_id in enumerate(targets, 1):
        spec = sources[source_id]
        target_ref = (commit_overrides or {}).get(source_id, "HEAD")
        if on_progress:
            label = "HEAD" if target_ref == "HEAD" else target_ref[:7]
            on_progress(f"[{idx}/{total_targets}] Fetching {source_id} ({label})...")
        t0 = time.monotonic()
        with temp_workspace(f"skills-catalog-{source_id}-") as tmp_dir:
            commit = sparse_checkout_repo(spec.url, _catalog_patterns(spec), tmp_dir, ref=target_ref)
            extracted = _extract_source_skills(spec, tmp_dir, commit)
        elapsed = time.monotonic() - t0
        if on_progress:
            unit = "skill" if len(extracted) == 1 else "skills"
            on_progress(f"[{idx}/{total_targets}] Done {source_id} @ {commit[:7]}: {len(extracted)} {unit} ({elapsed:.1f}s)")
        merged_sources[source_id] = {
            "commit": commit,
            "skill_root": spec.skill_root,
            "skill_depth": spec.skill_depth,
            "install_exclude": list(spec.install_exclude),
            "skill_count": len(extracted),
        }
        merged_skills.extend(extracted)

    merged_skills.sort(key=lambda item: (item["source"].lower(), item["skill"].lower()))
    payload: Dict[str, Any] = {
        "schema_version": CATALOG_SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources": {k: merged_sources[k] for k in sorted(merged_sources.keys())},
        "skills": merged_skills,
    }
    _write_catalog_atomic(cache_path, payload)
    return payload


def search_catalog(
    cache_path: Path,
    query: str,
    source_filter: Optional[str] = None,
) -> List[Dict[str, str]]:
    """Search cached skills by case-insensitive substring across source, skill, name, and description."""
    data = load_catalog(cache_path)
    needle = query.strip().lower()
    if not needle:
        raise ValueError("Search query cannot be empty.")
    results: List[Dict[str, str]] = []
    for item in data.get("skills", []):
        if not isinstance(item, dict):
            continue
        if source_filter and item.get("source") != source_filter:
            continue
        haystack = " ".join(
            [
                str(item.get("source", "")),
                str(item.get("skill", "")),
                str(item.get("name", "")),
                str(item.get("description", "")),
            ]
        ).lower()
        if needle in haystack:
            results.append(item)
    return results
