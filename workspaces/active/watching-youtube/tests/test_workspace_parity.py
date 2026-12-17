from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from validate_digest import REQUIRED_HEADINGS
import validate_playlist
from video_common import split_frontmatter

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent

_DOMAIN_FIRST_FILES = (
    WORKSPACE_ROOT / ".agents" / "agents" / "youtube-analyst" / "agent.md",
    WORKSPACE_ROOT / ".opencode" / "agents" / "youtube-analyst.md",
    WORKSPACE_ROOT / ".agents" / "agents" / "digest-verifier" / "agent.md",
    WORKSPACE_ROOT / ".opencode" / "agents" / "digest-verifier.md",
    WORKSPACE_ROOT / ".agents" / "rules" / "grounded-digest-integrity.rule.md",
    WORKSPACE_ROOT / ".agents" / "rules" / "digest-markdown-format.rule.md",
    WORKSPACE_ROOT / ".agents" / "skills" / "youtube-watch" / "SKILL.md",
)

_FORBIDDEN_BODY_TOKEN_RE = re.compile(
    r"\b(?:"
    r"opencode\.cmd|antigravity|opencode|agy|vs\s+code|obsidian|"
    r"read_file|write_file|edit_file|run_command|ask_question|invoke_subagent|"
    r"define_subagent|manage_subagents|send_message|call_mcp_tool"
    r")\b",
    re.IGNORECASE,
)

_FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
_USER_PROFILE_PATH_RE = re.compile(r"(?i)(?:[A-Z]:\\|[A-Z]:/|/)Users[/\\][A-Za-z0-9._-]+")
_PATH_ACTIONS = frozenset({"read", "edit", "write", "delete"})


def _raw_body_after_frontmatter(text: str) -> str:
    normalized = text.replace("\r\n", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0] != "---":
        raise ValueError("Missing opening YAML frontmatter delimiter '---'")
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            return "\n".join(lines[idx + 1 :])
    raise ValueError("Missing closing YAML frontmatter delimiter '---'")


def _strip_jsonc(text: str) -> str:
    """Strip // line comments, /* */ block comments, and trailing commas outside strings."""
    out: list[str] = []
    idx = 0
    length = len(text)
    in_string = False
    escape = False
    in_line_comment = False
    in_block_comment = False

    while idx < length:
        ch = text[idx]
        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
                out.append(ch)
            idx += 1
            continue

        if in_block_comment:
            if ch == "*" and idx + 1 < length and text[idx + 1] == "/":
                in_block_comment = False
                idx += 2
            else:
                if ch == "\n":
                    out.append(ch)
                idx += 1
            continue

        if in_string:
            out.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            idx += 1
            continue

        if ch == '"':
            in_string = True
            out.append(ch)
            idx += 1
        elif ch == "/" and idx + 1 < length and text[idx + 1] == "/":
            in_line_comment = True
            idx += 2
        elif ch == "/" and idx + 1 < length and text[idx + 1] == "*":
            in_block_comment = True
            idx += 2
        else:
            out.append(ch)
            idx += 1

    # Remove trailing commas before } or ] outside strings.
    cleaned_no_comments = "".join(out)
    final: list[str] = []
    in_string = False
    escape = False
    n = len(cleaned_no_comments)
    for pos, ch in enumerate(cleaned_no_comments):
        if in_string:
            final.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
            final.append(ch)
            continue
        if ch == ",":
            look = pos + 1
            while look < n and cleaned_no_comments[look] in " \t\r\n":
                look += 1
            if look < n and cleaned_no_comments[look] in "}]":
                continue
        final.append(ch)

    return "".join(final)


