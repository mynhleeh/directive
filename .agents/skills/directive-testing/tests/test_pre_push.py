from __future__ import annotations

from pathlib import Path
import hashlib
import json
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.push import (
    _CASEBOOK_FILES,
    _SUITE_FILES,
    _casebook_digest,
    _resource_digest_at_commit,
    _suite_digest,
    check_push,
    create_push_manifest,
    parse_ref_updates,
)
from directive_testing.hook_install import install_hook
from directive_testing.hook_install import main as install_hook_main
from directive_testing.runner import _resource_digest
import subprocess


def test_parse_ref_updates_keeps_multiple_updates_and_identifies_deletions() -> None:
    zero = "0" * 40
    lines = [
        f"refs/heads/main {'a' * 40} refs/heads/main {'b' * 40}",
        f"refs/tags/old {zero} refs/tags/old {'c' * 40}",
    ]

    updates = parse_ref_updates(lines)

    assert len(updates) == 2
    assert updates[0].local_ref == "refs/heads/main"
    assert updates[0].is_deletion is False
    assert updates[1].is_deletion is True


def test_parse_ref_updates_rejects_malformed_or_invalid_object_ids() -> None:
    with pytest.raises(ValueError, match="four fields"):
        parse_ref_updates(["refs/heads/main abc"])
    with pytest.raises(ValueError, match="object ID"):
        parse_ref_updates(["refs/heads/main not-a-sha refs/heads/main " + "a" * 40])


