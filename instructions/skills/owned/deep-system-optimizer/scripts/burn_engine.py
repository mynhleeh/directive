#!/usr/bin/env python3
"""Deterministic checkpoint, read-only audit, sandbox, and dashboard engine.

Uses Python 3.10+ standard library only so deep-system-optimizer runs offline
across arbitrary environments without mutating or polluting the source folder.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import html as html_lib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from typing import Any, Dict, List, Optional, Set, Tuple

DEFAULT_MAX_FILE_BYTES: int = 10 * 1024 * 1024
DEFAULT_MAX_CLUSTER_BYTES: int = 120_000
DEFAULT_MAX_DEEPENING_PASSES: int = 4

DEFAULT_IGNORED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        "dist",
        "build",
        ".mypy_cache",
        ".ruff_cache",
        ".tox",
        ".next",
        ".nuxt",
        "target",
    }
)

CACHE_DIR_NAMES: frozenset[str] = frozenset(
    {
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
    }
)

OS_JUNK_NAMES: frozenset[str] = frozenset(
    {
        ".DS_Store",
        "Thumbs.db",
        "desktop.ini",
    }
)

SECONDARY_LENSES: Tuple[str, ...] = (
    "cross-module-architecture",
    "security-and-failure-modes",
    "simplification-and-efficiency",
    "deep-test-and-tooling",
)

CODE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".py",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".go",
        ".rs",
        ".java",
        ".kt",
        ".c",
        ".cc",
        ".cpp",
        ".h",
        ".hpp",
        ".cs",
        ".rb",
        ".php",
        ".sh",
        ".ps1",
        ".sql",
    }
)

DATA_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".ipynb",
        ".csv",
        ".tsv",
        ".parquet",
        ".r",
        ".rmd",
        ".qmd",
        ".bib",
        ".tex",
    }
)

DOC_EXTENSIONS: frozenset[str] = frozenset({".md", ".markdown", ".txt", ".rst", ".adoc"})

OUTPUT_SUBDIRS: Tuple[str, ...] = (
    "manifests",
    "logs",
    "audits",
    "findings",
    "proposals",
    "proposals/patches",
    "reports",
    "artifacts",
    "sandbox",
)


class EngineError(Exception):
    """Raised on containment, validation, or missing-state failures."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "workspace"


def _is_within_or_equal(candidate: Path, base: Path) -> bool:
    cand_norm = Path(os.path.normcase(str(candidate.resolve())))
    base_norm = Path(os.path.normcase(str(base.resolve())))
    return cand_norm == base_norm or cand_norm.is_relative_to(base_norm)


def validate_out_dir(source_dir: Path, out_dir: Path) -> Path:
    """Resolve out_dir and fail closed if it equals or sits inside source_dir."""
    src = source_dir.expanduser().resolve()
    if not src.is_dir():
        raise EngineError(f"Source directory does not exist or is not a directory: {src}")
    out = out_dir.expanduser().resolve()
    if _is_within_or_equal(out, src):
        raise EngineError(
            f"Output directory {out} MUST stay outside read-only source directory {src}."
        )
    return out


def resolve_default_out_dir(source_dir: Path, timestamp: Optional[str] = None) -> Path:
    """Choose a deterministic external output directory outside source_dir."""
    src = source_dir.expanduser().resolve()
    if not src.is_dir():
        raise EngineError(f"Source directory does not exist or is not a directory: {src}")
    ts = timestamp or datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    slug = _slugify(src.name)
    folder_name = f"{slug}-deep-audit-{ts}"

    candidates: List[Path] = []
    if src.parent != src:
        candidates.append(src.parent / folder_name)
    cwd = Path.cwd().resolve()
    if not _is_within_or_equal(cwd, src):
        candidates.append(cwd / folder_name)
    candidates.append(Path.home().resolve() / "deep-system-optimizer-outputs" / f"{slug}-{ts}")

    for cand in candidates:
        if _is_within_or_equal(cand, src):
            continue
        parent = cand.parent
        if parent.exists() and os.access(parent, os.W_OK):
            return cand.resolve()
        if not parent.exists():
            return cand.resolve()
    raise EngineError(f"Could not find a writable output directory outside {src}")


