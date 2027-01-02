"""Pre-push ref parsing and fail-closed result-manifest validation."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any

from .casebook import discover_resources
from .dependencies import build_dependency_graph, select_affected

_OBJECT_ID_RE = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
_ZERO_IDS = {"0" * 40, "0" * 64}
_CASEBOOK_FILES = ("agents.json", "rules.json", "skills.json", "bundles.json")
_SUITE_FILES = (
    ".githooks/pre-push",
    ".gitignore",
    "opencode.jsonc",
    "pytest.ini",
    "README.md",
    ".agents/skills/directive-testing/SKILL.md",
    ".agents/skills/directive-testing/references/contracts.md",
    ".agents/skills/directive-testing/tests/test_casebook.py",
    ".agents/skills/directive-testing/tests/test_runner.py",
    ".agents/skills/directive-testing/tests/test_executor.py",
    ".agents/skills/directive-testing/tests/test_fixtures.py",
    ".agents/skills/directive-testing/tests/test_exporter.py",
    ".agents/skills/directive-testing/tests/test_review.py",
    ".agents/skills/directive-testing/tests/test_case_runner.py",
    ".agents/skills/directive-testing/tests/test_antigravity.py",
    ".agents/skills/directive-testing/tests/test_grading.py",
    ".agents/skills/directive-testing/tests/test_report.py",
    ".agents/skills/directive-testing/tests/test_pre_push.py",
    ".agents/skills/directive-testing/tests/test_create_manifest.py",
    ".agents/skills/directive-testing/tests/test_generate_skill_index.py",
    ".agents/skills/directive-testing/tests/test_instruction_library_governance.py",
    ".agents/skills/directive-testing/tests/test_workflow_skills_contract.py",
    ".agents/skills/directive-testing/tests/test_package_api.py",
    ".agents/skills/directive-testing/scripts/install_hook.py",
    ".agents/skills/directive-testing/scripts/pre_push.py",
    ".agents/skills/directive-testing/scripts/create_manifest.py",
    ".agents/skills/directive-testing/scripts/run_cases.py",
    ".agents/skills/directive-testing/scripts/directive_testing/__init__.py",
    ".agents/skills/directive-testing/scripts/directive_testing/casebook.py",
    ".agents/skills/directive-testing/scripts/directive_testing/dependencies.py",
    ".agents/skills/directive-testing/scripts/directive_testing/executor.py",
    ".agents/skills/directive-testing/scripts/directive_testing/fixtures.py",
    ".agents/skills/directive-testing/scripts/directive_testing/exporter.py",
    ".agents/skills/directive-testing/scripts/directive_testing/review.py",
    ".agents/skills/directive-testing/scripts/directive_testing/case_runner.py",
    ".agents/skills/directive-testing/scripts/directive_testing/grading.py",
    ".agents/skills/directive-testing/scripts/directive_testing/hook_install.py",
    ".agents/skills/directive-testing/scripts/directive_testing/host_antigravity.py",
    ".agents/skills/directive-testing/scripts/directive_testing/manifest.py",
    ".agents/skills/directive-testing/scripts/directive_testing/push.py",
    ".agents/skills/directive-testing/scripts/directive_testing/reporting.py",
    ".agents/skills/directive-testing/scripts/directive_testing/runner.py",
)


@dataclass(frozen=True)
class RefUpdate:
    local_ref: str
    local_sha: str
    remote_ref: str
    remote_sha: str

    @property
    def is_deletion(self) -> bool:
        return self.local_sha in _ZERO_IDS


def parse_ref_updates(lines: Iterable[str]) -> list[RefUpdate]:
    """Parse Git's four-field pre-push input; reject malformed updates."""
    updates: list[RefUpdate] = []
    for line_number, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        if not line:
            continue
        fields = line.split()
        if len(fields) != 4:
            raise ValueError(f"pre-push input line {line_number} must have four fields")
        local_ref, local_sha, remote_ref, remote_sha = fields
        if not _OBJECT_ID_RE.fullmatch(local_sha) or not _OBJECT_ID_RE.fullmatch(remote_sha):
            raise ValueError(f"pre-push input line {line_number} has an invalid object ID")
        updates.append(
            RefUpdate(local_ref, local_sha.lower(), remote_ref, remote_sha.lower())
        )
    return updates


