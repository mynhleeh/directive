"""Contract, isolation, EOL, gitignore, and parity tests for owned workflow skills."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import pytest

from skills.scripts.generate_skill_index import parse_domain, parse_frontmatter

REPO_ROOT = Path(__file__).resolve().parents[4]
SKILLS_OWNED = REPO_ROOT / "skills" / "owned"
INDEX_PATH = REPO_ROOT / "skills" / "INDEX.md"
GITIGNORE_PATH = REPO_ROOT / ".gitignore"

CHECKPOINT_REVIEW_FILES = [
    "SKILL.md",
    "references/decision-checklist.md",
    "references/step-checklist.md",
    "references/brainstorm-checklist.md",
    "references/spec-plan-checklist.md",
    "references/docs-rules-checklist.md",
    "references/code-checklist.md",
    "references/round-1-reviewer-prompt.md",
    "references/re-review-prompt.md",
]

REL_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)]*)?\)")
FENCED_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _assert_lf_only(path: Path) -> bytes:
    raw = path.read_bytes()
    assert b"\r" not in raw, f"Expected LF-only line endings (no CR/CRLF) in {path}"
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n"), (
        f"Expected single trailing LF newline in {path}"
    )
    return raw


def _collect_rel_files(root: Path) -> set[str]:
    return {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file()
    }


def _parse_version(text: str) -> str | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() in ("---", "..."):
            break
        m = re.match(r"^version:\s*(.*)$", line)
        if m:
            return m.group(1).strip().strip("'\"")
    return None


def _assert_library_frontmatter(
    skill_md: Path, expected_name: str, expected_version: str = "1.0.0"
) -> str:
    text = _assert_lf_only(skill_md).decode("utf-8")
    name, desc = parse_frontmatter(text)
    assert name == expected_name
    assert parse_domain(text) == "workflow"
    assert _parse_version(text) == expected_version
    desc = desc or ""
    assert desc.startswith("Use when"), f"{expected_name} description must start with 'Use when'"
    assert len(desc) <= 1024, f"{expected_name} description exceeds 1024 chars ({len(desc)})"
    return text


def test_checkpoint_review_structure_and_frontmatter() -> None:
    root = SKILLS_OWNED / "checkpoint-review"
    assert root.is_dir(), "Missing skills/owned/checkpoint-review/"
    assert _collect_rel_files(root) == set(CHECKPOINT_REVIEW_FILES)
    for rel in CHECKPOINT_REVIEW_FILES:
        _assert_lf_only(root / rel)
    _assert_library_frontmatter(root / "SKILL.md", "checkpoint-review")


def test_checkpoint_review_contracts_and_isolation() -> None:
    root = SKILLS_OWNED / "checkpoint-review"
    skill_text = (root / "SKILL.md").read_text(encoding="utf-8")
    for token in (
        "Trivial",
        "Standard",
        "Material",
        "critical",
        "important",
        "objective_minor",
        "needs_decision",
        "blocked_external",
        "out_of_scope_suggestion",
        "inline self-review (no independent reviewer available)",
        "Declined to judge",
    ):
        assert token in skill_text, f"checkpoint-review SKILL.md missing token: {token}"

    assert re.search(
        r"(never|forbid|prohibit|forbidden|disallowed).{0,80}deferred minor|deferred minor.{0,80}(never|forbid|prohibit|forbidden|disallowed)",
        skill_text,
        re.IGNORECASE | re.DOTALL,
    ), "checkpoint-review SKILL.md must explicitly forbid generic deferred minor closures"
    assert "note minor issues for later" not in skill_text.lower()

    for rel in CHECKPOINT_REVIEW_FILES:
        path = root / rel
        text = path.read_text(encoding="utf-8")
        lowered = text.lower()
        assert "review-fix-loop" not in lowered, f"Removed-skill leak 'review-fix-loop' in {rel}"
        assert "skill-router" not in lowered, f"Peer leak 'skill-router' in {rel}"
        unfenced = FENCED_BLOCK_RE.sub("", text)
        for target in REL_LINK_RE.findall(unfenced):
            if "://" in target or target.startswith("mailto:"):
                continue
            resolved = (path.parent / target).resolve()
            assert resolved.is_relative_to(root.resolve()), (
                f"Relative link '{target}' in {rel} escapes checkpoint-review/"
            )
            assert resolved.is_file(), f"Broken relative link '{target}' in {rel}"

    for required in (
        "Re-review verdict table",
        "Findings by Bucket",
        "Bucket 1",
        "Bucket 2",
        "Bucket 3",
        "Bucket 4",
        "Overall status",
        "Needs Fixes",
        "Needs Decision",
        "Blocked External",
        "Clean",
    ):
        assert required in skill_text, f"checkpoint-review SKILL.md missing structural label: {required}"

    r1_text = (root / "references" / "round-1-reviewer-prompt.md").read_text(encoding="utf-8")
    for ph in (
        "{CHECKPOINT_TYPE}",
        "{DEPTH}",
        "{REVIEWER_MODE}",
        "{SCOPE_AND_FILES}",
        "{REQUIREMENTS_OR_SPEC}",
        "{EVIDENCE_REF}",
        "{VERIFICATION_OUTPUT}",
        "{GLOBAL_CONSTRAINTS}",
        "Declined to judge",
    ):
        assert ph in r1_text, f"round-1-reviewer-prompt.md missing: {ph}"

    rr_text = (root / "references" / "re-review-prompt.md").read_text(encoding="utf-8")
    for ph in (
        "{CHECKPOINT_TYPE}",
        "{DEPTH}",
        "{REVIEWER_MODE}",
        "{ROUND_NUMBER}",
        "{OPEN_FINDINGS_VERBATIM}",
        "{REQUIREMENTS_OR_SPEC}",
        "{GLOBAL_CONSTRAINTS}",
        "{FIX_EVIDENCE_REF}",
        "{FIX_VERIFICATION_OUTPUT}",
        "ADDRESSED",
        "PARTIAL",
        "NOT_ADDRESSED",
        "Root-cause key",
    ):
        assert ph in rr_text, f"re-review-prompt.md missing: {ph}"
    assert not re.search(r"\bRound N\b", rr_text), (
        "re-review-prompt.md should use {ROUND_NUMBER} instead of literal Round N"
    )


def test_checkpoint_review_covers_decisions_steps_and_artifacts() -> None:
    root = SKILLS_OWNED / "checkpoint-review"
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    assert (root / "references" / "decision-checklist.md").is_file()
    assert (root / "references" / "step-checklist.md").is_file()
    for checkpoint in ("decision", "step", "artifact"):
        assert checkpoint in skill.lower()
    assert "no artifact" in skill.lower()
    assert "read-only" in skill.lower()
    decision = (root / "references" / "decision-checklist.md").read_text(encoding="utf-8").lower()
    assert "partial answer" in decision and "approval" in decision
    assert "dependent action" in skill.lower() and "partial" in skill.lower()
    assert not re.search(r"do not trigger[^\n]*on an uncompleted discussion", skill, re.IGNORECASE)
    for prompt_name in ("round-1-reviewer-prompt.md", "re-review-prompt.md"):
        prompt = (root / "references" / prompt_name).read_text(encoding="utf-8")
        assert "{CHECKPOINT_TYPE}" in prompt
        assert "{EVIDENCE_REF}" in prompt or "{FIX_EVIDENCE_REF}" in prompt


def test_migrated_review_skill_has_no_old_route_or_duplicate() -> None:
    for store in (SKILLS_OWNED, REPO_ROOT / ".agents" / "skills"):
        assert not (store / "artifact-review").exists()
    for path in (
        REPO_ROOT / "bundles" / "academy" / ".agents" / "agents" / "mentor" / "agent.md",
        REPO_ROOT / "bundles" / "academy" / "README.md",
        INDEX_PATH,
    ):
        assert "artifact-review" not in path.read_text(encoding="utf-8")


def test_review_fix_loop_and_opencode_skills_removed() -> None:
    for store in (SKILLS_OWNED, REPO_ROOT / ".agents" / "skills"):
        assert not (store / "review-fix-loop").exists(), (
            f"review-fix-loop should be removed from {store}"
        )
    assert not (REPO_ROOT / ".opencode" / "skills").exists(), (
        ".opencode/skills/ should stay retired under unified .agents/skills/"
    )


def test_skill_router_library_generalization_and_contracts() -> None:
    root = SKILLS_OWNED / "skill-router"
    assert root.is_dir(), "Missing skills/owned/skill-router/"
    assert _collect_rel_files(root) == {"SKILL.md"}, "skill-router must remain single-file"
    text = _assert_library_frontmatter(root / "SKILL.md", "skill-router", expected_version="1.1.0")
    lowered = text.lower()

    # Must describe routing contract, 0-3 selection, exception/on-demand bilingual announcement, and conflict suppression
    for token in (
        "0–3",
        "Route:",
        "Load:",
        "Skip:",
        "Tuyến:",
        "Nạp:",
        "Bỏ qua:",
        "Do not use for",
        "Use when",
        "sub-phase",
        "verbose",
    ):
        assert token in text, f"skill-router SKILL.md missing required token: {token}"

    assert "only on gaps, conflicts, or explicit request" in lowered
    assert "do not emit a routine routing header" in lowered

    for concept in ("dynamic", "catalog", "suppress", "conflict", "exclusion"):
        assert concept in lowered, f"skill-router SKILL.md missing contract concept: {concept}"

    # Must NOT hardcode workspace-specific skills, rules, paths, plugins, or fixed Directive routes
    for forbidden_path in (
        "skills/owned/",
        "instructions/skills/owned/",
        ".agents/rules/",
        ".opencode/skills/",
        "docs/superpowers/",
    ):
        assert forbidden_path not in lowered, (
            f"Hardcoded path '{forbidden_path}' leaked into library skill-router"
        )

    for forbidden in (
        "checkpoint-review",
        "review-fix-loop",
        "superpowers",
        "opencode",
        "antigravity",
        "directive",
        "karpathy-guidelines",
        "systematic-debugging",
        "test-driven-development",
        "verification-before-completion",
        "brainstorming",
        "executing-plans",
        "mastery-loop",
        "guided-coaching",
        "exam-prep",
        "tech-mentor",
        "commit-slicer",
        "deep-system-optimizer",
        "technical-doc-author",
        "agent-workspaces",
        "directive-research",
        "review-fix-convergence",
        "decision-autonomy-and-batching",
        "spec-plan-review-surface",
        "core-collaboration-charter",
        "instruction-library-governance",
    ):
        assert not re.search(rf"(?<![a-z0-9-]){re.escape(forbidden)}(?![a-z0-9-])", lowered), (
            f"Hardcoded workspace/peer/vendor reference '{forbidden}' leaked into library skill-router"
        )


def _assert_uniform_line_endings(raw: bytes) -> None:
    assert b"\r" not in raw.replace(b"\r\n", b""), "Bare CR in .gitignore"
    assert not (b"\r\n" in raw and b"\n" in raw.replace(b"\r\n", b"")), (
        "Mixed LF and CRLF in .gitignore"
    )


@pytest.mark.parametrize("raw", [b"first\nsecond\n", b"first\r\nsecond\r\n"])
def test_gitignore_accepts_uniform_line_endings(raw: bytes) -> None:
    _assert_uniform_line_endings(raw)


@pytest.mark.parametrize("raw", [b"first\r\nsecond\n", b"first\rsecond\n"])
def test_gitignore_rejects_mixed_or_bare_cr(raw: bytes) -> None:
    with pytest.raises(AssertionError):
        _assert_uniform_line_endings(raw)


def test_absent_runtime_skill_copy_skips_parity(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setitem(globals(), "REPO_ROOT", tmp_path)
    with pytest.raises(pytest.skip.Exception, match="runtime skill copy"):
        test_library_runtime_copies_exact_parity("skill-router")


def test_present_non_directory_runtime_skill_copy_fails_parity(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    runtime = tmp_path / ".agents" / "skills" / "skill-router"
    runtime.parent.mkdir(parents=True)
    runtime.write_text("not a skill directory", encoding="utf-8")
    monkeypatch.setitem(globals(), "REPO_ROOT", tmp_path)
    monkeypatch.setattr(pytest, "skip", lambda message: pytest.fail(f"Unexpected parity skip: {message}"))
    with pytest.raises(AssertionError, match="Unified runtime skill missing"):
        test_library_runtime_copies_exact_parity("skill-router")


def test_gitignore_has_uniform_line_endings_and_keeps_skill_router_ignored() -> None:
    raw = GITIGNORE_PATH.read_bytes()
    _assert_uniform_line_endings(raw)
    lines = raw.decode("utf-8").splitlines()
    assert ".agents/skills/*" in lines
    assert "!.agents/skills/directive-research/" in lines
    assert "!.agents/skills/directive-testing/" in lines
    assert ".opencode/skills/*" not in lines
    unignore_re = re.compile(r"^!\.agents/skills/skill-router(?:/|$)")
    offenders = [line for line in lines if unignore_re.match(line)]
    assert offenders == [], (
        f"Library skill-router copies should stay gitignored, found: {offenders}"
    )


def test_directive_testing_suite_is_registered_and_runtime_rule_points_to_moved_tests() -> None:
    pytest_config = (REPO_ROOT / "pytest.ini").read_text(encoding="utf-8")
    governance_rule = (
        REPO_ROOT / ".agents" / "rules" / "instruction-library-governance.rule.md"
    ).read_text(encoding="utf-8")
    assert ".agents/skills/directive-testing/tests" in pytest_config
    assert ".agents/skills/directive-testing/tests/test_instruction_library_governance.py" in governance_rule
    assert "scripts/tests/test_instruction_library_governance.py" not in governance_rule


def test_directive_testing_runtime_route_and_agent_mirrors_are_present() -> None:
    runtime_skill = REPO_ROOT / ".agents" / "skills" / "directive-testing" / "SKILL.md"
    governance_rule = (
        REPO_ROOT / ".agents" / "rules" / "instruction-library-governance.rule.md"
    ).read_text(encoding="utf-8")
    antigravity_agent = (
        REPO_ROOT / ".agents" / "agents" / "directive-architect" / "agent.md"
    ).read_text(encoding="utf-8")
    opencode_agent = (
        REPO_ROOT / ".opencode" / "agents" / "directive-architect.md"
    ).read_text(encoding="utf-8")

    assert runtime_skill.is_file()
    assert "approved case" in runtime_skill.read_text(encoding="utf-8").lower()
    assert "directive-testing" in governance_rule
    assert "directive-testing" in antigravity_agent
    assert "directive-testing" in opencode_agent
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".directive-testing/" in gitignore

@pytest.mark.parametrize("slug", ["checkpoint-review", "skill-router"])
def test_library_runtime_copies_exact_parity(slug: str) -> None:
    src_root = SKILLS_OWNED / slug
    dst_root = REPO_ROOT / ".agents" / "skills" / slug
    assert src_root.is_dir(), f"Canonical library skill missing: {src_root}"
    if not dst_root.exists() and not dst_root.is_symlink():
        pytest.skip(f"runtime skill copy not installed: {dst_root}")
    assert dst_root.is_dir(), f"Unified runtime skill missing: {dst_root}"
    src_files = _collect_rel_files(src_root)
    dst_files = _collect_rel_files(dst_root)
    assert dst_files == src_files, (
        f"File-set mismatch in .agents/skills/{slug}: missing={src_files - dst_files}, extra={dst_files - src_files}"
    )
    for rel in sorted(src_files):
        assert _sha256(dst_root / rel) == _sha256(src_root / rel), (
            f"SHA-256 mismatch for .agents/skills/{slug}/{rel}"
        )


def test_coaching_excludes_formal_project_reviews_but_keeps_submitted_attempts() -> None:
    text = (
        REPO_ROOT / "bundles" / "academy" / ".agents" / "skills" / "guided-coaching" / "SKILL.md"
    ).read_text(encoding="utf-8")
    scope = text.split("## 1. Scope & Activation", 1)[1].split("## 2. Host-Adaptive Contract", 1)[0]
    routes = text.split("## 3. Branch Routing", 1)[1].split("## 4. Zero Mental Math", 1)[0]
    assert "submitted" in scope.lower() and "exercise" in routes.lower()
    assert "formal project" in scope.lower() and "do not activate" in scope.lower()
    assert "learner-submitted" in routes.lower() and "formal project audits are outside this skill" in routes.lower()


def test_document_author_preserves_confirmed_ids_and_file_delivery() -> None:
    root = SKILLS_OWNED / "technical-doc-author"
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    matrix = (root / "references" / "document-types-matrix.md").read_text(encoding="utf-8")
    gates = (root / "references" / "writing-standards-and-gates.md").read_text(encoding="utf-8")
    for text in (skill, matrix, gates):
        assert "confirmed" in text.lower() and "existing" in text.lower()
        assert "UC01" in text and "FR01" in text
    output = skill.split("## 4. Output Contract", 1)[1].split("## 5.", 1)[0]
    assert "chat" in output.lower() and "file" in output.lower()
    assert "fenc" in output.lower()


def test_academy_mentor_separates_project_review_from_study_coaching() -> None:
    text = (REPO_ROOT / "bundles" / "academy" / ".agents" / "agents" / "mentor" / "agent.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (Agent|Rules|Skills)\b", text, re.MULTILINE) == ["Agent", "Rules", "Skills"]
    routes = text.split("## Skills", 1)[1]
    review = re.search(r"(?m)^\| GUIDE & INSPECT — Type C formal review \|[^\n]+", routes)
    coaching = re.search(r"(?m)^\| GUIDE & INSPECT — Study coaching \|[^\n]+", routes)
    assert review is not None and "checkpoint-review" in review.group() and "guided-coaching" not in review.group()
    assert coaching is not None and "guided-coaching" in coaching.group()
    for mode in ("LEARN", "PRACTICE — Interactive", "PRACTICE — Static / Prep"):
        assert re.search(rf"(?m)^\| {re.escape(mode)} \|", routes)


def test_index_lists_checkpoint_review_and_skill_router_without_review_fix_loop() -> None:
    text = INDEX_PATH.read_text(encoding="utf-8")
    m = re.search(
        r"(?ms)^\| \*\*workflow\*\* \|  \|  \|\n(.*?)(?=^\| \*\*|\n#{2,3} |\Z)",
        text,
    )
    assert m is not None, "Missing '**workflow**' group in INDEX.md"
    workflow_section = m.group(1)
    for slug in ("checkpoint-review", "skill-router"):
        assert re.search(
            rf"^\|[^\n]*owned/{slug}/SKILL\.md[^\n]*\|",
            workflow_section,
            re.MULTILINE,
        ), f"Missing INDEX.md row for {slug} under **workflow**"
    assert "review-fix-loop" not in text, (
        "Stale review-fix-loop mention still present in INDEX.md"
    )