def _extract_markdown_fence_h2_lists(text: str) -> list[list[str]]:
    """Extract H2 heading sequences from top-level markdown code fences."""
    lines = text.replace("\r\n", "\n").splitlines()
    blocks: list[list[str]] = []
    fence_char = ""
    fence_len = 0
    fence_lang = ""
    current: list[str] = []
    in_fence = False

    for line in lines:
        match = _FENCE_RE.match(line)
        if not in_fence:
            if match and not (match.group(2)[0] == "`" and "`" in match.group(3)):
                in_fence = True
                fence_char = match.group(2)[0]
                fence_len = len(match.group(2))
                fence_lang = match.group(3).strip().lower()
                current = []
            continue

        if match and not match.group(3).strip() and match.group(2)[0] == fence_char and len(match.group(2)) >= fence_len:
            if fence_lang == "markdown":
                h2s = [entry for entry in current if entry.startswith("## ")]
                if h2s:
                    blocks.append(h2s)
            in_fence = False
            continue

        current.append(line)

    return blocks


def _compile_simple_glob(pattern: str) -> re.Pattern[str]:
    """Compile an action or non-path resource glob where '*' matches any character."""
    out: list[str] = ["^"]
    idx = 0
    length = len(pattern)
    while idx < length:
        ch = pattern[idx]
        if ch == "*":
            while idx + 1 < length and pattern[idx + 1] == "*":
                idx += 1
            out.append(".*")
        elif ch == "?":
            out.append(".")
        else:
            out.append(re.escape(ch))
        idx += 1
    out.append("$")
    return re.compile("".join(out))


def _compile_path_glob(pattern: str) -> re.Pattern[str]:
    """Compile a POSIX-normalized path glob supporting single-segment '*' and '**'."""
    norm = pattern.replace("\\", "/")
    out: list[str] = ["^"]
    idx = 0
    length = len(norm)
    while idx < length:
        if norm.startswith("**/", idx):
            out.append("(?:.+/)?")
            idx += 3
        elif norm.startswith("/**", idx):
            out.append("(?:/.*)?")
            idx += 3
        elif norm.startswith("**", idx):
            out.append(".*")
            idx += 2
        elif norm[idx] == "*":
            out.append("[^/]*")
            idx += 1
        elif norm[idx] == "?":
            out.append("[^/]")
            idx += 1
        else:
            out.append(re.escape(norm[idx]))
            idx += 1
    out.append("$")
    return re.compile("".join(out))


def _permission_rule_matches(rule: dict[str, str], action: str, resource: str) -> bool:
    rule_action = rule["action"]
    if not _compile_simple_glob(rule_action).fullmatch(action):
        return False
    rule_resource = rule["resource"]
    if rule_action == "*" and rule_resource == "*":
        return True
    if action in _PATH_ACTIONS:
        return bool(_compile_path_glob(rule_resource).fullmatch(resource.replace("\\", "/")))
    return bool(_compile_simple_glob(rule_resource).fullmatch(resource))


def _eval_permissions(rules: list[dict[str, str]], action: str, resource: str) -> str | None:
    """Evaluate OpenCode last-match-wins permission entries for (action, resource)."""
    effect: str | None = None
    for rule in rules:
        if _permission_rule_matches(rule, action, resource):
            effect = rule["effect"]
    return effect