def _git(repo_root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo_root, capture_output=True, text=True
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Git command failed")
    return result.stdout


def _blob(repo_root: Path, commit_sha: str, path: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"{commit_sha}:{path}"],
        cwd=repo_root,
        capture_output=True,
    )
    if result.returncode:
        raise ValueError(f"commit {commit_sha[:12]} does not contain {path}")
    return result.stdout


@contextmanager
def _commit_snapshot(repo_root: Path, commit_sha: str) -> Iterator[Path]:
    """Materialize one exact commit worktree and always remove it after use."""
    with tempfile.TemporaryDirectory(prefix="directive-testing-") as temporary:
        snapshot = Path(temporary) / "checkout"
        added = subprocess.run(
            ["git", "worktree", "add", "--quiet", "--detach", str(snapshot), commit_sha],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        if added.returncode:
            raise RuntimeError(added.stderr.strip() or "unable to create commit snapshot")
        try:
            yield snapshot
        finally:
            removed = subprocess.run(
                ["git", "worktree", "remove", "--force", str(snapshot)],
                cwd=repo_root,
                capture_output=True,
                text=True,
            )
            if removed.returncode:
                raise RuntimeError(removed.stderr.strip() or f"unable to remove {snapshot}")


def _resource_digest_in_snapshot(snapshot: Path, resource_id: str) -> str:
    from .runner import _resource_digest, _resource_file

    return _resource_digest(_resource_file(resource_id, snapshot))


def _resource_digest_at_commit(repo_root: Path, commit_sha: str, resource_id: str) -> str:
    """Hash a resource from an isolated checkout of the requested commit."""
    with _commit_snapshot(repo_root, commit_sha) as snapshot:
        return _resource_digest_in_snapshot(snapshot, resource_id)


def _casebook_digest(repo_root: Path, commit_sha: str) -> str:
    digest = hashlib.sha256()
    for filename in _CASEBOOK_FILES:
        relative = f".agents/skills/directive-testing/cases/{filename}"
        digest.update(filename.encode("utf-8"))
        digest.update(b"\0")
        try:
            digest.update(_blob(repo_root, commit_sha, relative))
        except ValueError:
            digest.update(b"<missing>")
        digest.update(b"\0")
    return digest.hexdigest()


def _suite_digest(repo_root: Path, commit_sha: str) -> str:
    digest = hashlib.sha256()
    for relative in _SUITE_FILES:
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(_blob(repo_root, commit_sha, relative))
        digest.update(b"\0")
    return digest.hexdigest()


def _worktree_suite_matches_commit(repo_root: Path, commit_sha: str) -> bool:
    relevant_paths = (
        *_SUITE_FILES,
        *(f".agents/skills/directive-testing/cases/{filename}" for filename in _CASEBOOK_FILES),
    )
    result = subprocess.run(
        ["git", "diff", "--quiet", commit_sha, "--", *relevant_paths],
        cwd=repo_root,
        capture_output=True,
    )
    return result.returncode == 0


def _case_ids_by_resource(repo_root: Path, commit_sha: str) -> dict[str, set[str]] | None:
    from .casebook import discover_resources, materialize_cases

    case_ids: dict[str, set[str]] = {}
    try:
        tracked = _git(repo_root, "ls-tree", "-r", "--name-only", commit_sha).splitlines()
    except RuntimeError:
        return None
    resources = discover_resources(tracked)
    expected = dict(zip(_CASEBOOK_FILES, ("agent", "rule", "skill", "bundle")))
    for filename, resource_type in expected.items():
        relative = f".agents/skills/directive-testing/cases/{filename}"
        try:
            document = json.loads(_blob(repo_root, commit_sha, relative))
        except (ValueError, UnicodeError, json.JSONDecodeError):
            return None
        if (
            not isinstance(document, dict)
            or document.get("schema_version") not in {1, 2}
            or document.get("resource_type") != resource_type
            or not isinstance(document.get("cases"), list)
        ):
            return None
        cases = document["cases"]
        if document["schema_version"] == 2:
            cases = materialize_cases(resource_type, cases, resources[resource_type])
        for case in cases:
            if not isinstance(case, dict):
                return None
            resource_id = case.get("resource_id")
            case_id = case.get("case_id")
            if not isinstance(resource_id, str) or not isinstance(case_id, str):
                return None
            case_ids.setdefault(resource_id, set()).add(case_id)
    return case_ids


def _resource_ids_at_commit(repo_root: Path, commit_sha: str) -> set[str] | None:
    from .casebook import discover_resources

    try:
        tracked = _git(repo_root, "ls-tree", "-r", "--name-only", commit_sha).splitlines()
    except RuntimeError:
        return None
    groups = discover_resources(tracked)
    resources = {resource for values in groups.values() for resource in values}
    return resources


def _in_scope(path: str) -> bool:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.startswith(
        (".agents/", ".opencode/agents/", "rules/", "skills/owned/", "bundles/")
    )


def _changed_paths(repo_root: Path, update: RefUpdate) -> set[str]:
    if update.is_deletion:
        return set(_git(repo_root, "ls-tree", "-r", "--name-only", update.remote_sha).splitlines())
    if update.remote_sha in _ZERO_IDS:
        return set(_git(repo_root, "ls-tree", "-r", "--name-only", update.local_sha).splitlines())
    return set(
        _git(
            repo_root,
            "diff",
            "--name-only",
            update.remote_sha,
            update.local_sha,
            "--",
        ).splitlines()
    )


def _load_manifest(path: Path) -> Mapping[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, Mapping) else None


def create_push_manifest(
    *,
    repo_root: Path,
    commit_sha: str,
    store_dir: Path,
    case_results: Mapping[str, Mapping[str, str]],
    static_status: str,
    static_paths: Iterable[str] = (),
) -> dict[str, Any]:
    """Build and persist an immutable commit-bound aggregate result.

    `case_results` maps each tested resource to every case ID and its graded
    status. `static_paths` lists in-scope direct consumers covered by the
    static suite. A PASS manifest is written only when the approval receipt,
    all selected cases, and the static suite are valid and passing.
    """
    if static_status not in {"PASS", "FAIL", "BLOCKED"}:
        raise ValueError("static_status must be PASS, FAIL, or BLOCKED")
    root = repo_root.resolve()
    digest = _casebook_digest(root, commit_sha)
    receipt = _load_manifest(store_dir / "approval-receipt.json")
    if receipt is None or receipt.get("cases_sha256") != digest:
        raise ValueError("a matching case approval receipt is required")
    if not _worktree_suite_matches_commit(root, commit_sha):
        raise ValueError("the local testing suite or casebooks differ from the commit")
    all_case_ids = _case_ids_by_resource(root, commit_sha)
    inventory = _resource_ids_at_commit(root, commit_sha)
    if all_case_ids is None or inventory is None or inventory - set(all_case_ids):
        raise ValueError("committed casebooks do not cover the tracked resource inventory")
    if set(case_results) != set(all_case_ids):
        raise ValueError("case results must cover every resource in the committed casebooks")
    if case_results and receipt.get("live_run_authorized") is not True:
        raise ValueError("explicit live-run permission is required for behavioral cases")

    resource_results: dict[str, dict[str, Any]] = {}
    case_statuses: set[str] = set()
    with _commit_snapshot(root, commit_sha) as snapshot:
        for resource_id, verdicts in case_results.items():
            if resource_id not in inventory or not isinstance(verdicts, Mapping):
                raise ValueError(f"unknown or malformed resource case results: {resource_id}")
            expected_ids = all_case_ids.get(resource_id, set())
            if set(verdicts) != expected_ids:
                raise ValueError(f"case result IDs do not exactly cover {resource_id}")
            statuses = list(verdicts.values())
            if not all(status in {"PASS", "FAIL", "BLOCKED"} for status in statuses):
                raise ValueError(f"unsupported case status for {resource_id}")
            resource_status = (
                "FAIL" if "FAIL" in statuses else "BLOCKED" if "BLOCKED" in statuses else "PASS"
            )
            case_statuses.update(statuses)
            resource_results[resource_id] = {
                "status": resource_status,
                "sha256": _resource_digest_in_snapshot(snapshot, resource_id),
                "case_ids": sorted(expected_ids),
            }

        for raw_path in static_paths:
            path = _normalize_manifest_path(raw_path)
            if not _in_scope(path) or path in resource_results:
                raise ValueError(f"invalid or duplicate static consumer path: {raw_path}")
            resource_results[path] = {
                "status": static_status,
                "sha256": _resource_digest_in_snapshot(snapshot, path),
                "case_ids": [],
            }

    statuses = {static_status, *case_statuses}
    aggregate = "FAIL" if "FAIL" in statuses else "BLOCKED" if "BLOCKED" in statuses else "PASS"
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "commit_sha": commit_sha,
        "status": aggregate,
        "casebook_sha256": digest,
        "suite_sha256": _suite_digest(root, commit_sha),
        "resources": resource_results,
    }
    if aggregate == "PASS":
        destination = store_dir / "push-results" / f"{commit_sha}.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            with destination.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(manifest, stream, indent=2)
                stream.write("\n")
        except FileExistsError as exc:
            raise FileExistsError(f"push manifest already exists for {commit_sha}") from exc
    return manifest


