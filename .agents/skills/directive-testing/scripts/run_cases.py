"""Thin CLI entrypoint for approved Directive case execution."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from directive_testing.case_runner import main


if __name__ == "__main__":
    raise SystemExit(main())
