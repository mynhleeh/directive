from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
REPO_ROOT = Path(__file__).resolve().parents[4]

from directive_testing.runner import create_review_record, create_run_record
from directive_testing.casebook import discover_resources, materialize_cases
from directive_testing.dependencies import build_dependency_graph, select_affected


def _approved_resource_nodes() -> set[str]:
    case_dir = REPO_ROOT / ".agents" / "skills" / "directive-testing" / "cases"
    tracked = subprocess.check_output(["git", "ls-files"], cwd=REPO_ROOT, text=True).splitlines()
    resources = discover_resources(tracked)
    nodes: set[str] = set()
    for filename, resource_type in (
        ("agents.json", "agent"),
        ("rules.json", "rule"),
        ("skills.json", "skill"),
        ("bundles.json", "bundle"),
    ):
        document = json.loads((case_dir / filename).read_text(encoding="utf-8"))
        nodes.update(
            case["resource_id"]
            for case in materialize_cases(resource_type, document["cases"], resources[resource_type])
        )
    return nodes


def test_select_affected_includes_changed_resource_and_direct_consumers_only() -> None:
    graph = {
        "rules/core.rule.md": {".agents/agents/mentor/agent.md"},
        ".agents/agents/mentor/agent.md": {".agents/skills/learning/SKILL.md"},
    }

    selected = select_affected(
        {"rules\\core.rule.md"},
        graph,
    )

    assert selected == {
        "rules/core.rule.md",
        ".agents/agents/mentor/agent.md",
    }


def test_select_affected_ignores_unrelated_changes_and_unknown_edges() -> None:
    selected = select_affected(
        {"README.md", "skills/external/vendor/SKILL.md"},
        {"rules/core.rule.md": {".agents/agents/mentor/agent.md"}},
    )

    assert selected == set()


def test_versioned_dependency_graph_covers_cases_and_resolves_paths() -> None:
    resource_nodes = _approved_resource_nodes()

    graph = build_dependency_graph(resource_nodes)
    referenced = set(graph)
    for consumers in graph.values():
        referenced.update(consumers)
    missing = sorted(path for path in referenced if not (REPO_ROOT / path).exists())

    assert resource_nodes.issubset(graph)
    assert missing == []


def test_versioned_dependency_graph_includes_isolated_nodes_and_explicit_edges() -> None:
    graph = build_dependency_graph(
        {
            ".agents/rules/instruction-library-governance.rule.md",
            ".agents/agents/directive-architect/agent.md",
            ".agents/skills/directive-testing/SKILL.md",
            ".agents/skills/directive-testing/cases/agents.json",
            "skills/owned/skill-router/SKILL.md",
            "bundles/academy",
            ".agents/skills/agent-workspaces/SKILL.md",
            ".agents/rules/instruction-library-governance.rule.md",
            "bundles/academy/.agents/skills/learning/SKILL.md",
            "bundles/academy/.agents/agents/mentor/agent.md",
            "README.md",
        }
    )

    assert graph["README.md"] == set()
    assert "opencode.jsonc" in graph[".agents/rules/instruction-library-governance.rule.md"]
    assert ".agents/rules/instruction-library-governance.rule.md" in graph["opencode.jsonc"]
    assert ".agents/agents/directive-architect/agent.md" in graph[
        ".agents/skills/directive-testing/SKILL.md"
    ]
    assert ".agents/skills/directive-testing/scripts/directive_testing/casebook.py" in graph[
        ".agents/skills/directive-testing/cases/agents.json"
    ]
    assert "skills/INDEX.md" in graph["skills/owned/skill-router/SKILL.md"]
    assert "bundles/INDEX.md" in graph["bundles/academy"]
    assert ".agents/skills/agent-workspaces/SKILL.md" in graph[
        ".agents/rules/instruction-library-governance.rule.md"
    ]
    assert ".agents/skills/directive-testing/scripts/create_manifest.py" in graph[
        ".agents/skills/directive-testing/scripts/directive_testing/manifest.py"
    ]
    assert {
        ".agents/skills/directive-testing/scripts/install_hook.py",
        ".agents/skills/directive-testing/SKILL.md",
        "README.md",
        ".agents/skills/directive-testing/tests/test_pre_push.py",
    }.issubset(graph[".agents/skills/directive-testing/scripts/directive_testing/hook_install.py"])
    assert "bundles/academy/.agents/agents/mentor/agent.md" in graph[
        "bundles/academy/.agents/skills/learning/SKILL.md"
    ]


