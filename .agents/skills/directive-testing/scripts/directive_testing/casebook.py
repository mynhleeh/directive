"""Load, inventory, and validate approved Directive testing casebooks."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Iterable, Mapping


GROUPS = {
    "agents": "agent",
    "rules": "rule",
    "skills": "skill",
    "bundles": "bundle",
}
CASEBOOK_FILES = tuple(f"{group}.json" for group in GROUPS)


@dataclass(frozen=True)
class ValidationResult:
    errors: tuple[str, ...]
    missing_resources: dict[str, set[str]]
    case_count: int

    @property
    def is_complete(self) -> bool:
        return not self.errors and not any(self.missing_resources.values())


def _normalize_path(path: str) -> str:
    return path.replace("\\", "/").strip("/")


def discover_resources(tracked_paths: Iterable[str]) -> dict[str, set[str]]:
    """Classify Git-tracked resource definitions, excluding external sources."""
    resources = {resource_type: set() for resource_type in GROUPS.values()}

    for raw_path in tracked_paths:
        path = _normalize_path(raw_path)
        parts = path.split("/")

        if len(parts) >= 3 and parts[0] == "bundles":
            resources["bundle"].add("/".join(parts[:2]))

        if path.endswith("/agent.md") and (".agents" in parts and "agents" in parts):
            resources["agent"].add(path)
        elif len(parts) >= 3 and parts[-3] == ".opencode" and parts[-2] == "agents" and parts[-1].endswith(".md"):
            resources["agent"].add(path)
        elif (
            len(parts) >= 4
            and parts[0] == "bundles"
            and parts[-3] == ".agents"
            and parts[-2] == "agents"
            and parts[-1] == "agent.md"
        ):
            resources["agent"].add(path)

        if path.endswith(".rule.md") and "rules" in parts:
            if parts[0] in {".agents", "rules", "bundles"}:
                resources["rule"].add(path)

        if parts[-1] == "SKILL.md":
            if len(parts) >= 3 and parts[0] == "skills" and parts[1] == "owned":
                resources["skill"].add(path)
            elif ".agents" in parts and "skills" in parts:
                resources["skill"].add(path)

    return resources


def _read_casebook(path: Path, expected_type: str, errors: list[str]) -> tuple[list[dict], int]:
    if not path.is_file():
        errors.append(f"missing casebook: {path.name}")
        return [], 1
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        errors.append(f"invalid JSON in {path.name}: {exc}")
        return [], 1
    if not isinstance(document, dict):
        errors.append(f"casebook root must be an object: {path.name}")
        return [], 1
    schema_version = document.get("schema_version")
    if schema_version not in {1, 2}:
        errors.append(f"unsupported schema_version in {path.name}")
        schema_version = 1
    if document.get("resource_type") != expected_type:
        errors.append(f"wrong resource_type in {path.name}: expected {expected_type}")
    cases = document.get("cases")
    if not isinstance(cases, list):
        errors.append(f"cases must be an array in {path.name}")
        return [], schema_version
    records: list[dict] = []
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            errors.append(f"case record must be an object: {path.name} case[{index}]")
            continue
        records.append(case)
    return records, schema_version


def validate_casebooks(
    case_dir: Path, resources: Mapping[str, set[str]]
) -> ValidationResult:
    errors: list[str] = []
    covered = {resource_type: set() for resource_type in GROUPS.values()}
    seen_ids: set[str] = set()
    case_count = 0

    for filename, resource_type in GROUPS.items():
        cases, schema_version = _read_casebook(case_dir / f"{filename}.json", resource_type, errors)
        for index, case in enumerate(cases):
            case_count += 1
            prefix = f"{filename}.json case[{index}]"
            case_id = case.get("case_id")
            resource_id = case.get("resource_id")
            if not isinstance(case_id, str) or not case_id.strip():
                errors.append(f"missing case_id: {prefix}")
            elif case_id in seen_ids:
                errors.append(f"duplicate case_id: {case_id}")
            else:
                seen_ids.add(case_id)

            if schema_version == 1:
                if not isinstance(resource_id, str) or not resource_id.strip():
                    errors.append(f"missing resource_id: {prefix}")
                elif resource_id not in resources.get(resource_type, set()):
                    errors.append(f"unknown resource_id for {resource_type}: {resource_id}")
                else:
                    covered[resource_type].add(resource_id)
            elif resource_id is not None:
                errors.append(f"shared case must not declare resource_id: {prefix}")
            else:
                selectors = case.get("resource_prefixes", [])
                if not isinstance(selectors, list) or not all(
                    isinstance(item, str) and item.strip() for item in selectors
                ):
                    errors.append(f"invalid resource_prefixes: {prefix}")
                else:
                    matched = {
                        resource
                        for resource in resources.get(resource_type, set())
                        if not selectors or any(resource.startswith(item) for item in selectors)
                    }
                    if resources.get(resource_type) and not matched:
                        errors.append(f"resource_prefixes match no {resource_type} resources: {prefix}")
                    covered[resource_type].update(matched)

            if not isinstance(case.get("host"), str) or not case["host"].strip():
                errors.append(f"missing host: {prefix}")
            if schema_version == 1:
                if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
                    errors.append(f"missing prompt: {prefix}")
            else:
                turns = case.get("turns")
                if not isinstance(turns, list) or not turns or not all(
                    isinstance(turn, str) and turn.strip() for turn in turns
                ):
                    errors.append(f"turns must be a non-empty array of text: {prefix}")
                if "prompt" in case:
                    errors.append(f"shared case must use turns instead of prompt: {prefix}")
            assertions = case.get("assertions")
            if not isinstance(assertions, list) or not assertions:
                errors.append(f"assertions must be a non-empty array: {prefix}")
                continue
            assertion_ids: set[str] = set()
            for assertion in assertions:
                if not isinstance(assertion, dict):
                    errors.append(f"assertion must be an object: {prefix}")
                    continue
                assertion_id = assertion.get("assertion_id")
                if not isinstance(assertion_id, str) or not assertion_id.strip():
                    errors.append(f"missing assertion_id: {prefix}")
                elif assertion_id in assertion_ids:
                    errors.append(f"duplicate assertion_id in case {case_id}: {assertion_id}")
                else:
                    assertion_ids.add(assertion_id)
                if assertion.get("kind") not in {"must", "must_not", "rubric"}:
                    errors.append(f"invalid assertion kind in case {case_id}: {assertion.get('kind')}")
                if not isinstance(assertion.get("expected"), str) or not assertion["expected"].strip():
                    errors.append(f"missing assertion expectation in case {case_id}")
                evidence = assertion.get("evidence")
                if not isinstance(evidence, list) or not evidence or not all(
                    isinstance(item, str) and item.strip() for item in evidence
                ):
                    errors.append(f"invalid evidence list in case {case_id}")

    missing = {
        resource_type: set(resources.get(resource_type, set())) - covered[resource_type]
        for resource_type in GROUPS.values()
    }
    return ValidationResult(tuple(errors), missing, case_count)


def materialize_cases(
    resource_type: str, templates: Iterable[Mapping], resources: Iterable[str]
) -> list[dict]:
    """Bind shared case templates to resources only for the current run."""
    if resource_type not in GROUPS.values():
        raise ValueError(f"unsupported resource_type: {resource_type}")
    materialized: list[dict] = []
    for resource_id in sorted(set(resources)):
        for template in templates:
            if not isinstance(template, Mapping):
                raise ValueError("shared case template must be an object")
            prefixes = template.get("resource_prefixes", [])
            if not isinstance(prefixes, list) or not all(
                isinstance(prefix, str) and prefix.strip() for prefix in prefixes
            ):
                raise ValueError("resource_prefixes must be an array of non-empty strings")
            if prefixes and not any(resource_id.startswith(prefix) for prefix in prefixes):
                continue
            if "resource_id" in template:
                raise ValueError("shared case templates must not declare resource_id")
            turns = template.get("turns")
            if not isinstance(turns, list) or not turns or not all(
                isinstance(turn, str) and turn.strip() for turn in turns
            ):
                raise ValueError("shared case turns must be a non-empty array of text")
            case = {key: value for key, value in template.items() if key != "resource_prefixes"}
            case["turns"] = [turn.replace("{resource_id}", resource_id) for turn in turns]
            materialized.append(
                {**case, "resource_id": resource_id, "resource_type": resource_type}
            )
    return materialized


def casebook_digest(case_dir: Path) -> str:
    """Hash casebook names and bytes in a stable order; formatting changes revoke approval."""
    digest = hashlib.sha256()
    for filename in CASEBOOK_FILES:
        digest.update(filename.encode("utf-8"))
        digest.update(b"\0")
        path = case_dir / filename
        digest.update(path.read_bytes() if path.is_file() else b"<missing>")
        digest.update(b"\0")
    return digest.hexdigest()


def _load_receipt(receipt_path: Path) -> dict | None:
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    return receipt if isinstance(receipt, dict) else None


def approval_matches(case_dir: Path, receipt_path: Path) -> bool:
    receipt = _load_receipt(receipt_path)
    return receipt is not None and receipt.get("cases_sha256") == casebook_digest(case_dir)


def live_run_authorized(case_dir: Path, receipt_path: Path) -> bool:
    """Require exact casebook approval and an explicit live-run grant."""
    receipt = _load_receipt(receipt_path)
    return (
        receipt is not None
        and receipt.get("cases_sha256") == casebook_digest(case_dir)
        and receipt.get("live_run_authorized") is True
    )


def overlay_digest(case: Mapping) -> str:
    """Hash one temporary case independently from the shared casebooks."""
    payload = json.dumps(case, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def overlay_live_run_authorized(case: Mapping, receipt_path: Path) -> bool:
    """Require a separate exact-case receipt for a one-off live evaluation."""
    receipt = _load_receipt(receipt_path)
    return (
        receipt is not None
        and receipt.get("case_sha256") == overlay_digest(case)
        and receipt.get("live_run_authorized") is True
    )
