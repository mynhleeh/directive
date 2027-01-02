"""Behavior tests for changed Markdown selection on real Git snapshots."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_changed_markdown.py"
_SPEC = importlib.util.spec_from_file_location("md_audit_check_changed_markdown", SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
ccm = importlib.util.module_from_spec(_SPEC)
sys.modules["md_audit_check_changed_markdown"] = ccm
_SPEC.loader.exec_module(ccm)


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def new_repo(tmp_path: Path) -> tuple[Path, str]:
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "user.name", "Test")
    (tmp_path / "README.md").write_text("# Baseline\n", encoding="utf-8")
    git(tmp_path, "add", "README.md")
    git(tmp_path, "commit", "-qm", "baseline")
    return tmp_path, git(tmp_path, "rev-parse", "HEAD")


def test_no_changed_markdown_exits_successfully(tmp_path: Path) -> None:
    repo, base = new_repo(tmp_path)
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPT), base, "HEAD"],
        cwd=repo, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_selects_all_owned_markdown_extensions_case_insensitively_and_spaced_paths(
    tmp_path: Path, monkeypatch
) -> None:
    repo, base = new_repo(tmp_path)
    (repo / "docs").mkdir()
    for name in ("a note.md", "UPPER.MD", "config.qmd", "reference.markdown", "ignored.txt"):
        (repo / "docs" / name).write_text("# Document\n", encoding="utf-8")
    git(repo, "add", "docs")
    git(repo, "commit", "-qm", "new documents")
    monkeypatch.chdir(repo)
    assert [p.as_posix() for p in ccm.select_changed_markdown(base, "HEAD")] == [
        "docs/UPPER.MD", "docs/a note.md", "docs/config.qmd", "docs/reference.markdown"
    ]


def test_excludes_deleted_generated_external_and_fixtures(tmp_path: Path, monkeypatch) -> None:
    repo, _ = new_repo(tmp_path)
    (repo / "old.md").write_text("# Old\n", encoding="utf-8")
    (repo / "move.md").write_text("# Move\n", encoding="utf-8")
    git(repo, "add", "old.md", "move.md")
    git(repo, "commit", "-qm", "two more")
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "rm", "old.md")
    git(repo, "mv", "move.md", "moved.md")
    for name in (
        "skills/INDEX.md",
        "skills/diagram-skills-package/vendor/example.md",
        "skills/external/vendor/example.md",
        "skills/owned/md2latex-ptit/tests/fixtures/sample-broken.md",
    ):
        target = repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("Broken `0`.\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "mixed change")
    monkeypatch.chdir(repo)
    assert [p.as_posix() for p in ccm.select_changed_markdown(base, "HEAD")] == ["moved.md"]


def test_main_fails_on_invalid_base(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, _ = new_repo(tmp_path)
    monkeypatch.chdir(repo)
    assert ccm.main(["--bad-revision", "HEAD"]) != 0
    assert capsys.readouterr().err


def test_main_rejects_bad_changed_markdown(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, base = new_repo(tmp_path)
    (repo / "broken.md").write_text("Count `0` items.\n", encoding="utf-8")
    git(repo, "add", "broken.md")
    git(repo, "commit", "-qm", "bad document")
    monkeypatch.chdir(repo)
    assert ccm.main([base, "HEAD"]) != 0
    assert "plain number" in capsys.readouterr().out


def test_main_check_links_mode_catches_broken_relative_link(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo, base = new_repo(tmp_path)
    (repo / "doc.md").write_text("# Doc\n\nSee [gone](missing.md).\n", encoding="utf-8")
    git(repo, "add", "doc.md")
    git(repo, "commit", "-qm", "broken link")
    monkeypatch.chdir(repo)
    assert ccm.main(["--check-links", base, "HEAD"]) != 0
    assert "broken local link 'missing.md'" in capsys.readouterr().out


def test_modified_owned_markdown_is_selected_and_linted(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, base = new_repo(tmp_path)
    (repo / "README.md").write_text("Count `0` items.\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-qm", "modify document")
    monkeypatch.chdir(repo)
    assert [p.as_posix() for p in ccm.select_changed_markdown(base, "HEAD")] == ["README.md"]
    assert ccm.main([base, "HEAD"]) != 0
    assert "plain number" in capsys.readouterr().out


def test_leading_hyphen_markdown_name_is_passed_as_data(tmp_path: Path, monkeypatch) -> None:
    repo, base = new_repo(tmp_path)
    (repo / "-notes.md").write_text("# Valid\n", encoding="utf-8")
    git(repo, "add", "--", "-notes.md")
    git(repo, "commit", "-qm", "add hyphen document")
    monkeypatch.chdir(repo)
    assert ccm.main([base, "HEAD"]) == 0


def test_type_changed_symlink_to_regular_markdown_is_linted(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, _ = new_repo(tmp_path)
    link_blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"], input=b"target.md", cwd=repo,
        check=True, capture_output=True,
    ).stdout.decode().strip()
    git(repo, "update-index", "--add", "--cacheinfo", f"120000,{link_blob},changed.md")
    git(repo, "commit", "-qm", "add link entry")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "changed.md").write_text("Count `0` items.\n", encoding="utf-8")
    file_blob = git(repo, "hash-object", "-w", "changed.md")
    git(repo, "update-index", "--add", "--cacheinfo", f"100644,{file_blob},changed.md")
    git(repo, "commit", "-qm", "replace link with document")
    monkeypatch.chdir(repo)
    assert [p.as_posix() for p in ccm.select_changed_markdown(base, "HEAD")] == ["changed.md"]
    assert ccm.main([base, "HEAD"]) != 0
    assert "plain number" in capsys.readouterr().out


def test_runs_against_git_toplevel_from_subdirectory(tmp_path: Path, monkeypatch, capsys) -> None:
    repo, base = new_repo(tmp_path)
    sub = repo / "docs"
    sub.mkdir()
    (sub / "README.md").write_text("Broken `0` in subdir.\n", encoding="utf-8")
    git(repo, "add", "docs/README.md")
    git(repo, "commit", "-qm", "add subdir readme")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "README.md").write_text("# Clean root\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-qm", "update root readme")
    monkeypatch.chdir(sub)
    assert [p.as_posix() for p in ccm.select_changed_markdown(base, "HEAD")] == ["README.md"]
    assert ccm.main([base, "HEAD"]) == 0
    assert capsys.readouterr().out == ""


def test_check_links_flag_placement_arity_and_mutual_exclusivity(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo, base = new_repo(tmp_path)
    (repo / "other.md").write_text("# Other\n", encoding="utf-8")
    (repo / "doc.md").write_text("# Doc\n\nValid [ok](other.md) with `0`.\n", encoding="utf-8")
    git(repo, "add", "other.md", "doc.md")
    git(repo, "commit", "-qm", "valid link with lint issue")
    monkeypatch.chdir(repo)
    assert ccm.main(["--check-links", base, "HEAD"]) == 0
    assert ccm.main([base, "HEAD"]) != 0
    assert "plain number" in capsys.readouterr().out
    for bad_argv in (
        [base, "HEAD", "--check-links"],
        ["--check-links", "--check-links", base, "HEAD"],
        ["--check-links", base],
    ):
        assert ccm.main(bad_argv) != 0
        assert capsys.readouterr().err


def test_rejects_traversal_symlink_and_outside_root_paths(tmp_path: Path, monkeypatch) -> None:
    import pytest

    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    repo, base = new_repo(repo_dir)
    (repo / "link.md").write_text("# Target\n", encoding="utf-8")
    monkeypatch.chdir(repo)

    real_run = subprocess.run

    def _fake_diff(output: bytes):
        def _runner(cmd, *args, **kwargs):
            if cmd[:2] == ["git", "diff"]:
                return subprocess.CompletedProcess(cmd, 0, stdout=output, stderr=b"")
            return real_run(cmd, *args, **kwargs)

        return _runner

    monkeypatch.setattr(ccm.subprocess, "run", _fake_diff(b"../escape.md\0"))
    with pytest.raises(ValueError, match="Unsafe changed Markdown path"):
        ccm.select_changed_markdown(base, "HEAD")

    monkeypatch.setattr(ccm.subprocess, "run", _fake_diff(b"link.md\0"))
    orig_is_symlink = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda self: self.name == "link.md" or orig_is_symlink(self))
    with pytest.raises(ValueError, match="Unsafe changed Markdown path"):
        ccm.select_changed_markdown(base, "HEAD")

    monkeypatch.setattr(Path, "is_symlink", orig_is_symlink)
    outside = tmp_path / "outside.md"
    outside.write_text("# Out\n", encoding="utf-8")
    orig_resolve = Path.resolve
    monkeypatch.setattr(
        Path,
        "resolve",
        lambda self, strict=False: outside if self.name == "link.md" else orig_resolve(self, strict=strict),
    )
    with pytest.raises(ValueError, match="outside-repository"):
        ccm.select_changed_markdown(base, "HEAD")


def test_git_toplevel_decodes_utf8_non_ascii_repo_path(tmp_path: Path, monkeypatch) -> None:
    repo_dir = tmp_path / "tài liệu"
    repo_dir.mkdir()
    repo, base = new_repo(repo_dir)
    (repo / "README.md").write_text("# Clean UTF-8\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-qm", "update readme")
    monkeypatch.chdir(repo)
    assert ccm._git_toplevel() == repo.resolve()
    assert ccm.main([base, "HEAD"]) == 0
