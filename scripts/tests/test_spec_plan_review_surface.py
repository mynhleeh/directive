"""Static declaration checks for the Directive-only spec/plan review surface.

These checks do not validate generated documents or prove host runtime behavior.
Presentation changes require a separate consuming-agent document probe; adding
phrase assertions here cannot demonstrate readable generated output.
"""

from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
RULE_NAME = "spec-plan-review-surface.rule.md"
RUNTIME_RULE = REPO_ROOT / ".agents" / "rules" / RULE_NAME
ACADEMY_RULE = REPO_ROOT / "workspaces" / "active" / "academy" / ".agents" / "rules" / RULE_NAME
LIBRARY_RULE = REPO_ROOT / "instructions" / "rules" / "active" / RULE_NAME


def _rule_text() -> str:
    assert RUNTIME_RULE.is_file(), f"Missing Directive runtime rule: {RULE_NAME}"
    return RUNTIME_RULE.read_text(encoding="utf-8")


def test_rule_only_targets_execution_design_and_plan() -> None:
    text = _rule_text()
    lower = text.lower()
    assert "trigger: always_on" in text
    assert "Priority 3" in text
    assert "execution design specs and implementation plans" in lower
    assert "not srs, api specifications, or handover documents" in lower
    assert "only while authoring or reviewing" in lower


def test_review_opening_explains_verified_context_without_task_recital() -> None:
    text = _rule_text().lower()
    assert "current state" in text
    assert "why the change matters" in text
    assert "concrete" in text
    assert "do not invent" in text
    assert "task-by-task recap" in text


def test_review_opening_keeps_header_and_consent_boundary() -> None:
    text = _rule_text()
    assert "Goal -> Architecture -> Tech Stack -> Spec -> Global Constraints -> Review Focus" in text
    assert "Vietnamese review opening" in text
    assert "English technical detail" in text
    assert "Bạn đang duyệt" in text
    assert "after `Review Focus` and before `Tasks`" in text
    assert "approval of the listed decisions only" in text


def test_review_has_trace_and_conditional_visual_contract() -> None:
    text = _rule_text()
    assert "front-to-detail" in text
    assert "detail-to-front" in text
    assert "`.agents/`" in text
    assert "small Mermaid or ASCII" in text
    assert "Never auto-create interactive HTML" in text
    assert "unmeasured token or time saving" in text


def test_no_shared_or_academy_copy_is_created() -> None:
    _rule_text()
    assert not ACADEMY_RULE.exists(), "Pilot rule must not be copied into Academy"
    assert not LIBRARY_RULE.exists(), "Pilot rule must not be promoted into instructions/"