def test_agent_bodies_match_and_antigravity_tools():
    analyst_agy_path = WORKSPACE_ROOT / ".agents" / "agents" / "youtube-analyst" / "agent.md"
    analyst_oc_path = WORKSPACE_ROOT / ".opencode" / "agents" / "youtube-analyst.md"

    analyst_agy_text = analyst_agy_path.read_text(encoding="utf-8")
    analyst_oc_text = analyst_oc_path.read_text(encoding="utf-8")
    analyst_agy_meta, analyst_agy_body = split_frontmatter(analyst_agy_text)
    analyst_oc_meta, analyst_oc_body = split_frontmatter(analyst_oc_text)

    assert analyst_agy_meta.get("name") == "youtube-analyst"
    assert analyst_oc_meta.get("name") == "youtube-analyst"
    assert analyst_agy_body.strip() != ""
    assert analyst_agy_body == analyst_oc_body
    assert _raw_body_after_frontmatter(analyst_agy_text) == _raw_body_after_frontmatter(analyst_oc_text)

    analyst_tools = analyst_agy_meta.get("tools")
    assert isinstance(analyst_tools, list)
    for required_tool in ("invoke_subagent", "define_subagent", "manage_subagents", "send_message"):
        assert required_tool in analyst_tools
    for excluded_tool in ("ask_question", "search_web"):
        assert excluded_tool not in analyst_tools
    assert analyst_oc_meta.get("mode") == "primary"

    verifier_agy_path = WORKSPACE_ROOT / ".agents" / "agents" / "digest-verifier" / "agent.md"
    verifier_oc_path = WORKSPACE_ROOT / ".opencode" / "agents" / "digest-verifier.md"

    verifier_agy_text = verifier_agy_path.read_text(encoding="utf-8")
    verifier_oc_text = verifier_oc_path.read_text(encoding="utf-8")
    verifier_agy_meta, verifier_agy_body = split_frontmatter(verifier_agy_text)
    verifier_oc_meta, verifier_oc_body = split_frontmatter(verifier_oc_text)

    assert verifier_agy_meta.get("name") == "digest-verifier"
    assert verifier_oc_meta.get("name") == "digest-verifier"
    assert verifier_agy_body.strip() != ""
    assert verifier_agy_body == verifier_oc_body
    assert _raw_body_after_frontmatter(verifier_agy_text) == _raw_body_after_frontmatter(verifier_oc_text)
    assert verifier_agy_meta.get("tools") == ["read_file", "send_message"]
    assert verifier_agy_meta.get("mainAgent") is False
    assert verifier_agy_meta.get("subagent") is True
    assert verifier_oc_meta.get("mode") == "subagent"


def test_domain_first_bodies_omit_harness_and_tool_names():
    assert len(_DOMAIN_FIRST_FILES) == 7
    violations: list[str] = []
    for path in _DOMAIN_FIRST_FILES:
        text = path.read_text(encoding="utf-8")
        _, body = split_frontmatter(text)
        for match in _FORBIDDEN_BODY_TOKEN_RE.finditer(body):
            rel = path.relative_to(WORKSPACE_ROOT)
            violations.append(f"{rel}: matched forbidden token {match.group(0)!r}")

    assert not violations, "Harness/tool tokens found in domain-first bodies:\n" + "\n".join(violations)


def test_digest_markdown_format_rule_globs():
    rule_path = WORKSPACE_ROOT / ".agents" / "rules" / "digest-markdown-format.rule.md"
    meta, _ = split_frontmatter(rule_path.read_text(encoding="utf-8"))
    raw_globs = meta.get("globs")
    if isinstance(raw_globs, str):
        globs = [item.strip() for item in raw_globs.split(",") if item.strip()]
    elif isinstance(raw_globs, list):
        globs = [str(item).strip() for item in raw_globs if str(item).strip()]
    else:
        pytest.fail(f"Unexpected globs field in digest-markdown-format.rule.md: {raw_globs!r}")
    assert "output/**/*.md" in globs
    assert "notes/**/*.md" not in globs
    assert "cache/**/*.draft.md" in globs


