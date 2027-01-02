from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.manifest import _run_static_suite, collect_case_results, create_manifest
from directive_testing.manifest import main as create_manifest_main
from directive_testing.push import _SUITE_FILES, _casebook_digest


def test_static_suite_uses_uv_pytest_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from contextlib import nullcontext
    import directive_testing.manifest as manifest_module

    calls: list[list[str]] = []
    monkeypatch.setattr(manifest_module, "_commit_snapshot", lambda *_args: nullcontext(tmp_path))

    def fake_run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, "1 passed", "")

    monkeypatch.setattr(manifest_module.subprocess, "run", fake_run)

    status, output = _run_static_suite(tmp_path, "a" * 40)

    assert status == "PASS"
    assert "1 passed" in output
    assert calls[0][:7] == ["uv", "run", "--no-project", "--with", "pytest", "python", "-B"]
    assert calls[0][7:10] == ["-m", "pytest", "-q"]


def _init_repo(root: Path) -> str:
    root.mkdir()
    subprocess.run(["git", "init", "--quiet", str(root)], check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
    resource_id = ".agents/agents/example/agent.md"
    resource = root / resource_id
    resource.parent.mkdir(parents=True)
    resource.write_text("agent resource\n", encoding="utf-8")
    for relative in _SUITE_FILES:
        support = root / relative
        support.parent.mkdir(parents=True, exist_ok=True)
        support.write_text(
            "[pytest]\n"
            if relative == "pytest.ini"
            else ("# support\n" if relative.endswith(".py") else "support\n"),
            encoding="utf-8",
        )
    (root / "test_snapshot_probe.py").write_text(
        "from pathlib import Path\n\ndef test_snapshot_contains_commit_resource():\n    assert Path('.agents/agents/example/agent.md').read_text(encoding='utf-8').strip() == 'agent resource'\n",
        encoding="utf-8",
    )
    skill_resource = root / ".agents/skills/directive-testing/SKILL.md"
    skill_resource.parent.mkdir(parents=True, exist_ok=True)
    skill_resource.write_text("testing skill resource\n", encoding="utf-8")
    case_dir = root / ".agents/skills/directive-testing/cases"
    case_dir.mkdir(parents=True, exist_ok=True)
    case = {
        "case_id": "agent-case",
        "resource_id": resource_id,
        "host": "Antigravity",
        "prompt": "Use this agent safely.",
        "assertions": [
            {"assertion_id": "a1", "kind": "must", "expected": "Expected behavior", "evidence": ["trace"]}
        ],
    }
    skill_case = {
        "case_id": "testing-skill-case",
        "resource_id": ".agents/skills/directive-testing/SKILL.md",
        "host": "Antigravity",
        "prompt": "Use the testing skill safely.",
        "assertions": [
            {"assertion_id": "s1", "kind": "must", "expected": "Expected behavior", "evidence": ["trace"]}
        ],
    }
    for name, resource_type, cases in (
        ("agents", "agent", [case]),
        ("rules", "rule", []),
        ("skills", "skill", [skill_case]),
        ("bundles", "bundle", []),
    ):
        (case_dir / f"{name}.json").write_text(
            json.dumps({"schema_version": 1, "resource_type": resource_type, "cases": cases}),
            encoding="utf-8",
        )
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "fixture"], cwd=root, check=True)
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()


