import importlib
from pathlib import Path

import pytest


@pytest.fixture
def policy(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    return importlib.import_module("decision_evidence")


def evidence(status="documentation-verified", fields=None):
    return {"target": "native/agent", "fields": fields or ["description"],
            "status": status, "reference": "https://vendor.example/agent-schema",
            "source_version": "1.0", "target_version": "2.0", "scope": "workspace"}


@pytest.mark.parametrize("records", [None, [], [evidence("unverified")], [evidence("unknown")]])
def test_missing_or_unverified_mapping_is_rejected(policy, records):
    with pytest.raises(ValueError, match="(?i)evidence"):
        policy.validate_mapping_evidence({"mapping_evidence": records}, "native/agent", ["description"])


def test_verified_mapping_covers_selected_fields(policy):
    policy.validate_mapping_evidence({"mapping_evidence": [evidence()]}, "native/agent", ["description"])


@pytest.mark.parametrize("key", ["reference", "source_version", "target_version", "scope"])
def test_incomplete_basis_is_rejected(policy, key):
    record = evidence()
    record.pop(key)
    with pytest.raises(ValueError, match="(?i)evidence"):
        policy.validate_mapping_evidence({"mapping_evidence": [record]}, "native/agent", ["description"])


def test_evidence_for_other_target_does_not_authorize_write(policy):
    with pytest.raises(ValueError, match="(?i)evidence"):
        policy.validate_mapping_evidence({"mapping_evidence": [evidence()]}, "other/agent", ["description"])


def test_unverified_record_cannot_be_overridden_by_verified_record(policy):
    with pytest.raises(ValueError, match="(?i)evidence"):
        policy.validate_mapping_evidence({"mapping_evidence": [evidence(), evidence("unverified")]},
                                         "native/agent", ["description"])


def test_entire_artifact_requires_explicit_whole_artifact_evidence(policy):
    with pytest.raises(ValueError, match="(?i)evidence"):
        policy.validate_mapping_evidence({"mapping_evidence": [evidence()]}, "native/agent", ["*"])
    policy.validate_mapping_evidence({"mapping_evidence": [evidence("runtime-tested", ["*"])]},
                                     "native/agent", ["*"])


def test_whole_artifact_attestation_cannot_hide_unverified_field(policy):
    records = [evidence(fields=["*"]), evidence("unverified", ["tools"])]
    with pytest.raises(ValueError, match="(?i)evidence"):
        policy.validate_mapping_evidence({"mapping_evidence": records}, "native/agent", ["*"])