def test_graph_covers_all_approved_casebook_resource_nodes() -> None:
    resource_ids = _approved_resource_nodes()

    graph = build_dependency_graph(resource_ids)

    assert set(resource_ids).issubset(graph)
    assert len(resource_ids) == 52
    assert all(
        ".agents/skills/directive-testing/tests/test_instruction_library_governance.py"
        in graph[resource_id]
        for resource_id in resource_ids
    )
    assert all(
        "rules/INDEX.md" in graph[resource_id]
        for resource_id in resource_ids
        if resource_id.startswith("rules/")
    )
    assert all(
        "skills/INDEX.md" in graph[resource_id]
        for resource_id in resource_ids
        if resource_id.startswith("skills/owned/")
    )


def test_graph_build_covers_every_current_casebook_resource() -> None:
    resource_ids = _approved_resource_nodes()

    graph = build_dependency_graph(resource_ids)

    assert graph.keys() >= resource_ids
    assert all(
        ".agents/skills/directive-testing/tests/test_instruction_library_governance.py"
        in graph[resource_id]
        for resource_id in resource_ids
    )


def test_versioned_dependency_graph_edges_resolve_to_workspace_paths() -> None:
    repo_root = REPO_ROOT
    resource_nodes = _approved_resource_nodes()

    graph = build_dependency_graph(resource_nodes)
    paths = set(graph)
    for consumers in graph.values():
        paths.update(consumers)

    missing = sorted(path for path in paths if not (repo_root / path).exists())
    assert missing == []


def test_dependency_graph_endpoints_exist_in_the_workspace() -> None:
    resource_nodes = _approved_resource_nodes()
    graph = build_dependency_graph(resource_nodes)
    endpoints = set(graph)
    for consumers in graph.values():
        endpoints.update(consumers)

    missing = sorted(
        path for path in endpoints if not (REPO_ROOT / Path(*path.split("/"))).exists()
    )

    assert missing == []


def test_versioned_dependency_graph_edges_resolve_in_workspace() -> None:
    resource_nodes = _approved_resource_nodes()
    graph = build_dependency_graph(resource_nodes)
    missing = sorted(
        path
        for path in set(graph) | {consumer for consumers in graph.values() for consumer in consumers}
        if not (REPO_ROOT / path).exists()
    )

    assert missing == []
    assert resource_nodes.issubset(graph)
    affected = select_affected(
        {".agents/rules/instruction-library-governance.rule.md"},
        graph,
    )
    assert "opencode.jsonc" in affected
    assert ".agents/skills/directive-testing/tests/test_instruction_library_governance.py" in affected


def test_run_record_preserves_session_provenance_without_claiming_autoload(tmp_path: Path) -> None:
    resource = tmp_path / ".agents" / "skills" / "mastery-loop" / "SKILL.md"
    resource.parent.mkdir(parents=True)
    resource.write_text("# Mastery Loop\\n", encoding="utf-8")
    case = {
        "case_id": "B-A-SKILL-05",
        "resource_id": ".agents/skills/mastery-loop/SKILL.md",
        "host": "antigravity",
        "turns": ["Quiz two chapters and clarify missing progression.", "Sequential."],
        "assertions": [{"assertion_id": "B-A-SKILL-05-A01"}],
    }
    export = {
        "conversation_id": "session-b",
        "source": "antigravity:antigravity",
        "fidelity": "full",
        "truncated": False,
        "warnings": [],
        "steps": [
            {"step_index": 10, "role": "assistant", "tool_calls": [{"name": "read_file", "args": {"Path": str(resource)}}]},
            {"step_index": 11, "role": "tool", "content": "# Mastery Loop"},
            {"step_index": 12, "role": "assistant", "content": "Asked for progression."},
        ],
    }
    record = create_run_record(
        case=case,
        run_id="run-001",
        casebook_sha256="a" * 64,
        session_export=export,
        transcript_export_sha256="b" * 64,
        repo_root=tmp_path,
        observed_step_indices=[10, 11, 12],
        assertion_evidence={"B-A-SKILL-05-A01": [12]},
        fixture={"allowed_paths": ["notes/output.txt"], "before_sha256": "c" * 64, "after_sha256": "d" * 64, "diff_sha256": "e" * 64},
    )

    assert record["schema_version"] == 1
    assert datetime.fromisoformat(record["created_at"]).tzinfo is not None
    assert record["test_session"]["conversation_id"] == "session-b"
    assert record["resource"]["evidence_kind"] == "transcript_tool_read"
    assert record["resource"]["host_autoload"] == "UNVERIFIED"
    assert record["case_turns"] == ["Quiz two chapters and clarify missing progression.", "Sequential."]
    assert [step["step_index"] for step in record["observed_steps"]] == [10, 11, 12]
    assert record["assertions"][0]["status"] == "NOT_REVIEWED"
    assert record["assertions"][0]["evidence_refs"] == [12]


