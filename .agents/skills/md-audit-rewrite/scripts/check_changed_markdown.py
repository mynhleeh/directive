"""Lint repository-owned Markdown changed between two Git revisions."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys

_CHECK_MD_PATH = Path(__file__).resolve().parent / "check_md.py"


def _load_check_md():
    spec = importlib.util.spec_from_file_location("md_audit_check_md", _CHECK_MD_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load Markdown validator: {_CHECK_MD_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["md_audit_check_md"] = module
    spec.loader.exec_module(module)
    return module


check_md = _load_check_md()

MARKDOWN_SUFFIXES = {".md", ".qmd", ".markdown"}
EXCLUDED_PREFIXES = (
    "skills/diagram-skills-package/",
    "skills/external/",
    "skills/owned/md2latex-ptit/tests/fixtures/",
)
REVISION_RE = re.compile(r"[0-9a-fA-F]{40}")


def _git_toplevel() -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        check=True, capture_output=True,
    )
    return Path(os.fsdecode(result.stdout.rstrip(b"\r\n"))).resolve()


def select_changed_markdown(base: str, head: str) -> list[Path]:
    """Return owned, existing Markdown files (repo-relative) changed in the snapshot."""
    if not REVISION_RE.fullmatch(base) or not (head == "HEAD" or REVISION_RE.fullmatch(head)):
        raise ValueError("Expected a full Git commit SHA or HEAD for the head revision.")
    root = _git_toplevel()
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--name-only", "--diff-filter=ACMRT", "-z", base, head, "--"],
        check=True, capture_output=True,
    )
    selected: list[Path] = []
    for raw_name in result.stdout.split(b"\0"):
        if not raw_name:
            continue
        name = os.fsdecode(raw_name)
        if name == "skills/INDEX.md" or name.startswith(EXCLUDED_PREFIXES):
            continue
        path = Path(name)
        if path.suffix.lower() not in MARKDOWN_SUFFIXES:
            continue
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Unsafe changed Markdown path: {name}")
        full_path = root / path
        if full_path.is_symlink():
            raise ValueError(f"Unsafe changed Markdown path: {name}")
        if not full_path.is_file() or not full_path.resolve().is_relative_to(root):
            raise ValueError(f"Missing or outside-repository Markdown path: {name}")
        selected.append(path)
    return selected


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    check_links = False
    if args and args[0] == "--check-links":
        check_links = True
        args = args[1:]
    if len(args) != 2:
        print("Expected [--check-links] base and head revisions.", file=sys.stderr)
        return 1
    try:
        root = _git_toplevel()
        files = select_changed_markdown(args[0], args[1])
        if not files:
            return 0
        cli_args = (["--check-links"] if check_links else []) + ["--", *(str(root / path) for path in files)]
        return check_md.main(cli_args)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Cannot validate changed Markdown: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
