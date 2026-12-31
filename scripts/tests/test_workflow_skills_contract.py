"""Contract, isolation, EOL, gitignore, and parity tests for active workflow skills."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import pytest

from scripts.generate_skill_index import parse_domain, parse_frontmatter

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILLS_ACTIVE = REPO_ROOT / "instructions" / "skills" / "active"
INDEX_PATH = REPO_ROOT / "instructions" / "skills" / "INDEX.md"
GITIGNORE_PATH = REPO_ROOT / ".gitignore"

ARTIFACT_REVIEW_FILES = [
    "SKILL.md",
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


def _assert_library_frontmatter(skill_md: Path, expected_name: str) -> str:
    text = _assert_lf_only(skill_md).decode("utf-8")
    name, desc = parse_frontmatter(text)
    assert name == expected_name
    assert parse_domain(text) == "workflow"
    assert _parse_version(text) == "1.0.0"
    desc = desc or ""
    assert desc.startswith("Use when"), f"{expected_name} description must start with 'Use when'"
    assert len(desc) <= 1024, f"{expected_name} description exceeds 1024 chars ({len(desc)})"
    return text


def test_artifact_review_structure_and_frontmatter() -> None:
    root = SKILLS_ACTIVE / "artifact-review"
    assert root.is_dir(), "Missing instructions/skills/active/artifact-review/"
    assert _collect_rel_files(root) == set(ARTIFACT_REVIEW_FILES)
    for rel in ARTIFACT_REVIEW_FILES:
        _assert_lf_only(root / rel)
    _assert_library_frontmatter(root / "SKILL.md", "artifact-review")


def test_artifact_review_contracts_and_isolation() -> None:
    root = SKILLS_ACTIVE / "artifact-review"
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
        assert token in skill_text, f"artifact-review SKILL.md missing token: {token}"

    assert re.search(
        r"(never|forbid|prohibit|forbidden|disallowed).{0,80}deferred minor|deferred minor.{0,80}(never|forbid|prohibit|forbidden|disallowed)",
        skill_text,
        re.IGNORECASE | re.DOTALL,
    ), "artifact-review SKILL.md must explicitly forbid generic deferred minor closures"
    assert "note minor issues for later" not in skill_text.lower()

    for rel in ARTIFACT_REVIEW_FILES:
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
                f"Relative link '{target}' in {rel} escapes artifact-review/"
            )
            assert resolved.is_file(), f"Broken relative link '{target}' in {rel}"

    assert "in their original bucket" in skill_text
    assert "retaining their original `Root-cause key`" in skill_text
    assert "Re-review verdict table` (Rounds 2+ only" in skill_text
    assert skill_text.index("Re-review verdict table") < skill_text.index("4. `Findings by Bucket`")
    assert "Finding ID | Root-cause key | Status | Evidence" in skill_text
    assert "ID | Severity/Label | Root-cause key | Location | Evidence | Expected fix or Options" in skill_text
    assert (
        "`Needs Fixes` (any open Bucket 1 item) > `Needs Decision` (any open Bucket 2 item) > "
        "`Blocked External` (only when a Bucket 3 item directly blocks an active Bucket 1 fix) > `Clean`"
        in skill_text
    )

    r1_text = (root / "references" / "round-1-reviewer-prompt.md").read_text(encoding="utf-8")
    for ph in (
        "{ARTIFACT_TYPE}",
        "{DEPTH}",
        "{REVIEWER_MODE}",
        "{SCOPE_AND_FILES}",
        "{REQUIREMENTS_OR_SPEC}",
        "{DIFF_OR_CONTENT_REF}",
        "{VERIFICATION_OUTPUT}",
        "{GLOBAL_CONSTRAINTS}",
        "Declined to judge",
        "precedence: Needs Fixes > Needs Decision > Blocked External [only when directly blocking an active Bucket 1 fix] > Clean",
    ):
        assert ph in r1_text, f"round-1-reviewer-prompt.md missing: {ph}"

    rr_text = (root / "references" / "re-review-prompt.md").read_text(encoding="utf-8")
    for ph in (
        "{ARTIFACT_TYPE}",
        "{DEPTH}",
        "{REVIEWER_MODE}",
        "{ROUND_NUMBER}",
        "{OPEN_FINDINGS_VERBATIM}",
        "{REQUIREMENTS_OR_SPEC}",
        "{GLOBAL_CONSTRAINTS}",
        "{FIX_DIFF_OR_UPDATED_SECTIONS}",
        "{FIX_VERIFICATION_OUTPUT}",
        "ADDRESSED",
        "PARTIAL",
        "NOT_ADDRESSED",
        "carried-over PARTIAL/NOT_ADDRESSED",
        "stays open in its original bucket",
        "staying in their original bucket",
        "keeping their original Root-cause key",
        "Finding ID | Root-cause key | Status (ADDRESSED / PARTIAL / NOT_ADDRESSED) | Evidence",
        "ID | Severity/Label | Root-cause key | Location | Evidence | Expected fix or Options",
        "precedence: Needs Fixes > Needs Decision > Blocked External [only when directly blocking an active Bucket 1 fix] > Clean",
    ):
        assert ph in rr_text, f"re-review-prompt.md missing: {ph}"
    assert rr_text.count("keeps its original Root-cause key") == 2
    assert rr_text.index("3. Re-review verdict table") < rr_text.index("4. Findings by Bucket")
    assert not re.search(r"\bRound N\b", rr_text), (
        "re-review-prompt.md should use {ROUND_NUMBER} instead of literal Round N"
    )


def test_review_fix_loop_removed_from_all_stores() -> None:
    for store in (
        SKILLS_ACTIVE,
        REPO_ROOT / ".agents" / "skills",
        REPO_ROOT / ".opencode" / "skills",
    ):
        assert not (store / "review-fix-loop").exists(), (
            f"review-fix-loop should be removed from {store}"
        )


def test_skill_router_library_generalization_and_contracts() -> None:
    root = SKILLS_ACTIVE / "skill-router"
    assert root.is_dir(), "Missing instructions/skills/active/skill-router/"
    assert _collect_rel_files(root) == {"SKILL.md"}, "skill-router must remain single-file"
    text = _assert_library_frontmatter(root / "SKILL.md", "skill-router")
    lowered = text.lower()

    # Must describe dynamic discovery, intent matching, 0-3 selection, conflict suppression, and announcement
    for token in (
        "0–3",
        "Route:",
        "Load:",
        "Skip:",
        "Tuyến:",
        "Do not use for",
        "Use when",
        "sub-phase",
    ):
        assert token in text, f"skill-router SKILL.md missing required token: {token}"

    for phrase in (
        "dynamic",
        "skills actually available",
        "catalog",
        "active workspace rules",
        "suppress",
        "conflict",
        "exclusion",
        "read each selected skill",
        "completely",
        "exceeds the default 3-skill cap",
        "clarifying question",
    ):
        assert phrase in lowered, f"skill-router SKILL.md missing workflow concept: {phrase}"

    for vi_token in ("Nạp:", "Bỏ qua:"):
        assert vi_token in text, f"skill-router SKILL.md missing Vietnamese label: {vi_token}"

    # Must NOT hardcode workspace-specific skills, rules, paths, plugins, or fixed Directive routes
    for forbidden_path in (
        "instructions/skills/active/",
        ".agents/rules/",
        ".opencode/skills/",
        "docs/superpowers/",
    ):
        assert forbidden_path not in lowered, (
            f"Hardcoded path '{forbidden_path}' leaked into library skill-router"
        )

    for forbidden in (
        "artifact-review",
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


def test_gitignore_preserves_crlf_and_keeps_skill_router_ignored() -> None:
    raw = GITIGNORE_PATH.read_bytes()
    assert b"\r\n" in raw, ".gitignore must preserve CRLF line endings"
    bare_lf = raw.count(b"\n") - raw.count(b"\r\n")
    bare_cr = raw.count(b"\r") - raw.count(b"\r\n")
    assert bare_lf == 0, f".gitignore contains {bare_lf} bare LF line endings"
    assert bare_cr == 0, f".gitignore contains {bare_cr} bare CR line endings"
    lines = raw.decode("utf-8").split("\r\n")
    assert ".agents/skills/*" in lines
    assert ".opencode/skills/*" in lines
    assert "!.opencode/skills/directive-research/" in lines
    assert "!.agents/skills/directive-research/" in lines
    unignore_re = re.compile(r"^!\.(agents|opencode)/skills/skill-router(?:/|$)")
    offenders = [line for line in lines if unignore_re.match(line)]
    assert offenders == [], (
        f"Library skill-router copies should stay gitignored, found: {offenders}"
    )


@pytest.mark.parametrize(
    ("slug", "store"),
    [
        ("artifact-review", ".agents/skills"),
        ("artifact-review", ".opencode/skills"),
        ("skill-router", ".agents/skills"),
        ("skill-router", ".opencode/skills"),
    ],
)
def test_library_runtime_copies_exact_parity_when_present(slug: str, store: str) -> None:
    src_root = SKILLS_ACTIVE / slug
    dst_root = REPO_ROOT / store / slug
    if not dst_root.exists():
        pytest.skip(f"Optional local runtime copy absent: {store}/{slug}")
    assert src_root.is_dir(), f"Canonical library skill missing: {src_root}"
    src_files = _collect_rel_files(src_root)
    dst_files = _collect_rel_files(dst_root)
    assert dst_files == src_files, (
        f"File-set mismatch in {store}/{slug}: missing={src_files - dst_files}, extra={dst_files - src_files}"
    )
    for rel in sorted(src_files):
        assert _sha256(dst_root / rel) == _sha256(src_root / rel), (
            f"SHA-256 mismatch for {store}/{slug}/{rel}"
        )


def test_index_lists_artifact_review_and_skill_router_without_review_fix_loop() -> None:
    text = INDEX_PATH.read_text(encoding="utf-8")
    m = re.search(r"(?ms)^### workflow\n(.*?)(?=^#{2,3} |\Z)", text)
    assert m is not None, "Missing '### workflow' section in INDEX.md"
    workflow_section = m.group(1)
    for slug in ("artifact-review", "skill-router"):
        assert re.search(
            rf"^\|[^\n]*active/{slug}/SKILL\.md[^\n]*\|",
            workflow_section,
            re.MULTILINE,
        ), f"Missing INDEX.md row for {slug} under ### workflow"
    assert "review-fix-loop" not in text, (
        "Stale review-fix-loop mention still present in INDEX.md"
    )
