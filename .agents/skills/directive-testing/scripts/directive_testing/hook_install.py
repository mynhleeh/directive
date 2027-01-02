"""Install the versioned pre-push hook without overwriting user hook settings."""

from __future__ import annotations

from pathlib import Path, PurePosixPath
import argparse
import subprocess


def install_hook(repo_root: Path, hooks_path: str = ".githooks") -> str:
    """Set local core.hooksPath only when unset or already targeting this hook."""
    relative = PurePosixPath(hooks_path)
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        raise ValueError("hooks_path must be a safe repository-relative path")
    root = repo_root.resolve()
    top = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if Path(top).resolve() != root:
        raise ValueError("repo_root must be the Git worktree root")
    hook = root.joinpath(*relative.parts, "pre-push")
    if not hook.is_file():
        raise ValueError(f"versioned pre-push hook is missing: {hook}")

    existing = subprocess.run(
        ["git", "config", "--get", "core.hooksPath"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    current = existing.stdout.strip() if existing.returncode == 0 else None
    if existing.returncode not in (0, 1):
        raise RuntimeError("unable to read effective core.hooksPath")
    if current and current != hooks_path:
        raise ValueError(f"core.hooksPath is already set to {current!r}")
    if current == hooks_path:
        return hooks_path

    subprocess.run(
        ["git", "config", "--local", "core.hooksPath", hooks_path],
        cwd=root,
        check=True,
    )
    return hooks_path



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enable Directive's versioned local pre-push hook.")
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--hooks-path", default=".githooks")
    args = parser.parse_args(argv)
    try:
        hooks_path = install_hook(args.repo_root, args.hooks_path)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"BLOCKED: unable to install local hook: {exc}")
        return 1
    print(f"Installed local Git hooks path: {hooks_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