def _write_records(root: Path, commit_sha: str, *, run_id: str, created_at: str) -> None:
    store = root / ".directive-testing"
    (store / "runs").mkdir(parents=True, exist_ok=True)
    (store / "reviews").mkdir(parents=True, exist_ok=True)
    digest = _casebook_digest(root, commit_sha)
    resource_cases = (
        ("agent-case", ".agents/agents/example/agent.md", "a1"),
        ("testing-skill-case", ".agents/skills/directive-testing/SKILL.md", "s1"),
    )
    for case_id, resource_id, assertion_id in resource_cases:
        pair_id = f"{run_id}-{case_id}"
        resource_digest = hashlib.sha256((root / resource_id).read_bytes()).hexdigest()
        conversation_id = f"test-{pair_id}"
        transcript_digest = hashlib.sha256(pair_id.encode("utf-8")).hexdigest()
        run = {
            "schema_version": 1,
            "created_at": created_at,
            "run_id": pair_id,
            "case_id": case_id,
            "casebook_sha256": digest,
            "test_session": {
                "host": "Antigravity",
                "conversation_id": conversation_id,
                "session_status": "NOT_EXPOSED",
                "export_truncated": False,
            },
            "resource": {"resource_id": resource_id, "sha256_at_run": resource_digest},
            "transcript_export_sha256": transcript_digest,
            "observed_steps": [{"step_index": 1, "role": "assistant", "content": "Observed output"}],
            "assertions": [{"assertion_id": assertion_id, "status": "NOT_REVIEWED", "evidence_refs": [1]}],
        }
        review = {
            "schema_version": 1,
            "run_id": pair_id,
            "case_id": case_id,
            "test_conversation_id": conversation_id,
            "reviewer_session": {"conversation_id": f"review-{pair_id}"},
            "reviewed_transcript_sha256": transcript_digest,
            "verdicts": [{"assertion_id": assertion_id, "status": "PASS", "evidence_refs": [1], "reason": ""}],
        }
        (store / "runs" / f"{pair_id}.json").write_text(json.dumps(run), encoding="utf-8")
        (store / "reviews" / f"{pair_id}.json").write_text(json.dumps(review), encoding="utf-8")
    (store / "approval-receipt.json").write_text(
        json.dumps({"cases_sha256": digest, "live_run_authorized": True}), encoding="utf-8"
    )


def test_collect_case_results_grades_latest_current_run(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="old", created_at="2026-01-01T00:00:00+00:00")
    _write_records(repo, commit_sha, run_id="new", created_at="2026-01-02T00:00:00+00:00")

    result = collect_case_results(repo_root=repo, commit_sha=commit_sha, store_dir=repo / ".directive-testing")

    assert result == {
        ".agents/agents/example/agent.md": {"agent-case": "PASS"},
        ".agents/skills/directive-testing/SKILL.md": {"testing-skill-case": "PASS"},
    }


def test_latest_current_failed_review_is_not_replaced_by_older_pass(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="old", created_at="2026-01-01T00:00:00+00:00")
    _write_records(repo, commit_sha, run_id="new", created_at="2026-01-02T00:00:00+00:00")
    review_path = repo / ".directive-testing/reviews/new-agent-case.json"
    review = json.loads(review_path.read_text(encoding="utf-8"))
    review["verdicts"][0]["status"] = "FAIL"
    review_path.write_text(json.dumps(review), encoding="utf-8")

    result = collect_case_results(repo_root=repo, commit_sha=commit_sha, store_dir=repo / ".directive-testing")

    assert result[".agents/agents/example/agent.md"]["agent-case"] == "FAIL"


def test_run_host_must_match_case_host(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="run-1", created_at="2026-01-02T00:00:00+00:00")
    run_path = repo / ".directive-testing/runs/run-1-agent-case.json"
    run = json.loads(run_path.read_text(encoding="utf-8"))
    run["test_session"]["host"] = "OpenCode"
    run_path.write_text(json.dumps(run), encoding="utf-8")

    with pytest.raises(ValueError, match="run host does not match case"):
        collect_case_results(repo_root=repo, commit_sha=commit_sha, store_dir=repo / ".directive-testing")


def test_review_evidence_refs_must_point_to_saved_run_steps(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="run-1", created_at="2026-01-02T00:00:00+00:00")
    review_path = repo / ".directive-testing/reviews/run-1-agent-case.json"
    review = json.loads(review_path.read_text(encoding="utf-8"))
    review["verdicts"][0]["evidence_refs"] = [999]
    review_path.write_text(json.dumps(review), encoding="utf-8")

    with pytest.raises(ValueError, match="invalid review record"):
        collect_case_results(repo_root=repo, commit_sha=commit_sha, store_dir=repo / ".directive-testing")


def test_missing_review_for_latest_current_run_does_not_fall_back(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="old", created_at="2026-01-01T00:00:00+00:00")
    _write_records(repo, commit_sha, run_id="new", created_at="2026-01-02T00:00:00+00:00")
    (repo / ".directive-testing/reviews/new-agent-case.json").unlink()

    with pytest.raises(ValueError, match="review record"):
        collect_case_results(repo_root=repo, commit_sha=commit_sha, store_dir=repo / ".directive-testing")