def test_opencode_jsonc_parses_and_targets_exist():
    config_path = WORKSPACE_ROOT / "opencode.jsonc"
    raw = config_path.read_text(encoding="utf-8")
    stripped = _strip_jsonc(raw)
    data = json.loads(stripped)

    assert isinstance(data, dict)
    assert data.get("$schema") == "https://opencode.ai/config.json"
    assert data.get("default_agent") == "youtube-analyst"
    assert "permission" not in data

    instructions = data.get("instructions")
    assert isinstance(instructions, list) and len(instructions) > 0
    for rel_path in instructions:
        assert isinstance(rel_path, str)
        assert (WORKSPACE_ROOT / rel_path).is_file(), f"Missing instruction target: {rel_path}"

    skills = data.get("skills")
    assert isinstance(skills, list)
    assert "./.agents/skills" in skills
    for rel_path in skills:
        assert isinstance(rel_path, str)
        assert (WORKSPACE_ROOT / rel_path).is_dir(), f"Missing skills directory: {rel_path}"

    policies = data.get("policies")
    assert isinstance(policies, list) and len(policies) > 0
    for entry in policies:
        assert isinstance(entry, dict)
        assert set(entry.keys()) == {"action", "resource", "effect"}
    assert {"action": "mcp.use", "resource": "browse*", "effect": "deny"} in policies

    permissions = data.get("permissions")
    assert isinstance(permissions, list) and len(permissions) > 0
    for entry in permissions:
        assert isinstance(entry, dict)
        assert set(entry.keys()) == {"action", "resource", "effect"}
        assert entry["action"] != "bash"

    agents = data.get("agents")
    assert isinstance(agents, dict)
    assert "youtube-analyst" in agents
    assert "digest-verifier" in agents
    for agent_name, agent_cfg in agents.items():
        assert isinstance(agent_cfg, dict), f"Agent {agent_name} must be a dict"
        agent_perms = agent_cfg.get("permissions")
        assert isinstance(agent_perms, list) and len(agent_perms) > 0
        for entry in agent_perms:
            assert isinstance(entry, dict)
            assert set(entry.keys()) == {"action", "resource", "effect"}
            assert entry["action"] != "bash"

    # Top-level restrictive baseline
    for action, resource in (
        ("external_directory", "*"),
        ("question", "*"),
        ("browser", "*"),
        ("browse*", "*"),
        ("browse_navigate", "https://example.com"),
        ("skill", "browser"),
        ("webfetch", "*"),
        ("websearch", "*"),
        ("edit", "cache/abc123XYZ01/digest.draft.md"),
        ("write", "output/2026_12_17-16_55-x/x.md"),
        ("delete", "cache/tasks/x.md"),
        ("shell", ".venv/Scripts/python.exe -B .agents/skills/youtube-watch/scripts/run_state.py"),
        ("subagent", "digest-verifier"),
    ):
        assert _eval_permissions(permissions, action, resource) == "deny"

    assert _eval_permissions(permissions, "read", "output/2026_12_17-16_55-x/x.md") == "allow"
    for denied_env in (".env", ".env.local", "sub/.env", "sub/.env.local", r"sub\.env", r"sub\.env.local"):
        assert _eval_permissions(permissions, "read", denied_env) == "deny"
    for allowed_env in (".env.example", "sub/.env.example", r"sub\.env.example"):
        assert _eval_permissions(permissions, "read", allowed_env) == "allow"

    # Merged youtube-analyst permissions: [top-level + agents.youtube-analyst.permissions]
    analyst_perms = agents["youtube-analyst"]["permissions"]
    analyst_merged = permissions + analyst_perms

    shell_deny_idx = analyst_perms.index({"action": "shell", "resource": "*", "effect": "deny"})
    expected_shell_variants = (
        ".venv/Scripts/python.exe -B .agents/skills/youtube-watch/scripts/*",
        r".venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/*",
        r".venv/Scripts/python.exe -B .agents\skills\youtube-watch\scripts\*",
        r".venv\Scripts\python.exe -B .agents\skills\youtube-watch\scripts\*",
    )
    for variant in expected_shell_variants:
        allow_idx = analyst_perms.index({"action": "shell", "resource": variant, "effect": "allow"})
        assert allow_idx > shell_deny_idx

    for allowed_cmd in (
        ".venv/Scripts/python.exe -B .agents/skills/youtube-watch/scripts/run_state.py resolve-resume",
        r".venv\Scripts\python.exe -B .agents/skills/youtube-watch/scripts/run_state.py resolve-resume",
        r".venv/Scripts/python.exe -B .agents\skills\youtube-watch\scripts\run_state.py resolve-resume",
        r".venv\Scripts\python.exe -B .agents\skills\youtube-watch\scripts\run_state.py resolve-resume",
    ):
        assert _eval_permissions(analyst_merged, "shell", allowed_cmd) == "allow"

    for denied_cmd in (
        'python -B -c "print(1)"',
        r".\.venv\Scripts\python.exe -B .agents\skills\youtube-watch\scripts\run_state.py resolve-resume",
        ".venv/Scripts/python.exe -B .agents/skills/youtube-fetcher/scripts/fetch_media.py",
        r".venv\Scripts\python.exe -B .agents\skills\youtube-fetcher\scripts\fetch_media.py",
        "yt-dlp --version",
    ):
        assert _eval_permissions(analyst_merged, "shell", denied_cmd) == "deny"

    for allowed_draft in (
        "cache/abc123XYZ01/digest.draft.md",
        r"cache\abc123XYZ01\digest.draft.md",
        "cache/abc123XYZ01/chunk_notes/chunk_01.md",
        "cache/abc123XYZ01/visual_notes.md",
        "cache/playlists/PL123/playlist_digest.draft.md",
    ):
        assert _eval_permissions(analyst_merged, "edit", allowed_draft) == "allow"
        assert _eval_permissions(analyst_merged, "write", allowed_draft) == "allow"

    protected_paths = (
        "output/2026_12_17-16_55-x/x.md",
        r"output\2026_12_17-16_55-x\x.md",
        "output/2026_12_17-16_55-x/assets/f.jpg",
        r"output\2026_12_17-16_55-x\assets\f.jpg",
        "cache/hf/model.bin",
        r"cache\hf\hub\model.bin",
        "cache/tasks/TASK-2026-12-17-001.json",
        r"cache\tasks\TASK-2026-12-17-001_slug.md",
        "cache/active_run.json",
        r"cache\active_run.json",
        "cache/abc123XYZ01/state.json",
        r"cache\abc123XYZ01\state.json",
        "cache/abc123XYZ01/reviews/round_01.json",
        r"cache\abc123XYZ01\reviews\round_01_slice_01.json",
        "cache/playlists/PL123/state.json",
        r"cache\playlists\PL123\state.json",
        "cache/playlists/PL123/reviews/round_01.json",
        r"cache\playlists\PL123\reviews\round_01.json",
        # P5a raw read-only inputs
        "cache/abc123XYZ01/metadata.json",
        r"cache\abc123XYZ01\metadata.json",
        "cache/abc123XYZ01/raw_note.md",
        r"cache\abc123XYZ01\raw_note.md",
        "cache/abc123XYZ01/transcript_asr.json",
        r"cache\abc123XYZ01\transcript_asr.json",
        "cache/abc123XYZ01/staged_assets/abc123XYZ01/p01_frame_01.jpg",
        r"cache\abc123XYZ01\staged_assets\abc123XYZ01\p01_frame_01.jpg",
        "cache/playlists/PL123/manifest.json",
        r"cache\playlists\PL123\manifest.json",
        "cache/abc123XYZ01/cover.jpg",
        r"cache\abc123XYZ01\cover.jpg",
    )
    for protected in protected_paths:
        assert _eval_permissions(analyst_merged, "edit", protected) == "deny", protected
        assert _eval_permissions(analyst_merged, "write", protected) == "deny", protected

    for delete_target in (
        "cache/tasks/x.md",
        "output/2026_12_17-16_55-x/x.md",
        "cache/abc123XYZ01/state.json",
        "cache/abc123XYZ01/digest.draft.md",
        r"cache\abc123XYZ01\digest.draft.md",
    ):
        assert _eval_permissions(analyst_merged, "delete", delete_target) == "deny"

    assert _eval_permissions(analyst_merged, "subagent", "digest-verifier") == "allow"
    assert _eval_permissions(analyst_merged, "subagent", "general") == "deny"
    assert _eval_permissions(analyst_merged, "subagent", "explore") == "deny"
    for action, resource in (
        ("external_directory", "*"),
        ("question", "*"),
        ("browser", "*"),
        ("browse*", "*"),
        ("skill", "browser"),
        ("webfetch", "*"),
        ("websearch", "*"),
    ):
        assert _eval_permissions(analyst_merged, action, resource) == "deny"

    # Merged digest-verifier permissions: strictly read-only
    verifier_merged = permissions + agents["digest-verifier"]["permissions"]
    for action, resource in (
        ("edit", "cache/abc123XYZ01/digest.draft.md"),
        ("write", "output/2026_12_17-16_55-x/x.md"),
        ("delete", "cache/abc123XYZ01/digest.draft.md"),
        ("shell", ".venv/Scripts/python.exe -B .agents/skills/youtube-watch/scripts/run_state.py"),
        ("subagent", "digest-verifier"),
        ("subagent", "explore"),
        ("question", "*"),
        ("external_directory", "*"),
        ("browser", "*"),
        ("browse*", "*"),
        ("skill", "browser"),
        ("webfetch", "*"),
        ("websearch", "*"),
    ):
        assert _eval_permissions(verifier_merged, action, resource) == "deny"

    for allowed_read in (
        "cache/abc123XYZ01/digest.draft.md",
        "output/2026_12_17-16_55-x/x.md",
        r"cache\abc123XYZ01\metadata.json",
        ".env.example",
        "sub/.env.example",
    ):
        assert _eval_permissions(verifier_merged, "read", allowed_read) == "allow"
    for denied_read in (".env", "sub/.env.local", r"sub\.env.local"):
        assert _eval_permissions(verifier_merged, "read", denied_read) == "deny"
    assert _eval_permissions(verifier_merged, "glob", "*") == "allow"
    assert _eval_permissions(verifier_merged, "grep", "*") == "allow"


