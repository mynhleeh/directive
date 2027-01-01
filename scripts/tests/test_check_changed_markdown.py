"""Behavior tests for changed Markdown selection on real Git snapshots."""

from pathlib import Path
import subprocess
import sys

import scripts.check_changed_markdown as ccm

SCRIPT = Path(__file__).resolve().parents[1] / "check_changed_markdown.py"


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


def test_selects_all_owned_markdown_extensions_and_spaced_paths(tmp_path: Path, monkeypatch) -> None:
    repo, base = new_repo(tmp_path)
    (repo / "docs").mkdir()
    for name in ("a note.md", "config.qmd", "reference.markdown", "ignored.txt"):
        (repo / "docs" / name).write_text("# Document\n", encoding="utf-8")
    git(repo, "add", "docs")
    git(repo, "commit", "-qm", "new documents")
    monkeypatch.chdir(repo)
    assert [p.as_posix() for p in ccm.select_changed_markdown(base, "HEAD")] == [
        "docs/a note.md", "docs/config.qmd", "docs/reference.markdown"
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
        "skills/INDEX.md", "skills/external/vendor/example.md",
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