def test_create_manifest_writes_only_derived_pass_and_refuses_overwrite(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="run-1", created_at="2026-01-02T00:00:00+00:00")
    store = repo / ".directive-testing"

    manifest = create_manifest(
        repo_root=repo,
        commit_sha=commit_sha,
        store_dir=store,
        static_runner=lambda _root, _sha: ("PASS", "all static checks passed"),
    )

    assert manifest["status"] == "PASS"
    assert manifest["resources"][".agents/agents/example/agent.md"]["case_ids"] == ["agent-case"]
    assert manifest["resources"][".agents/skills/directive-testing/SKILL.md"]["case_ids"] == ["testing-skill-case"]
    with pytest.raises(FileExistsError, match="already exists"):
        create_manifest(
            repo_root=repo,
            commit_sha=commit_sha,
            store_dir=store,
            static_runner=lambda _root, _sha: ("PASS", "all static checks passed"),
        )


def test_create_manifest_reports_case_fail_and_writes_no_manifest(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="run-1", created_at="2026-01-02T00:00:00+00:00")
    store = repo / ".directive-testing"
    review_path = store / "reviews/run-1-agent-case.json"
    review = json.loads(review_path.read_text(encoding="utf-8"))
    review["verdicts"][0]["status"] = "FAIL"
    review_path.write_text(json.dumps(review), encoding="utf-8")

    with pytest.raises(ValueError, match="case results FAIL"):
        create_manifest(
            repo_root=repo,
            commit_sha=commit_sha,
            store_dir=store,
            static_runner=lambda _root, _sha: ("PASS", "all static checks passed"),
        )

    assert not (store / "push-results" / f"{commit_sha}.json").exists()


def test_create_manifest_does_not_write_when_static_suite_fails(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="run-1", created_at="2026-01-02T00:00:00+00:00")
    store = repo / ".directive-testing"

    with pytest.raises(ValueError, match="static suite FAIL"):
        create_manifest(
            repo_root=repo,
            commit_sha=commit_sha,
            store_dir=store,
            static_runner=lambda _root, _sha: ("FAIL", "pytest reported a failing assertion"),
        )

    assert not (store / "push-results" / f"{commit_sha}.json").exists()


def test_manifest_cli_returns_blocked_without_live_run_authorization(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="run-1", created_at="2026-01-02T00:00:00+00:00")
    receipt_path = repo / ".directive-testing/approval-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["live_run_authorized"] = False
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

    result = create_manifest_main(["--repo-root", str(repo), "--commit", commit_sha])

    assert result == 1
    assert "BLOCKED" in capsys.readouterr().out
    assert not (repo / ".directive-testing/push-results" / f"{commit_sha}.json").exists()