def test_youtube_watch_frontmatter_and_template_contract():
    skill_dir = WORKSPACE_ROOT / ".agents" / "skills" / "youtube-watch"
    skill_path = skill_dir / "SKILL.md"
    skill_text = skill_path.read_text(encoding="utf-8")

    meta, _ = split_frontmatter(skill_text)
    assert meta.get("name") == skill_dir.name == "youtube-watch"

    description = meta.get("description")
    assert isinstance(description, str)
    assert description.startswith("Use when")
    assert len(description) <= 1024
    assert len(skill_text.splitlines()) < 350

    template_path = skill_dir / "references" / "digest-template.md"
    template_text = template_path.read_text(encoding="utf-8")

    cursor = 0
    for heading in REQUIRED_HEADINGS:
        idx = template_text.find(heading, cursor)
        assert idx != -1, f"Heading missing or out of order in digest-template.md: {heading}"
        cursor = idx + len(heading)

    fence_h2_lists = _extract_markdown_fence_h2_lists(template_text)
    assert len(fence_h2_lists) >= 1
    for h2_list in fence_h2_lists:
        assert h2_list == list(REQUIRED_HEADINGS)

    playlist_template_path = skill_dir / "references" / "playlist-template.md"
    playlist_template_text = playlist_template_path.read_text(encoding="utf-8")

    p_cursor = 0
    for heading in validate_playlist.REQUIRED_HEADINGS:
        idx = playlist_template_text.find(heading, p_cursor)
        assert idx != -1, f"Heading missing or out of order in playlist-template.md: {heading}"
        p_cursor = idx + len(heading)

    playlist_fence_h2_lists = _extract_markdown_fence_h2_lists(playlist_template_text)
    assert len(playlist_fence_h2_lists) >= 2
    for h2_list in playlist_fence_h2_lists:
        assert h2_list == list(validate_playlist.REQUIRED_HEADINGS)


