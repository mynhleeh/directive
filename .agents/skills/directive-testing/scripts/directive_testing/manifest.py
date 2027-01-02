"""Create commit-bound push manifests from reviewed run evidence and static checks."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from .casebook import materialize_cases
from .grading import grade
from .runner import create_review_record
from .push import (
    _CASEBOOK_FILES,
    _OBJECT_ID_RE,
    _casebook_digest,
    _commit_snapshot,
    _git,
    _in_scope,
    _load_manifest,
    _resource_digest_in_snapshot,
    _resource_ids_at_commit,
    create_push_manifest,
)

_CASE_DIR = ".agents/skills/directive-testing/cases"


def _require_commit_sha(repo_root: Path, commit_sha: str) -> str:
    if not isinstance(commit_sha, str) or not _OBJECT_ID_RE.fullmatch(commit_sha):
        raise ValueError("a full commit SHA is required")
    resolved = _git(repo_root, "rev-parse", "--verify", f"{commit_sha}^{{commit}}").strip()
    if resolved.lower() != commit_sha.lower():
        raise ValueError("commit SHA did not resolve to the requested commit")
    return resolved.lower()


class ManifestFailure(ValueError):
    """A verified required check failed, so no PASS manifest may be written."""



def _load_cases(repo_root: Path, commit_sha: str) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    seen: set[str] = set()
    expected_types = {"agents.json": "agent", "rules.json": "rule", "skills.json": "skill", "bundles.json": "bundle"}
    tracked = _git(repo_root, "ls-tree", "-r", "--name-only", commit_sha).splitlines()
    from .casebook import discover_resources
    resources = discover_resources(tracked)
    for filename in _CASEBOOK_FILES:
        path = f"{_CASE_DIR}/{filename}"
        try:
            document = json.loads(subprocess.check_output(["git", "show", f"{commit_sha}:{path}"], cwd=repo_root))
        except (OSError, subprocess.CalledProcessError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"unable to load committed casebook {filename}") from exc
        if (
            not isinstance(document, Mapping)
            or document.get("schema_version") not in {1, 2}
            or document.get("resource_type") != expected_types[filename]
            or not isinstance(document.get("cases"), list)
        ):
            raise ValueError(f"committed casebook is malformed: {filename}")
        templates = document["cases"]
        for case in templates:
            if not isinstance(case, dict) or not isinstance(case.get("case_id"), str):
                raise ValueError(f"committed casebook contains a malformed case: {filename}")
            if case["case_id"] in seen:
                raise ValueError(f"duplicate case ID in committed casebooks: {case['case_id']}")
            seen.add(case["case_id"])
        if document["schema_version"] == 2:
            cases.extend(materialize_cases(expected_types[filename], templates, resources[expected_types[filename]]))
        else:
            cases.extend(templates)
    return cases


def _read_json(path: Path) -> Mapping[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid evidence record: {path.name}") from exc
    if not isinstance(value, Mapping):
        raise ValueError(f"evidence record must be an object: {path.name}")
    return value


def _timestamp(record: Mapping[str, Any], path: Path) -> datetime:
    value = record.get("created_at")
    if not isinstance(value, str):
        raise ValueError(f"run record has no created_at: {path.name}")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"run record has an invalid created_at: {path.name}") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"run record created_at must include a timezone: {path.name}")
    return parsed.astimezone(timezone.utc)


def _review_for(store_dir: Path, run: Mapping[str, Any], run_id: str) -> Mapping[str, Any]:
    path = store_dir / "reviews" / f"{run_id}.json"
    try:
        review = _read_json(path)
    except ValueError as exc:
        raise ValueError(f"review record is missing or malformed: {run_id}") from exc
    test_session = run.get("test_session")
    if not isinstance(test_session, Mapping):
        raise ValueError(f"run record has no test_session: {run_id}")
    reviewer = review.get("reviewer_session")
    if not isinstance(reviewer, Mapping):
        raise ValueError(f"review record has no reviewer_session: {run_id}")
    if (
        review.get("run_id") != run_id
        or review.get("case_id") != run.get("case_id")
        or review.get("test_conversation_id") != test_session.get("conversation_id")
        or reviewer.get("conversation_id") == test_session.get("conversation_id")
        or review.get("reviewed_transcript_sha256") != run.get("transcript_export_sha256")
    ):
        raise ValueError(f"review record does not match run record: {run_id}")
    try:
        return create_review_record(
            run_record=run,
            reviewer_conversation_id=reviewer["conversation_id"],
            transcript_export_sha256=review["reviewed_transcript_sha256"],
            verdicts=review.get("verdicts", []),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"invalid review record: {run_id}") from exc


def collect_case_results(*, repo_root: Path, commit_sha: str, store_dir: Path) -> dict[str, dict[str, str]]:
    """Grade the newest current-version run/review pair for every committed case."""
    root = repo_root.resolve()
    commit_sha = _require_commit_sha(root, commit_sha)
    digest = _casebook_digest(root, commit_sha)
    receipt = _load_manifest(store_dir / "approval-receipt.json")
    if receipt is None or receipt.get("cases_sha256") != digest:
        raise ValueError("a matching case approval receipt is required")
    if receipt.get("live_run_authorized") is not True:
        raise ValueError("explicit live-run permission is required")

    cases = _load_cases(root, commit_sha)
    inventory = _resource_ids_at_commit(root, commit_sha)
    if inventory is None:
        raise ValueError("committed resource inventory is malformed")
    by_resource: dict[str, set[str]] = {}
    for case in cases:
        resource_id = case.get("resource_id")
        case_id = case.get("case_id")
        if not isinstance(resource_id, str) or resource_id not in inventory:
            raise ValueError(f"case targets an unknown resource: {case_id}")
        by_resource.setdefault(resource_id, set()).add(case_id)
    if inventory - set(by_resource):
        raise ValueError("committed casebooks do not cover the tracked resource inventory")

    with _commit_snapshot(root, commit_sha) as snapshot:
        current_hashes = {
            resource_id: _resource_digest_in_snapshot(snapshot, resource_id)
            for resource_id in by_resource
        }

    runs_dir = store_dir / "runs"
    run_paths = sorted(runs_dir.glob("*.json")) if runs_dir.is_dir() else []
    candidates: dict[tuple[str, str], list[tuple[datetime, str, Mapping[str, Any]]]] = {
        (case["case_id"], case["resource_id"]): [] for case in cases
    }
    for path in run_paths:
        run = _read_json(path)
        run_id = run.get("run_id")
        if not isinstance(run_id, str) or path.stem != run_id:
            raise ValueError(f"run filename and run_id do not match: {path.name}")
        case_id = run.get("case_id")
        resource = run.get("resource")
        if not isinstance(resource, Mapping) or not isinstance(resource.get("resource_id"), str):
            continue
        key = (case_id, resource["resource_id"])
        if key not in candidates or run.get("casebook_sha256") != digest:
            continue
        if resource.get("sha256_at_run") != current_hashes[resource["resource_id"]]:
            continue
        candidates[key].append((_timestamp(run, path), run_id, run))

    results: dict[str, dict[str, str]] = {}
    for case in cases:
        case_id = case["case_id"]
        resource_id = case["resource_id"]
        records = candidates[(case_id, resource_id)]
        if not records:
            raise ValueError(f"no current run record for case {case_id}")
        records.sort(key=lambda item: (item[0], item[1]))
        if len(records) > 1 and records[-1][0] == records[-2][0]:
            raise ValueError(f"latest run timestamp is ambiguous for case {case_id}")
        _, run_id, run = records[-1]
        test_session = run.get("test_session")
        if not isinstance(test_session, Mapping) or test_session.get("host") != case.get("host"):
            raise ValueError(f"run host does not match case: {case_id}")
        review = _review_for(store_dir, run, run_id)
        graded = grade(case, run, review)
        status = graded.get("status")
        if status not in {"PASS", "FAIL", "BLOCKED"}:
            status = "BLOCKED"
        results.setdefault(case["resource_id"], {})[case_id] = status
    return results


def _run_static_suite(repo_root: Path, commit_sha: str) -> tuple[str, str]:
    try:
        with _commit_snapshot(repo_root, commit_sha) as snapshot:
            result = subprocess.run(
                ["uv", "run", "--no-project", "--with", "pytest", "python", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                cwd=snapshot,
                capture_output=True,
                text=True,
            )
    except (OSError, RuntimeError) as exc:
        return "BLOCKED", str(exc)
    output = (result.stdout + result.stderr).strip()
    if result.returncode == 0:
        return "PASS", output
    if "No module named pytest" in output or "No module named 'pytest'" in output:
        return "BLOCKED", output
    return "FAIL", output


def create_manifest(*, repo_root: Path, commit_sha: str, store_dir: Path,
                    static_runner: Callable[[Path, str], tuple[str, str]] | None = None) -> dict[str, Any]:
    root = repo_root.resolve()
    commit_sha = _require_commit_sha(root, commit_sha)
    case_results = collect_case_results(repo_root=root, commit_sha=commit_sha, store_dir=store_dir)
    runner = static_runner or _run_static_suite
    static_status, static_output = runner(root, commit_sha)
    if static_status == "FAIL":
        raise ManifestFailure(f"static suite FAIL: {static_output}")
    if static_status != "PASS":
        raise ValueError(f"static suite {static_status}: {static_output}")
    inventory = _resource_ids_at_commit(root, commit_sha)
    if inventory is None:
        raise ValueError("committed resource inventory is malformed")
    tracked = _git(root, "ls-tree", "-r", "--name-only", commit_sha).splitlines()
    static_paths = sorted(path for path in tracked if _in_scope(path) and path not in inventory)
    manifest = create_push_manifest(
        repo_root=root,
        commit_sha=commit_sha,
        store_dir=store_dir,
        case_results=case_results,
        static_status=static_status,
        static_paths=static_paths,
    )
    if manifest["status"] == "FAIL":
        raise ManifestFailure("case results FAIL")
    if manifest["status"] != "PASS":
        raise ValueError("case results BLOCKED; no PASS manifest was written")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a push manifest from reviewed local evidence.")
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()
    store_dir = repo_root / ".directive-testing"
    try:
        manifest = create_manifest(repo_root=repo_root, commit_sha=args.commit, store_dir=store_dir)
    except ManifestFailure as exc:
        print(f"FAIL: unable to create push manifest: {exc}")
        return 1
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"BLOCKED: unable to create push manifest: {exc}")
        return 1
    print(f"{manifest['status']}: manifest created for {args.commit}")
    return 0 if manifest["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