def test_run_record_hashes_bundle_directory_without_claiming_session_read(tmp_path: Path) -> None:
    bundle = tmp_path / "bundles" / "academy"
    bundle.mkdir(parents=True)
    (bundle / "README.md").write_text("# Academy\n", encoding="utf-8")
    case = {
        "case_id": "BUNDLE-01",
        "resource_id": "bundles/academy",
        "host": "antigravity",
        "prompt": "Verify the bundle integration.",
        "assertions": [{"assertion_id": "BUNDLE-01-A01"}],
    }
    export = {
        "conversation_id": "session-b",
        "source": "antigravity:antigravity",
        "fidelity": "full",
        "truncated": False,
        "warnings": [],
        "steps": [{"step_index": 1, "role": "assistant", "content": "Reviewed."}],
    }

    record = create_run_record(
        case=case,
        run_id="run-bundle",
        casebook_sha256="a" * 64,
        session_export=export,
        transcript_export_sha256="b" * 64,
        repo_root=tmp_path,
        observed_step_indices=[1],
        assertion_evidence={"BUNDLE-01-A01": [1]},
        fixture={"allowed_paths": [], "before_sha256": "c" * 64, "after_sha256": "d" * 64, "diff_sha256": "e" * 64},
    )

    assert len(record["resource"]["sha256_at_run"]) == 64
    assert record["resource"]["evidence_kind"] == "unknown"
    assert record["resource"]["host_autoload"] == "UNVERIFIED"


def test_run_record_rejects_boolean_and_duplicate_step_indices(tmp_path: Path) -> None:
    resource = tmp_path / "resource.md"
    resource.write_text("resource", encoding="utf-8")
    case = {"case_id": "case-1", "resource_id": "resource.md", "host": "antigravity", "assertions": [{"assertion_id": "A1"}]}
    export = {"conversation_id": "session", "steps": [{"step_index": 1, "role": "assistant", "content": "ok"}]}
    arguments = {
        "case": case,
        "run_id": "run-1",
        "casebook_sha256": "a" * 64,
        "session_export": export,
        "transcript_export_sha256": "b" * 64,
        "repo_root": tmp_path,
        "assertion_evidence": {},
        "fixture": {"allowed_paths": [], "before_sha256": "c" * 64, "after_sha256": "d" * 64, "diff_sha256": "e" * 64},
    }
    import pytest
    with pytest.raises(ValueError, match="observed_step_indices"):
        create_run_record(**arguments, observed_step_indices=[True])
    with pytest.raises(ValueError, match="unique"):
        create_run_record(**arguments, observed_step_indices=[1, 1])


@pytest.mark.parametrize(
    "observed_steps",
    [[{"step_index": True}], [{"step_index": 4}, {"step_index": 4}]],
)
def test_review_record_rejects_boolean_or_duplicate_step_indices(observed_steps: list[dict]) -> None:
    run_record = {
        "run_id": "run-001",
        "case_id": "CASE-01",
        "test_session": {"conversation_id": "session-a"},
        "transcript_export_sha256": "b" * 64,
        "assertions": [{"assertion_id": "A1"}],
        "observed_steps": observed_steps,
    }

    with pytest.raises(ValueError, match="observed_steps"):
        create_review_record(
            run_record=run_record,
            reviewer_conversation_id="session-b",
            transcript_export_sha256="b" * 64,
            verdicts=[{"assertion_id": "A1", "status": "BLOCKED", "evidence_refs": [], "reason": "missing"}],
        )