@pytest.mark.skipif(
    not (WORKSPACE_ROOT / ".agents" / "skills" / "youtube-fetcher").exists(),
    reason="youtube-fetcher is installed manually by the user after workspace setup",
)
def test_youtube_fetcher_when_installed():
    fetcher_dir = WORKSPACE_ROOT / ".agents" / "skills" / "youtube-fetcher"
    assert (fetcher_dir / "SKILL.md").is_file()
    assert (fetcher_dir / "LICENSE").is_file()
    assert (fetcher_dir / "scripts" / "fetch_transcript.py").is_file()
    assert (fetcher_dir / "scripts" / "fetch_visuals.py").is_file()


def test_opencode_skill_fallback_parity_if_present():
    assert not (WORKSPACE_ROOT / ".opencode" / "skills" / "youtube-fetcher").exists()

    fallback_dir = WORKSPACE_ROOT / ".opencode" / "skills" / "youtube-watch"
    if not fallback_dir.exists():
        return

    canonical_dir = WORKSPACE_ROOT / ".agents" / "skills" / "youtube-watch"

    def _collect_files(root: Path) -> dict[Path, bytes]:
        files: dict[Path, bytes] = {}
        for item in sorted(root.rglob("*")):
            if not item.is_file():
                continue
            rel = item.relative_to(root)
            if "__pycache__" in rel.parts or item.suffix == ".pyc":
                continue
            files[rel] = item.read_bytes()
        return files

    canonical_files = _collect_files(canonical_dir)
    fallback_files = _collect_files(fallback_dir)
    assert sorted(fallback_files.keys()) == sorted(canonical_files.keys())
    for rel, content in canonical_files.items():
        assert fallback_files[rel] == content, f"Content drift in .opencode mirror: {rel}"


