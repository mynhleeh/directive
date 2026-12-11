"""Validate caller-supplied mapping attestations; never research their contents."""


def validate_mapping_evidence(choice, target, fields):
    records = choice.get("mapping_evidence")
    if not isinstance(records, list) or not records:
        raise ValueError(f"Missing mapping evidence for {target}")
    covered = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Invalid mapping evidence record")
        if record.get("target") != target:
            continue
        mapped = record.get("fields")
        if not isinstance(mapped, list) or not mapped or any(not isinstance(x, str) or not x for x in mapped):
            raise ValueError(f"Invalid mapping evidence fields for {target}")
        if not (set(mapped) & set(fields) or "*" in mapped or "*" in fields):
            continue
        if record.get("status") not in ("documentation-verified", "runtime-tested"):
            raise ValueError(f"Unverified mapping evidence for {target}: {mapped}")
        for key in ("reference", "source_version", "target_version", "scope"):
            if not isinstance(record.get(key), str) or not record[key].strip():
                raise ValueError(f"Missing mapping evidence {key} for {target}")
        covered.update(fields if "*" in mapped else mapped)
    missing = set(fields) - covered
    if missing:
        raise ValueError(f"Missing mapping evidence for {target}: {sorted(missing)}")