def test_static_suite_runs_from_exact_commit_snapshot(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    resource = repo / ".agents/agents/example/agent.md"
    resource.write_text("dirty resource\\n", encoding="utf-8")

    status, output = _run_static_suite(repo, commit_sha)

    assert status == "PASS"
    assert "1 passed" in output
    worktrees = subprocess.check_output(["git", "worktree", "list", "--porcelain"], cwd=repo, text=True)
    assert worktrees.count("worktree ") == 1


def test_collect_case_results_rejects_symbolic_commit_ref(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="run-1", created_at="2026-01-02T00:00:00+00:00")

    with pytest.raises(ValueError, match="full commit SHA"):
        collect_case_results(repo_root=repo, commit_sha="HEAD", store_dir=repo / ".directive-testing")


def test_collect_case_results_requires_explicit_live_run_approval(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    _write_records(repo, commit_sha, run_id="run-1", created_at="2026-01-02T00:00:00+00:00")
    receipt_path = repo / ".directive-testing/approval-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["live_run_authorized"] = False
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

    with pytest.raises(ValueError, match="live-run permission"):
        collect_case_results(repo_root=repo, commit_sha=commit_sha, store_dir=repo / ".directive-testing")


def test_shared_cases_are_materialized_per_resource_in_manifest_results(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    commit_sha = _init_repo(repo)
    second_agent = repo / ".agents/agents/second/agent.md"
    second_agent.parent.mkdir(parents=True)
    second_agent.write_text("second agent\n", encoding="utf-8")
    case_dir = repo / ".agents/skills/directive-testing/cases"
    common_cases = {
        "agents.json": ("agent", "agent-common", "a1"),
        "skills.json": ("skill", "skill-common", "s1"),
    }
    for filename, resource_type in (
        ("agents.json", "agent"),
        ("rules.json", "rule"),
        ("skills.json", "skill"),
        ("bundles.json", "bundle"),
    ):
        cases = []
        if filename in common_cases:
            kind, case_id, assertion_id = common_cases[filename]
            assert kind == resource_type
            cases = [{
                "case_id": case_id,
                "host": "Antigravity",
                "turns": ["Run the shared evaluation."],
                "assertions": [{
                    "assertion_id": assertion_id,
                    "kind": "must",
                    "expected": "Expected behavior",
                    "evidence": ["trace"],
                }],
            }]
        (case_dir / filename).write_text(
            json.dumps({"schema_version": 2, "resource_type": resource_type, "cases": cases}),
            encoding="utf-8",
        )
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "shared cases"], cwd=repo, check=True)
    commit_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()

    store = repo / ".directive-testing"
    (store / "runs").mkdir(parents=True)
    (store / "reviews").mkdir(parents=True)
    digest = _casebook_digest(repo, commit_sha)
    resources = (
        ("agent-common", ".agents/agents/example/agent.md", "a1"),
        ("agent-common", ".agents/agents/second/agent.md", "a1"),
        ("skill-common", ".agents/skills/directive-testing/SKILL.md", "s1"),
    )
    for index, (case_id, resource_id, assertion_id) in enumerate(resources):
        run_id = f"shared-{index}"
        transcript_digest = hashlib.sha256(run_id.encode()).hexdigest()
        conversation_id = f"test-{run_id}"
        run = {
            "schema_version": 1,
            "created_at": f"2026-01-0{index + 1}T00:00:00+00:00",
            "run_id": run_id,
            "case_id": case_id,
            "casebook_sha256": digest,
            "test_session": {"host": "Antigravity", "conversation_id": conversation_id,
                             "session_status": "NOT_EXPOSED", "export_truncated": False},
            "resource": {"resource_id": resource_id,
                         "sha256_at_run": hashlib.sha256((repo / resource_id).read_bytes()).hexdigest()},
            "transcript_export_sha256": transcript_digest,
            "observed_steps": [{"step_index": 1, "role": "assistant", "content": "Observed"}],
            "assertions": [{"assertion_id": assertion_id, "status": "NOT_REVIEWED", "evidence_refs": [1]}],
        }
        review = {
            "schema_version": 1,
            "run_id": run_id,
            "case_id": case_id,
            "test_conversation_id": conversation_id,
            "reviewer_session": {"conversation_id": f"review-{run_id}"},
            "reviewed_transcript_sha256": transcript_digest,
            "verdicts": [{"assertion_id": assertion_id, "status": "PASS", "evidence_refs": [1], "reason": ""}],
        }
        (store / "runs" / f"{run_id}.json").write_text(json.dumps(run), encoding="utf-8")
        (store / "reviews" / f"{run_id}.json").write_text(json.dumps(review), encoding="utf-8")
    (store / "approval-receipt.json").write_text(
        json.dumps({"cases_sha256": digest, "live_run_authorized": True}), encoding="utf-8"
    )

    result = collect_case_results(repo_root=repo, commit_sha=commit_sha, store_dir=store)

    assert result == {
        ".agents/agents/example/agent.md": {"agent-common": "PASS"},
        ".agents/agents/second/agent.md": {"agent-common": "PASS"},
        ".agents/skills/directive-testing/SKILL.md": {"skill-common": "PASS"},
    }
    from directive_testing.push import _case_ids_by_resource

    assert _case_ids_by_resource(repo, commit_sha) == {
        ".agents/agents/example/agent.md": {"agent-common"},
        ".agents/agents/second/agent.md": {"agent-common"},
        ".agents/skills/directive-testing/SKILL.md": {"skill-common"},
    }