def test_bundle_commit_digest_matches_runner_directory_digest(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    bundle = repo / "bundles" / "example"
    bundle.mkdir(parents=True)
    (bundle / "README.md").write_text("Bundle root.\n", encoding="utf-8")
    skill = bundle / ".agents/skills/example/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("Skill content.\n", encoding="utf-8")
    subprocess.run(["git", "add", "bundles/example"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "bundle"], cwd=repo, check=True)
    commit_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()

    assert _resource_digest_at_commit(repo, commit_sha, "bundles/example") == _resource_digest(bundle)


def test_bundle_commit_digest_ignores_dirty_worktree_content(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    bundle = repo / "bundles" / "example"
    bundle.mkdir(parents=True)
    (bundle / "README.md").write_text("Bundle root.\n", encoding="utf-8")
    subprocess.run(["git", "add", "bundles/example"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "bundle"], cwd=repo, check=True)
    commit_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    committed_digest = _resource_digest_at_commit(repo, commit_sha, "bundles/example")
    (bundle / "README.md").write_text("Changed after commit.\n", encoding="utf-8")

    assert _resource_digest_at_commit(repo, commit_sha, "bundles/example") == committed_digest


def test_bundle_commit_digest_ignores_untracked_worktree_content(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    bundle = repo / "bundles" / "example"
    bundle.mkdir(parents=True)
    (bundle / "README.md").write_text("Bundle root.\n", encoding="utf-8")
    (repo / ".gitignore").write_text("bundles/example/ignored.txt\n", encoding="utf-8")
    subprocess.run(["git", "add", ".gitignore", "bundles/example/README.md"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "bundle"], cwd=repo, check=True)
    commit_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    committed_digest = _resource_digest_at_commit(repo, commit_sha, "bundles/example")
    (bundle / "ignored.txt").write_text("not in commit\n", encoding="utf-8")

    assert _resource_digest_at_commit(repo, commit_sha, "bundles/example") == committed_digest


def test_push_with_in_scope_changes_blocks_without_matching_pass_record(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    resource = repo / ".agents" / "skills" / "example" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("version 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "base"], cwd=repo, check=True)
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    resource.write_text("version 2\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "change"], cwd=repo, check=True)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    update = parse_ref_updates(
        [f"refs/heads/main {head} refs/heads/main {base}"]
    )

    result = check_push(
        update,
        repo_root=repo,
        store_dir=tmp_path / "store",
        dependency_graph={".agents/skills/example/SKILL.md": set()},
    )

    assert result == 1


def test_create_push_manifest_rejects_incomplete_case_results(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    resource_id = ".agents/skills/example/SKILL.md"
    resource = repo / resource_id
    resource.parent.mkdir(parents=True)
    resource.write_text("example skill\n", encoding="utf-8")
    for relative in _SUITE_FILES:
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("support\n", encoding="utf-8")
    case_dir = repo / ".agents/skills/directive-testing/cases"
    case_dir.mkdir(parents=True, exist_ok=True)
    groups = {
        "agents": ("agent", [
            {"case_id": "agent-1", "resource_id": ".agents/agents/directive-architect/agent.md"},
            {"case_id": "agent-2", "resource_id": ".opencode/agents/directive-architect.md"},
        ]),
        "rules": ("rule", [
            {"case_id": "rule-1", "resource_id": ".agents/rules/instruction-library-governance.rule.md"},
        ]),
        "skills": ("skill", [
            {"case_id": "skill-1", "resource_id": resource_id},
            {"case_id": "skill-2", "resource_id": ".agents/skills/directive-testing/SKILL.md"},
        ]),
        "bundles": ("bundle", []),
    }
    for name, (resource_type, cases) in groups.items():
        (case_dir / f"{name}.json").write_text(
            json.dumps({"schema_version": 1, "resource_type": resource_type, "cases": cases}),
            encoding="utf-8",
        )
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "base"], cwd=repo, check=True)
    commit_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    store = tmp_path / "store"
    store.mkdir()
    receipt = store / "approval-receipt.json"
    receipt.write_text(
        json.dumps({"cases_sha256": _casebook_digest(repo, commit_sha), "live_run_authorized": True}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="every resource"):
        create_push_manifest(
            repo_root=repo,
            commit_sha=commit_sha,
            store_dir=store,
            case_results={resource_id: {"skill-1": "PASS"}},
            static_status="PASS",
        )


def test_suite_fingerprint_covers_manifest_creator_changes(tmp_path: Path) -> None:
    from directive_testing.push import _SUITE_FILES, _suite_digest

    repo = tmp_path / "repo"
    _init_repo(repo)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    for relative in (*_SUITE_FILES, "pytest.ini"):
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("version 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "base"], cwd=repo, check=True)
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    creator = repo / ".agents/skills/directive-testing/scripts/create_manifest.py"
    creator.write_text("version 2\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "skill change"], cwd=repo, check=True)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()

    assert _suite_digest(repo, base) != _suite_digest(repo, head)


@pytest.mark.parametrize(
    ("status", "dirty_path", "expected"),
    [("PASS", None, 1), ("FAIL", None, 1), ("PASS", "suite", 1), ("PASS", "casebook", 1)],
)
def test_push_requires_matching_aggregate_manifest_and_clean_suite(
    tmp_path: Path, status: str, dirty_path: str | None, expected: int
) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    from directive_testing.push import _CASEBOOK_FILES, _SUITE_FILES

    case_dir = repo / ".agents" / "skills" / "directive-testing" / "cases"
    case_dir.mkdir(parents=True, exist_ok=True)
    casebook_types = {"agents.json": "agent", "rules.json": "rule", "skills.json": "skill", "bundles.json": "bundle"}
    for filename, resource_type in casebook_types.items():
        cases = []
        if filename == "agents.json":
            cases = [
                {"case_id": "directive-agent-case", "resource_id": ".agents/agents/directive-architect/agent.md"},
                {"case_id": "opencode-agent-case", "resource_id": ".opencode/agents/directive-architect.md"},
            ]
        elif filename == "rules.json":
            cases = [
                {"case_id": "governance-rule-case", "resource_id": ".agents/rules/instruction-library-governance.rule.md"}
            ]
        elif filename == "skills.json":
            cases = [
                {"case_id": "example-case", "resource_id": ".agents/skills/example/SKILL.md"},
                {"case_id": "testing-skill-case", "resource_id": ".agents/skills/directive-testing/SKILL.md"},
            ]
        (case_dir / filename).write_text(
            json.dumps({"schema_version": 1, "resource_type": resource_type, "cases": cases}),
            encoding="utf-8",
        )
    for relative in _SUITE_FILES:
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("support\n", encoding="utf-8")
    resource = repo / ".agents" / "skills" / "example" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("version 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "base"], cwd=repo, check=True)
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    resource.write_text("version 2\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "change"], cwd=repo, check=True)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    store = tmp_path / "store"
    results = store / "push-results"
    results.mkdir(parents=True)
    manifest = {
        "schema_version": 1,
        "commit_sha": head,
        "status": status,
        "casebook_sha256": _casebook_digest(repo, head),
        "suite_sha256": _suite_digest(repo, head),
        "resources": {
            ".agents/skills/example/SKILL.md": {
                "status": "PASS",
                "sha256": _resource_digest_at_commit(repo, head, ".agents/skills/example/SKILL.md"),
                "case_ids": ["example-case"],
            }
        },
    }
    (results / f"{head}.json").write_text(json.dumps(manifest), encoding="utf-8")
    (store / "approval-receipt.json").write_text(
        json.dumps(
            {
                "cases_sha256": _casebook_digest(repo, head),
                "live_run_authorized": True,
            }
        ),
        encoding="utf-8",
    )

    if dirty_path == "suite":
        (repo / ".agents/skills/directive-testing/scripts/pre_push.py").write_text(
            "uncommitted change\n", encoding="utf-8"
        )
    elif dirty_path == "casebook":
        (repo / ".agents/skills/directive-testing/cases/skills.json").write_text(
            "uncommitted case change\n", encoding="utf-8"
        )
    result = check_push(
        parse_ref_updates([f"refs/heads/main {head} refs/heads/main {base}"]),
        repo_root=repo,
        store_dir=store,
        dependency_graph={".agents/skills/example/SKILL.md": set()},
    )

    assert result == expected


def _init_repo(path: Path) -> None:
    path.mkdir()
    subprocess.run(["git", "init", "--quiet", str(path)], check=True)


@pytest.mark.parametrize(
    ("manifest_status", "live_run_authorized", "expected_status"),
    [("FAIL", True, 1), ("PASS", False, 1), ("PASS", True, 1)],
)
def test_push_requires_case_coverage_passing_manifest_and_explicit_run_approval(
    tmp_path: Path,
    manifest_status: str,
    live_run_authorized: bool,
    expected_status: int,
) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    resource_id = ".agents/skills/example/SKILL.md"
    resource = repo / resource_id
    resource.parent.mkdir(parents=True)
    resource.write_text("version 1\n", encoding="utf-8")
    suite_files = _SUITE_FILES
    for relative in suite_files:
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("test suite placeholder\n", encoding="utf-8")
    case_dir = repo / ".agents/skills/directive-testing/cases"
    case_dir.mkdir(parents=True, exist_ok=True)
    for filename in _CASEBOOK_FILES:
        (case_dir / filename).write_text("{}", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "base"], cwd=repo, check=True)
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    resource.write_text("version 2\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "change"], cwd=repo, check=True)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    store = tmp_path / "store" / "push-results"
    store.mkdir(parents=True)
    (store / f"{head}.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "commit_sha": head,
                "status": manifest_status,
                "casebook_sha256": _casebook_digest(repo, head),
                "suite_sha256": _suite_digest(repo, head),
                "resources": {
                    resource_id: {
                        "status": "PASS",
                        "sha256": _resource_digest_at_commit(repo, head, resource_id),
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    case_digest = _casebook_digest(repo, head)
    (tmp_path / "store" / "approval-receipt.json").write_text(
        json.dumps(
            {"cases_sha256": case_digest, "live_run_authorized": live_run_authorized}
        ),
        encoding="utf-8",
    )
    update = parse_ref_updates([f"refs/heads/main {head} refs/heads/main {base}"])

    result = check_push(
        update,
        repo_root=repo,
        store_dir=tmp_path / "store",
        dependency_graph={resource_id: set()},
    )

    assert result == expected_status


def test_install_hook_sets_only_empty_or_matching_local_path(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    hook = repo / ".githooks" / "pre-push"
    hook.parent.mkdir()
    hook.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")

    assert install_hook(repo) == ".githooks"
    assert install_hook(repo) == ".githooks"
    configured = subprocess.check_output(
        ["git", "config", "--local", "--get", "core.hooksPath"], cwd=repo, text=True
    ).strip()
    assert configured == ".githooks"


def test_install_hook_cli_sets_local_path_without_overwriting_existing_config(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    hook = repo / ".githooks" / "pre-push"
    hook.parent.mkdir()
    hook.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")

    assert install_hook_main(["--repo-root", str(repo)]) == 0
    configured = subprocess.check_output(
        ["git", "config", "--local", "--get", "core.hooksPath"], cwd=repo, text=True
    ).strip()
    assert configured == ".githooks"


def test_install_hook_refuses_to_replace_an_existing_custom_path(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    hook = repo / ".githooks" / "pre-push"
    hook.parent.mkdir()
    hook.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    subprocess.run(
        ["git", "config", "--local", "core.hooksPath", ".custom-hooks"],
        cwd=repo,
        check=True,
    )

    with pytest.raises(ValueError, match="already set"):
        install_hook(repo)