def atomic_write_text(path: Path, content: str) -> None:
    """Atomically write UTF-8 text via temp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def atomic_write_json(path: Path, payload: Any) -> None:
    """Atomically serialize JSON with stable indentation."""
    atomic_write_text(path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def _append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


def _read_jsonl_tolerant(path: Path) -> Tuple[List[Dict[str, Any]], int]:
    """Read JSONL rows while skipping empty or corrupt/truncated trailing lines."""
    if not path.exists():
        return [], 0
    rows: List[Dict[str, Any]] = []
    skipped = 0
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                rows.append(parsed)
            else:
                skipped += 1
        except json.JSONDecodeError:
            skipped += 1
    return rows, skipped


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _scan_source(
    source_dir: Path,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> Dict[str, Any]:
    """Walk source_dir deterministically without creating any writes or caches."""
    src = source_dir.resolve()
    files: List[Dict[str, Any]] = []
    excluded: List[Dict[str, Any]] = []
    cache_dirs: Set[str] = set()

    for root_str, dirnames, filenames in os.walk(src, topdown=True, followlinks=False):
        root_path = Path(root_str)
        kept_dirs: List[str] = []
        for dname in sorted(dirnames):
            rel_dir = (root_path / dname).relative_to(src).as_posix()
            low_d = dname.lower()
            if low_d in CACHE_DIR_NAMES:
                cache_dirs.add(rel_dir)
            if low_d in DEFAULT_IGNORED_DIRS:
                excluded.append({"path": rel_dir + "/", "reason": "ignored_dir"})
                continue
            kept_dirs.append(dname)
        dirnames[:] = kept_dirs

        os_junk_lower = {n.lower() for n in OS_JUNK_NAMES}
        for fname in sorted(filenames):
            fpath = root_path / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue
            rel_path = fpath.relative_to(src).as_posix()
            if fname.lower() in os_junk_lower:
                excluded.append({"path": rel_path, "reason": "os_junk"})
                continue
            stat = fpath.stat()
            if stat.st_size > max_file_bytes:
                excluded.append(
                    {
                        "path": rel_path,
                        "reason": "exceeds_max_bytes",
                        "size": stat.st_size,
                    }
                )
                continue
            files.append(
                {
                    "path": rel_path,
                    "size": stat.st_size,
                    "mtime_ns": stat.st_mtime_ns,
                    "sha256": _sha256_file(fpath),
                    "ext": fpath.suffix.lower(),
                }
            )

    return {
        "source_dir": str(src),
        "max_file_bytes": max_file_bytes,
        "files": files,
        "excluded": excluded,
        "initial_cache_dirs": sorted(cache_dirs),
    }


def _detect_domain(source_dir: Path, files: List[Dict[str, Any]]) -> str:
    """Classify target workspace into one of 5 domain profiles."""
    if not files:
        return "mixed"

    paths = [f["path"] for f in files]
    has_agents_tree = (source_dir / ".agents").is_dir() or (source_dir / ".claude").is_dir()
    agent_hits = sum(
        1
        for p in paths
        if p.startswith((".agents/", ".claude/", "instructions/"))
        or p.endswith(("SKILL.md", "agent.md", ".rule.md"))
    )
    code_hits = sum(
        1
        for f in files
        if f["ext"] in CODE_EXTENSIONS
        or Path(f["path"]).name in ("pyproject.toml", "package.json", "Cargo.toml", "go.mod", "Makefile")
    )
    data_hits = sum(1 for f in files if f["ext"] in DATA_EXTENSIONS)
    doc_hits = sum(1 for f in files if f["ext"] in DOC_EXTENSIONS)

    total = len(files)
    if (has_agents_tree or agent_hits >= 2) and agent_hits >= code_hits:
        return "agent-workspace"
    if data_hits > 0 and data_hits >= code_hits and data_hits / total >= 0.3:
        return "data-research"
    if code_hits > 0 and doc_hits > 0 and code_hits >= 2 and data_hits >= 2 and (data_hits / total) >= 0.25:
        return "mixed"
    if code_hits > 0:
        return "code-repo"
    if (source_dir / ".obsidian").is_dir() or doc_hits / total >= 0.5:
        return "knowledge-vault"
    return "mixed"


def _file_priority(rel_path: str) -> Tuple[int, str, str]:
    """Assign deterministic reading priority: entry/config -> core -> tests -> peripheral."""
    lower = rel_path.lower()
    parts = lower.split("/")
    name = parts[-1]
    if len(parts) == 1 or name in ("readme.md", "pyproject.toml", "package.json", "skill.md", "agent.md") or lower.endswith(".rule.md"):
        return (1, parts[0], rel_path)
    if parts[0] in ("src", "lib", "app", "scripts", "instructions", "core"):
        return (2, parts[0], rel_path)
    if "test" in parts[0] or name.startswith("test_") or ".test." in name or "eval" in parts[0]:
        return (3, parts[0], rel_path)
    return (4, parts[0], rel_path)


def _build_clusters(
    files: List[Dict[str, Any]],
    max_cluster_bytes: int,
    start_index: int = 1,
) -> List[Dict[str, Any]]:
    """Group files deterministically by priority + top-level module up to max_cluster_bytes."""
    ranked = sorted(files, key=lambda f: _file_priority(f["path"]))
    buckets: Dict[Tuple[int, str], List[Dict[str, Any]]] = {}
    for item in ranked:
        prio, top, _ = _file_priority(item["path"])
        buckets.setdefault((prio, top), []).append(item)

    clusters: List[Dict[str, Any]] = []
    idx = start_index
    for (prio, top), items in sorted(buckets.items(), key=lambda kv: kv[0]):
        current_files: List[str] = []
        current_bytes = 0
        for item in items:
            size = item["size"]
            if current_files and current_bytes + size > max_cluster_bytes:
                clusters.append(
                    {
                        "cluster_id": f"C-{idx:03d}",
                        "label": top,
                        "priority": prio,
                        "status": "pending",
                        "files": current_files,
                        "total_bytes": current_bytes,
                        "notes": "",
                    }
                )
                idx += 1
                current_files = []
                current_bytes = 0
            current_files.append(item["path"])
            current_bytes += size
        if current_files:
            clusters.append(
                {
                    "cluster_id": f"C-{idx:03d}",
                    "label": top,
                    "priority": prio,
                    "status": "pending",
                    "files": current_files,
                    "total_bytes": current_bytes,
                    "notes": "",
                }
            )
            idx += 1
    return clusters


def _load_json(path: Path, label: str) -> Dict[str, Any]:
    if not path.is_file():
        raise EngineError(f"Missing required {label} at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _recompute_counters(state: Dict[str, Any], clusters: List[Dict[str, Any]], out_dir: Path) -> Dict[str, Any]:
    findings, skipped_findings = _read_jsonl_tolerant(out_dir / "findings" / "findings.jsonl")
    events, _ = _read_jsonl_tolerant(out_dir / "logs" / "events.jsonl")
    subagents, _ = _read_jsonl_tolerant(out_dir / "logs" / "subagents.jsonl")

    audited = sum(1 for c in clusters if c.get("status") == "audited")
    skipped = sum(1 for c in clusters if c.get("status") == "skipped")
    in_prog = sum(1 for c in clusters if c.get("status") == "in_progress")
    pending = sum(1 for c in clusters if c.get("status") == "pending")
    total_clusters = len(clusters)
    done = audited + skipped

    proposals_dir = out_dir / "proposals"
    proposals_count = (
        sum(1 for p in proposals_dir.glob("*.md") if p.is_file())
        if proposals_dir.is_dir()
        else 0
    )

    state["progress"] = {
        "total_clusters": total_clusters,
        "audited_clusters": audited,
        "skipped_clusters": skipped,
        "in_progress_clusters": in_prog,
        "pending_clusters": pending,
        "coverage_pct": round((done / total_clusters) * 100.0, 1) if total_clusters else 100.0,
        "total_findings": len(findings),
        "corrupt_finding_lines_ignored": skipped_findings,
        "total_proposals": proposals_count,
        "total_events": len(events),
        "total_subagents": len(subagents),
    }
    state["updated_at"] = _utc_now()
    return state


VALID_CLUSTER_STATUSES: frozenset[str] = frozenset({"pending", "in_progress", "audited", "skipped"})
VALID_SEVERITIES: frozenset[str] = frozenset({"critical", "high", "medium", "low", "info"})
VALID_CONFIDENCES: frozenset[str] = frozenset({"direct", "derived", "conjecture"})

SECRET_BLOCKED_EXACT: frozenset[str] = frozenset(
    {
        ".env",
        ".npmrc",
        ".pypirc",
        "id_rsa",
        "id_ed25519",
    }
)

SECRET_BLOCKED_SUFFIXES: Tuple[str, ...] = (
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".keystore",
)


def _is_sandbox_blocked_rel(rel_path: str) -> Optional[str]:
    stripped = rel_path.strip()
    if not stripped:
        return "invalid_path"
    parts = Path(stripped.replace("\\", "/")).parts
    if not parts or any(part in ("", ".", "..", "/", "\\") for part in parts):
        return "invalid_path"
    for part in parts[:-1]:
        low = part.lower()
        if low in DEFAULT_IGNORED_DIRS:
            return f"ignored_dir:{part}"
        if low in {"secret", "secrets", "credential", "credentials"} or low.startswith((".secret", ".credential")):
            return f"secret_dir:{part}"
    name = parts[-1].lower()
    if name in SECRET_BLOCKED_EXACT or name.startswith(".env."):
        return "secret_file"
    if name.endswith(SECRET_BLOCKED_SUFFIXES):
        return "secret_key_ext"
    if "secret" in name or "credential" in name or name.startswith("id_rsa") or name.startswith("id_ed25519"):
        return "secret_name"
    return None


def _has_symlink_or_junction(base: Path, clean_rel: str) -> bool:
    cur = base
    for part in Path(clean_rel).parts:
        cur = cur / part
        if cur.is_symlink():
            return True
        is_junc = getattr(cur, "is_junction", None)
        if callable(is_junc) and is_junc():
            return True
    return False


def _proposal_mentions_any_path(text: str, rel_paths: Set[str]) -> bool:
    for rel in rel_paths:
        for variant in {rel, rel.replace("/", "\\")}:
            pattern = rf"(?<![A-Za-z0-9_./\\-]){re.escape(variant)}(?![A-Za-z0-9_.-])"
            if re.search(pattern, text):
                return True
    return False


def _safe_json_for_script(data: Any) -> str:
    return (
        json.dumps(data, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def _read_dir_texts(directory: Path, pattern: str = "*", limit: int = 80) -> List[Dict[str, str]]:
    if not directory.is_dir():
        return []
    items: List[Dict[str, str]] = []
    for fpath in sorted(directory.glob(pattern))[:limit]:
        if fpath.is_file():
            items.append(
                {
                    "name": fpath.name,
                    "content": fpath.read_text(encoding="utf-8", errors="replace"),
                }
            )
    return items


def render_outputs(out_dir: Path) -> Dict[str, Path]:
    """Deterministically rebuild README.md and offline self-contained index.html."""
    out = out_dir.expanduser().resolve()
    state = _load_json(out / "state.json", "state.json")
    clusters_doc = _load_json(out / "manifests" / "clusters.json", "clusters.json")
    clusters = clusters_doc.get("clusters", [])
    _recompute_counters(state, clusters, out)
    atomic_write_json(out / "state.json", state)

    findings, _ = _read_jsonl_tolerant(out / "findings" / "findings.jsonl")
    events, _ = _read_jsonl_tolerant(out / "logs" / "events.jsonl")
    subagents, _ = _read_jsonl_tolerant(out / "logs" / "subagents.jsonl")
    audits = _read_dir_texts(out / "audits", "*.md")
    proposals = _read_dir_texts(out / "proposals", "*.md")
    patches = _read_dir_texts(out / "proposals" / "patches", "*")

    action_queue_md = (
        (out / "reports" / "action-queue.md").read_text(encoding="utf-8", errors="replace")
        if (out / "reports" / "action-queue.md").is_file()
        else ""
    )
    decisions_md = (
        (out / "reports" / "decisions-and-assumptions.md").read_text(encoding="utf-8", errors="replace")
        if (out / "reports" / "decisions-and-assumptions.md").is_file()
        else ""
    )
    sandbox_manifest = (
        json.loads((out / "sandbox" / "sandbox-manifest.json").read_text(encoding="utf-8"))
        if (out / "sandbox" / "sandbox-manifest.json").is_file()
        else {}
    )

    prog = state["progress"]
    ro_check = state.get("last_readonly_check")
    ro_status = "UNVERIFIED" if not ro_check else ("PASS" if ro_check.get("passed") else "FAIL")
    src_name = Path(state["source_dir"]).name

    sev_counts: Dict[str, int] = {s: 0 for s in ("critical", "high", "medium", "low", "info")}
    for f in findings:
        sev = str(f.get("severity", "info")).lower()
        sev_counts[sev] = sev_counts.get(sev, 0) + 1

    readme_lines: List[str] = [
        f"# Deep System Optimization Audit: `{src_name}`",
        "",
        f"- **Source:** `{state['source_dir']}`",
        f"- **Domain:** `{state.get('domain', 'mixed')}` | **Wave:** `{state.get('wave', 'wave-0')}` | **Read-Only Seal:** `{ro_status}`",
        f"- **Cluster Coverage:** `{prog['audited_clusters']}/{prog['total_clusters']}` (`{prog['coverage_pct']}%`)",
        f"- **Findings:** `{prog['total_findings']}` (`critical={sev_counts['critical']}`, `high={sev_counts['high']}`, `medium={sev_counts['medium']}`, `low={sev_counts['low']}`, `info={sev_counts['info']}`)",
        f"- **Proposals:** `{prog['total_proposals']}` | **Patches:** `{len(patches)}` | **Subagents:** `{prog['total_subagents']}`",
        "",
        "Open `index.html` locally in any browser for interactive search, severity filtering, audit notes, and patch previews (100% offline).",
        "",
        "## Quick Links",
        "",
        "- [Action Queue](reports/action-queue.md)",
        "- [Decisions & Assumptions](reports/decisions-and-assumptions.md)",
        "- [Inventory Manifest](manifests/inventory.json)",
        "",
    ]
    if findings:
        readme_lines.extend(
            [
                "## Recent Findings",
                "",
                "| ID | Severity | Status | Title | Location |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for f in findings[:25]:
            title_clean = str(f.get("title", "")).replace("|", "\\|").replace("\n", " ")
            loc_clean = str(f.get("location", "")).replace("|", "\\|")
            readme_lines.append(
                f"| `{f.get('id', '')}` | `{f.get('severity', '')}` | `{f.get('status', 'active')}` | {title_clean} | `{loc_clean}` |"
            )
        readme_lines.append("")
    if proposals:
        readme_lines.extend(["## Proposals", ""])
        for prop in proposals:
            readme_lines.append(f"- [{prop['name']}](proposals/{prop['name']})")
        readme_lines.append("")

    readme_path = out / "README.md"
    atomic_write_text(readme_path, "\n".join(readme_lines))

    dashboard_payload = {
        "source_name": src_name,
        "state": state,
        "readonly_status": ro_status,
        "severity_counts": sev_counts,
        "clusters": clusters,
        "findings": findings,
        "proposals": proposals,
        "patches": patches,
        "audits": audits,
        "action_queue_md": action_queue_md,
        "decisions_md": decisions_md,
        "events": events[-200:],
        "subagents": subagents[-100:],
        "sandbox": sandbox_manifest,
    }

    fallback_rows = "".join(
        f"<tr><td>{html_lib.escape(str(f.get('id', '')))}</td>"
        f"<td>{html_lib.escape(str(f.get('severity', '')))}</td>"
        f"<td>{html_lib.escape(str(f.get('title', '')))}</td>"
        f"<td>{html_lib.escape(str(f.get('location', '')))}</td></tr>"
        for f in findings[:50]
    )
    fallback_proposals = "".join(
        f"<li>{html_lib.escape(p['name'])}</li>" for p in proposals
    )

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html_lib.escape(src_name)} - Deep System Audit</title>
<style>
:root {{
  --bg: #0f1419; --panel: #161d24; --border: #26313d; --text: #e6edf3;
  --muted: #8b949e; --accent: #58a6ff; --ok: #3fb950; --warn: #d29922; --bad: #f85149;
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }}
header {{ padding: 20px 24px; border-bottom: 1px solid var(--border); background: var(--panel); }}
h1 {{ margin: 0 0 6px; font-size: 20px; }}
.meta {{ color: var(--muted); font-size: 13px; }}
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; padding: 16px 24px; }}
.kpi {{ background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 12px; }}
.kpi .label {{ font-size: 12px; color: var(--muted); }}
.kpi .val {{ font-size: 22px; font-weight: 700; margin-top: 4px; }}
nav.tabs {{ display: flex; gap: 8px; flex-wrap: wrap; padding: 0 24px 12px; border-bottom: 1px solid var(--border); }}
nav.tabs button {{ background: var(--panel); color: var(--text); border: 1px solid var(--border); padding: 8px 14px; border-radius: 6px; cursor: pointer; }}
nav.tabs button.active {{ border-color: var(--accent); color: var(--accent); font-weight: 600; }}
main {{ padding: 20px 24px; max-width: 1400px; }}
.card {{ background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 16px; margin-bottom: 16px; }}
.controls {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }}
input, select {{ background: var(--bg); color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 7px 10px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }}
pre {{ background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 12px; overflow-x: auto; white-space: pre-wrap; font-size: 12px; }}
.badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; border: 1px solid var(--border); }}
.sev-critical, .sev-high {{ color: var(--bad); border-color: var(--bad); }}
.sev-medium {{ color: var(--warn); border-color: var(--warn); }}
.sev-low, .sev-info {{ color: var(--accent); border-color: var(--accent); }}
.hidden {{ display: none; }}
</style>
</head>
<body>
<header>
  <h1>Deep System Audit: {html_lib.escape(src_name)}</h1>
  <div class="meta">Domain: {html_lib.escape(str(state.get('domain', 'mixed')))} | Wave: {html_lib.escape(str(state.get('wave', '')))} | Read-Only Seal: <strong>{html_lib.escape(ro_status)}</strong> | Updated: {html_lib.escape(str(state.get('updated_at', '')))}</div>
</header>
<section class="kpis">
  <div class="kpi"><div class="label">Cluster Coverage</div><div class="val">{prog['coverage_pct']}% ({prog['audited_clusters']}/{prog['total_clusters']})</div></div>
  <div class="kpi"><div class="label">Findings</div><div class="val">{prog['total_findings']}</div></div>
  <div class="kpi"><div class="label">Proposals / Patches</div><div class="val">{prog['total_proposals']} / {len(patches)}</div></div>
  <div class="kpi"><div class="label">Deepening Passes</div><div class="val">{state.get('deepening', {}).get('pass_number', 0)} / {state.get('deepening', {}).get('max_passes', DEFAULT_MAX_DEEPENING_PASSES)}</div></div>
  <div class="kpi"><div class="label">Subagents / Events</div><div class="val">{prog['total_subagents']} / {prog['total_events']}</div></div>
</section>
<nav class="tabs" id="tabs">
  <button data-tab="findings" class="active">Findings</button>
  <button data-tab="proposals">Proposals &amp; Patches</button>
  <button data-tab="audits">Cluster Audits</button>
  <button data-tab="decisions">Action Queue &amp; Decisions</button>
  <button data-tab="logs">Logs &amp; Sandbox</button>
</nav>
<main id="app">
  <div id="tab-findings" class="card">
    <div class="controls">
      <input id="q" type="search" placeholder="Search findings by title, location, evidence...">
      <select id="sev">
        <option value="">All severities</option>
        <option value="critical">critical</option>
        <option value="high">high</option>
        <option value="medium">medium</option>
        <option value="low">low</option>
        <option value="info">info</option>
      </select>
    </div>
    <table><thead><tr><th>ID</th><th>Severity</th><th>Title</th><th>Location</th></tr></thead><tbody id="findings-body">{fallback_rows}</tbody></table>
  </div>
  <div id="tab-proposals" class="card hidden"><h2>Proposals</h2><ul id="proposals-list">{fallback_proposals}</ul><div id="proposals-detail"></div></div>
  <div id="tab-audits" class="card hidden"><div id="audits-detail"></div></div>
  <div id="tab-decisions" class="card hidden"><h2>Action Queue</h2><pre id="action-q"></pre><h2>Decisions &amp; Assumptions</h2><pre id="decisions-q"></pre></div>
  <div id="tab-logs" class="card hidden"><h2>Sandbox</h2><pre id="sandbox-box"></pre><h2>Subagents</h2><pre id="subagents-box"></pre><h2>Events</h2><pre id="events-box"></pre></div>
</main>
<script id="audit-data" type="application/json">{_safe_json_for_script(dashboard_payload)}</script>
<script>
(function() {{
  const data = JSON.parse(document.getElementById('audit-data').textContent);
  const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
  document.querySelectorAll('#tabs button').forEach((btn) => {{
    btn.addEventListener('click', () => {{
      document.querySelectorAll('#tabs button').forEach((b) => b.classList.remove('active'));
      document.querySelectorAll('main > div').forEach((p) => p.classList.add('hidden'));
      btn.classList.add('active');
      document.getElementById('tab-' + btn.dataset.tab).classList.remove('hidden');
    }});
  }});
  function renderFindings() {{
    const q = (document.getElementById('q').value || '').toLowerCase();
    const sev = document.getElementById('sev').value;
    const rows = (data.findings || []).filter((f) => {{
      if (sev && String(f.severity || '').toLowerCase() !== sev) return false;
      if (!q) return true;
      return JSON.stringify(f).toLowerCase().includes(q);
    }});
    document.getElementById('findings-body').innerHTML = rows.map((f) =>
      '<tr><td><code>' + esc(f.id) + '</code></td>' +
      '<td><span class="badge sev-' + esc(f.severity) + '">' + esc(f.severity) + '</span> ' + esc(f.status || 'active') + '</td>' +
      '<td><strong>' + esc(f.title) + '</strong><br><small>' + esc(f.evidence) + '</small></td>' +
      '<td><code>' + esc(f.location) + '</code></td></tr>'
    ).join('') || '<tr><td colspan="4">No matching findings.</td></tr>';
  }}
  document.getElementById('q').addEventListener('input', renderFindings);
  document.getElementById('sev').addEventListener('change', renderFindings);
  renderFindings();
  document.getElementById('proposals-detail').innerHTML =
    (data.proposals || []).map((p) => '<h3>' + esc(p.name) + '</h3><pre>' + esc(p.content) + '</pre>').join('') +
    (data.patches || []).map((p) => '<h3>Patch: ' + esc(p.name) + '</h3><pre>' + esc(p.content) + '</pre>').join('');
  document.getElementById('audits-detail').innerHTML =
    (data.audits || []).map((a) => '<h3>' + esc(a.name) + '</h3><pre>' + esc(a.content) + '</pre>').join('') || '<p>No cluster audits written yet.</p>';
  document.getElementById('action-q').textContent = data.action_queue_md || '';
  document.getElementById('decisions-q').textContent = data.decisions_md || '';
  document.getElementById('sandbox-box').textContent = JSON.stringify(data.sandbox || {{}}, null, 2);
  document.getElementById('subagents-box').textContent = JSON.stringify(data.subagents || [], null, 2);
  document.getElementById('events-box').textContent = JSON.stringify(data.events || [], null, 2);
}})();
</script>
</body>
</html>
"""
    index_path = out / "index.html"
    atomic_write_text(index_path, index_html)
    return {"readme": readme_path, "index": index_path}


