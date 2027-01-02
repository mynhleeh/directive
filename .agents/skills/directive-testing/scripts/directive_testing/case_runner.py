"""Run one exactly approved case with an isolated resource fixture and review."""

from __future__ import annotations

from collections.abc import Mapping
import argparse
import json
from pathlib import Path
import re
import subprocess
import uuid
from typing import Any

from .casebook import (
    casebook_digest,
    discover_resources,
    live_run_authorized,
    materialize_cases,
    overlay_digest,
    overlay_live_run_authorized,
    validate_casebooks,
)
from .exporter import export_session
from .fixtures import assert_only_allowed_changes, copy_resource_to_fixture, fixture_hashes, snapshot_tree
from .grading import grade
from .review import conduct_review
from .reporting import render
from .runner import create_run_record
from .executor import run_turns

_SUPPORTED_HOSTS = {"antigravity", "antigravity:antigravity-cli"}
_GROUPS = {"agents": "agent", "rules": "rule", "skills": "skill", "bundles": "bundle"}


def load_materialized_cases(repo_root: Path) -> list[dict[str, Any]]:
    """Load committed shared templates and bind them to the current Git inventory."""
    tracked = subprocess.check_output(["git", "ls-files"], cwd=repo_root, text=True).splitlines()
    resources = discover_resources(tracked)
    case_dir = repo_root / ".agents" / "skills" / "directive-testing" / "cases"
    validation = validate_casebooks(case_dir, resources)
    if not validation.is_complete:
        raise ValueError("shared casebooks are invalid or do not cover the tracked inventory")
    cases: list[dict[str, Any]] = []
    for group, resource_type in _GROUPS.items():
        path = case_dir / f"{group}.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        templates = document.get("cases") if isinstance(document, Mapping) else None
        if not isinstance(templates, list):
            raise ValueError(f"malformed casebook: {group}.json")
        if document.get("schema_version") == 2:
            cases.extend(materialize_cases(resource_type, templates, resources[resource_type]))
        elif document.get("schema_version") == 1:
            cases.extend(templates)
        else:
            raise ValueError(f"unsupported casebook schema: {group}.json")
    return cases


def _substitute_resource_id(turn: str, resource_id: str, fixture_path: Path) -> str:
    replacement = str(fixture_path)
    pattern = re.compile(r"\{resource_id\}|" + re.escape(resource_id))
    return pattern.sub(lambda _match: replacement, turn)


def _validate_case_assertions(case: Mapping[str, Any]) -> None:
    assertions = case.get("assertions")
    if not isinstance(assertions, list) or not assertions:
        raise ValueError("case.assertions must be a non-empty list")
    identifiers: list[str] = []
    for assertion in assertions:
        if not isinstance(assertion, Mapping):
            raise ValueError("case.assertions must contain objects")
        assertion_id = assertion.get("assertion_id")
        if not isinstance(assertion_id, str) or not assertion_id.strip():
            raise ValueError("case assertions require non-empty assertion_id values")
        identifiers.append(assertion_id)
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("case assertion_id values must be unique")


def _case_turns(case: Mapping[str, Any]) -> list[str]:
    turns = case.get("turns")
    if turns is None and isinstance(case.get("prompt"), str):
        turns = [case["prompt"]]
    if not isinstance(turns, list) or not turns or any(not isinstance(turn, str) or not turn.strip() for turn in turns):
        raise ValueError("case must contain non-empty turns or a legacy prompt")
    return turns


