"""Static contract and parity checks for decision-autonomy-and-batching.rule.md."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from scripts.tests.test_instruction_library_governance import (
    WAIVER_RE,
    strip_jsonc_comments,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RULE_NAME = "decision-autonomy-and-batching.rule.md"

RUNTIME_RULE = REPO_ROOT / ".agents" / "rules" / RULE_NAME
ACADEMY_RULE = REPO_ROOT / "workspaces" / "active" / "academy" / ".agents" / "rules" / RULE_NAME
LIBRARY_RULE = REPO_ROOT / "instructions" / "rules" / "active" / RULE_NAME

RUNTIME_CHARTER = REPO_ROOT / ".agents" / "rules" / "core-collaboration-charter.rule.md"
ACADEMY_CHARTER = REPO_ROOT / "workspaces" / "active" / "academy" / ".agents" / "rules" / "core-collaboration-charter.rule.md"
LIBRARY_CHARTER = REPO_ROOT / "instructions" / "rules" / "active" / "core-collaboration-charter.rule.md"

RUNTIME_CHAT = REPO_ROOT / ".agents" / "rules" / "chat-issue-presentation.rule.md"
ACADEMY_CHAT = REPO_ROOT / "workspaces" / "active" / "academy" / ".agents" / "rules" / "chat-issue-presentation.rule.md"
LIBRARY_CHAT = REPO_ROOT / "instructions" / "rules" / "active" / "chat-issue-presentation.rule.md"

ACADEMY_README = REPO_ROOT / "workspaces" / "active" / "academy" / "README.md"
OPENCODE_CONFIG = REPO_ROOT / "opencode.jsonc"
RULES_INDEX = REPO_ROOT / "instructions" / "rules" / "INDEX.md"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _waiver_section_text(text: str) -> str:
    m = re.search(
        r"^##\s+\d+\.\s+Autonomous Read-Only External-Output Waiver.*?(?=^##\s+\d+\.|\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    assert m is not None, "Missing Autonomous Read-Only External-Output Waiver section"
    return m.group(0)


def test_new_rule_exists_and_byte_identical_across_all_three_stores() -> None:
    paths = [RUNTIME_RULE, ACADEMY_RULE, LIBRARY_RULE]
    for path in paths:
        assert path.is_file(), f"Missing rule file: {path.relative_to(REPO_ROOT)}"
        raw = path.read_bytes()
        assert b"\r\n" not in raw, f"Expected LF-only bytes in {path.relative_to(REPO_ROOT)}"

    digests = {_sha256(p) for p in paths}
    assert len(digests) == 1, f"Expected identical SHA-256 across 3 stores, got: {digests}"


def test_new_rule_required_invariants_and_frontmatter() -> None:
    text = RUNTIME_RULE.read_text(encoding="utf-8")
    lines = text.splitlines()
    assert 45 <= len(lines) <= 95, f"Expected 45..95 lines, got {len(lines)}"
    assert "trigger: always_on" in text
    lower = text.lower()
    for phrase in [
        "level 1",
        "level 2",
        "level 3",
        "no silent consent",
        "overrides",
        "interactive structured-question tool",
        "·",
        "scope & coordinates -> contract & impact -> confirmation checkpoint -> surgical execution & verification",
        "3 or more",
    ]:
        assert phrase in lower, f"Missing required phrase in {RULE_NAME}: {phrase!r}"

    # Explicit no read-only audit waiver statement
    assert re.search(
        r"no\s+read-only\s+audit\s+waiver",
        lower,
    ) and re.search(
        r"read-only\s+audit.*still\s+pause\s+and\s+ask",
        lower,
    ), "Missing explicit no-read-only-audit-waiver statement"
    # Peer-level coexistence phrasing (does not overstate "subordinate only to")
    assert "subordinate only to" not in lower, (
        "Precedence wording overstates superiority over peer Priority 3 invariants"
    )
    assert re.search(r"peer\s+.*invariants.*same\s+precedence\s+level", lower), (
        "Missing peer-invariants coexistence wording"
    )
    # Explicit user override clause for bundling independent issues
    assert re.search(r"explicit(?:ly)?\s+(?:user\s+)?(?:override|request)", lower), (
        "Missing explicit user override clause for bundling"
    )


def _find_forbidden_tokens(text: str) -> list[str]:
    masked = re.sub(
        r"(?<![a-z-])structured-question\s+tool\b",
        "STRUCTURED_PROMPT_UI",
        text,
        flags=re.IGNORECASE,
    )
    checks = [
        (r"\bask_question\b", re.IGNORECASE),
        (r"\bquestion[\s_-]*tool\b", re.IGNORECASE),
        (r"`question`", re.IGNORECASE),
        (r"\bread_file\b", 0),
        (r"\brun_command\b", 0),
        (r"\bTier\s+[1-4]\b", 0),
        (r"\bR[1-9]\d*\b", 0),
        (WAIVER_RE.pattern, re.IGNORECASE),
    ]
    return [pat for pat, flags in checks if re.search(pat, masked, flags=flags)]


def test_new_rule_harness_neutral_and_no_forbidden_tokens() -> None:
    text = RUNTIME_RULE.read_text(encoding="utf-8")
    assert _find_forbidden_tokens(text) == []

    # Guard self-checks: catch case, hyphenation, non-structured prefix, and R10+
    assert _find_forbidden_tokens("Use Question tool") != []
    assert _find_forbidden_tokens("Use question-tool") != []
    assert _find_forbidden_tokens("Use non-structured-question tool") != []
    assert _find_forbidden_tokens("Follow R10") != []
    assert _find_forbidden_tokens("Use the interactive structured-question tool") == []


def test_deoverlapped_peers_drop_duplicates_and_update_waiver() -> None:
    for path in [RUNTIME_CHARTER, ACADEMY_CHARTER, LIBRARY_CHARTER]:
        txt = path.read_text(encoding="utf-8")
        assert "Three-Question Decision Gate" not in txt, (
            f"Duplicate Three-Question Decision Gate remains in {path.relative_to(REPO_ROOT)}"
        )

    for path in [RUNTIME_CHAT, LIBRARY_CHAT]:
        txt = path.read_text(encoding="utf-8")
        assert "One Topic Per Decision Prompt" not in txt, (
            f"Duplicate One Topic Per Decision Prompt remains in {path.relative_to(REPO_ROOT)}"
        )

    academy_chat = ACADEMY_CHAT.read_text(encoding="utf-8")
    assert "Raise at most 1 unrelated question" not in academy_chat

    runtime_charter = RUNTIME_CHARTER.read_text(encoding="utf-8")
    assert "6 runtime rules" in runtime_charter
    assert "3-question decision gate" not in runtime_charter.lower()
    assert "5-rule" not in runtime_charter.lower()
    assert "5 runtime rules" not in runtime_charter.lower()
    assert re.search(r"\|\s*3\s*\|[^\n]*decision-autonomy-and-batching\.rule\.md", runtime_charter)
    rt_waiver = _waiver_section_text(runtime_charter)
    assert "Section 2 decision gate" not in rt_waiver
    assert "R1 checkpoints" not in rt_waiver
    assert "decision-autonomy-and-batching.rule.md" in rt_waiver
    assert re.search(r"does\s+\*\*?not\*\*?\s+waive", rt_waiver, flags=re.IGNORECASE)
    assert re.search(r"non-spec|never\s+unconfirmed\s+spec", rt_waiver, flags=re.IGNORECASE)

    lib_charter = LIBRARY_CHARTER.read_text(encoding="utf-8")
    assert "3-question decision gate" not in lib_charter.lower()
    lib_waiver = _waiver_section_text(lib_charter)
    assert "Section 2 decision gate" not in lib_waiver
    assert "R1 checkpoints" not in lib_waiver
    assert "decision-autonomy-and-batching" not in lib_charter
    assert re.search(r"does\s+\*\*?not\*\*?\s+waive.*level\s+3", lib_waiver, flags=re.IGNORECASE | re.DOTALL)
    assert re.search(r"non-spec|never\s+unconfirmed\s+spec", lib_waiver, flags=re.IGNORECASE)


    for path, content in [("runtime", runtime_charter), ("library", lib_charter)]:
        p1_row = re.search(r"^\|\s*1\s*\|[^\n]+", content, flags=re.MULTILINE)
        assert p1_row is not None, f"Missing Priority 1 row in {path} charter"
        row_low = p1_row.group(0).lower()
        for guard in ["level 3 pauses", "adaptive/incremental spec/plan gates", "single-topic prompts"]:
            assert guard in row_low, f"Priority 1 row in {path} charter omits {guard!r}"


def test_core_charter_internal_section_refs_valid() -> None:
    for path in [RUNTIME_CHARTER, LIBRARY_CHARTER, RUNTIME_RULE]:
        text = path.read_text(encoding="utf-8")
        headings = {int(n) for n in re.findall(r"^##\s+(\d+)\.", text, flags=re.MULTILINE)}
        assert headings, f"No numbered H2 headings found in {path.relative_to(REPO_ROOT)}"
        for m in re.finditer(r"\bSections?\s+(\d+)(?:\s*[–-]\s*(\d+))?", text):
            start = int(m.group(1))
            end = int(m.group(2)) if m.group(2) else start
            for num in range(start, end + 1):
                assert num in headings, (
                    f"Dangling section reference '{m.group(0)}' in {path.relative_to(REPO_ROOT)}; valid={sorted(headings)}"
                )


def test_academy_domain_rules_preserved_and_readme_updated() -> None:
    ac_charter = ACADEMY_CHARTER.read_text(encoding="utf-8")
    for token in [
        "Zero Mental Math",
        "Type A/B/C",
        "read-only",
        "First-Write Path Confirmation",
        "Destructive Action Gate",
    ]:
        assert token in ac_charter, f"Missing preserved academy invariant {token!r}"

    ac_chat = ACADEMY_CHAT.read_text(encoding="utf-8")
    assert "Quiet Study Chat" in ac_chat
    assert "signals confusion" in ac_chat

    readme = ACADEMY_README.read_text(encoding="utf-8")
    assert RULE_NAME in readme
    assert "4 rule files" in readme


def test_opencode_and_index_declare_new_rule() -> None:
    data = json.loads(strip_jsonc_comments(OPENCODE_CONFIG.read_text(encoding="utf-8")))
    instructions = data["instructions"]
    assert f".agents/rules/{RULE_NAME}" in instructions
    assert len(instructions) == 6

    index_txt = RULES_INDEX.read_text(encoding="utf-8")
    assert "version: 1.12.0" in index_txt
    assert "decision-autonomy-and-batching" in index_txt
    assert "output-as-truth" in index_txt.lower()
    assert "demo/spike" in index_txt.lower()
    assert "4-condition" in index_txt.lower()
    assert "closed execution plans" in index_txt.lower()
    assert re.search(r"\|\s*\[`active/`\]\(active/\)\s*\|[^|]*\|[^|]*\|\s*8\s*\|", index_txt)


def test_output_first_adaptive_gate_in_decision_autonomy_rule() -> None:
    text = RUNTIME_RULE.read_text(encoding="utf-8")
    low = text.lower()
    # D5: 4-condition trigger, scoped override (3 cases), verification preserved, skip notice + Level 1 silent
    for phrase in [
        "3 or more level 3 decisions",
        "multi-session",
        "hard-to-reverse",
        "document itself is the deliverable",
        "before target edits",
        "on target write or implementation tasks",
        "native",
        "subagent",
        "completely silent",
        "doc-before-build",
        "in-repo committed",
        "user-yes-first",
        "level 3 confirmation gates",
        "this **never overrides**",
        "adaptive/incremental spec or plan gates",
        "test-first",
        "post-edit verification",
    ]:
        assert phrase in low, f"Missing D5 phrase in {RULE_NAME}: {phrase!r}"
    # D2, D3, D4, D7: isolated demo/spike lane, unconditional no-mutation, honesty guard, outside-repo storage, no back-sync, no auto-delete
    for phrase in [
        "isolated demo / spike",
        "minimal slice",
        "never mutate target files or external state in any demo or spike",
        "dry-run",
        "non-final",
        "long-horizon",
        "outside the repository",
        "scratch",
        "do not back-sync closed or diverged execution specs",
        "in flight",
        "never auto-delete",
        "confirmed domain rules",
    ]:
        assert phrase in low, f"Missing D2/D3/D4/D7 phrase in {RULE_NAME}: {phrase!r}"
    # No hardcoded repo spec paths leaked into standalone rule
    assert "docs/superpowers" not in low


def test_charter_output_as_truth_and_spike_carve_outs() -> None:
    for label, path in [("runtime", RUNTIME_CHARTER), ("library", LIBRARY_CHARTER)]:
        raw = path.read_bytes()
        assert b"\r\n" not in raw, f"Expected LF-only in {label} charter"
        low = raw.decode("utf-8").lower()
        assert "isolated" in low and "spike" in low, f"Missing spike carve-out in {label} charter"
        assert "throwaway" in low and "conjecture" in low, f"Missing R6 spike separation in {label} charter"
        assert "output-as-truth" in low, f"Missing Output-as-Truth R7 heading in {label} charter"
        assert "single source of truth for current implementation state" in low, f"Missing narrowed R7 SSoT phrasing in {label} charter"
        assert "adaptive/incremental spec/plan gates" in low, f"Missing adaptive/incremental waiver phrasing in {label} charter"
        assert "disposable scaffolding" in low, f"Missing disposable scaffolding clause in {label} charter"
        assert "in flight" in low, f"Missing in-flight multi-session note in {label} charter"
        assert "confirmed domain rules" in low, f"Missing confirmed-rule protection in {label} charter"
        assert "bidirectional lifecycle synchronization" not in low
        assert "docs/superpowers" not in low

    lib_low = LIBRARY_CHARTER.read_text(encoding="utf-8").lower()
    assert "decision-autonomy-and-batching" not in lib_low
    assert "knowledge-grounding-and-citation" not in lib_low


def test_knowledge_grounding_drift_protocol_carve_out() -> None:
    for path in [
        REPO_ROOT / ".agents" / "rules" / "knowledge-grounding-and-citation.rule.md",
        REPO_ROOT / "instructions" / "rules" / "active" / "knowledge-grounding-and-citation.rule.md",
    ]:
        raw = path.read_bytes()
        assert b"\r\n" not in raw, f"Expected LF-only in {path.relative_to(REPO_ROOT)}"
        low = raw.decode("utf-8").lower()
        assert "disposable execution" in low, f"Missing D7 carve-out in {path.relative_to(REPO_ROOT)}"
        assert "in flight" in low or "active multi-session" in low
        assert "deliverable specs" in low or "deliverable spec" in low
        assert "docs/superpowers" not in low

    lib_txt = (REPO_ROOT / "instructions" / "rules" / "active" / "knowledge-grounding-and-citation.rule.md").read_text(encoding="utf-8")
    assert "core-collaboration-charter" not in lib_txt
    assert "R7" not in lib_txt


def test_library_task_workflow_adaptive_gate_and_clean_engineering_carve_out() -> None:
    tw_path = REPO_ROOT / "instructions" / "rules" / "active" / "task-workflow-and-construction.rule.md"
    tw_raw = tw_path.read_bytes()
    assert b"\r\n" not in tw_raw
    tw_low = tw_raw.decode("utf-8").lower()
    assert "exceeds 3 independent decision groups" not in tw_low
    for phrase in [
        "3 or more unresolved confirmation-gated decisions",
        "still confirming any 1–2 unresolved confirmation-gated decisions before target edits",
        "multi-session",
        "hard-to-reverse",
        "document itself is the deliverable",
        "outside the repository",
        "native",
        "subagent",
        "keeping read-only, check, and typo fixes silent",
        "minimal-slice",
        "dry-run",
        "non-final",
        "long-horizon",
        "unclear 0/4-condition creations",
        "output-as-truth",
        "excluding closed historical or disposable execution plans",
        "step b scaffold or demo/spike (when created)",
        "closed or diverged",
        "in flight",
        "confirmed domain rules",
    ]:
        assert phrase in tw_low, f"Missing phrase in task-workflow-and-construction.rule.md: {phrase!r}"
    assert "whenever creating a new document, major section (h2/h3), or code module from zero" not in tw_low
    assert "docs/superpowers" not in tw_low

    ce_path = REPO_ROOT / "instructions" / "rules" / "active" / "clean-engineering-and-testing.rule.md"
    ce_raw = ce_path.read_bytes()
    assert b"\r\n" not in ce_raw
    ce_low = ce_raw.decode("utf-8").lower()
    assert "disposable execution" in ce_low
    assert "deliverable specs" in ce_low or "deliverable spec" in ce_low
    assert "in flight" in ce_low or "active multi-session" in ce_low
    assert "docs/superpowers" not in ce_low


def test_academy_charter_scratch_preview_note_and_crlf_preserved() -> None:
    raw = ACADEMY_CHARTER.read_bytes()
    assert b"\r\n" in raw, "Expected existing CRLF line endings preserved in academy charter"
    low = raw.decode("utf-8").lower()
    assert "throwaway previews" in low
    assert "scratch" in low
    assert "do not require first-write path confirmation" in low


def test_decision_autonomy_test_file_single_trailing_newline() -> None:
    raw = Path(__file__).read_bytes()
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n"), "Expected single trailing newline at EOF"