def test_trigger_evals_balanced():
    evals_path = WORKSPACE_ROOT / "tests" / "evals" / "trigger_evals.json"
    data = json.loads(evals_path.read_text(encoding="utf-8"))

    assert isinstance(data, list)
    assert len(data) == 24

    true_count = 0
    false_count = 0
    for item in data:
        assert isinstance(item, dict)
        query = item.get("query")
        should_trigger = item.get("should_trigger")
        assert isinstance(query, str) and query.strip() != ""
        assert isinstance(should_trigger, bool)
        if should_trigger:
            true_count += 1
        else:
            false_count += 1

    assert true_count == 12
    assert false_count == 12


def test_no_workstation_user_profile_paths():
    targets: list[Path] = []
    readme = WORKSPACE_ROOT / "README.md"
    if readme.is_file():
        targets.append(readme)
    for rel_file in ("opencode.jsonc", "pyproject.toml"):
        candidate = WORKSPACE_ROOT / rel_file
        if candidate.is_file():
            targets.append(candidate)

    for folder_name in (".agents", ".opencode", "tests"):
        root = WORKSPACE_ROOT / folder_name
        if not root.is_dir():
            continue
        for item in sorted(root.rglob("*")):
            if not item.is_file():
                continue
            rel = item.relative_to(WORKSPACE_ROOT)
            if any(part in {"__pycache__", ".pytest_cache"} for part in rel.parts):
                continue
            if (
                len(rel.parts) >= 4
                and rel.parts[0] in {".agents", ".opencode"}
                and rel.parts[1] == "skills"
                and rel.parts[2] != "youtube-watch"
            ):
                continue
            if item.suffix == ".pyc":
                continue
            targets.append(item)

    violations: list[str] = []
    for path in targets:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for match in _USER_PROFILE_PATH_RE.finditer(text):
            rel = path.relative_to(WORKSPACE_ROOT)
            violations.append(f"{rel}: matched workstation profile path {match.group(0)!r}")

    assert not violations, "Workstation user-profile paths found:\n" + "\n".join(violations)
