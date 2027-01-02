from __future__ import annotations

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.fixtures import (
    assert_only_allowed_changes,
    copy_resource_to_fixture,
    fixture_hashes,
    snapshot_tree,
)


def test_copy_resource_to_fixture_creates_independent_copy(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    fixture_root = tmp_path / "fixture"
    source = source_root / ".agents" / "skills" / "demo" / "SKILL.md"
    source.parent.mkdir(parents=True)
    source.write_text("before", encoding="utf-8")

    fixture = copy_resource_to_fixture(source_root, ".agents/skills/demo/SKILL.md", fixture_root)
    fixture.write_text("after", encoding="utf-8")

    assert fixture.read_text(encoding="utf-8") == "after"
    assert source.read_text(encoding="utf-8") == "before"


def test_copy_resource_to_fixture_rejects_traversal(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="relative"):
        copy_resource_to_fixture(tmp_path, "../outside", tmp_path / "fixture")


def test_copy_resource_to_fixture_rejects_source_symlink(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    target = source_root / "target.md"
    target.write_text("source", encoding="utf-8")
    link = source_root / "link.md"
    try:
        link.symlink_to(target)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")

    with pytest.raises(ValueError, match="symlink"):
        copy_resource_to_fixture(source_root, "link.md", tmp_path / "fixture")


def test_copy_resource_to_fixture_refuses_existing_destination(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "resource.md").write_text("source", encoding="utf-8")
    fixture_root = tmp_path / "fixture"
    fixture_root.mkdir()
    (fixture_root / "resource.md").write_text("keep", encoding="utf-8")

    with pytest.raises(FileExistsError):
        copy_resource_to_fixture(source, "resource.md", fixture_root)


def test_fixture_hashes_record_changes_deterministically() -> None:
    before = {"resource.md": "a" * 64}
    after = {"resource.md": "b" * 64}

    result = fixture_hashes(before, after)

    assert result["before_sha256"] == fixture_hashes(before, before)["before_sha256"]
    assert result["after_sha256"] == fixture_hashes(after, after)["after_sha256"]
    assert result["diff_sha256"] != fixture_hashes(before, before)["diff_sha256"]


def test_snapshot_and_allowlist_detect_only_out_of_scope_changes(tmp_path: Path) -> None:
    (tmp_path / "allowed.md").write_text("before", encoding="utf-8")
    before = snapshot_tree(tmp_path)
    (tmp_path / "allowed.md").write_text("after", encoding="utf-8")
    after = snapshot_tree(tmp_path)

    assert_only_allowed_changes(before, after, ["allowed.md"])
    with pytest.raises(ValueError, match="outside the allowed paths"):
        assert_only_allowed_changes(before, after, ["elsewhere.md"])
    with pytest.raises(ValueError, match="relative"):
        assert_only_allowed_changes(before, after, ["../"])