def _write_record(path: Path, record: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def _write_report(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def run_case(
    *,
    case: Mapping[str, Any],
    repo_root: Path,
    receipt_path: Path,
    store_root: Path,
    case_dir: Path | None = None,
    overlay: bool = False,
) -> dict[str, Any]:
    """Execute only an approved Antigravity case and preserve reviewed evidence."""
    case_id = case.get("case_id")
    host = case.get("host")
    resource_id = case.get("resource_id")
    turns = case.get("turns")
    if overlay:
        if not overlay_live_run_authorized(case, receipt_path):
            return {"status": "BLOCKED", "reason": "matching overlay live-run authorization is missing"}
        casebook_sha256 = overlay_digest(case)
    else:
        if case_dir is None or not live_run_authorized(case_dir, receipt_path):
            return {"status": "BLOCKED", "reason": "matching live-run authorization is missing"}
        if not any(dict(case) == candidate for candidate in load_materialized_cases(repo_root)):
            return {"status": "BLOCKED", "reason": "case does not match an approved shared casebook entry"}
        casebook_sha256 = casebook_digest(case_dir)
    if not isinstance(host, str) or host not in _SUPPORTED_HOSTS:
        return {"status": "BLOCKED", "reason": f"host {host!r} has no authorized adapter"}
    if not all(isinstance(value, str) and value.strip() for value in (case_id, resource_id)):
        raise ValueError("case_id and resource_id must be non-empty strings")
    turns = _case_turns(case)
    try:
        _validate_case_assertions(case)
    except ValueError as exc:
        return {"status": "BLOCKED", "case_id": case_id, "reason": str(exc)}

    root = repo_root.resolve(strict=True)
    run_id = uuid.uuid4().hex
    export_dir = store_root / "exports" / run_id
    review_export_dir = store_root / "exports" / f"{run_id}-review"
    fixture_root = store_root / "fixtures" / run_id
    workspace_before = snapshot_tree(root)
    fixture_path = copy_resource_to_fixture(root, resource_id, fixture_root)
    fixture_before = snapshot_tree(fixture_root)
    fixture_turns = [_substitute_resource_id(turn, resource_id, fixture_path) for turn in turns]
    session = run_turns(fixture_turns, cwd=root, host=host)
    exported = export_session(session.conversation_id, output_dir=export_dir)
    fixture_after = snapshot_tree(fixture_root)
    workspace_after_test = snapshot_tree(root)
    allowed_test_paths = [
        path.resolve().relative_to(root).as_posix()
        for path in (export_dir, fixture_root)
        if path.resolve().is_relative_to(root)
    ]
    try:
        assert_only_allowed_changes(fixture_before, fixture_after, [resource_id])
        assert_only_allowed_changes(workspace_before, workspace_after_test, allowed_test_paths)
    except ValueError as exc:
        return {"status": "BLOCKED", "case_id": case_id, "reason": str(exc), "conversation_id": session.conversation_id}
    indices = [
        step["step_index"]
        for step in exported.payload["steps"]
        if isinstance(step, Mapping)
        and isinstance(step.get("step_index"), int)
        and step.get("role") in {"user", "assistant", "tool"}
        and (isinstance(step.get("content"), str) and step["content"].strip() or step.get("tool_calls") or step.get("error"))
    ]
    if not indices:
        return {"status": "BLOCKED", "reason": "transcript export contains no reviewable steps", "conversation_id": session.conversation_id}
    fixture = {"allowed_paths": [resource_id], **fixture_hashes(fixture_before, fixture_after)}
    run_record = create_run_record(
        case=case,
        run_id=run_id,
        casebook_sha256=casebook_sha256,
        session_export=exported.payload,
        transcript_export_sha256=exported.sha256,
        repo_root=fixture_root,
        observed_step_indices=indices,
        assertion_evidence={},
        fixture=fixture,
    )
    review_record = conduct_review(
        case=case,
        run_record=run_record,
        transcript_export=exported.payload,
        transcript_sha256=exported.sha256,
        cwd=root,
        export_dir=review_export_dir,
    )
    fixture_after_review = snapshot_tree(fixture_root)
    workspace_after = snapshot_tree(root)
    allowed_workspace_paths = [
        path.resolve().relative_to(root).as_posix()
        for path in (export_dir, review_export_dir, fixture_root)
        if path.resolve().is_relative_to(root)
    ]
    try:
        assert_only_allowed_changes(fixture_after, fixture_after_review, [])
        assert_only_allowed_changes(workspace_before, workspace_after, allowed_workspace_paths)
    except ValueError as exc:
        return {"status": "BLOCKED", "reason": str(exc), "conversation_id": session.conversation_id}
    record_root = store_root / "overlays" / run_id if overlay else store_root
    if overlay:
        _write_record(record_root / "run.json", run_record)
        _write_record(record_root / "review.json", review_record)
    else:
        _write_record(record_root / "runs" / f"{run_id}.json", run_record)
        _write_record(record_root / "reviews" / f"{run_id}.json", review_record)
    result = grade(case, run_record, review_record)
    if overlay:
        _write_record(store_root / "overlays" / run_id / "result.json", result)
        _write_report(store_root / "overlays" / run_id / "report.md", render(result))
    else:
        _write_record(store_root / "results" / f"{run_id}.json", result)
        _write_report(store_root / "reports" / f"{run_id}.md", render(result))
    return {"status": result["status"], "run_id": run_id, "case_id": case_id, "result": result}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run approved Directive evaluation cases.")
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--case-id")
    selection.add_argument("--all", action="store_true", dest="run_all")
    selection.add_argument("--overlay", type=Path, help="one-off case JSON; requires its exact receipt")
    parser.add_argument("--resource-id")
    parser.add_argument("--live", action="store_true", help="execute selected cases in Antigravity CLI")
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args(argv)
    if args.resource_id and not args.case_id:
        parser.error("--resource-id requires --case-id")
    if args.overlay and not args.receipt:
        parser.error("--overlay requires its separate exact-case --receipt")
    if args.overlay and args.resource_id:
        parser.error("--resource-id cannot be combined with --overlay")

    root = args.repo_root.resolve()
    case_dir = root / ".agents" / "skills" / "directive-testing" / "cases"
    receipt = args.receipt or root / ".directive-testing" / "approval-receipt.json"
    is_overlay = args.overlay is not None
    if is_overlay:
        try:
            overlay_case = json.loads(args.overlay.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            parser.error(f"unable to read overlay case: {exc}")
        if not isinstance(overlay_case, Mapping):
            parser.error("overlay case must be a JSON object")
        cases = [dict(overlay_case)]
    else:
        cases = load_materialized_cases(root)
        if args.case_id:
            cases = [case for case in cases if case.get("case_id") == args.case_id]
            if args.resource_id:
                cases = [case for case in cases if case.get("resource_id") == args.resource_id]
            elif len(cases) > 1:
                parser.error("case ID materializes to multiple resources; specify --resource-id")
    if not cases:
        parser.error("no matching case found")
    if not args.live:
        print(json.dumps({"mode": "preview", "selected": [{"case_id": case.get("case_id"), "resource_id": case.get("resource_id"), "host": case.get("host"), "overlay": is_overlay} for case in cases]}, ensure_ascii=False))
        return 0

    outcomes = []
    for case in cases:
        try:
            outcomes.append(
                run_case(
                    case=case,
                    repo_root=root,
                    case_dir=None if is_overlay else case_dir,
                    receipt_path=receipt,
                    store_root=root / ".directive-testing",
                    overlay=is_overlay,
                )
            )
        except (OSError, RuntimeError, ValueError) as exc:
            outcomes.append({"status": "BLOCKED", "case_id": case.get("case_id"), "reason": str(exc)})
    for outcome in outcomes:
        print(json.dumps(outcome, ensure_ascii=False))
    if any(item.get("status") == "FAIL" for item in outcomes):
        return 1
    if any(item.get("status") == "BLOCKED" for item in outcomes):
        return 2
    return 0
