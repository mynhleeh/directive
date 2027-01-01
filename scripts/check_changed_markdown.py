"""Lint repository-owned Markdown changed between two Git revisions."""

from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys

if __package__:
    from . import check_markdown
else:
    import check_markdown

MARKDOWN_SUFFIXES = {".md", ".qmd", ".markdown"}
EXCLUDED_PREFIXES = (
    "skills/external/",
    "skills/owned/md2latex-ptit/tests/fixtures/",
)
REVISION_RE = re.compile(r"[0-9a-fA-F]{40}")


def select_changed_markdown(base: str, head: str) -> list[Path]:
    """Return owned, existing Markdown files changed in the checked-out snapshot."""
    if not REVISION_RE.fullmatch(base) or not (head == "HEAD" or REVISION_RE.fullmatch(head)):
        raise ValueError("Expected a full Git commit SHA or HEAD for the head revision.")
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--name-only", "--diff-filter=ACMRT", "-z", base, head, "--"],
        check=True, capture_output=True,
    )
    root = Path.cwd().resolve()
    selected: list[Path] = []
    for raw_name in result.stdout.split(b"\0"):
        if not raw_name:
            continue
        name = os.fsdecode(raw_name)
        if name == "skills/INDEX.md" or name.startswith(EXCLUDED_PREFIXES):
            continue
        path = Path(name)
        if path.suffix not in MARKDOWN_SUFFIXES:
            continue
        if path.is_absolute() or ".." in path.parts or path.is_symlink():
            raise ValueError(f"Unsafe changed Markdown path: {name}")
        if not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError(f"Missing or outside-repository Markdown path: {name}")
        selected.append(path)
    return selected


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("Expected base and head revisions.", file=sys.stderr)
        return 1
    try:
        files = select_changed_markdown(args[0], args[1])
        return check_markdown.main(["--", *(str(path) for path in files)]) if files else 0
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Cannot validate changed Markdown: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