def log_event(
    out_dir: Path,
    wave: str,
    kind: str,
    message: str,
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Append one structured event entry to logs/events.jsonl."""
    out = out_dir.expanduser().resolve()
    _load_json(out / "state.json", "state.json")
    record: Dict[str, Any] = {
        "timestamp": _utc_now(),
        "wave": wave,
        "kind": kind,
        "message": message,
        "meta": meta or {},
    }
    _append_jsonl(out / "logs" / "events.jsonl", record)
    return record


def log_subagent(
    out_dir: Path,
    wave: str,
    role: str,
    scope: str,
    status: str,
    summary: str = "",
) -> Dict[str, Any]:
    """Append one subagent dispatch/result record to logs/subagents.jsonl."""
    out = out_dir.expanduser().resolve()
    _load_json(out / "state.json", "state.json")
    record: Dict[str, Any] = {
        "timestamp": _utc_now(),
        "wave": wave,
        "role": role,
        "scope": scope,
        "status": status,
        "summary": summary,
    }
    _append_jsonl(out / "logs" / "subagents.jsonl", record)
    return record


def log_finding(
    out_dir: Path,
    cluster_id: str,
    severity: str,
    category: str,
    title: str,
    location: str,
    evidence: str,
    confidence: str,
    recommendation: str = "",
) -> Dict[str, Any]:
    """Append a normalized finding with monotonic F-NNN ID to findings/findings.jsonl."""
    out = out_dir.expanduser().resolve()
    state = _load_json(out / "state.json", "state.json")
    clusters_doc = _load_json(out / "manifests" / "clusters.json", "clusters.json")

    sev_norm = severity.strip().lower()
    if sev_norm not in VALID_SEVERITIES:
        raise EngineError(f"Invalid severity {severity!r}; expected one of {sorted(VALID_SEVERITIES)}")
    conf_norm = confidence.strip().lower()
    if conf_norm not in VALID_CONFIDENCES:
        raise EngineError(f"Invalid confidence {confidence!r}; expected one of {sorted(VALID_CONFIDENCES)}")

    findings_path = out / "findings" / "findings.jsonl"
    existing, _ = _read_jsonl_tolerant(findings_path)
    max_id = 0
    for row in existing:
        match = re.match(r"^F-(\d+)$", str(row.get("id", "")))
        if match:
            max_id = max(max_id, int(match.group(1)))

    record: Dict[str, Any] = {
        "id": f"F-{max_id + 1:03d}",
        "timestamp": _utc_now(),
        "cluster_id": cluster_id,
        "severity": sev_norm,
        "category": category.strip().lower(),
        "title": title,
        "location": location,
        "evidence": evidence,
        "confidence": conf_norm,
        "recommendation": recommendation,
        "status": "active",
    }
    _append_jsonl(findings_path, record)
    _recompute_counters(state, clusters_doc.get("clusters", []), out)
    atomic_write_json(out / "state.json", state)
    return record


def mark_cluster(
    out_dir: Path,
    cluster_id: str,
    status: str,
    notes: str = "",
) -> Dict[str, Any]:
    """Atomically update a cluster's status inside manifests/clusters.json and state.json."""
    out = out_dir.expanduser().resolve()
    if status not in VALID_CLUSTER_STATUSES:
        raise EngineError(
            f"Invalid cluster status {status!r}; expected one of {sorted(VALID_CLUSTER_STATUSES)}"
        )
    state = _load_json(out / "state.json", "state.json")
    clusters_doc = _load_json(out / "manifests" / "clusters.json", "clusters.json")
    clusters = clusters_doc.get("clusters", [])

    target: Optional[Dict[str, Any]] = None
    for cluster in clusters:
        if cluster.get("cluster_id") == cluster_id:
            target = cluster
            break
    if target is None:
        raise EngineError(f"Cluster {cluster_id!r} not found in {out / 'manifests' / 'clusters.json'}")

    target["status"] = status
    if notes:
        target["notes"] = notes
    target["updated_at"] = _utc_now()

    if state.get("wave") == "wave-0-initialized" and status in ("in_progress", "audited"):
        state["wave"] = "wave-1-auditing"

    atomic_write_json(out / "manifests" / "clusters.json", clusters_doc)
    _recompute_counters(state, clusters, out)
    atomic_write_json(out / "state.json", state)
    return target


def advance_deepening(
    out_dir: Path,
    lens: str,
    status: str = "completed",
    new_high_medium: int = 0,
) -> Dict[str, Any]:
    """Record a Wave 4 deepening pass and compute saturation state."""
    out = out_dir.expanduser().resolve()
    state = _load_json(out / "state.json", "state.json")
    deepening = state.setdefault(
        "deepening",
        {
            "pass_number": 0,
            "max_passes": DEFAULT_MAX_DEEPENING_PASSES,
            "completed_lenses": [],
            "saturated": False,
        },
    )
    deepening["pass_number"] = int(deepening.get("pass_number", 0)) + 1
    completed = list(deepening.get("completed_lenses", []))
    if lens not in completed:
        completed.append(lens)
    deepening["completed_lenses"] = completed
    deepening["last_status"] = status
    deepening["last_new_high_medium"] = int(new_high_medium)

    max_passes = int(deepening.get("max_passes", DEFAULT_MAX_DEEPENING_PASSES))
    deepening["saturated"] = int(new_high_medium) == 0 or deepening["pass_number"] >= max_passes
    state["wave"] = "wave-4-deepening"
    state["updated_at"] = _utc_now()
    atomic_write_json(out / "state.json", state)

    _append_jsonl(
        out / "logs" / "events.jsonl",
        {
            "timestamp": state["updated_at"],
            "wave": "wave-4",
            "kind": "deepening_pass",
            "message": f"Deepening lens '{lens}' ({status}): new_high_medium={new_high_medium}",
            "meta": dict(deepening),
        },
    )
    return deepening


def stage_sandbox(
    out_dir: Path,
    rel_paths: Optional[List[str]] = None,
    all_code: bool = False,
) -> Dict[str, Any]:
    """Copy scoped source files safely into <out_dir>/sandbox/ excluding secrets & caches."""
    out = out_dir.expanduser().resolve()
    inventory = _load_json(out / "manifests" / "inventory.json", "inventory.json")
    src = Path(inventory["source_dir"]).resolve()
    if not src.is_dir():
        raise EngineError(f"Source directory does not exist: {src}")

    sandbox = out / "sandbox"
    sandbox.mkdir(parents=True, exist_ok=True)
    for cache_sub in ("pycache", "pytest_cache", "tmp"):
        (sandbox / ".cache" / cache_sub).mkdir(parents=True, exist_ok=True)

    candidates: List[str] = []
    blocked: List[Dict[str, str]] = []

    if rel_paths:
        candidates = list(rel_paths)
    elif all_code:
        for item in inventory.get("files", []):
            candidates.append(item["path"])
        for excl in inventory.get("excluded", []):
            blocked.append({"path": excl["path"], "reason": excl["reason"]})
    else:
        raise EngineError("Pass either rel_paths or all_code=True to stage_sandbox")

    max_file_bytes = int(inventory.get("max_file_bytes", DEFAULT_MAX_FILE_BYTES))
    copied: List[str] = []
    seen_blocked: Set[str] = {b["path"] for b in blocked}
    for rel in sorted(set(candidates)):
        raw_str = str(rel)
        raw_norm = raw_str.replace("\\", "/")
        raw_segments = [s for s in raw_norm.split("/") if s]
        if (
            not raw_str.strip()
            or Path(raw_str).is_absolute()
            or raw_norm.startswith("/")
            or any(seg in (".", "..") for seg in raw_segments)
        ):
            if raw_str not in seen_blocked:
                blocked.append({"path": raw_str, "reason": "invalid_or_outside_source"})
                seen_blocked.add(raw_str)
            continue
        clean_rel = "/".join(raw_segments)
        reason = _is_sandbox_blocked_rel(clean_rel)
        if reason:
            if clean_rel not in seen_blocked:
                blocked.append({"path": clean_rel, "reason": reason})
                seen_blocked.add(clean_rel)
            continue
        if _has_symlink_or_junction(src, clean_rel):
            if clean_rel not in seen_blocked:
                blocked.append({"path": clean_rel, "reason": "symlink_blocked"})
                seen_blocked.add(clean_rel)
            continue
        src_file = (src / clean_rel).resolve()
        if not _is_within_or_equal(src_file, src) or not src_file.is_file():
            blocked.append({"path": clean_rel, "reason": "missing_or_outside_source"})
            continue
        resolved_rel = src_file.relative_to(src).as_posix()
        resolved_reason = _is_sandbox_blocked_rel(resolved_rel)
        if resolved_reason:
            if clean_rel not in seen_blocked:
                blocked.append({"path": clean_rel, "reason": resolved_reason})
                seen_blocked.add(clean_rel)
            continue
        if src_file.stat().st_size > max_file_bytes:
            if clean_rel not in seen_blocked:
                blocked.append({"path": clean_rel, "reason": "exceeds_max_bytes"})
                seen_blocked.add(clean_rel)
            continue
        dest_file = (sandbox / clean_rel).resolve()
        if not _is_within_or_equal(dest_file, sandbox):
            blocked.append({"path": clean_rel, "reason": "outside_sandbox"})
            continue
        dest_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dest_file)
        copied.append(clean_rel)

    manifest = {
        "timestamp": _utc_now(),
        "source_dir": str(src),
        "sandbox_dir": str(sandbox),
        "copied": copied,
        "blocked": blocked,
        "cache_dirs": ["sandbox/.cache/pycache", "sandbox/.cache/pytest_cache", "sandbox/.cache/tmp"],
        "recommended_env": {
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPYCACHEPREFIX": str(sandbox / ".cache" / "pycache"),
            "TMPDIR": str(sandbox / ".cache" / "tmp"),
            "TEMP": str(sandbox / ".cache" / "tmp"),
            "PYTHONPATH": os.pathsep.join([str(sandbox / "src"), str(sandbox)]),
        },
    }
    atomic_write_json(sandbox / "sandbox-manifest.json", manifest)
    state_path = out / "state.json"
    state = _load_json(state_path, "state.json")
    if state.get("wave") in ("wave-0-initialized", "wave-1-auditing", "wave-2-synthesis"):
        state["wave"] = "wave-3-sandbox"
        state["updated_at"] = manifest["timestamp"]
        atomic_write_json(state_path, state)
    _append_jsonl(
        out / "logs" / "events.jsonl",
        {
            "timestamp": manifest["timestamp"],
            "wave": "wave-3",
            "kind": "stage_sandbox",
            "message": f"Staged {len(copied)} file(s) to sandbox ({len(blocked)} blocked)",
            "meta": {"copied_count": len(copied), "blocked_count": len(blocked)},
        },
    )
    render_outputs(out)
    return manifest


