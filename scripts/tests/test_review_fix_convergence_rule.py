"""Static contract, isolation, and parity checks for review-fix-convergence.rule.md."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from scripts.tests.test_instruction_library_governance import strip_jsonc_comments

REPO_ROOT = Path(__file__).resolve().parents[2]
RULE_NAME = "review-fix-convergence.rule.md"

RUNTIME_RULE = REPO_ROOT / ".agents" / "rules" / RULE_NAME
LIBRARY_RULE = REPO_ROOT / "instructions" / "rules" / "active" / RULE_NAME
ACADEMY_RULE = REPO_ROOT / "workspaces" / "active" / "academy" / ".agents" / "rules" / RULE_NAME

RUNTIME_CHARTER = REPO_ROOT / ".agents" / "rules" / "core-collaboration-charter.rule.md"
LIBRARY_CHARTER = REPO_ROOT / "instructions" / "rules" / "active" / "core-collaboration-charter.rule.md"
ACADEMY_README = REPO_ROOT / "workspaces" / "active" / "academy" / "README.md"
OPENCODE_CONFIG = REPO_ROOT / "opencode.jsonc"
RULES_INDEX = REPO_ROOT / "instructions" / "rules" / "INDEX.md"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _assert_crlf_only_single_eof(path: Path) -> bytes:
    raw = path.read_bytes()
    label = path.relative_to(REPO_ROOT)
    assert b"\r\n" in raw, f"Expected CRLF line endings in {label}"
    stripped = raw.replace(b"\r\n", b"")
    assert b"\n" not in stripped and b"\r" not in stripped, (
        f"Expected CRLF-only bytes (no bare LF/CR) in {label}"
    )
    assert raw.endswith(b"\r\n") and not raw.endswith(b"\r\n\r\n"), (
        f"Expected single trailing CRLF in {label}"
    )
    return raw


def _assert_lf_only_single_eof(path: Path) -> bytes:
    raw = path.read_bytes()
    label = path.relative_to(REPO_ROOT)
    assert b"\r" not in raw, f"Expected LF-only bytes (no CR) in {label}"
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n"), (
        f"Expected single trailing LF in {label}"
    )
    return raw


def _find_forbidden_tokens(text: str) -> list[str]:
    checks = [
        (r"\bR[1-9]\d*\b", 0),
        (r"\bPriority\s+\d+\b", re.IGNORECASE),
        (r"\bTier\s+[1-4]\b", re.IGNORECASE),
        (r"\bLevel\s+[1-3]\b", re.IGNORECASE),
        (r"\bReview\s+Loop\b", re.IGNORECASE),
        (
            r"\b(?:superpowers|karpathy-guidelines|decision-autonomy-and-batching|"
            r"core-collaboration-charter|task-workflow-and-construction)\b",
            re.IGNORECASE,
        ),
        (
            r"\b(?:ask_question|invoke_subagent|read_file|run_command|"
            r"antigravity|opencode|claude|gemini|codex)\b",
            re.IGNORECASE,
        ),
        (r"https?://|docs/superpowers", re.IGNORECASE),
    ]
    return [pat for pat, flags in checks if re.search(pat, text, flags=flags)]


def test_rule_exists_lf_only_and_byte_identical_across_three_stores() -> None:
    paths = [RUNTIME_RULE, LIBRARY_RULE, ACADEMY_RULE]
    for path in paths:
        assert path.is_file(), f"Missing rule file: {path.relative_to(REPO_ROOT)}"
        _assert_lf_only_single_eof(path)

    digests = {_sha256(p) for p in paths}
    assert len(digests) == 1, f"Expected identical SHA-256 across 3 stores, got: {digests}"


def test_rule_frontmatter_size_and_required_invariants() -> None:
    text = RUNTIME_RULE.read_text(encoding="utf-8")
    lines = text.splitlines()
    assert 45 <= len(lines) <= 95, f"Expected 45..95 lines, got {len(lines)}"
    assert "trigger: always_on" in text
    low = text.lower()
    for phrase in [
        "note minor issues for later",
        "minor findings never enter the loop",
        "rulings, not stalls",
        "no second fix wave",
        "critical",
        "important",
        "objective_minor",
        "needs_decision",
        "blocked_external",
        "out_of_scope_suggestion",
        "deferred minor",
        "follow-up minor",
        "accept with minor caveats",
        "trivial",
        "standard",
        "material",
        "must not be the authoring subagent",
        "inline self-review (no independent reviewer available)",
        "round 1",
        "round 2",
        "round 3",
        "approved write scope",
        "direct dependent",
        "output quality",
        "unbounded",
        "3-round cap",
        "unblocked",
        "directly blocks",
        "2 consecutive",
        "after round 2",
        "root cause",
        "loop receipt",
        "bucket 1 open:",
        "fixed:",
        "escalated (bucket 2):",
        "non-blocking logged:",
        "never replaces observed",
        "quiet study",
        "throwaway",
        "1-spot typo",
    ]:
        assert phrase in low, f"Missing required phrase in {RULE_NAME}: {phrase!r}"


def test_rule_neutrality_and_forbidden_token_guard_self_checks() -> None:
    text = RUNTIME_RULE.read_text(encoding="utf-8")
    assert _find_forbidden_tokens(text) == []

    # Guard self-checks prevent silent regex blind spots
    assert _find_forbidden_tokens("Use R1 then R2") != []
    assert _find_forbidden_tokens("Priority 3 rule") != []
    assert _find_forbidden_tokens("Tier 2 authority") != []
    assert _find_forbidden_tokens("Level 3 pause") != []
    assert _find_forbidden_tokens("Run Review Loop") != []
    assert _find_forbidden_tokens("Round 1 then Round 2") == []


def test_rule_internal_section_refs_valid() -> None:
    text = RUNTIME_RULE.read_text(encoding="utf-8")
    headings = {int(n) for n in re.findall(r"^##\s+(\d+)\.", text, flags=re.MULTILINE)}
    assert headings, "No numbered H2 headings found"
    for m in re.finditer(r"\bSections?\s+(\d+)(?:\s*[–-]\s*(\d+))?", text):
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) else start
        for num in range(start, end + 1):
            assert num in headings, f"Dangling ref {m.group(0)!r}; valid={sorted(headings)}"


def test_wiring_charters_index_readme_and_line_endings() -> None:
    oc_raw = _assert_crlf_only_single_eof(OPENCODE_CONFIG)
    instructions = json.loads(strip_jsonc_comments(oc_raw.decode("utf-8")))["instructions"]
    assert f".agents/rules/{RULE_NAME}" in instructions
    assert len(instructions) == 8

    rt_charter = RUNTIME_CHARTER.read_text(encoding="utf-8")
    assert "explicit 8-rule precedence" in rt_charter
    assert "8 runtime rules" in rt_charter
    assert re.search(
        r"^\|[ \t]*3[ \t]*\|[^|\n]*review-fix-convergence\.rule\.md[^|\n]*\|[^|\n]*convergence[^|\n]*\|$",
        rt_charter,
        flags=re.MULTILINE | re.IGNORECASE,
    ), "Missing runtime charter Priority 3 row citing rule and convergence in Rationale"

    lib_charter = LIBRARY_CHARTER.read_text(encoding="utf-8")
    assert "review-fix-convergence" not in lib_charter
    assert re.search(
        r"^\|[ \t]*3[ \t]*\|[^|\n]*review-convergence rules[^|\n]*\|[^|\n]*convergence[^|\n]*\|$",
        lib_charter,
        flags=re.MULTILINE | re.IGNORECASE,
    ), "Missing library charter Priority 3 row citing review-convergence rules and convergence in Rationale"

    idx_txt = _assert_lf_only_single_eof(RULES_INDEX).decode("utf-8")
    assert "version: 1.13.0" in idx_txt
    assert re.search(r"\|\s*\[`active/`\]\(active/\)\s*\|[^|]*\|[^|]*\|\s*9\s*\|", idx_txt)
    assert re.search(
        r"^\|[ \t]*\[`review-fix-convergence`\]\(active/review-fix-convergence\.rule\.md\)[ \t]*\|[ \t]*Always[ \t]*\|[ \t]*3[ \t]*\|",
        idx_txt,
        flags=re.MULTILINE,
    ), "Missing or drifted INDEX.md row for review-fix-convergence"

    rd_txt = _assert_crlf_only_single_eof(ACADEMY_README).decode("utf-8")
    assert RULE_NAME in rd_txt
    assert "5 rule files" in rd_txt


def test_test_file_lf_only_and_single_trailing_newline() -> None:
    _assert_lf_only_single_eof(Path(__file__))