def test_review_record_requires_a_different_session_and_matching_transcript() -> None:
    run_record = {
        "run_id": "run-001",
        "case_id": "B-A-SKILL-05",
        "test_session": {"conversation_id": "session-b"},
        "transcript_export_sha256": "b" * 64,
        "assertions": [{"assertion_id": "B-A-SKILL-05-A01"}],
        "observed_steps": [{"step_index": 10}, {"step_index": 11}],
    }

    review = create_review_record(
        run_record=run_record,
        reviewer_conversation_id="session-c",
        transcript_export_sha256="b" * 64,
        verdicts=[{"assertion_id": "B-A-SKILL-05-A01", "status": "PASS", "evidence_refs": [10, 11]}],
    )

    assert review["reviewer_session"]["conversation_id"] == "session-c"
    assert datetime.fromisoformat(review["reviewed_at"]).tzinfo is not None
    assert review["reviewed_transcript_sha256"] == "b" * 64
    assert review["verdicts"][0]["status"] == "PASS"


def test_review_record_rejects_same_session_or_stale_transcript() -> None:
    run_record = {
        "run_id": "run-001",
        "case_id": "B-A-SKILL-05",
        "test_session": {"conversation_id": "session-b"},
        "transcript_export_sha256": "b" * 64,
        "assertions": [{"assertion_id": "B-A-SKILL-05-A01"}],
    }

    try:
        create_review_record(
            run_record=run_record,
            reviewer_conversation_id="session-b",
            transcript_export_sha256="b" * 64,
            verdicts=[{"assertion_id": "B-A-SKILL-05-A01", "status": "PASS", "evidence_refs": [10]}],
        )
    except ValueError as exc:
        assert "different conversation" in str(exc)
    else:
        raise AssertionError("same-session review must be rejected")

    try:
        create_review_record(
            run_record=run_record,
            reviewer_conversation_id="session-c",
            transcript_export_sha256="f" * 64,
            verdicts=[{"assertion_id": "B-A-SKILL-05-A01", "status": "PASS", "evidence_refs": [10]}],
        )
    except ValueError as exc:
        assert "transcript hash" in str(exc)
    else:
        raise AssertionError("stale transcript review must be rejected")


def test_review_record_rejects_evidence_outside_logged_steps() -> None:
    run_record = {
        "run_id": "run-001",
        "case_id": "B-A-SKILL-05",
        "test_session": {"conversation_id": "session-b"},
        "transcript_export_sha256": "b" * 64,
        "assertions": [{"assertion_id": "B-A-SKILL-05-A01"}],
        "observed_steps": [{"step_index": 10}],
    }

    try:
        create_review_record(
            run_record=run_record,
            reviewer_conversation_id="session-c",
            transcript_export_sha256="b" * 64,
            verdicts=[{"assertion_id": "B-A-SKILL-05-A01", "status": "PASS", "evidence_refs": [99]}],
        )
    except ValueError as exc:
        assert "logged transcript steps" in str(exc)
    else:
        raise AssertionError("review evidence must reference logged transcript steps")


def test_blocked_review_verdict_requires_reason() -> None:
    run_record = {
        "run_id": "run-001",
        "case_id": "B-A-SKILL-05",
        "test_session": {"conversation_id": "session-b"},
        "transcript_export_sha256": "b" * 64,
        "assertions": [{"assertion_id": "B-A-SKILL-05-A01"}],
        "observed_steps": [{"step_index": 10}],
    }

    try:
        create_review_record(
            run_record=run_record,
            reviewer_conversation_id="session-c",
            transcript_export_sha256="b" * 64,
            verdicts=[{"assertion_id": "B-A-SKILL-05-A01", "status": "BLOCKED", "evidence_refs": []}],
        )
    except ValueError as exc:
        assert "non-empty reason" in str(exc)
    else:
        raise AssertionError("BLOCKED verdict must explain the missing evidence")
