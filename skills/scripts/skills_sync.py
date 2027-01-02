#!/usr/bin/env python3
"""CLI orchestrator for remote external skill catalog, search, and sparse install."""

import argparse
import json
from pathlib import Path
import sys
from typing import Dict, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(REPO_ROOT))

from skills.scripts.skills_sync_lib.catalog import build_catalog, needs_catalog_refresh, search_catalog
from skills.scripts.skills_sync_lib.fetcher import install_targets
from skills.scripts.skills_sync_lib.sources import (
    DEFAULT_CACHE_PATH,
    DEFAULT_DEST_DIR,
    DEFAULT_MANIFEST_PATH,
    load_sources,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Sync remote external skills declared in skills/external-sources.json."
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH, help="Path to external-sources.json.")
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE_PATH, help="Path to catalog cache JSON.")

    sub = parser.add_subparsers(dest="command", required=True)

    p_catalog = sub.add_parser("catalog", help="Refresh local searchable metadata cache using sparse SKILL.md fetch.")
    p_catalog.add_argument("sources", nargs="*", help="Optional subset of source IDs to refresh.")

    p_search = sub.add_parser("search", help="Search the local external skill catalog cache.")
    p_search.add_argument("query", help="Case-insensitive search keyword.")
    p_search.add_argument("--source", default=None, help="Restrict search to a single source ID.")
    p_search.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_install = sub.add_parser(
        "install",
        help="Install '<source>/<skill-path>' or whole '<source>' into destination dir.",
    )
    p_install.add_argument(
        "targets",
        nargs="+",
        help="Targets formatted as '<source>' or '<source>/<skill-path>' (matching configured skill_depth).",
    )
    p_install.add_argument("--dest", type=Path, default=DEFAULT_DEST_DIR, help="Destination skills directory.")
    p_install.add_argument("--force", action="store_true", help="Overwrite existing skill directories.")
    p_install.add_argument("--dry-run", action="store_true", help="Preview actions without network or file writes.")

    return parser


def _cmd_catalog(args: argparse.Namespace) -> int:
    sources = load_sources(args.manifest)
    payload = build_catalog(
        sources,
        args.cache,
        selected_sources=args.sources or None,
        on_progress=lambda msg: print(msg, file=sys.stderr, flush=True),
    )
    total = len(payload["skills"])
    src_count = len(payload["sources"])
    print(f"SUCCESS: Cached {total} skills across {src_count} sources in {args.cache}.")
    for source_id, info in payload["sources"].items():
        unit = "skill" if info["skill_count"] == 1 else "skills"
        print(f"  - {source_id}: {info['skill_count']} {unit} @ {info['commit'][:7]}")
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    matches = search_catalog(args.cache, args.query, source_filter=args.source)
    if args.json:
        print(json.dumps(matches, indent=2, ensure_ascii=False))
        return 0
    if not matches:
        print(f"No matches for '{args.query}'.")
        return 0
    print(f"Found {len(matches)} match(es) for '{args.query}':")
    for item in matches:
        desc = item.get("description", "")
        short_desc = desc if len(desc) <= 120 else desc[:117] + "..."
        print(f"  - {item['source']}/{item['skill']}: {short_desc}")
    return 0


def _cmd_install(args: argparse.Namespace) -> int:
    sources = load_sources(args.manifest)
    results = install_targets(
        args.targets,
        sources,
        dest_dir=args.dest,
        force=args.force,
        dry_run=args.dry_run,
        cache_path=args.cache,
    )
    installed_commits: Dict[str, str] = {}
    skipped = 0
    for res in results:
        if res.status == "skipped-exists":
            skipped += 1
            print(f"  SKIP (exists; pass --force to overwrite): {res.source_id}/{res.skill_name} -> {res.dest_path}")
        elif res.status == "installed" and res.commit:
            installed_commits[res.source_id] = res.commit
            print(f"  INSTALLED: {res.source_id}/{res.skill_name} @ {res.commit[:7]} -> {res.dest_path}")
        else:
            print(f"  {res.status.upper()}: {res.source_id}/{res.skill_name} -> {res.dest_path}")
    if installed_commits and not args.dry_run:
        stale_sources = needs_catalog_refresh(args.cache, installed_commits, sources=sources)
        if stale_sources:
            build_catalog(
                sources,
                args.cache,
                selected_sources=stale_sources,
                on_progress=lambda msg: print(msg, file=sys.stderr, flush=True),
                commit_overrides={sid: installed_commits[sid] for sid in stale_sources},
            )
            for sid in stale_sources:
                print(f"CACHE UPDATED: {sid} @ {installed_commits[sid][:7]} -> {args.cache}")
    if skipped and not args.dry_run:
        return 1
    return 0


def _configure_stdio() -> None:
    """Use UTF-8 with replacement on real console/pipe streams to avoid cp1252 crashes."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def main(argv: Optional[Sequence[str]] = None) -> int:
    _configure_stdio()
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "catalog":
            return _cmd_catalog(args)
        if args.command == "search":
            return _cmd_search(args)
        if args.command == "install":
            return _cmd_install(args)
        parser.error(f"Unknown command: {args.command}")
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
