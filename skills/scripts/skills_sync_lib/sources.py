"""Load and validate skills/external-sources.json."""

from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Dict, Tuple
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MANIFEST_PATH = REPO_ROOT / "skills" / "external-sources.json"
DEFAULT_CACHE_PATH = REPO_ROOT / ".cache" / "external-catalog.json"
DEFAULT_DEST_DIR = REPO_ROOT / ".agents" / "skills"

SOURCE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*\Z")
SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+\Z")
ALLOWED_URL_SCHEMES = {"https", "http", "file"}
ALLOWED_SOURCE_KEYS = {"url", "skill_root", "description", "install_exclude", "skill_depth"}
MANIFEST_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class SourceSpec:
    """Validated declaration of a remote external skill repository."""

    source_id: str
    url: str
    skill_root: str
    description: str
    install_exclude: Tuple[str, ...] = ()
    skill_depth: int = 1


def _validate_relative_path(raw: str, field_name: str, source_id: str, allow_dot: bool = False) -> str:
    if not isinstance(raw, str) or not raw:
        raise ValueError(f"Source '{source_id}': '{field_name}' must be a non-empty string.")
    if allow_dot and raw == ".":
        return "."
    if "\\" in raw or raw.startswith("/") or raw.endswith("/") or ":" in raw:
        raise ValueError(f"Source '{source_id}': invalid '{field_name}' path '{raw}'.")
    parts = raw.split("/")
    for part in parts:
        if not part or part in (".", "..") or not SAFE_SEGMENT_RE.fullmatch(part):
            raise ValueError(f"Source '{source_id}': unsafe segment '{part}' in '{field_name}' path '{raw}'.")
    return "/".join(parts)


def _validate_url(raw: str, source_id: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"Source '{source_id}': 'url' must be a non-empty string.")
    url = raw.strip()
    if url.startswith("-") or any(ch.isspace() for ch in url):
        raise ValueError(f"Source '{source_id}': unsafe 'url' value '{url}'.")
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_URL_SCHEMES:
        raise ValueError(
            f"Source '{source_id}': unsupported URL scheme '{parsed.scheme}' "
            f"(allowed: {sorted(ALLOWED_URL_SCHEMES)})."
        )
    if parsed.scheme in {"https", "http"} and not parsed.netloc:
        raise ValueError(f"Source '{source_id}': HTTP(S) URL must include a host: '{url}'.")
    return url


def _parse_source(source_id: str, raw: object) -> SourceSpec:
    if not SOURCE_ID_RE.fullmatch(source_id):
        raise ValueError(f"Invalid source id '{source_id}'; expected lowercase slug matching {SOURCE_ID_RE.pattern}.")
    if not isinstance(raw, dict):
        raise ValueError(f"Source '{source_id}' must be a JSON object.")

    unknown_keys = sorted(set(raw.keys()) - ALLOWED_SOURCE_KEYS)
    if unknown_keys:
        raise ValueError(
            f"Source '{source_id}': unexpected key(s) {unknown_keys} "
            f"(allowed: {sorted(ALLOWED_SOURCE_KEYS)})."
        )

    url = _validate_url(raw.get("url"), source_id)

    skill_root = _validate_relative_path(raw.get("skill_root"), "skill_root", source_id, allow_dot=True)

    description = raw.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError(f"Source '{source_id}': 'description' must be a non-empty string.")

    raw_exclude = raw.get("install_exclude", [])
    if not isinstance(raw_exclude, list):
        raise ValueError(f"Source '{source_id}': 'install_exclude' must be a list of relative paths.")
    install_exclude = tuple(
        _validate_relative_path(item, "install_exclude", source_id, allow_dot=False) for item in raw_exclude
    )

    skill_depth = _parse_skill_depth(raw.get("skill_depth", 1), source_id, skill_root)

    return SourceSpec(
        source_id=source_id,
        url=url,
        skill_root=skill_root,
        description=description.strip(),
        install_exclude=install_exclude,
        skill_depth=skill_depth,
    )


def _parse_skill_depth(raw: object, source_id: str, skill_root: str) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        raise ValueError(f"Source '{source_id}': 'skill_depth' must be a positive integer (got {raw!r}).")
    if skill_root == "." and raw != 1:
        raise ValueError(f"Source '{source_id}': 'skill_depth' must be 1 when 'skill_root' is '.'.")
    return raw


def load_sources(manifest_path: Path = DEFAULT_MANIFEST_PATH) -> Dict[str, SourceSpec]:
    """Load and validate all remote skill sources from manifest_path."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"External sources manifest not found: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Manifest {manifest_path} must contain a top-level JSON object.")
    version = data.get("schema_version")
    if isinstance(version, bool) or version != MANIFEST_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version in {manifest_path}: {version!r} (expected {MANIFEST_SCHEMA_VERSION})."
        )
    raw_sources = data.get("sources")
    if not isinstance(raw_sources, dict):
        raise ValueError(f"Manifest {manifest_path}: 'sources' must be a JSON object.")

    parsed: Dict[str, SourceSpec] = {}
    for source_id in sorted(raw_sources.keys()):
        parsed[source_id] = _parse_source(source_id, raw_sources[source_id])
    return parsed


def repo_web_url(url: str) -> str:
    """Return a browsable HTTP(S) repo URL with trailing .git removed, or raw url."""
    parsed = urlparse(url)
    if parsed.scheme in {"https", "http"} and url.endswith(".git"):
        return url[:-4]
    return url
