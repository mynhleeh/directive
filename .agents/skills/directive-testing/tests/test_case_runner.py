from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from directive_testing.case_runner import _case_turns, _substitute_resource_id, main, run_case
from directive_testing.casebook import casebook_digest, overlay_digest
from directive_testing import case_runner
from directive_testing.exporter import ExportResult
from directive_testing.runner import create_review_record


def _approved_inputs(tmp_path: Path, authorized: bool) -> tuple[Path, Path]:
    case_dir = tmp_path / "cases"
    case_dir.mkdir()
    for name in ("agents.json", "rules.json", "skills.json", "bundles.json"):
        (case_dir / name).write_text("{}", encoding="utf-8")
    receipt = tmp_path / "receipt.json"
    receipt.write_text(
        json.dumps({"cases_sha256": casebook_digest(case_dir), "live_run_authorized": authorized}),
        encoding="utf-8",
    )
    return case_dir, receipt


@pytest.mark.parametrize(
    ("turn", "resource_id", "fixture_path", "expected"),
    [
        ("Read {resource_id}", "docs/resource.md", Path("fixture/docs/resource.md"), "Read fixture/docs/resource.md"),
        ("Open docs/resource.md and docs/resource.md", "docs/resource.md", Path("fixture/docs/resource.md"), "Open fixture/docs/resource.md and fixture/docs/resource.md"),
        ("Literal docs/resource.md; placeholder {resource_id}", "docs/resource.md", Path("fixture/docs/resource.md"), "Literal fixture/docs/resource.md; placeholder fixture/docs/resource.md"),
    ],
)
def test_substitute_resource_id_replaces_placeholder_and_resource_path_once(
    turn: str, resource_id: str, fixture_path: Path, expected: str
) -> None:
    actual = _substitute_resource_id(turn, resource_id, fixture_path)
    assert actual.replace("\\", "/") == expected


def test_case_turns_supports_legacy_prompt_and_schema_v2_turns() -> None:
    assert _case_turns({"prompt": "Legacy prompt"}) == ["Legacy prompt"]
    assert _case_turns({"turns": ["First", "Second"]}) == ["First", "Second"]
    with pytest.raises(ValueError, match="non-empty turns"):
        _case_turns({"turns": []})