def init_run(
    source_dir: Path,
    out_dir: Optional[Path] = None,
    max_cluster_bytes: int = DEFAULT_MAX_CLUSTER_BYTES,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> Dict[str, Any]:
    """Initialize output workspace from read-only scan of source_dir."""
    src = source_dir.expanduser().resolve()
    target_out = (
        validate_out_dir(src, out_dir)
        if out_dir is not None
        else resolve_default_out_dir(src)
    )
    target_out.mkdir(parents=True, exist_ok=True)
    for sub in OUTPUT_SUBDIRS:
        (target_out / sub).mkdir(parents=True, exist_ok=True)

    scan = _scan_source(src, max_file_bytes=max_file_bytes)
    domain = _detect_domain(src, scan["files"])
    clusters = _build_clusters(scan["files"], max_cluster_bytes=max_cluster_bytes)
    now = _utc_now()

    inventory = {
        "schema_version": 1,
        "created_at": now,
        "updated_at": now,
        "source_dir": str(src),
        "max_file_bytes": max_file_bytes,
        "total_files": len(scan["files"]),
        "total_bytes": sum(f["size"] for f in scan["files"]),
        "initial_cache_dirs": scan["initial_cache_dirs"],
        "files": scan["files"],
        "excluded": scan["excluded"],
    }
    clusters_doc = {
        "schema_version": 1,
        "max_cluster_bytes": max_cluster_bytes,
        "clusters": clusters,
    }
    state: Dict[str, Any] = {
        "schema_version": 1,
        "created_at": now,
        "updated_at": now,
        "source_dir": str(src),
        "out_dir": str(target_out),
        "domain": domain,
        "wave": "wave-0-initialized",
        "stale_proposals": [],
        "deepening": {
            "pass_number": 0,
            "max_passes": DEFAULT_MAX_DEEPENING_PASSES,
            "completed_lenses": [],
            "saturated": False,
        },
        "last_readonly_check": None,
        "progress": {},
    }

    atomic_write_json(target_out / "manifests" / "inventory.json", inventory)
    atomic_write_json(target_out / "manifests" / "clusters.json", clusters_doc)
    atomic_write_json(target_out / "state.json", state)

    action_q = target_out / "reports" / "action-queue.md"
    if not action_q.exists():
        atomic_write_text(
            action_q,
            "# Prioritized Action Queue\n\nNo verified optimization proposals finalized yet.\n",
        )
    decisions_doc = target_out / "reports" / "decisions-and-assumptions.md"
    if not decisions_doc.exists():
        atomic_write_text(
            decisions_doc,
            "# Decisions and Assumptions Log\n\nRecord autonomous defaults `[ASSUMPTION]` and deferred choices `[NEEDS_HUMAN_DECISION]` below.\n",
        )

    _append_jsonl(
        target_out / "logs" / "events.jsonl",
        {
            "timestamp": now,
            "wave": "wave-0",
            "kind": "init",
            "message": f"Initialized read-only audit of {src} ({len(scan['files'])} files, {len(clusters)} clusters)",
            "meta": {"domain": domain},
        },
    )

    render_outputs(target_out)
    return _load_json(target_out / "state.json", "state.json")


def verify_readonly(out_dir: Path) -> Dict[str, Any]:
    """Compare live source_dir against recorded inventory.json without mutating source."""
    out = out_dir.expanduser().resolve()
    inventory = _load_json(out / "manifests" / "inventory.json", "inventory.json")
    state = _load_json(out / "state.json", "state.json")

    src = Path(inventory["source_dir"])
    if not src.is_dir():
        raise EngineError(f"Recorded source directory no longer exists: {src}")

    current = _scan_source(src, max_file_bytes=int(inventory.get("max_file_bytes", DEFAULT_MAX_FILE_BYTES)))
    old_map = {f["path"]: f for f in inventory.get("files", [])}
    new_map = {f["path"]: f for f in current["files"]}

    old_keys = set(old_map.keys())
    new_keys = set(new_map.keys())
    added = sorted(new_keys - old_keys)
    removed = sorted(old_keys - new_keys)

    modified: List[str] = []
    mtime_warnings: List[str] = []
    for rel in sorted(old_keys & new_keys):
        o = old_map[rel]
        n = new_map[rel]
        if o["sha256"] != n["sha256"] or o["size"] != n["size"]:
            modified.append(rel)
        elif o["mtime_ns"] != n["mtime_ns"]:
            mtime_warnings.append(rel)

    initial_caches = set(inventory.get("initial_cache_dirs", []))
    cache_dirs_created = sorted(set(current["initial_cache_dirs"]) - initial_caches)
    passed = not (added or removed or modified or cache_dirs_created)

    result: Dict[str, Any] = {
        "timestamp": _utc_now(),
        "passed": passed,
        "added": added,
        "removed": removed,
        "modified": modified,
        "cache_dirs_created": cache_dirs_created,
        "mtime_warnings": mtime_warnings,
    }

    state["last_readonly_check"] = result
    state["updated_at"] = result["timestamp"]
    atomic_write_json(out / "state.json", state)
    _append_jsonl(
        out / "logs" / "events.jsonl",
        {
            "timestamp": result["timestamp"],
            "wave": state.get("wave", "unknown"),
            "kind": "readonly_check",
            "message": "Read-only seal PASSED" if passed else "Read-only seal FAILED",
            "meta": result,
        },
    )
    return result


def resume_run(out_dir: Path) -> Dict[str, Any]:
    """Resume from state.json, performing incremental delta re-sync if source changed."""
    out = out_dir.expanduser().resolve()
    state = _load_json(out / "state.json", "state.json")
    inventory = _load_json(out / "manifests" / "inventory.json", "inventory.json")
    clusters_doc = _load_json(out / "manifests" / "clusters.json", "clusters.json")

    src = Path(inventory["source_dir"])
    if not src.is_dir():
        raise EngineError(f"Recorded source directory no longer exists: {src}")

    max_file_bytes = int(inventory.get("max_file_bytes", DEFAULT_MAX_FILE_BYTES))
    max_cluster_bytes = int(clusters_doc.get("max_cluster_bytes", DEFAULT_MAX_CLUSTER_BYTES))
    current = _scan_source(src, max_file_bytes=max_file_bytes)

    old_map = {f["path"]: f for f in inventory.get("files", [])}
    new_map = {f["path"]: f for f in current["files"]}
    old_keys = set(old_map.keys())
    new_keys = set(new_map.keys())

    added = sorted(new_keys - old_keys)
    removed = sorted(old_keys - new_keys)
    modified = sorted(
        rel
        for rel in (old_keys & new_keys)
        if old_map[rel]["sha256"] != new_map[rel]["sha256"]
        or old_map[rel]["size"] != new_map[rel]["size"]
    )
    changed_or_removed: Set[str] = set(modified) | set(removed)

    clusters: List[Dict[str, Any]] = clusters_doc.get("clusters", [])
    reopened_clusters: List[str] = []
    updated_clusters: List[Dict[str, Any]] = []

    max_num = 0
    for cluster in clusters:
        match = re.match(r"^C-(\d+)$", cluster.get("cluster_id", ""))
        if match:
            max_num = max(max_num, int(match.group(1)))

        c_files = cluster.get("files", [])
        touched = any(f in changed_or_removed for f in c_files)
        remaining_files = [f for f in c_files if f in new_map]
        if not remaining_files:
            if touched:
                reopened_clusters.append(cluster["cluster_id"])
            continue
        if touched:
            cluster["files"] = remaining_files
            cluster["total_bytes"] = sum(new_map[f]["size"] for f in remaining_files)
            cluster["status"] = "pending"
            reopened_clusters.append(cluster["cluster_id"])
        updated_clusters.append(cluster)

    if added:
        added_items = [new_map[rel] for rel in added]
        updated_clusters.extend(
            _build_clusters(
                added_items,
                max_cluster_bytes=max_cluster_bytes,
                start_index=max_num + 1,
            )
        )

    stale_findings: List[str] = []
    findings_path = out / "findings" / "findings.jsonl"
    if changed_or_removed and findings_path.exists():
        rows, _ = _read_jsonl_tolerant(findings_path)
        reopened_set = set(reopened_clusters)
        changed_rows = False
        for row in rows:
            loc = str(row.get("location", ""))
            loc_matched = any(loc == rel or loc.startswith(rel + ":") for rel in changed_or_removed)
            if row.get("cluster_id") in reopened_set or loc_matched:
                if row.get("status") != "stale_source_changed":
                    row["status"] = "stale_source_changed"
                    changed_rows = True
                if "id" in row:
                    stale_findings.append(str(row["id"]))
        if changed_rows:
            atomic_write_text(
                findings_path,
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
            )

    stale_proposals: List[str] = list(state.get("stale_proposals", []))
    proposals_dir = out / "proposals"
    if changed_or_removed and proposals_dir.is_dir():
        for prop_file in sorted(proposals_dir.glob("*.md")):
            text = prop_file.read_text(encoding="utf-8", errors="replace")
            if _proposal_mentions_any_path(text, changed_or_removed):
                if prop_file.name not in stale_proposals:
                    stale_proposals.append(prop_file.name)

    if added or removed or modified:
        now = _utc_now()
        inventory["updated_at"] = now
        inventory["files"] = current["files"]
        inventory["excluded"] = current["excluded"]
        inventory["total_files"] = len(current["files"])
        inventory["total_bytes"] = sum(f["size"] for f in current["files"])
        clusters_doc["clusters"] = updated_clusters
        state["stale_proposals"] = stale_proposals
        state["domain"] = _detect_domain(src, current["files"])
        deepening_state = state.setdefault(
            "deepening",
            {
                "pass_number": 0,
                "max_passes": DEFAULT_MAX_DEEPENING_PASSES,
                "completed_lenses": [],
                "saturated": False,
            },
        )
        deepening_state["saturated"] = False
        pending_after = [
            c["cluster_id"]
            for c in updated_clusters
            if c.get("status") in ("pending", "in_progress")
        ]
        if pending_after:
            state["wave"] = "wave-1-auditing"
        elif state.get("wave") in ("wave-3-sandbox", "wave-4-deepening"):
            state["wave"] = "wave-2-synthesis"
        atomic_write_json(out / "manifests" / "inventory.json", inventory)
        atomic_write_json(out / "manifests" / "clusters.json", clusters_doc)
        atomic_write_json(out / "state.json", state)
        _append_jsonl(
            out / "logs" / "events.jsonl",
            {
                "timestamp": now,
                "wave": state.get("wave", "resume"),
                "kind": "resume_delta",
                "message": (
                    f"Delta re-sync: +{len(added)} added, ~{len(modified)} modified, -{len(removed)} removed"
                ),
                "meta": {
                    "added": added,
                    "removed": removed,
                    "modified": modified,
                    "reopened_clusters": reopened_clusters,
                    "stale_findings": stale_findings,
                },
            },
        )
        render_outputs(out)

    pending_clusters = [
        c["cluster_id"]
        for c in updated_clusters
        if c.get("status") in ("pending", "in_progress")
    ]
    return {
        "out_dir": str(out),
        "source_dir": str(src),
        "wave": state.get("wave"),
        "pending_clusters": pending_clusters,
        "delta": {
            "added": added,
            "removed": removed,
            "modified": modified,
            "reopened_clusters": reopened_clusters,
            "stale_findings": stale_findings,
            "stale_proposals": stale_proposals,
        },
        "deepening": state.get("deepening", {}),
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="deep-system-optimizer deterministic engine")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--source", type=Path, required=True)
    p_init.add_argument("--out", type=Path, default=None)
    p_init.add_argument("--max-cluster-bytes", type=int, default=DEFAULT_MAX_CLUSTER_BYTES)
    p_init.add_argument("--max-file-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES)

    p_res = sub.add_parser("resume")
    p_res.add_argument("--out", type=Path, required=True)

    p_ev = sub.add_parser("log-event")
    p_ev.add_argument("--out", type=Path, required=True)
    p_ev.add_argument("--wave", required=True)
    p_ev.add_argument("--kind", required=True)
    p_ev.add_argument("--message", required=True)
    p_ev.add_argument("--meta-json", default="{}")

    p_sub = sub.add_parser("log-subagent")
    p_sub.add_argument("--out", type=Path, required=True)
    p_sub.add_argument("--wave", required=True)
    p_sub.add_argument("--role", required=True)
    p_sub.add_argument("--scope", required=True)
    p_sub.add_argument("--status", required=True)
    p_sub.add_argument("--summary", default="")

    p_f = sub.add_parser("log-finding")
    p_f.add_argument("--out", type=Path, required=True)
    p_f.add_argument("--cluster", required=True)
    p_f.add_argument("--severity", required=True)
    p_f.add_argument("--category", required=True)
    p_f.add_argument("--title", required=True)
    p_f.add_argument("--location", required=True)
    p_f.add_argument("--evidence", required=True)
    p_f.add_argument("--confidence", required=True)
    p_f.add_argument("--recommendation", default="")

    p_mc = sub.add_parser("mark-cluster")
    p_mc.add_argument("--out", type=Path, required=True)
    p_mc.add_argument("--cluster", required=True)
    p_mc.add_argument("--status", required=True)
    p_mc.add_argument("--notes", default="")

    p_adv = sub.add_parser("advance-deepening")
    p_adv.add_argument("--out", type=Path, required=True)
    p_adv.add_argument("--lens", required=True)
    p_adv.add_argument("--status", default="completed")
    p_adv.add_argument("--new-high-medium", type=int, default=0)

    p_sb = sub.add_parser("stage-sandbox")
    p_sb.add_argument("--out", type=Path, required=True)
    sb_mode = p_sb.add_mutually_exclusive_group(required=True)
    sb_mode.add_argument("--paths", nargs="+", default=None)
    sb_mode.add_argument("--all-code", action="store_true")

    p_ro = sub.add_parser("verify-readonly")
    p_ro.add_argument("--out", type=Path, required=True)

    p_ren = sub.add_parser("render")
    p_ren.add_argument("--out", type=Path, required=True)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            res = init_run(
                args.source,
                args.out,
                max_cluster_bytes=args.max_cluster_bytes,
                max_file_bytes=args.max_file_bytes,
            )
            print(json.dumps(res, ensure_ascii=False))
            return 0
        if args.command == "resume":
            res = resume_run(args.out)
            print(json.dumps(res, ensure_ascii=False))
            return 0
        if args.command == "log-event":
            meta = json.loads(args.meta_json)
            res = log_event(args.out, args.wave, args.kind, args.message, meta=meta)
            print(json.dumps(res, ensure_ascii=False))
            return 0
        if args.command == "log-subagent":
            res = log_subagent(args.out, args.wave, args.role, args.scope, args.status, args.summary)
            print(json.dumps(res, ensure_ascii=False))
            return 0
        if args.command == "log-finding":
            res = log_finding(
                args.out,
                args.cluster,
                args.severity,
                args.category,
                args.title,
                args.location,
                args.evidence,
                args.confidence,
                args.recommendation,
            )
            print(json.dumps(res, ensure_ascii=False))
            return 0
        if args.command == "mark-cluster":
            res = mark_cluster(args.out, args.cluster, args.status, args.notes)
            print(json.dumps(res, ensure_ascii=False))
            return 0
        if args.command == "advance-deepening":
            res = advance_deepening(args.out, args.lens, args.status, args.new_high_medium)
            print(json.dumps(res, ensure_ascii=False))
            return 0
        if args.command == "stage-sandbox":
            res = stage_sandbox(args.out, rel_paths=args.paths, all_code=args.all_code)
            print(json.dumps(res, ensure_ascii=False))
            return 0
        if args.command == "verify-readonly":
            res = verify_readonly(args.out)
            print(json.dumps(res, ensure_ascii=False))
            return 0 if res["passed"] else 1
        if args.command == "render":
            res = render_outputs(args.out)
            print(json.dumps({k: str(v) for k, v in res.items()}, ensure_ascii=False))
            return 0
    except (EngineError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
