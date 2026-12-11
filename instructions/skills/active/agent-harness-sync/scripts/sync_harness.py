"""Inspect project harnesses and apply hash-bound user decisions. Python 3.11+."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from adapters import load_adapters
import legacy_conversion
from adapter_contract import NormalizedArtifact
from decision_evidence import validate_mapping_evidence as validate_declared_mapping_evidence


STATE = ".agent-harness-sync.json"


def digest(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else None


def checked(root, rel):
    if not isinstance(rel, str) or not rel or any(
        part in ("", ".", "..") or ":" in part or "\\" in part
        for part in rel.split("/")
    ):
        raise ValueError(f"Invalid relative path: {rel!r}")
    path = root / rel
    if path.resolve() != path or not path.resolve().is_relative_to(root):
        raise ValueError(f"Linked path outside sync scope: {rel}")
    return path


def load_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def atomic_write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        if path.exists():
            temp.chmod(path.stat().st_mode)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def load_state(root):
    state = load_json(checked(root, STATE), {"version": 1, "systems": [], "files": {}, "partial": {}})
    if state.get("version") != 1 or not isinstance(state.get("files"), dict):
        raise ValueError("Invalid agent-harness-sync manifest")
    return state


def save_state(root, state):
    path = checked(root, STATE)
    raw = (json.dumps(state, indent=2, sort_keys=True) + "\n").encode()
    if not path.exists() or path.read_bytes() != raw:
        atomic_write(path, raw)


def adapter_catalog(adapters=None):
    adapters = tuple(load_adapters() if adapters is None else adapters)
    by_id = {adapter.system_id: adapter for adapter in adapters}
    if len(by_id) != len(adapters):
        raise ValueError("Duplicate adapter system_id")
    return adapters, by_id


def validate_ref_owners(ref, known_ids):
    if not ref.owners or any(not isinstance(owner, str) or not owner for owner in ref.owners):
        raise ValueError(f"Artifact has invalid owners: {ref.path}")
    unknown = set(ref.owners) - known_ids
    if unknown:
        raise ValueError(f"Unknown adapter owner(s) for {ref.path}: {sorted(unknown)}")


def discover_artifacts(root, adapters=None):
    adapters, by_id = adapter_catalog(adapters)
    inventory = {}
    present = []
    for adapter in adapters:
        refs = tuple(adapter.discover(root))
        if refs:
            present.append(adapter.system_id)
        for ref in refs:
            checked(root, ref.path)
            validate_ref_owners(ref, set(by_id))
            if adapter.system_id not in ref.owners:
                raise ValueError(f"Adapter {adapter.system_id} does not own {ref.path}")
            if ref.path in inventory:
                raise ValueError(f"Multiple adapters claim artifact path: {ref.path}")
            inventory[ref.path] = (adapter, ref)
    return adapters, by_id, inventory, sorted(present)


def resolve_artifact(root, rel, adapters):
    checked(root, rel)
    matches = []
    known_ids = {adapter.system_id for adapter in adapters}
    for adapter in adapters:
        ref = adapter.resolve_path(root, rel)
        if ref is None:
            continue
        if ref.path != rel:
            raise ValueError(f"Adapter {adapter.system_id} resolved a different path for {rel}")
        validate_ref_owners(ref, known_ids)
        if adapter.system_id not in ref.owners:
            raise ValueError(f"Adapter {adapter.system_id} does not own {rel}")
        matches.append((adapter, ref))
    if len(matches) != 1:
        raise ValueError(f"Unknown or ambiguous artifact path: {rel}")
    return matches[0]


def require_selected_owners(ref, systems):
    unselected = set(ref.owners) - set(systems)
    if unselected:
        raise ValueError(f"Unselected adapter owner(s) for {ref.path}: {sorted(unselected)}")


def require_selected_source(ref, systems, label):
    if not set(ref.owners) & set(systems):
        raise ValueError(f"{label} outside selected systems: {ref.path}")


def fanout_targets(choice):
    if "targets" not in choice:
        return [{"path": choice["target"], "hash": choice["target_hash"]}]
    targets = choice["targets"]
    if not isinstance(targets, list) or not targets:
        raise ValueError("Fan-out targets must be a non-empty list")
    paths = [target.get("path") for target in targets if isinstance(target, dict)]
    if len(paths) != len(targets) or len(set(paths)) != len(paths):
        raise ValueError("Fan-out targets must have unique paths")
    for target in targets:
        if not isinstance(target.get("path"), str) or not target["path"]:
            raise ValueError("Fan-out target path must be a non-empty string")
        if "hash" not in target or (
            target["hash"] is not None and not isinstance(target["hash"], str)
        ):
            raise ValueError("Fan-out target hash must be a string or null")
    return targets


def normalize_artifact(adapter, ref, raw):
    adapter.validate(ref, raw)
    return adapter.normalize(ref, raw)


def field_fingerprints(artifact):
    return {key: digest(value.encode()) for key, value in artifact.fields.items()}


def save_field_fingerprints(state, path, artifact, fields=None):
    snapshots = state.setdefault("field_fingerprints", {})
    current = field_fingerprints(artifact)
    if fields is None:
        snapshots[path] = current
        return
    updated = dict(snapshots.get(path, {}))
    for field in fields:
        if field in current:
            updated[field] = current[field]
        else:
            updated.pop(field, None)
    snapshots[path] = updated


def merge_peer_fields(state, participants):
    if not participants:
        raise ValueError("No verified peer content is available")
    field_names = set().union(*(set(item[1].fields) for item in participants))
    fingerprints = state.get("field_fingerprints", {})
    merged = {}
    for field in sorted(field_names):
        values = [(path, artifact.fields[field]) for path, artifact in participants if field in artifact.fields]
        distinct_values = set(value for _, value in values)
        if len(values) == 1 or len(distinct_values) == 1:
            merged[field] = values[0][1]
            continue
        baselines = [fingerprints.get(path, {}).get(field) for path, _ in values]
        if any(value is None for value in baselines) or len(set(baselines)) != 1:
            raise ValueError(f"Missing or conflicting baseline evidence for field {field}")
        changed = {
            value for (_, value), baseline in zip(values, baselines)
            if digest(value.encode()) != baseline
        }
        if len(changed) > 1:
            raise ValueError(f"Same-field conflict for {field}")
        merged[field] = next(iter(changed), values[0][1])
    return merged


def git(root, *args):
    try:
        run = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                             encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    return run.stdout.strip() if run.returncode == 0 else None


def semantic_hash(ref, raw, adapter):
    if raw is None:
        return None
    if ref.kind not in ("agent", "rule"):
        return digest(raw)
    if hasattr(adapter, "semantic_value"):
        value = adapter.semantic_value(ref, raw)
    else:
        artifact = normalize_artifact(adapter, ref, raw)
        value = [artifact.kind, artifact.identity, dict(artifact.fields)]
    return digest(json.dumps(value, sort_keys=True, default=str).encode())


def inspect_workspace(root, history=()):
    adapters, _, inventory, present = discover_artifacts(root)
    state = load_state(root)
    baseline = legacy_conversion.manifest_baseline(root, checked)
    baseline.update(state["files"])
    paths = set(baseline) | set(inventory)
    files = {}
    for rel in sorted(paths):
        entry = inventory.get(rel)
        sides = list(entry[1].owners) if entry else []
        path = checked(root, rel)
        exists = path.is_file()
        raw = path.read_bytes() if exists else None
        current = digest(raw)
        status = "unbased" if rel not in baseline else "unchanged" if baseline[rel] == current else "changed"
        files[rel] = dict(systems=sides, hash=current, baseline=baseline.get(rel), status=status,
                          modified=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
                          if exists else None)
        if rel in state.get("semantic", {}):
            try:
                if entry is None:
                    raise ValueError("No current adapter recognizes this artifact")
                equivalent = semantic_hash(entry[1], raw, entry[0]) == state["semantic"][rel]
                files[rel]["semantic_status"] = "equivalent" if equivalent else "different"
            except (UnicodeError, ValueError) as error:
                files[rel]["parse_error"] = str(error)
    histories = {}
    for rel in history:
        checked(root, rel)
        if rel not in files:
            raise ValueError(f"Unknown history path: {rel}")
        histories[rel] = dict(commits=git(root, "log", "-5", "--format=%h %aI %s", "--", rel),
                              status=git(root, "status", "--porcelain", "--", rel),
                              diff=git(root, "diff", "HEAD", "--", rel))
    return dict(files=files, systems=state["systems"], partial=state.get("partial", {}),
                pending=state.get("pending"),
                present=present,
                git_shallow=git(root, "rev-parse", "--is-shallow-repository"), history=histories)


def validate_identity(root, target, raw, adapters):
    adapter, ref = resolve_artifact(root, target, adapters)
    validate = getattr(adapter, "validate_legacy_identity", adapter.validate)
    validate(ref, raw)
    validate_adapter_workspace(root, adapter, ref, raw)


def validate_adapter_workspace(root, adapter, ref, raw):
    validate = getattr(adapter, "validate_in_workspace", None)
    if validate is not None:
        validate(root, ref, raw)


def review_adapter_context(root, choice, adapters):
    for adapter in adapters:
        review = getattr(adapter, "review_context", None)
        if review is not None:
            review(root, choice)

def output_for(root, choice, raw, old, adapters):
    src, dst = choice["source"], choice["target"]
    source_adapter, source_ref = resolve_artifact(root, src, adapters)
    target_adapter, target_ref = resolve_artifact(root, dst, adapters)
    source_side, source_kind = source_adapter.system_id, source_ref.kind
    target_side, target_kind = target_adapter.system_id, target_ref.kind
    if choice.get("action", "write") == "delete":
        if choice.get("confirm_delete") is not True:
            raise ValueError("Deletion requires confirm_delete")
        if raw is not None:
            raise ValueError("Deletion source still exists")
        return None
    if choice.get("action", "write") != "write" or raw is None:
        raise ValueError("Missing write source or unknown action")
    legacy_conversion.preflight(source_side, source_kind, target_side, target_kind)
    if {source_kind, target_kind} == {"agent", "main_agent"}:
        if choice.get("fields") is not None or choice.get("merged_fields") is not None:
            raise ValueError("Partial main agent field transfers are unverified")
        review_adapter_context(root, choice, (source_adapter, target_adapter))
        validate_transfer = getattr(source_adapter, "validate_transfer", None)
        if validate_transfer is not None:
            validate_transfer(source_ref, raw)
    if source_kind == target_kind == "agent":
        review_adapter_context(root, choice, (source_adapter, target_adapter))
        if not (getattr(source_adapter, "legacy_agent_conversion", False) and
                getattr(target_adapter, "legacy_agent_conversion", False)):
            source_artifact = normalize_artifact(source_adapter, source_ref, raw)
            target_artifact = normalize_artifact(target_adapter, target_ref, old) if old else None
            if target_artifact and target_artifact.identity != source_artifact.identity:
                raise ValueError("Different agent identities at source and target")
            artifact, selected = fanout_artifact(
                source_artifact, source_artifact.fields, target_artifact, choice
            )
            result = target_adapter.render(target_ref, artifact, old)
            rendered = normalize_artifact(target_adapter, target_ref, result)
            if any(rendered.fields.get(field) != artifact.fields[field] for field in selected):
                raise ValueError("Destination cannot preserve selected agent fields")
            return result
    if source_kind == target_kind == "skill":
        if not (getattr(source_adapter, "legacy_agent_conversion", False) and
                getattr(target_adapter, "legacy_agent_conversion", False)):
            artifact = normalize_artifact(source_adapter, source_ref, raw)
            result = target_adapter.render(target_ref, artifact, old)
            rendered = normalize_artifact(target_adapter, target_ref, result)
            if rendered.identity != artifact.identity or rendered.payload != artifact.payload:
                raise ValueError("Destination cannot preserve selected skill payload")
            return result
    if source_kind == target_kind == "rule" and "content" not in choice:
        if "vscode" in (source_side, target_side) or not (getattr(source_adapter, "legacy_agent_conversion", False) and
                getattr(target_adapter, "legacy_agent_conversion", False)):
            artifact = normalize_artifact(source_adapter, source_ref, raw)
            result = target_adapter.render(target_ref, artifact, old)
            rendered = normalize_artifact(target_adapter, target_ref, result)
            if any(rendered.fields.get(field) != value for field, value in artifact.fields.items()):
                raise ValueError("Destination cannot preserve selected rule fields")
            return result
    return legacy_conversion.convert(
        root, choice, raw, old, adapters, source_adapter, source_ref,
        target_adapter, target_ref, validate_identity,
    )


def fanout_artifact(source_artifact, merged_fields, target_artifact, choice):
    fields = choice.get("fields")
    selected = list(merged_fields) if fields is None else fields
    if not isinstance(selected, list) or not selected or set(selected) - set(merged_fields):
        raise ValueError("Invalid shared field selection")
    if target_artifact is None and set(selected) != set(source_artifact.fields):
        raise ValueError("A new agent requires all source fields; partial creation is not allowed")
    target_fields = dict(target_artifact.fields) if target_artifact else dict(source_artifact.fields)
    target_fields.update((key, merged_fields[key]) for key in selected)
    overrides = choice.get("merged_fields")
    if overrides is not None:
        if not isinstance(overrides, dict) or set(overrides) - set(selected) or "name" in overrides:
            raise ValueError("Reviewed merge must use selected non-identity fields")
        if not all(isinstance(value, str) and value.strip() for value in overrides.values()):
            raise ValueError("Reviewed merge fields must be non-empty strings")
        target_fields.update(overrides)
    if not {"name", "description", "developer_instructions"} <= set(target_fields):
        raise ValueError("A new agent needs all required shared fields")
    identity = target_fields["name"]
    return NormalizedArtifact(source_artifact.kind, identity, target_fields, source_artifact.payload), selected


def verify_merge_inputs(root, inputs, systems, adapters, pending=None, source_path=None):
    if not isinstance(inputs, dict):
        raise ValueError("Fan-out inputs must be a mapping of paths to hashes")
    verified = {}
    for path, expected in inputs.items():
        if not isinstance(path, str) or (
            expected is not None and not isinstance(expected, str)
        ):
            raise ValueError("Fan-out input paths and hashes must be strings or null")
        input_file = checked(root, path)
        _, input_ref = resolve_artifact(root, path, adapters)
        require_selected_source(input_ref, systems, "Input")
        raw = input_file.read_bytes() if input_file.is_file() else None
        if digest(raw) != expected:
            records = (pending or {}).get("targets", [])
            own_target = any(item.get("path") == path and item.get("original_hash") == expected
                             and item.get("result_hash") == digest(raw) for item in records)
            own_source = (path == source_path and (pending or {}).get("source_hash") == expected
                          and (pending or {}).get("source_result", {}).get("result_hash") == digest(raw))
            if not (own_target or own_source):
                raise ValueError(f"Merge input changed: {path}")
        verified[path] = expected
    return verified


def verify_fanout_inputs(root, choice, systems, adapters, pending=None):
    source_path = choice["source"]
    source_file = checked(root, source_path)
    source_raw = source_file.read_bytes() if source_file.is_file() else None
    if digest(source_raw) != choice["source_hash"]:
        source_record = (pending or {}).get("source_result", {})
        if (source_record.get("result_hash") != digest(source_raw)
                or any(digest(checked(root, item["path"]).read_bytes()
                              if checked(root, item["path"]).is_file() else None)
                       != item["result_hash"] for item in pending.get("targets", []))):
            raise ValueError(f"Source changed: {source_path}")
    if source_raw is None:
        raise ValueError(f"Missing fan-out source: {source_path}")
    inputs = verify_merge_inputs(root, choice.get("inputs", {}), systems, adapters, pending, source_path)
    return source_raw, inputs


def validate_staged_targets(pending, source_hash, input_hashes, specs):
    records = pending.get("targets")
    if (
        pending.get("source_hash") != source_hash
        or pending.get("inputs") != input_hashes
        or not isinstance(records, list)
    ):
        raise ValueError("Prepared fan-out state does not match the reviewed inputs")
    staged = {
        item["path"]: item for item in records
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }
    if len(staged) != len(records) or set(staged) != {spec["path"] for spec in specs}:
        raise ValueError("Prepared fan-out targets do not match the reviewed decision")
    for spec in specs:
        record = staged[spec["path"]]
        if (
            record.get("original_hash") != spec["hash"]
            or not isinstance(record.get("result_hash"), str)
            or record.get("status") not in ("prepared", "verified")
        ):
            raise ValueError("Prepared fan-out target record is invalid")
    return staged


def load_fanout_targets(root, specs, source_path, source_adapter, source_ref, systems, adapters, staged_targets):
    targets = []
    participants = []
    for spec in specs:
        path = spec["path"]
        adapter, ref = resolve_artifact(root, path, adapters)
        require_selected_owners(ref, systems)
        target = checked(root, path)
        old = target.read_bytes() if target.is_file() else None
        staged = staged_targets.get(path)
        old_hash = digest(old)
        if old_hash != spec["hash"] and (staged is None or old_hash != staged["result_hash"]):
            raise ValueError(f"Target changed: {path}")
        if staged and staged["status"] == "verified" and old_hash != staged["result_hash"]:
            raise ValueError(f"Verified fan-out target changed: {path}")
        if ref.kind != source_ref.kind and {ref.kind, source_ref.kind} != {"agent", "main_agent"}:
            raise ValueError(f"Incompatible artifact kinds: {source_ref.kind} -> {ref.kind}")
        if (ref.kind == "skill" and getattr(source_adapter, "legacy_agent_conversion", False)
                and getattr(adapter, "legacy_agent_conversion", False)
                and source_path.split("/", 2)[2] != path.split("/", 2)[2]):
            raise ValueError("Skill paths differ")
        artifact = normalize_artifact(adapter, ref, old) if old is not None and ref.kind == source_ref.kind == "agent" else None
        if artifact:
            participants.append((path, artifact))
        targets.append((path, adapter, ref, old, artifact, staged))
    return targets, participants


def merged_fanout_fields(state, participants, targets, source_ref):
    if source_ref.kind != "agent":
        return None
    identities = {artifact.identity for _, artifact in participants}
    if len(identities) > 1:
        raise ValueError("Ambiguous agent identity or rename")
    completed = [
        artifact for _, _, _, old, artifact, staged in targets
        if staged and digest(old) == staged["result_hash"] and artifact is not None
    ]
    if not completed:
        return merge_peer_fields(state, participants)
    merged = dict(completed[0].fields)
    if any(dict(artifact.fields) != merged for artifact in completed[1:]):
        raise ValueError("Verified fan-out peers disagree on shared fields")
    return merged


def render_fanout_targets(root, choice, source_raw, source_ref, source_artifact,
                          targets, merged_fields, adapters):
    prepared = []
    for path, adapter, ref, old, target_artifact, staged in targets:
        if {source_ref.kind, ref.kind} == {"agent", "main_agent"}:
            target_choice = dict(choice, target=path, target_hash=digest(old))
            result = output_for(root, target_choice, source_raw, old, adapters)
            selected = None
        elif source_ref.kind == "agent":
            artifact, selected = fanout_artifact(
                source_artifact, merged_fields, target_artifact, choice
            )
            result = adapter.render(ref, artifact, old)
        elif "content" in choice:
            target_choice = dict(choice, target=path, target_hash=digest(old))
            result = output_for(root, target_choice, source_raw, old, adapters)
            selected = None
        else:
            if source_ref.kind not in ("rule", "skill"):
                raise ValueError("Explicitly review destination content for this mapping")
            result = adapter.render(ref, source_artifact, old)
            selected = None
        adapter.validate(ref, result)
        validate_adapter_workspace(root, adapter, ref, result)
        if source_ref.kind == ref.kind == "agent":
            rendered = normalize_artifact(adapter, ref, result)
            if any(rendered.fields.get(field) != artifact.fields[field] for field in selected):
                raise ValueError("Destination cannot preserve selected agent fields")
        if source_ref.kind == "skill" and not getattr(adapter, "legacy_agent_conversion", False):
            rendered = normalize_artifact(adapter, ref, result)
            if rendered.identity != source_artifact.identity or rendered.payload != source_artifact.payload:
                raise ValueError("Destination cannot preserve selected skill payload")
        if staged and digest(result) != staged["result_hash"]:
            raise ValueError(f"Prepared fan-out output changed: {path}")
        prepared.append((path, adapter, ref, old, result, selected))
    return prepared


def prepare_fanout(root, choice, systems, adapters, state, pending=None):
    source_path = choice["source"]
    source_adapter, source_ref = resolve_artifact(root, source_path, adapters)
    require_selected_source(source_ref, systems, "Decision")
    source_raw, input_hashes = verify_fanout_inputs(root, choice, systems, adapters, pending)
    validate_adapter_workspace(root, source_adapter, source_ref, source_raw)
    source_artifact = normalize_artifact(source_adapter, source_ref, source_raw)
    specs = fanout_targets(choice)
    if source_path in {spec["path"] for spec in specs}:
        raise ValueError("Source cannot also be a fan-out target")
    staged = validate_staged_targets(pending, choice["source_hash"], input_hashes, specs) if pending else {}
    targets, participants = load_fanout_targets(
        root, specs, source_path, source_adapter, source_ref, systems, adapters, staged
    )
    if source_ref.kind == "agent":
        review_adapter_context(root, choice, (source_adapter, *(item[1] for item in targets)))
    merged = merged_fanout_fields(state, [(source_path, source_artifact), *participants],
                                  targets, source_ref)
    prepared = render_fanout_targets(
        root, choice, source_raw, source_ref, source_artifact, targets,
        merged if merged is not None else source_artifact.fields, adapters,
    )
    source_result = source_raw
    if source_ref.kind == "agent":
        artifact, selected = fanout_artifact(source_artifact, merged, source_artifact, choice)
        if any(source_artifact.fields.get(field) != artifact.fields[field] for field in selected):
            source_result = source_adapter.render(source_ref, artifact, source_raw)
        source_adapter.validate(source_ref, source_result)
        validate_adapter_workspace(root, source_adapter, source_ref, source_result)
        rendered = normalize_artifact(source_adapter, source_ref, source_result)
        if any(rendered.fields.get(field) != artifact.fields[field] for field in selected):
            raise ValueError("Source cannot preserve selected agent fields")
        record = (pending or {}).get("source_result")
        if record and digest(source_result) != record.get("result_hash"):
            raise ValueError("Prepared source output changed")
    for path, _, _, _, _, selected in prepared:
        validate_mapping_evidence(choice, path, selected or ["*"])
    if source_result != source_raw or (pending and pending.get("source_hash") != digest(source_result)):
        validate_mapping_evidence(choice, source_path, selected_source_fields(choice, source_artifact))
    return source_path, source_adapter, source_ref, source_raw, source_artifact, prepared, source_result


def record_fanout_target(state, source_path, source_raw, path, adapter, ref, result, fields,
                         partial_fields, selected_fields):
    artifact = normalize_artifact(adapter, ref, result)
    if partial_fields:
        save_field_fingerprints(state, path, artifact, fields or selected_fields)
        receipts = state.setdefault("partial", {}).setdefault(source_path + " -> " + path, {})
        for field in fields or selected_fields or ():
            receipts[field] = dict(source_hash=digest(source_raw), target_hash=digest(result))
        return
    save_field_fingerprints(state, path, artifact)
    state.setdefault("files", {})[path] = digest(result)
    state.setdefault("semantic", {})[path] = semantic_hash(ref, result, adapter)


def save_prepared_fanout(root, state, token, source_raw, inputs, prepared, source_result):
    state["pending"] = dict(
        token=token,
        status="prepared",
        source_hash=digest(source_raw),
        source_result=dict(result_hash=digest(source_result), status="prepared"),
        inputs=inputs,
        targets=[
            dict(path=path, original_hash=digest(old), result_hash=digest(result),
                 status="prepared")
            for path, _, _, old, result, _ in prepared
        ],
    )
    save_state(root, state)


def apply_prepared_target(root, choice, systems, adapters, state, source_path, source_raw,
                          item, partial_fields, selected_fields):
    path, adapter, ref, old, result, fields = item
    verify_fanout_inputs(root, choice, systems, adapters, state.get("pending"))
    source_adapter, source_ref = resolve_artifact(root, source_path, adapters)
    if source_ref.kind == "agent":
        review_adapter_context(root, choice, (source_adapter, adapter))
    target = checked(root, path)
    current = target.read_bytes() if target.is_file() else None
    target_record = next(
        record for record in state["pending"]["targets"] if record["path"] == path
    )
    current_hash = digest(current)
    if current_hash != target_record["result_hash"] and current_hash != target_record["original_hash"]:
        raise ValueError(f"Target changed during fan-out: {path}")
    changed = current_hash != target_record["result_hash"]
    if changed:
        validate_adapter_workspace(root, adapter, ref, result)
        atomic_write(target, result)
        if target.read_bytes() != result:
            raise ValueError(f"Verification failed: {path}")
    target_record["status"] = "verified"
    record_fanout_target(state, source_path, source_raw, path, adapter, ref, result,
                         fields, partial_fields, selected_fields)
    save_state(root, state)
    return changed


def finalize_fanout(root, state, token, source_path, source_adapter, source_ref, source_raw,
                    source_artifact, prepared, partial_fields, selected_fields):
    for path, _, _, _, result, _ in prepared:
        target = checked(root, path)
        current = target.read_bytes() if target.is_file() else None
        if digest(current) != digest(result):
            raise ValueError(f"Verified target changed during fan-out: {path}")
    save_field_fingerprints(state, source_path, source_artifact, selected_fields if partial_fields else None)
    if not partial_fields:
        for item in prepared:
            state.setdefault("applied", {})[token] = [digest(source_raw), digest(item[4])]
        state.setdefault("files", {})[source_path] = digest(source_raw)
        state.setdefault("semantic", {})[source_path] = semantic_hash(
            source_ref, source_raw, source_adapter
        )
    state.pop("pending", None)
    save_state(root, state)


def fanout_resume_state(choice, state):
    token = digest(json.dumps(choice, sort_keys=True).encode())
    prior = state.get("pending")
    if prior and prior.get("token") != token and choice.get("supersedes") != prior.get("token"):
        raise ValueError("Inspect the pending decision before starting a different fan-out")
    pending = prior if prior and prior.get("token") == token else None
    if pending and pending.get("status") == "pending":
        raise ValueError("Inspect the pending fan-out and submit a fresh decision")
    if pending and pending.get("status") != "prepared":
        raise ValueError("Fan-out recovery state is invalid; inspect before retrying")
    return token, pending if pending and pending.get("status") == "prepared" else None


def record_fanout_error(root, state, choice, error):
    token = digest(json.dumps(choice, sort_keys=True).encode())
    pending = state.get("pending")
    if pending and pending.get("token") != token and choice.get("supersedes") != pending.get("token"):
        return
    if pending and pending.get("token") == token:
        pending["status"] = "pending"
        pending["reason"] = str(error)
    else:
        state["pending"] = dict(
            token=token,
            status="pending",
            reason=str(error),
            targets=choice.get("targets", []),
        )
    save_state(root, state)


def apply_fanout(root, choice, systems, adapters, state, changed=None):
    changed = [] if changed is None else changed
    token, staged = fanout_resume_state(choice, state)
    source_path, source_adapter, source_ref, source_raw, source_artifact, prepared, source_result = prepare_fanout(
        root, choice, systems, adapters, state, staged
    )
    if staged is None:
        save_prepared_fanout(root, state, token, source_raw, choice.get("inputs", {}), prepared, source_result)
    else:
        state["pending"] = staged
        save_state(root, state)
    partial_fields = choice.get("fields") is not None or choice.get("merged_fields") is not None
    selected_fields = choice.get("fields")
    for item in prepared:
        if apply_prepared_target(root, choice, systems, adapters, state, source_path,
                                 source_raw, item, partial_fields, selected_fields):
            changed.append(item[0])
    verify_fanout_inputs(root, choice, systems, adapters, state["pending"])
    for path, _, _, _, result, _ in prepared:
        target = checked(root, path)
        if digest(target.read_bytes() if target.is_file() else None) != digest(result):
            raise ValueError(f"Verified target changed during fan-out: {path}")
    source_file = checked(root, source_path)
    current = source_file.read_bytes()
    if digest(current) != digest(source_result):
        if digest(current) != choice["source_hash"]:
            raise ValueError(f"Source changed: {source_path}")
        require_selected_owners(source_ref, systems)
        review_adapter_context(root, choice, (source_adapter,))
        atomic_write(source_file, source_result)
        if source_file.read_bytes() != source_result:
            raise ValueError(f"Verification failed: {source_path}")
        changed.append(source_path)
    state["pending"].get("source_result", {})["status"] = "verified"
    save_state(root, state)
    verify_fanout_inputs(root, choice, systems, adapters, state["pending"])
    final_source = source_file.read_bytes()
    if digest(final_source) != digest(source_result):
        raise ValueError(f"Source changed during fan-out: {source_path}")
    finalize_fanout(root, state, token, source_path, source_adapter, source_ref, final_source,
                    normalize_artifact(source_adapter, source_ref, final_source), prepared,
                    partial_fields, selected_fields)
    return changed


@contextmanager
def writer_lock(root):
    """OS releases the advisory writer lock even after a process crash."""
    key = digest(str(root).casefold().encode())
    with (Path(tempfile.gettempdir()) / f"agent-harness-{key}.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


class MappingEvidenceError(ValueError):
    pass


def validate_mapping_evidence(choice, target, fields):
    try:
        validate_declared_mapping_evidence(choice, target, fields)
    except ValueError as error:
        failure = MappingEvidenceError(str(error))
        failure.target = target
        raise failure from error


class DecisionApplyError(ValueError):
    def __init__(self, errors, changed, pending):
        super().__init__("\n".join(errors))
        self.report = {"changed": changed, "pending": pending}


def pending_choice(choice, error):
    record = dict(source=choice.get("source"), reason=str(error))
    target = getattr(error, "target", choice.get("target"))
    if target is not None:
        record["target"] = target
    if "targets" in choice:
        record["targets"] = [item["path"] for item in choice["targets"]]
    return record


def selected_source_fields(choice, artifact):
    return choice.get("fields") or list(artifact.fields) or ["*"]


def validate_legacy_evidence(root, choice, adapters):
    _, source_ref = resolve_artifact(root, choice["source"], adapters)
    _, target_ref = resolve_artifact(root, choice["target"], adapters)
    partial_agent = source_ref.kind == target_ref.kind == "agent" and choice.get("action", "write") == "write"
    fields = choice.get("fields") if partial_agent else None
    validate_mapping_evidence(choice, choice["target"], fields or ["*"])


@contextmanager
def report_legacy_failure(choice, errors, changed, pending_choices):
    try:
        yield
    except ValueError as error:
        pending = [*pending_choices, pending_choice(choice, error)]
        raise DecisionApplyError([*errors, str(error)], changed, pending) from error


def apply_decisions(root, decisions):
    changes = decisions["changes"]
    with writer_lock(root):
        state = load_state(root)
        adapters, adapter_by_id = adapter_catalog()
        systems = decisions.get("systems", state["systems"])
        if not systems:
            raise ValueError("Choose participating systems")
        unknown = set(systems) - set(adapter_by_id)
        if unknown:
            raise ValueError(f"Unknown adapter system(s): {sorted(unknown)}")
        changed = []
        errors = []
        pending_choices = []
        for choice in changes:
            if "targets" in choice:
                fanout_changed = []
                try:
                    apply_fanout(root, choice, systems, adapters, state, fanout_changed)
                except MappingEvidenceError as error:
                    pending_choices.append(pending_choice(choice, error))
                    errors.append(f"{choice.get('source', 'unknown source')}: {error}")
                except ValueError as error:
                    record_fanout_error(root, state, choice, error)
                    pending_choices.append(pending_choice(choice, error))
                    errors.append(f"{choice.get('source', 'unknown source')}: {error}")
                finally:
                    changed.extend(fanout_changed)
                continue
            try:
                validate_legacy_evidence(root, choice, adapters)
            except ValueError as error:
                pending_choices.append(pending_choice(choice, error))
                errors.append(f"{choice.get('target', 'unknown target')}: {error}")
                continue
            with report_legacy_failure(choice, errors, changed, pending_choices):
                src, dst = choice["source"], choice["target"]
                source, target = checked(root, src), checked(root, dst)
                source_adapter, source_ref = resolve_artifact(root, src, adapters)
                target_adapter, target_ref = resolve_artifact(root, dst, adapters)
                require_selected_source(source_ref, systems, "Decision")
                require_selected_owners(target_ref, systems)
                evidence = {}
                for rel, expected in choice.get("inputs", {}).items():
                    path = checked(root, rel)
                    _, input_ref = resolve_artifact(root, rel, adapters)
                    require_selected_source(input_ref, systems, "Input")
                    data = path.read_bytes() if path.is_file() else None
                    if digest(data) != expected:
                        raise ValueError(f"Merge input changed: {rel}")
                    evidence[path] = data
                raw = source.read_bytes() if source.exists() else None
                old = target.read_bytes() if target.exists() else None
                token = digest(json.dumps(choice, sort_keys=True).encode())
                pending = state.get("pending", {})
                if digest(raw) != choice["source_hash"]:
                    raise ValueError(f"Source changed: {src}")
                resumed = pending.get("token") == token and pending.get("result_hash") == digest(old)
                superseded = pending and choice.get("supersedes") == pending.get("token") and pending.get("target") == dst
                if superseded and digest(old) == choice["target_hash"]:
                    state.pop("pending")
                    pending = {}
                if pending and pending.get("token") != token:
                    # A completed prefix can be rechecked while replaying the original decisions.
                    if state.get("applied", {}).get(token) == [digest(raw), digest(old)]:
                        continue
                    raise ValueError("Resume the pending decision or inspect before recovery")
                if not resumed:
                    if digest(old) != choice["target_hash"]:
                        if state.get("applied", {}).get(token) == [digest(raw), digest(old)]:
                            continue
                        raise ValueError(f"Target changed: {dst}")
                    try:
                        result = output_for(root, choice, raw, old, adapters)
                    except ValueError as error:
                        pending_choices.append(pending_choice(choice, error))
                        errors.append(f"{dst}: {error}")
                        continue
                    if result != old:
                        state["pending"] = dict(token=token, result_hash=digest(result), target=dst)
                        save_state(root, state)
                        for path, before in ((source, raw), (target, old), *evidence.items()):
                            if (path.read_bytes() if path.exists() else None) != before:
                                raise ValueError(f"Input changed: {path}")
                        if source_ref.kind == target_ref.kind == "agent":
                            review_adapter_context(root, choice, (source_adapter, target_adapter))
                            if result is not None:
                                validate_adapter_workspace(root, target_adapter, target_ref, result)
                        if result is None:
                            target.unlink()
                        else:
                            atomic_write(target, result)
                        if (target.read_bytes() if target.exists() else None) != result:
                            raise ValueError(f"Verification failed: {dst}")
                        changed.append(dst)
                after = digest(target.read_bytes()) if target.exists() else None
                state.pop("pending", None)
                if "fields" in choice or "content" in choice or "merged_fields" in choice:
                    receipts = state.setdefault("partial", {}).setdefault(src + " -> " + dst, {})
                    for field in choice.get("fields", ["reviewed_content"]):
                        receipts[field] = dict(source_hash=digest(raw), target_hash=after)
                else:
                    state["files"].update({src: digest(raw), dst: after})
                    state.setdefault("semantic", {}).update({
                        src: semantic_hash(source_ref, raw, source_adapter),
                        dst: semantic_hash(
                            target_ref,
                            target.read_bytes() if target.exists() else None,
                            target_adapter,
                        ),
                    })
                state.setdefault("applied", {})[token] = [digest(raw), after]
                save_state(root, state)
        if not errors or changed:
            state["systems"] = decisions.get("remember_systems", state["systems"] or systems)
            save_state(root, state)
        if errors:
            raise DecisionApplyError(errors, changed, pending_choices)
    return {"changed": changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inspect", "apply"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--history", action="append", default=[])
    parser.add_argument("--decisions", type=Path)
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if args.mode == "inspect":
            report = inspect_workspace(root, args.history)
        elif args.decisions:
            report = apply_decisions(root, load_json(args.decisions, {}))
        else:
            parser.error("apply needs --decisions")
        print(json.dumps(report, indent=2, ensure_ascii=True))
    except (ValueError, OSError, KeyError, TypeError) as error:
        if isinstance(error, DecisionApplyError):
            print(json.dumps(error.report, indent=2, ensure_ascii=True))
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