def _normalize_manifest_path(value: str) -> str:
    normalized = value.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    if not normalized or normalized.startswith("/") or ".." in normalized.split("/"):
        raise ValueError("manifest path must be repository-relative and non-traversing")
    return normalized


def check_push(
    ref_updates: Iterable[RefUpdate],
    *,
    repo_root: Path,
    store_dir: Path,
    dependency_graph: Mapping[str, Iterable[str]],
) -> int:
    """Return 0 only when in-scope changes have a matching PASS manifest.

    Manifests live at `<store_dir>/push-results/<commit-sha>.json`. Missing,
    stale, malformed, or blocked evidence fails closed. Resource hashes are
    computed from an isolated checkout of the exact pushed commit.
    """
    root = repo_root.resolve()
    for update in ref_updates:
        try:
            changed = _changed_paths(root, update)
            if update.is_deletion:
                if any(_in_scope(path) for path in changed):
                    print(f"BLOCKED: deleting in-scope ref {update.remote_ref} requires review.")
                    return 1
                continue
            affected = select_affected(changed, dependency_graph)
            required = {path for path in affected if _in_scope(path)}
            required.update(path for path in changed if _in_scope(path))
            if not required:
                continue

            manifest_path = store_dir / "push-results" / f"{update.local_sha}.json"
            manifest = _load_manifest(manifest_path)
            if manifest is None:
                print(f"BLOCKED: no valid PASS manifest for {update.local_ref} {update.local_sha[:12]}.")
                return 1
            if (
                manifest.get("schema_version") != 1
                or manifest.get("commit_sha") != update.local_sha
                or manifest.get("status") != "PASS"
            ):
                print("BLOCKED: PASS manifest schema, status, or commit does not match the pushed ref.")
                return 1
            if manifest.get("status") != "PASS":
                print("BLOCKED: aggregate PASS manifest status is missing or not PASS.")
                return 1
            commit_casebook_digest = _casebook_digest(root, update.local_sha)
            if manifest.get("casebook_sha256") != commit_casebook_digest:
                print("BLOCKED: PASS manifest uses a stale casebook digest.")
                return 1
            receipt = _load_manifest(store_dir / "approval-receipt.json")
            if receipt is None or receipt.get("cases_sha256") != commit_casebook_digest:
                print("BLOCKED: a matching case approval receipt is required.")
                return 1
            if manifest.get("suite_sha256") != _suite_digest(root, update.local_sha):
                print("BLOCKED: PASS manifest uses a stale testing-suite fingerprint.")
                return 1
            if not _worktree_suite_matches_commit(root, update.local_sha):
                print("BLOCKED: the local testing suite differs from the pushed commit.")
                return 1
            try:
                from .manifest import _run_static_suite, collect_case_results

                derived_cases = collect_case_results(
                    repo_root=root, commit_sha=update.local_sha, store_dir=store_dir
                )
                static_status, _ = _run_static_suite(root, update.local_sha)
            except (OSError, RuntimeError, ValueError) as exc:
                print(f"BLOCKED: unable to revalidate manifest evidence: {exc}")
                return 1
            if static_status != "PASS":
                print(f"BLOCKED: static suite is {static_status} for the pushed commit.")
                return 1
            case_ids_by_resource = _case_ids_by_resource(root, update.local_sha)
            resource_ids = _resource_ids_at_commit(root, update.local_sha)
            if case_ids_by_resource is None or resource_ids is None:
                print("BLOCKED: committed casebooks or resource inventory are malformed.")
                return 1
            uncovered = resource_ids - set(case_ids_by_resource)
            if uncovered:
                print(f"BLOCKED: {len(uncovered)} tracked resource(s) lack a casebook entry.")
                return 1
            results = manifest.get("resources")
            if not isinstance(results, Mapping):
                print("BLOCKED: PASS manifest has no resource results.")
                return 1
            try:
                snapshot_context = _commit_snapshot(root, update.local_sha)
                with snapshot_context as snapshot:
                    for resource_id in sorted(required):
                        expected_statuses = derived_cases.get(resource_id)
                        if expected_statuses is not None and any(
                            status != "PASS" for status in expected_statuses.values()
                        ):
                            print(f"BLOCKED: reviewed case results are not all PASS for {resource_id}.")
                            return 1
                        if expected_statuses is None and resource_id in case_ids_by_resource:
                            print(f"BLOCKED: reviewed case results are missing for {resource_id}.")
                            return 1
                        item = results.get(resource_id)
                        if not isinstance(item, Mapping) or item.get("status") != "PASS":
                            print(f"BLOCKED: {resource_id} has no PASS result for the pushed commit.")
                            return 1
                        expected_case_ids = sorted(case_ids_by_resource.get(resource_id, set()))
                        recorded_case_ids = item.get("case_ids", [])
                        if not isinstance(recorded_case_ids, list) or not all(
                            isinstance(case_id, str) for case_id in recorded_case_ids
                        ):
                            print(f"BLOCKED: case IDs are malformed for {resource_id}.")
                            return 1
                        if expected_case_ids:
                            if receipt.get("live_run_authorized") is not True:
                                print("BLOCKED: explicit live-run permission is required for behavioral cases.")
                                return 1
                            if sorted(recorded_case_ids) != expected_case_ids:
                                print(f"BLOCKED: case results are incomplete or stale for {resource_id}.")
                                return 1
                        elif recorded_case_ids:
                            print(f"BLOCKED: case IDs do not apply to non-resource consumer {resource_id}.")
                            return 1
                        actual = _resource_digest_in_snapshot(snapshot, resource_id)
                        if item.get("sha256") != actual:
                            print(f"BLOCKED: PASS result is stale for {resource_id}.")
                            return 1
            except (OSError, RuntimeError, ValueError) as exc:
                print(f"BLOCKED: unable to verify pushed commit resources: {exc}")
                return 1
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"BLOCKED: unable to verify push evidence: {exc}")
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Git pre-push refs against local testing evidence.")
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--store-dir", type=Path)
    arguments = parser.parse_args(argv)
    repo_root = arguments.repo_root.resolve()
    store_dir = arguments.store_dir or repo_root / ".directive-testing"
    try:
        tracked = _git(repo_root, "ls-files", "-z").split("\0")
        resource_groups = discover_resources(tracked)
        resource_nodes = {
            resource_id
            for group in resource_groups.values()
            for resource_id in group
        }
        graph = build_dependency_graph(resource_nodes)
        updates = parse_ref_updates(sys.stdin)
        return check_push(
            updates,
            repo_root=repo_root,
            store_dir=store_dir,
            dependency_graph=graph,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"BLOCKED: unable to initialize pre-push checks: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