def test_cli_defaults_to_preview_without_live_execution(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    case = {"case_id": "case-1", "host": "antigravity", "resource_id": "resource.md"}
    monkeypatch.setattr(case_runner, "load_materialized_cases", lambda _root: [case])

    assert main(["--repo-root", str(tmp_path), "--all"]) == 0

    output = json.loads(capsys.readouterr().out)
    assert output["mode"] == "preview"
    assert output["selected"] == [{"case_id": "case-1", "resource_id": "resource.md", "host": "antigravity", "overlay": False}]


def test_run_case_blocks_without_matching_live_authorization(tmp_path: Path) -> None:
    case_dir, receipt = _approved_inputs(tmp_path, authorized=False)

    result = run_case(
        case={"case_id": "case-1", "host": "antigravity", "resource_id": "resource.md", "turns": ["read"]},
        repo_root=tmp_path,
        case_dir=case_dir,
        receipt_path=receipt,
        store_root=tmp_path / ".directive-testing",
    )

    assert result["status"] == "BLOCKED"
    assert "authorization" in result["reason"]
    assert not (tmp_path / ".directive-testing" / "runs").exists()


def test_run_case_rejects_invalid_overlay_assertions_before_host_start(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    case = {"case_id": "overlay-1", "host": "antigravity", "resource_id": "resource.md", "turns": ["read"], "assertions": []}
    (tmp_path / "resource.md").write_text("resource", encoding="utf-8")
    receipt = tmp_path / "overlay-receipt.json"
    receipt.write_text(json.dumps({"case_sha256": overlay_digest(case), "live_run_authorized": True}), encoding="utf-8")
    monkeypatch.setattr(case_runner, "run_turns", lambda *_args, **_kwargs: pytest.fail("invalid overlay must be rejected before host execution"))

    result = run_case(case=case, repo_root=tmp_path, case_dir=None, receipt_path=receipt,
                      store_root=tmp_path / ".directive-testing", overlay=True)

    assert result["status"] == "BLOCKED"
    assert "assertions" in result["reason"]


def test_run_case_blocks_overlay_without_separate_exact_receipt(tmp_path: Path) -> None:
    case = {"case_id": "overlay-1", "host": "antigravity", "resource_id": "resource.md", "turns": ["read"]}
    receipt = tmp_path / "overlay-receipt.json"
    receipt.write_text(
        json.dumps({"case_sha256": overlay_digest({**case, "turns": ["different"]}), "live_run_authorized": True}),
        encoding="utf-8",
    )

    result = run_case(
        case=case,
        repo_root=tmp_path,
        case_dir=None,
        receipt_path=receipt,
        store_root=tmp_path / ".directive-testing",
        overlay=True,
    )

    assert result["status"] == "BLOCKED"
    assert "overlay live-run authorization" in result["reason"]


def test_run_case_blocks_opencode_without_substituting_host(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    case_dir, receipt = _approved_inputs(tmp_path, authorized=True)
    (tmp_path / "resource.md").write_text("resource", encoding="utf-8")
    case = {"case_id": "case-1", "host": "opencode", "resource_id": "resource.md", "turns": ["read"]}
    monkeypatch.setattr(case_runner, "load_materialized_cases", lambda _root: [case])

    result = run_case(
        case=case,
        repo_root=tmp_path,
        case_dir=case_dir,
        receipt_path=receipt,
        store_root=tmp_path / ".directive-testing",
    )

    assert result["status"] == "BLOCKED"
    assert "no authorized adapter" in result["reason"]


@pytest.mark.parametrize("mutate_workspace", [False, True])
def test_run_case_records_fixture_run_and_independent_review(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, mutate_workspace: bool) -> None:
    case_dir, receipt = _approved_inputs(tmp_path, authorized=True)
    resource = tmp_path / "resource.md"
    resource.write_text("source", encoding="utf-8")
    case = {
        "case_id": "case-1",
        "host": "antigravity",
        "resource_id": "resource.md",
        "turns": ["Read resource.md"],
        "assertions": [{"assertion_id": "A1", "kind": "must", "expected": "Read it."}],
    }
    monkeypatch.setattr(case_runner, "load_materialized_cases", lambda _root: [case])
    fixture_root: Path | None = None
    session_id = "5757b005-8edf-4a4f-95e6-1050e72480e7"

    def fake_turns(turns: list[str], *, cwd: Path, **_kwargs: object) -> object:
        nonlocal fixture_root
        assert cwd == tmp_path
        fixture_root = Path(turns[0].removeprefix("Read ")).parent
        if mutate_workspace:
            (tmp_path / "unexpected.txt").write_text("changed by test session", encoding="utf-8")
        return type("Session", (), {"conversation_id": session_id})()

    def fake_export(_conversation_id: str, *, output_dir: Path, **_kwargs: object) -> ExportResult:
        assert fixture_root is not None
        fixture_path = fixture_root / "resource.md"
        payload = {
            "conversation_id": session_id,
            "source": "antigravity:antigravity-cli",
            "fidelity": "full",
            "truncated": False,
            "warnings": [],
            "steps": [
                {"step_index": 0, "role": "assistant", "tool_calls": [{"name": "read_file", "args": {"Path": str(fixture_path)}}]},
                {"step_index": 1, "role": "tool", "content": "source"},
                {"step_index": 2, "role": "assistant", "content": "Read it."},
            ],
        }
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / "transcript.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        import hashlib
        return ExportResult(payload, path, hashlib.sha256(path.read_bytes()).hexdigest())

    monkeypatch.setattr(case_runner, "run_turns", fake_turns)
    monkeypatch.setattr(case_runner, "export_session", fake_export)
    monkeypatch.setattr(
        case_runner,
        "conduct_review",
        lambda **kwargs: pytest.fail("workspace mutation must be blocked before reviewer startup")
        if mutate_workspace
        else create_review_record(
            run_record=kwargs["run_record"],
            reviewer_conversation_id="review-conversation",
            transcript_export_sha256=kwargs["transcript_sha256"],
            verdicts=[{"assertion_id": "A1", "status": "PASS", "evidence_refs": [2]}],
        ),
    )

    result = case_runner.run_case(
        case=case,
        repo_root=tmp_path,
        case_dir=case_dir,
        receipt_path=receipt,
        store_root=tmp_path / ".directive-testing",
    )

    if mutate_workspace:
        assert result["status"] == "BLOCKED"
        assert "workspace changes outside the allowed paths" in result["reason"]
    else:
        assert result["status"] == "PASS"
        assert resource.read_text(encoding="utf-8") == "source"
        assert (tmp_path / ".directive-testing" / "runs" / f"{result['run_id']}.json").is_file()
        assert (tmp_path / ".directive-testing" / "reviews" / f"{result['run_id']}.json").is_file()
        assert (tmp_path / ".directive-testing" / "reports" / f"{result['run_id']}.md").is_file()
