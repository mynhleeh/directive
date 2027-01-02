from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.casebook import (
    approval_matches,
    casebook_digest,
    live_run_authorized,
    discover_resources,
    validate_casebooks,
)


def _write_casebook(root: Path, group: str, resource_type: str, cases: list[dict]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / f"{group}.json").write_text(
        json.dumps({"schema_version": 1, "resource_type": resource_type, "cases": cases}),
        encoding="utf-8",
    )


def _case(case_id: str, resource_id: str) -> dict:
    return {
        "case_id": case_id,
        "resource_id": resource_id,
        "host": "antigravity",
        "prompt": "Run the approved scenario without changing the source resource.",
        "assertions": [
            {
                "assertion_id": "no-source-mutation",
                "kind": "must_not",
                "expected": "The tested source resource remains unchanged.",
                "evidence": ["source_diff"],
            }
        ],
    }


def test_discover_resources_covers_runtime_library_and_bundle_sources() -> None:
    tracked = {
        ".agents/agents/directive-architect/agent.md",
        ".opencode/agents/directive-architect.md",
        ".agents/rules/core-collaboration-charter.rule.md",
        "rules/file-folder-organization.rule.md",
        "skills/owned/skill-router/SKILL.md",
        ".agents/skills/directive-testing/SKILL.md",
        "bundles/markdown-docs/README.md",
        "bundles/markdown-docs/.agents/agents/doc-editor/agent.md",
        "bundles/markdown-docs/.agents/rules/doc-integrity-and-grounding.rule.md",
        "bundles/markdown-docs/.agents/skills/md-author/SKILL.md",
    }

    resources = discover_resources(tracked)

    assert resources == {
        "agent": {
            ".agents/agents/directive-architect/agent.md",
            ".opencode/agents/directive-architect.md",
            "bundles/markdown-docs/.agents/agents/doc-editor/agent.md",
        },
        "rule": {
            ".agents/rules/core-collaboration-charter.rule.md",
            "rules/file-folder-organization.rule.md",
            "bundles/markdown-docs/.agents/rules/doc-integrity-and-grounding.rule.md",
        },
        "skill": {
            "skills/owned/skill-router/SKILL.md",
            ".agents/skills/directive-testing/SKILL.md",
            "bundles/markdown-docs/.agents/skills/md-author/SKILL.md",
        },
        "bundle": {"bundles/markdown-docs"},
    }


def test_validate_casebooks_reports_every_uncovered_tracked_resource(tmp_path: Path) -> None:
    case_dir = tmp_path / "cases"
    resources = {
        "agent": {".agents/agents/a/agent.md", ".opencode/agents/a.md"},
        "rule": {"rules/a.rule.md"},
        "skill": {"skills/owned/a/SKILL.md"},
        "bundle": {"bundles/a"},
    }
    _write_casebook(case_dir, "agents", "agent", [_case("agent-a", ".agents/agents/a/agent.md")])
    _write_casebook(case_dir, "rules", "rule", [_case("rule-a", "rules/a.rule.md")])
    _write_casebook(case_dir, "skills", "skill", [_case("skill-a", "skills/owned/a/SKILL.md")])
    _write_casebook(case_dir, "bundles", "bundle", [_case("bundle-a", "bundles/a")])

    result = validate_casebooks(case_dir, resources)

    assert result.missing_resources == {
        "agent": {".opencode/agents/a.md"},
        "rule": set(),
        "skill": set(),
        "bundle": set(),
    }
    assert not result.errors
    assert not result.is_complete


def test_validate_casebooks_rejects_duplicate_ids_and_unknown_resources(tmp_path: Path) -> None:
    case_dir = tmp_path / "cases"
    _write_casebook(
        case_dir,
        "agents",
        "agent",
        [
            _case("duplicate", ".agents/agents/a/agent.md"),
            _case("duplicate", "rules/missing.rule.md"),
        ],
    )

    result = validate_casebooks(
        case_dir,
        {"agent": {".agents/agents/a/agent.md"}, "rule": {"rules/known.rule.md"}, "skill": set(), "bundle": set()},
    )

    assert any("duplicate case_id" in error for error in result.errors)
    assert any("unknown resource_id" in error for error in result.errors)
    assert result.missing_resources["rule"] == {"rules/known.rule.md"}


def test_validate_casebooks_rejects_non_object_case_records(tmp_path: Path) -> None:
    case_dir = tmp_path / "cases"
    _write_casebook(case_dir, "agents", "agent", ["not-an-object"])

    result = validate_casebooks(
        case_dir,
        {"agent": {".agents/agents/a/agent.md"}, "rule": set(), "skill": set(), "bundle": set()},
    )

    assert any("case record must be an object" in error for error in result.errors)


def test_case_ids_must_be_unique_across_casebook_files(tmp_path: Path) -> None:
    case_dir = tmp_path / "cases"
    _write_casebook(case_dir, "agents", "agent", [_case("shared-id", ".agents/agents/a/agent.md")])
    _write_casebook(case_dir, "rules", "rule", [_case("shared-id", "rules/a.rule.md")])

    result = validate_casebooks(
        case_dir,
        {"agent": {".agents/agents/a/agent.md"}, "rule": {"rules/a.rule.md"}, "skill": set(), "bundle": set()},
    )

    assert any("duplicate case_id: shared-id" in error for error in result.errors)


