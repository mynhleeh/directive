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
FULL_SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+\Z")
ALLOWED_URL_SCHEMES = {"https", "http", "file"}


@dataclass(frozen=True)
class SourceSpec:
    """Validated declaration of a remote external skill repository."""

    source_id: str
    url: str
    ref: str
    skill_root: str
    tier: int
    focus: str
    license: str
    notes: str = ""
    install_exclude: Tuple[str, ...] = ()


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

    url = _validate_url(raw.get("url"), source_id)

    ref = raw.get("ref")
    if not isinstance(ref, str) or not FULL_SHA_RE.fullmatch(ref):
        raise ValueError(
            f"Source '{source_id}': 'ref' must be a full 40-character lowercase hex commit SHA (got {ref!r})."
        )

    skill_root = _validate_relative_path(raw.get("skill_root"), "skill_root", source_id, allow_dot=True)

    tier = raw.get("tier")
    if isinstance(tier, bool) or not isinstance(tier, int) or not (1 <= tier <= 6):
        raise ValueError(f"Source '{source_id}': 'tier' must be an integer between 1 and 6 (got {tier!r}).")

    focus = raw.get("focus")
    if not isinstance(focus, str) or not focus.strip():
        raise ValueError(f"Source '{source_id}': 'focus' must be a non-empty string.")

    lic = raw.get("license")
    if not isinstance(lic, str) or not lic.strip():
        raise ValueError(f"Source '{source_id}': 'license' must be a non-empty string.")

    notes = raw.get("notes", "")
    if not isinstance(notes, str):
        raise ValueError(f"Source '{source_id}': 'notes' must be a string.")

    raw_exclude = raw.get("install_exclude", [])
    if not isinstance(raw_exclude, list):
        raise ValueError(f"Source '{source_id}': 'install_exclude' must be a list of relative paths.")
    install_exclude = tuple(
        _validate_relative_path(item, "install_exclude", source_id, allow_dot=False) for item in raw_exclude
    )

    return SourceSpec(
        source_id=source_id,
        url=url,
        ref=ref,
        skill_root=skill_root,
        tier=tier,
        focus=focus.strip(),
        license=lic.strip(),
        notes=notes.strip(),
        install_exclude=install_exclude,
    )


def load_sources(manifest_path: Path = DEFAULT_MANIFEST_PATH) -> Dict[str, SourceSpec]:
    """Load and validate all remote skill sources from manifest_path."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"External sources manifest not found: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Manifest {manifest_path} must contain a top-level JSON object.")
    version = data.get("schema_version")
    if isinstance(version, bool) or version != 1:
        raise ValueError(f"Unsupported schema_version in {manifest_path}: {version!r} (expected 1).")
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


def commit_web_url(url: str, ref: str) -> str:
    """Return a commit link for GitHub/GitLab HTTP(S) remotes, or empty string."""
    parsed = urlparse(url)
    if parsed.scheme not in {"https", "http"}:
        return ""
    host = (parsed.hostname or "").lower()
    base = repo_web_url(url).rstrip("/")
    if host == "github.com" or host.endswith(".github.com"):
        return f"{base}/commit/{ref}"
    if host == "gitlab.com" or host.startswith("gitlab.") or host.endswith(".gitlab.com"):
        return f"{base}/-/commit/{ref}"
    return ""