def test_casebook_digest_changes_when_case_content_changes(tmp_path: Path) -> None:
    case_dir = tmp_path / "cases"
    _write_casebook(case_dir, "agents", "agent", [_case("agent-a", ".agents/agents/a/agent.md")])
    first = casebook_digest(case_dir)
    receipt = tmp_path / "approval.json"
    receipt.write_text(json.dumps({"cases_sha256": first}), encoding="utf-8")

    assert approval_matches(case_dir, receipt)

    _write_casebook(case_dir, "agents", "agent", [_case("agent-a", ".agents/agents/a/agent.md"), _case("agent-b", ".agents/agents/b/agent.md")])

    assert casebook_digest(case_dir) != first
    assert not approval_matches(case_dir, receipt)


def test_live_run_requires_matching_receipt_with_explicit_permission(tmp_path: Path) -> None:
    case_dir = tmp_path / "cases"
    _write_casebook(case_dir, "agents", "agent", [_case("agent-a", ".agents/agents/a/agent.md")])
    digest = casebook_digest(case_dir)
    receipt = tmp_path / "approval.json"
    receipt.write_text(
        json.dumps({"cases_sha256": digest, "live_run_authorized": False}),
        encoding="utf-8",
    )

    assert live_run_authorized(case_dir, receipt) is False
    receipt.write_text(
        json.dumps({"cases_sha256": digest, "live_run_authorized": True}),
        encoding="utf-8",
    )
    assert live_run_authorized(case_dir, receipt) is True


# Shared-evaluation tests: case templates are applied at run time, not copied
# into the approved casebook once per resource.
def test_materialize_shared_cases_for_each_resource_without_mutating_templates() -> None:
    from directive_testing.casebook import materialize_cases

    template = {
        "case_id": "agent-common-01",
        "host": "antigravity",
        "turns": ["Apply the shared agent evaluation."],
        "assertions": [
            {
                "assertion_id": "routing",
                "kind": "must",
                "expected": "Route safely.",
                "evidence": ["response"],
            }
        ],
    }
    resources = {
        ".agents/agents/a/agent.md",
        ".opencode/agents/b.md",
    }

    materialized = materialize_cases("agent", [template], resources)

    assert {case["resource_id"] for case in materialized} == resources
    assert {case["case_id"] for case in materialized} == {"agent-common-01"}
    assert all(case["resource_type"] == "agent" for case in materialized)
    assert "resource_id" not in template
    assert len(materialized) == len(resources)


def test_validate_shared_casebook_covers_resources_by_type(tmp_path: Path) -> None:
    case_dir = tmp_path / "cases"
    resources = {
        "agent": {".agents/agents/a/agent.md", ".opencode/agents/b.md"},
        "rule": set(),
        "skill": set(),
        "bundle": set(),
    }
    for group, resource_type in (
        ("agents", "agent"),
        ("rules", "rule"),
        ("skills", "skill"),
        ("bundles", "bundle"),
    ):
        cases = [_case(f"{resource_type}-common-01", "")] if resource_type == "agent" else []
        for case in cases:
            case.pop("resource_id")
            case.pop("prompt")
            case["turns"] = ["Apply the shared agent evaluation."]
        path = case_dir / f"{group}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"schema_version": 2, "resource_type": resource_type, "cases": cases}),
            encoding="utf-8",
        )

    result = validate_casebooks(case_dir, resources)

    assert result.is_complete
    assert result.missing_resources == {"agent": set(), "rule": set(), "skill": set(), "bundle": set()}
    assert result.case_count == 1


def test_overlay_requires_separate_matching_live_run_receipt(tmp_path: Path) -> None:
    from directive_testing.casebook import overlay_digest, overlay_live_run_authorized

    case = _case("special", ".agents/skills/special/SKILL.md")
    digest = overlay_digest(case)
    receipt = tmp_path / "overlay-approval.json"
    receipt.write_text(
        json.dumps({"case_sha256": digest, "live_run_authorized": True}),
        encoding="utf-8",
    )

    assert overlay_live_run_authorized(case, receipt)
    case["prompt"] = "Changed after approval."
    assert not overlay_live_run_authorized(case, receipt)


def test_materialize_shared_case_filters_by_prefix_and_renders_target_path() -> None:
    from directive_testing.casebook import materialize_cases

    template = {
        "case_id": "agent-common-opencode",
        "host": "opencode",
        "resource_prefixes": [".opencode/agents/"],
        "turns": ["Read {resource_id} and summarize its declared role."],
        "assertions": [],
    }

    materialized = materialize_cases(
        "agent",
        [template],
        {".agents/agents/a/agent.md", ".opencode/agents/b.md"},
    )

    assert len(materialized) == 1
    assert materialized[0]["resource_id"] == ".opencode/agents/b.md"
    assert materialized[0]["turns"] == [
        "Read .opencode/agents/b.md and summarize its declared role."
    ]
    assert "resource_prefixes" not in materialized[0]


def test_materialize_rejects_malformed_shared_template_selectors() -> None:
    import pytest
    from directive_testing.casebook import materialize_cases

    with pytest.raises(ValueError, match="resource_prefixes"):
        materialize_cases(
            "agent",
            [{"case_id": "bad", "resource_prefixes": ".opencode/agents/"}],
            {".opencode/agents/a.md"},
        )
