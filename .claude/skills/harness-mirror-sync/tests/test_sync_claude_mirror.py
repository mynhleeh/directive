"""Tests for harness-mirror-sync/scripts/sync_claude_mirror.py."""

import hashlib
import json
from pathlib import Path
import pytest

import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from sync_claude_mirror import (
    MirrorValidationError,
    extract_canonical_rule,
    extract_shared_agent_canonical,
    main,
    parse_markdown,
    render_markdown,
    transform_agent_to_agents,
    transform_agent_to_claude,
    transform_rule_to_agents,
    transform_rule_to_claude,
    translate_body_tools,
)


def test_parse_markdown_preserves_colons_in_quoted_scalars_and_nested_blocks():
    raw = (
        "---\r\n"
        "name: directive-architect\r\n"
        'description: "Scope: rules, agents & skills"\r\n'
        "notes: >\r\n"
        "  Folded multi-line\r\n"
        "  metadata value.\r\n"
        "tools:\r\n"
        "  - read_file\r\n"
        "  - run_command\r\n"
        "hooks:\r\n"
        "  PreToolUse:\r\n"
        '    - matcher: "Bash"\r\n'
        "---\r\n\r\n"
        "# Title\r\n"
    )
    parsed = parse_markdown(raw)
    assert parsed.eol == "\r\n"
    assert parsed.fields["name"] == "directive-architect"
    assert parsed.fields["description"] == "Scope: rules, agents & skills"
    assert parsed.fields["tools"] == ["read_file", "run_command"]
    assert "hooks" in parsed.raw_blocks
    assert "notes" in parsed.raw_blocks
    rendered = render_markdown(
        [
            ("name", parsed.fields["name"]),
            ("description", parsed.fields["description"]),
            ("tools", parsed.fields["tools"]),
        ],
        parsed.raw_blocks,
        parsed.body,
        parsed.eol,
    )
    assert '    - matcher: "Bash"' in rendered
    assert "  Folded multi-line" in rendered
    assert rendered.endswith("\r\n")


def test_translate_body_tools_ignores_plain_english_prose():
    src = (
        "# Directive Architect Agent\n\n"
        "**Read Canonical Entry Maps First:**\n"
        "Use `read_file`, `run_command`, `search_web`, and `invoke_subagent`.\n"
        "│     └─ Tools: read_file, run_command (Test-Path / rg)\n"
        "│     └─ Tools: run_command + selective read_file + search_web\n"
    )
    claude_body = translate_body_tools(src, to_claude=True)
    assert "# Directive Architect Agent" in claude_body
    assert "**Read Canonical Entry Maps First:**" in claude_body
    assert "Use `Read`, `Bash`, `WebSearch`, and `Agent`." in claude_body
    assert "Tools: Read, Bash (Test-Path / rg)" in claude_body
    assert "Tools: Bash + selective Read + WebSearch" in claude_body

    round_trip = translate_body_tools(claude_body, to_claude=False)
    assert round_trip == src


def test_rule_always_on_and_glob_round_trip():
    always_src = (
        "---\n"
        "trigger: always_on\n"
        'description: "Workflow pipeline"\n'
        "---\n\n"
        "# Workflow\n\n"
        "Call `read_file` first.\n"
    )
    always_claude = transform_rule_to_claude(always_src)
    assert always_claude.startswith("# Workflow\n")
    assert not always_claude.startswith("---")
    assert "Call `Read` first." in always_claude
    assert transform_rule_to_agents(always_claude, existing_agents_text=always_src) == always_src

    glob_src = (
        "---\n"
        "trigger: glob\n"
        'globs: "**/*.md, **/*.qmd"\n'
        'description: "Markdown rules"\n'
        "---\n\n"
        "# Markdown\n"
    )
    glob_claude = transform_rule_to_claude(glob_src)
    assert 'paths:\n  - "**/*.md"\n  - "**/*.qmd"\n' in glob_claude
    assert "trigger:" not in glob_claude
    assert transform_rule_to_agents(glob_claude, existing_agents_text=glob_src) == glob_src


def test_rule_rejects_disallowed_triggers_and_empty_globs():
    for bad in (
        '---\ntrigger: model_decision\ndescription: "x"\n---\n\n# Bad\n',
        "---\ntrigger: manual\n---\n\n# Bad\n",
        '---\ntrigger: glob\nglobs: ""\n---\n\n# Bad\n',
        "# Missing frontmatter entirely\n",
    ):
        with pytest.raises(MirrorValidationError):
            transform_rule_to_claude(bad)


def test_extract_canonical_rule_ignores_crlf_flow_lists_and_extra_claude_keys():
    agents_rule = (
        "---\n"
        "trigger: glob\n"
        'globs: "**/*.md, **/*.qmd"\n'
        'description: "Markdown rules"\n'
        "---\n\n"
        "# Markdown\n\nUse `read_file`.\n"
    )
    claude_custom = (
        "---\r\n"
        'paths: "**/*.md, **/*.qmd"\r\n'
        'note: "ignored by claude"\r\n'
        "---\r\n\r\n"
        "# Markdown\r\n\r\nUse `Read`.\r\n"
    )
    assert extract_canonical_rule(agents_rule, "agents") == extract_canonical_rule(
        claude_custom, "claude"
    )


def test_agent_forward_initial_seed_and_split_ownership_round_trip():
    agents_md = (
        "---\n"
        "name: directive-architect\n"
        'description: "Master architect"\n'
        "version: 3.2.0\n"
        "tags:\n"
        "  - directive-architect\n"
        "tools:\n"
        "  - read_file\n"
        "  - run_command\n"
        "  - list_plugin_accounts\n"
        "  - send_message\n"
        "---\n\n"
        "# Directive Architect Agent\n\n"
        "Use `read_file` and `run_command`.\n"
    )
    claude_md = transform_agent_to_claude(agents_md)
    parsed_c = parse_markdown(claude_md)
    assert "model" not in parsed_c.fields
    assert "version" not in parsed_c.fields
    assert "tags" not in parsed_c.fields
    assert parsed_c.fields["tools"] == [
        "Read",
        "Bash",
        "SendMessage",
        "Skill",
        "Glob",
        "Grep",
    ]
    assert extract_shared_agent_canonical(agents_md, "agents") == extract_shared_agent_canonical(
        claude_md, "claude"
    )

    tuned_claude = (
        claude_md.replace(
            "name: directive-architect\n",
            "name: directive-architect\nmodel: sonnet\neffort: high\n",
        )
        .replace("  - Grep\n", "  - Grep\n  - WebFetch\n")
        .replace("Use `Read`", "Always use `Read`")
    )
    updated_agents = transform_agent_to_agents(tuned_claude, existing_agents_text=agents_md)
    parsed_a = parse_markdown(updated_agents)
    assert parsed_a.fields["version"] == "3.2.0"
    assert parsed_a.fields["tags"] == ["directive-architect"]
    assert "list_plugin_accounts" in parsed_a.fields["tools"]
    assert "read_url_content" in parsed_a.fields["tools"]
    assert "Always use `read_file`" in parsed_a.body

    agents_v2 = updated_agents.replace("Always use `read_file`", "Must use `read_file`")
    claude_v2 = transform_agent_to_claude(agents_v2, existing_claude_text=tuned_claude)
    parsed_c2 = parse_markdown(claude_v2)
    assert parsed_c2.fields["model"] == "sonnet"
    assert parsed_c2.fields["effort"] == "high"
    assert "Skill" in parsed_c2.fields["tools"]
    assert "WebFetch" in parsed_c2.fields["tools"]
    assert "Must use `Read`" in parsed_c2.body


def test_agent_rejects_cross_layer_tools_deleted_tools_and_empty_tools():
    bad_ide_tool = "---\nname: a\ndescription: d\ntools:\n  - grep_search\n---\n\n# A\n"
    with pytest.raises(MirrorValidationError):
        transform_agent_to_claude(bad_ide_tool)

    bad_opposite = "---\nname: a\ndescription: d\ntools:\n  - read_file\n---\n\n# A\n"
    with pytest.raises(MirrorValidationError):
        transform_agent_to_agents(bad_opposite)

    only_pinned = "---\nname: a\ndescription: d\ntools:\n  - schedule\n---\n\n# A\n"
    with pytest.raises(MirrorValidationError):
        transform_agent_to_claude(only_pinned)

    existing_a = "---\nname: a\ndescription: d\ntools:\n  - read_file\n---\n\n# A\n"
    deleted_tools_c = "---\nname: a\ndescription: d\n---\n\n# A\n"
    with pytest.raises(MirrorValidationError):
        transform_agent_to_agents(deleted_tools_c, existing_agents_text=existing_a)

    # Omitted tools on a brand-new agent stays omitted on counterpart
    inherit_a = "---\nname: a\ndescription: d\n---\n\n# A\n"
    inherit_c = transform_agent_to_claude(inherit_a)
    assert "tools" not in parse_markdown(inherit_c).fields
    assert extract_shared_agent_canonical(inherit_a, "agents") == extract_shared_agent_canonical(
        inherit_c, "claude"
    )


def test_sync_and_check_end_to_end_with_cache_exclusion_and_conflicts(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    (agents_dir / "agents" / "helper").mkdir(parents=True)
    (agents_dir / "rules").mkdir(parents=True)
    (agents_dir / "skills" / "demo" / "scripts" / "__pycache__").mkdir(parents=True)

    (agents_dir / "agents" / "helper" / "agent.md").write_text(
        '---\nname: helper\ndescription: "Help"\ntools:\n  - read_file\n---\n\n# Helper\n',
        encoding="utf-8",
    )
    (agents_dir / "rules" / "core.rule.md").write_text(
        '---\ntrigger: always_on\ndescription: "Core"\n---\n\n# Core\n',
        encoding="utf-8",
    )
    (agents_dir / "skills" / "demo" / "SKILL.md").write_bytes(
        b"---\nname: demo\ndescription: d\n---\n"
    )
    (agents_dir / "skills" / "demo" / "scripts" / "__pycache__" / "x.pyc").write_bytes(
        b"\x00\x01"
    )

    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert main(["--root", str(tmp_path), "--check"]) == 0
    assert not (tmp_path / ".claude" / "skills" / "demo" / "scripts" / "__pycache__").exists()

    claude_skill = tmp_path / ".claude" / "skills" / "demo" / "SKILL.md"
    claude_skill.write_bytes(b"---\nname: demo\ndescription: updated\n---\n")
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert (agents_dir / "skills" / "demo" / "SKILL.md").read_bytes() == claude_skill.read_bytes()
    assert main(["--root", str(tmp_path), "--check"]) == 0

    (agents_dir / "skills" / "demo" / "SKILL.md").unlink()
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert not claude_skill.exists()
    assert main(["--root", str(tmp_path), "--check"]) == 0

    (agents_dir / "rules" / "core.rule.md").write_text(
        '---\ntrigger: always_on\ndescription: "Core"\n---\n\n# Agents Edit\n',
        encoding="utf-8",
    )
    (tmp_path / ".claude" / "rules" / "core.rule.md").write_text(
        "# Claude Edit\n",
        encoding="utf-8",
    )
    manifest_file = tmp_path / ".claude-mirror-manifest.json"
    manifest_before = manifest_file.read_text(encoding="utf-8")
    assert main(["--root", str(tmp_path), "--sync"]) != 0
    assert manifest_file.read_text(encoding="utf-8") == manifest_before

    assert main(["--root", str(tmp_path), "--sync", "--prefer", "claude"]) == 0
    assert "# Claude Edit" in (agents_dir / "rules" / "core.rule.md").read_text(encoding="utf-8")
    assert main(["--root", str(tmp_path), "--check"]) == 0


def test_strict_directory_scope_delete_vs_modify_and_one_way_overrides(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    (agents_dir / "agents" / "helper" / "references").mkdir(parents=True)
    (agents_dir / "rules").mkdir(parents=True)
    (agents_dir / "skills" / "demo").mkdir(parents=True)
    (agents_dir / "agents" / "helper" / "references" / "notes.md").write_text(
        "# Stray\n", encoding="utf-8"
    )
    assert main(["--root", str(tmp_path), "--sync"]) != 0

    (agents_dir / "agents" / "helper" / "references" / "notes.md").unlink()
    (agents_dir / "agents" / "helper" / "references").rmdir()
    (agents_dir / "rules" / "a.rule.md").write_text(
        '---\ntrigger: always_on\ndescription: "A"\n---\n\n# A\n', encoding="utf-8"
    )
    (agents_dir / "skills" / "demo" / "SKILL.md").write_bytes(
        b"---\nname: demo\ndescription: d\n---\n"
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0

    (agents_dir / "skills" / "demo" / "SKILL.md").unlink()
    (tmp_path / ".claude" / "skills" / "demo" / "SKILL.md").write_bytes(
        b"---\nname: demo\ndescription: edited\n---\n"
    )
    assert main(["--root", str(tmp_path), "--sync"]) != 0

    assert main(["--root", str(tmp_path), "--to-claude"]) == 0
    assert not (tmp_path / ".claude" / "skills" / "demo" / "SKILL.md").exists()
    assert main(["--root", str(tmp_path), "--check"]) == 0

    (agents_dir / "skills" / "extra").mkdir(parents=True)
    (agents_dir / "skills" / "extra" / "SKILL.md").write_bytes(b"extra")
    assert main(["--root", str(tmp_path), "--from-claude"]) == 0
    assert not (agents_dir / "skills" / "extra" / "SKILL.md").exists()
    assert main(["--root", str(tmp_path), "--check"]) == 0


def test_agent_tools_reorder_passes_check_and_prefer_resolves_canonical_drift(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    (agents_dir / "agents" / "worker").mkdir(parents=True)
    (agents_dir / "rules").mkdir(parents=True)
    (agents_dir / "skills").mkdir(parents=True)
    agent_a = agents_dir / "agents" / "worker" / "agent.md"
    agent_a.write_text(
        '---\nname: worker\ndescription: "Worker"\ntools:\n  - read_file\n---\n\n# Worker\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert main(["--root", str(tmp_path), "--check"]) == 0

    # Prepend write_file before read_file -> .claude appends Write after Read/Skill/Glob/Grep
    agent_a.write_text(
        '---\nname: worker\ndescription: "Worker"\ntools:\n  - write_file\n  - read_file\n---\n\n# Worker\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert main(["--root", str(tmp_path), "--check"]) == 0

    # Simulate broken canonical parity with unchanged manifest hashes -> plain --sync halts, --prefer agents repairs it
    agent_c = tmp_path / ".claude" / "agents" / "worker" / "agent.md"
    bad_c = agent_c.read_text(encoding="utf-8").replace("  - Write\n", "")
    agent_c.write_text(bad_c, encoding="utf-8")
    manifest_file = tmp_path / ".claude-mirror-manifest.json"
    m_data = json.loads(manifest_file.read_text(encoding="utf-8"))
    m_data["entries"]["agents/worker/agent.md"]["claude_sha256"] = hashlib.sha256(
        agent_c.read_bytes()
    ).hexdigest()
    manifest_file.write_text(json.dumps(m_data, indent=2) + "\n", encoding="utf-8")
    assert main(["--root", str(tmp_path), "--sync"]) != 0
    assert main(["--root", str(tmp_path), "--sync", "--prefer", "agents"]) == 0
    assert "  - Write\n" in agent_c.read_text(encoding="utf-8")
    assert main(["--root", str(tmp_path), "--check"]) == 0


def test_yaml_comments_multiline_flow_list_and_fail_closed_core_raw_blocks():
    rule_with_comment_and_multiline_flow = (
        "---\n"
        "# user comment\n"
        "paths: [\n"
        '  "**/*.py",\n'
        '  "**/*.ts"\n'
        "]\n"
        "---\n\n"
        "# Scoped\n"
    )
    agents_rule = transform_rule_to_agents(rule_with_comment_and_multiline_flow)
    assert "trigger: glob\n" in agents_rule
    assert "**/*.py, **/*.ts" in agents_rule

    # Fail closed if a core field like tools has unparsed nested YAML structure
    bad_nested_tools = (
        "---\n"
        "name: bad\n"
        'description: "Bad"\n'
        "tools:\n"
        "  nested:\n"
        "    - read_file\n"
        "---\n\n# Bad\n"
    )
    with pytest.raises(MirrorValidationError):
        transform_agent_to_claude(bad_nested_tools)


def test_pinned_booleans_and_empty_flow_dicts_preserved_end_to_end(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    (agents_dir / "agents" / "worker").mkdir(parents=True)
    (agents_dir / "rules").mkdir(parents=True)
    (agents_dir / "skills").mkdir(parents=True)
    agent_a = agents_dir / "agents" / "worker" / "agent.md"
    agent_a.write_text(
        "---\n"
        "name: worker\n"
        'description: "Worker"\n'
        "mainAgent: false\n"
        "subagent: true\n"
        "tools:\n"
        "  - read_file\n"
        "---\n\n# Worker\n",
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0

    agent_c = tmp_path / ".claude" / "agents" / "worker" / "agent.md"
    c_text = agent_c.read_text(encoding="utf-8")
    c_with_pinned = c_text.replace(
        "name: worker\n",
        "name: worker\nbackground: true\nhooks: {}\nmcpServers:\n  notion:\n    command: npx\n",
    ).replace("# Worker", "# Worker updated")
    agent_c.write_text(c_with_pinned, encoding="utf-8")
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    a_after = agent_a.read_text(encoding="utf-8")
    assert "mainAgent: false\n" in a_after
    assert "subagent: true\n" in a_after
    assert 'mainAgent: "false"' not in a_after

    # Forward sync after editing .agents/ preserves background: true, hooks: {}, and mcpServers block
    agent_a.write_text(a_after.replace("# Worker updated", "# Worker v2"), encoding="utf-8")
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    c_after = agent_c.read_text(encoding="utf-8")
    assert "background: true\n" in c_after
    assert "hooks: {}\n" in c_after
    assert "    command: npx\n" in c_after
    assert main(["--root", str(tmp_path), "--check"]) == 0


def test_brace_expansion_globs_round_trip_and_check():
    agents_rule = (
        "---\n"
        "trigger: glob\n"
        'globs: "src/**/*.{ts,tsx}, tests/**/*.ts"\n'
        'description: "Frontend"\n'
        "---\n\n# Frontend\n"
    )
    claude_rule = transform_rule_to_claude(agents_rule)
    assert '  - "src/**/*.{ts,tsx}"\n' in claude_rule
    assert '  - "tests/**/*.ts"\n' in claude_rule
    assert extract_canonical_rule(agents_rule, "agents") == extract_canonical_rule(
        claude_rule, "claude"
    )
    assert transform_rule_to_agents(claude_rule, existing_agents_text=agents_rule) == agents_rule


def test_tools_line_prose_safety_with_bold_and_sentence_tools_labels():
    prose = (
        "**Available Tools:** Read the guide first.\n"
        "\n"
        "Tools: Read and Write tests before Agent dispatch.\n"
        "Tools: Write tests before code.\n"
        "│     └─ Tools: read_file, run_command (Test-Path)\n"
    )
    out = translate_body_tools(prose, to_claude=True)
    assert "**Available Tools:** Read the guide first." in out
    assert "\n\nTools: Read and Write tests before Agent dispatch.\n" in out
    assert "Tools: Write tests before code." in out
    assert "│     └─ Tools: Read, Bash (Test-Path)" in out
    assert translate_body_tools(out, to_claude=False) == prose


def test_mixed_crlf_lf_flat_agent_claude_new_delete_and_atomic_conflict_protection(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    (agents_dir / "agents").mkdir(parents=True)
    (agents_dir / "rules").mkdir(parents=True)
    (agents_dir / "skills" / "demo").mkdir(parents=True)

    # Flat <name>.md agent + CRLF rule + LF skill
    (agents_dir / "agents" / "flat.md").write_text(
        '---\nname: flat\ndescription: "Flat"\ntools:\n  - read_file\n---\n\n# Flat\n',
        encoding="utf-8",
    )
    (agents_dir / "rules" / "win.rule.md").write_bytes(
        b'---\r\ntrigger: always_on\r\ndescription: "Win"\r\n---\r\n\r\n# Win\r\n'
    )
    (agents_dir / "skills" / "demo" / "SKILL.md").write_bytes(b"---\nname: demo\n---\n")

    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert (tmp_path / ".claude" / "agents" / "flat.md").exists()
    assert main(["--root", str(tmp_path), "--check"]) == 0

    # Mixed CRLF on .claude/rules + .claude/agents passes canonical check after sync
    claude_win = tmp_path / ".claude" / "rules" / "win.rule.md"
    claude_win.write_bytes(b"# Win\r\n\r\nEdited.\r\n")
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert main(["--root", str(tmp_path), "--check"]) == 0

    # New rule created on .claude side & deleted on .claude side
    claude_new = tmp_path / ".claude" / "rules" / "extra.rule.md"
    claude_new.write_text("# Extra\n", encoding="utf-8")
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert (agents_dir / "rules" / "extra.rule.md").exists()
    claude_new.unlink()
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert not (agents_dir / "rules" / "extra.rule.md").exists()

    # Skill CRLF flip fails --check (raw-byte equality enforced on skills)
    (tmp_path / ".claude" / "skills" / "demo" / "SKILL.md").write_bytes(b"---\r\nname: demo\r\n---\r\n")
    assert main(["--root", str(tmp_path), "--check"]) != 0
    assert main(["--root", str(tmp_path), "--to-claude"]) == 0
    assert main(["--root", str(tmp_path), "--check"]) == 0

    # Atomic abort: conflict on flat.md must not mutate sibling win.rule.md OR flat.md OR manifest
    (agents_dir / "agents" / "flat.md").write_text(
        '---\nname: flat\ndescription: "Flat A"\ntools:\n  - read_file\n---\n\n# A\n',
        encoding="utf-8",
    )
    (tmp_path / ".claude" / "agents" / "flat.md").write_text(
        '---\nname: flat\ndescription: "Flat C"\ntools:\n  - Read\n---\n\n# C\n',
        encoding="utf-8",
    )
    (agents_dir / "rules" / "win.rule.md").write_bytes(
        b'---\r\ntrigger: always_on\r\ndescription: "Win"\r\n---\r\n\r\n# Sibling Edit\r\n'
    )
    win_c_before = claude_win.read_bytes()
    manifest_file = tmp_path / ".claude-mirror-manifest.json"
    manifest_before = manifest_file.read_text(encoding="utf-8")
    assert main(["--root", str(tmp_path), "--sync"]) != 0
    assert claude_win.read_bytes() == win_c_before
    assert manifest_file.read_text(encoding="utf-8") == manifest_before


def test_adding_tools_to_existing_inheriting_agent_propagates(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    (agents_dir / "agents" / "worker").mkdir(parents=True)
    (agents_dir / "rules").mkdir(parents=True)
    (agents_dir / "skills").mkdir(parents=True)
    agent_a = agents_dir / "agents" / "worker" / "agent.md"
    agent_a.write_text(
        '---\nname: worker\ndescription: "Inherit all"\n---\n\n# Worker\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    agent_c = tmp_path / ".claude" / "agents" / "worker" / "agent.md"
    assert "tools" not in parse_markdown(agent_c.read_text(encoding="utf-8")).fields

    # Add explicit tools: on .agents side -> propagates cleanly to .claude
    agent_a.write_text(
        '---\nname: worker\ndescription: "Scoped"\ntools:\n  - read_file\n---\n\n# Worker\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert parse_markdown(agent_c.read_text(encoding="utf-8")).fields["tools"] == [
        "Read",
        "Skill",
        "Glob",
        "Grep",
    ]
    assert main(["--root", str(tmp_path), "--check"]) == 0

    # Symmetrically, adding tools: on .claude side of another inheriting agent propagates to .agents
    (agents_dir / "agents" / "worker2").mkdir(parents=True)
    agent_a2 = agents_dir / "agents" / "worker2" / "agent.md"
    agent_a2.write_text(
        '---\nname: worker2\ndescription: "Inherit"\n---\n\n# W2\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    agent_c2 = tmp_path / ".claude" / "agents" / "worker2" / "agent.md"
    agent_c2.write_text(
        '---\nname: worker2\ndescription: "Scoped2"\ntools:\n  - Read\n---\n\n# W2\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert parse_markdown(agent_a2.read_text(encoding="utf-8")).fields["tools"] == ["read_file"]
    assert main(["--root", str(tmp_path), "--check"]) == 0


def test_yaml_multiline_quoted_escaped_flow_and_trailing_comments():
    raw = (
        "---\n"
        'name: worker # agent id\n'
        'description: "Line one\n'
        '  line two" # trailing note\n'
        'paths: ["a\\"b", "c,d"]\n'
        "---\n\n"
        "# Worker\n"
    )
    parsed = parse_markdown(raw)
    assert parsed.fields["name"] == "worker"
    assert parsed.fields["description"] == "Line one line two"
    assert parsed.fields["paths"] == ['a"b', "c,d"]


def test_corrupt_manifest_non_utf8_invalid_prefer_and_rule_stem(tmp_path: Path):
    agents_dir = tmp_path / ".agents"
    (agents_dir / "agents").mkdir(parents=True)
    (agents_dir / "rules").mkdir(parents=True)
    (agents_dir / "skills").mkdir(parents=True)

    # Fallback description for new .claude rule named rule-rules.rule.md without heading
    (tmp_path / ".claude" / "rules").mkdir(parents=True)
    (tmp_path / ".claude" / "rules" / "rule-rules.rule.md").write_text(
        "Plain body without heading.\n", encoding="utf-8"
    )
    assert main(["--root", str(tmp_path), "--sync"]) == 0
    assert 'description: "rule-rules"' in (
        agents_dir / "rules" / "rule-rules.rule.md"
    ).read_text(encoding="utf-8")

    # --prefer rejected with --check / --to-claude / --from-claude
    for flag in ("--check", "--to-claude", "--from-claude"):
        with pytest.raises(SystemExit) as exc:
            main(["--root", str(tmp_path), flag, "--prefer", "agents"])
        assert exc.value.code != 0

    # Corrupt manifest JSON fails cleanly with exit 1 (no unhandled traceback)
    manifest_file = tmp_path / ".claude-mirror-manifest.json"
    manifest_file.write_text("{broken json", encoding="utf-8")
    assert main(["--root", str(tmp_path), "--check"]) == 1

    # Restore valid manifest, then test invalid UTF-8 bytes in a rule fail cleanly with exit 1
    assert main(["--root", str(tmp_path), "--to-claude"]) == 0
    (agents_dir / "rules" / "rule-rules.rule.md").write_bytes(b"\xff\xfe\x00")
    assert main(["--root", str(tmp_path), "--sync"]) == 1


def test_rule_preserves_existing_lf_target_when_source_is_crlf():
    crlf_agents = (
        "---\r\n"
        "trigger: always_on\r\n"
        'description: "Win"\r\n'
        "---\r\n\r\n"
        "# Win Updated\r\n"
    )
    existing_lf_claude = "# Win Old\n"
    out = transform_rule_to_claude(crlf_agents, existing_claude_text=existing_lf_claude)
    assert out == "# Win Updated\n"
    assert "\r\n" not in out


def test_round2_minor_guards_multiline_flow_comment_target_unparsed_and_bad_manifest_entry(
    tmp_path: Path,
):
    # Multiline flow list with trailing comment + trailing-colon item quoting
    rule_raw = (
        "---\n"
        "paths: [\n"
        '  "**/*.py",\n'
        '  "**/*.ts"\n'
        "] # trailing comment\n"
        "---\n\n# Body\n"
    )
    parsed_rule = parse_markdown(rule_raw)
    assert parsed_rule.fields["paths"] == ["**/*.py", "**/*.ts"]
    rendered_colon = render_markdown([("tools", ["Note:"])], {}, "\n# B\n", "\n")
    assert '  - "Note:"\n' in rendered_colon

    # Existing target with unparsed nested tools block fails closed
    valid_a = '---\nname: a\ndescription: "D"\ntools:\n  - read_file\n---\n\n# A\n'
    bad_existing_c = '---\nname: a\ndescription: "D"\ntools:\n  nested:\n    - Read\n---\n\n# A\n'
    with pytest.raises(MirrorValidationError):
        transform_agent_to_claude(valid_a, existing_claude_text=bad_existing_c)

    # Malformed manifest entry value exits 1 cleanly instead of AttributeError
    (tmp_path / ".agents").mkdir()
    (tmp_path / ".claude").mkdir()
    manifest_file = tmp_path / ".claude-mirror-manifest.json"
    manifest_file.write_text('{"version": 1, "entries": {"rules/a.md": "bad"}}', encoding="utf-8")
    assert main(["--root", str(tmp_path), "--check"]) == 1


def test_dotted_quoted_keys_and_invalid_column0_yaml_fail_closed():
    raw = (
        "---\n"
        "name: worker\n"
        'description: "Worker"\n'
        "plugin.enabled: true\n"
        '"custom:meta": "kept"\n'
        "tools:\n"
        "  - Read\n"
        "---\n\n# Worker\n"
    )
    parsed = parse_markdown(raw)
    assert parsed.fields["name"] == "worker"
    assert parsed.fields["plugin.enabled"] == "true"
    assert parsed.fields["tools"] == ["Read"]
    assert '"custom:meta"' in parsed.raw_blocks

    # Round-trip through agent forward/reverse preserves both dotted and quoted keys without corrupting preceding keys
    agents_out = transform_agent_to_agents(raw)
    assert "version: 1.0.0\n" in agents_out
    assert "tools:\n  - read_file\n" in agents_out

    claude_roundtrip = transform_agent_to_claude(agents_out, existing_claude_text=raw)
    assert "plugin.enabled: true\n" in claude_roundtrip
    assert '"custom:meta": "kept"\n' in claude_roundtrip

    # Stray unindented non-key text at column 0 must fail closed rather than attaching to preceding key
    bad_col0 = (
        "---\n"
        "name: worker\n"
        "stray_unindented_text\n"
        'description: "Worker"\n'
        "---\n\n# Bad\n"
    )
    with pytest.raises(MirrorValidationError):
        parse_markdown(bad_col0)


def test_auto_discovers_repo_root_from_nested_cwd_over_script_parent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    (tmp_path / ".agents" / "rules").mkdir(parents=True)
    (tmp_path / ".agents" / "agents").mkdir(parents=True)
    (tmp_path / ".agents" / "skills").mkdir(parents=True)
    (tmp_path / ".agents" / "rules" / "core.rule.md").write_text(
        '---\ntrigger: always_on\ndescription: "Core"\n---\n\n# Core\n',
        encoding="utf-8",
    )
    nested = tmp_path / "src" / "pkg"
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)

    assert main(["--sync"]) == 0
    assert (tmp_path / ".claude-mirror-manifest.json").exists()
    assert (tmp_path / ".claude" / "rules" / "core.rule.md").exists()
    assert main(["--check"]) == 0


def test_manifest_override_and_missing_root_fails_closed(tmp_path: Path):
    repo = tmp_path / "repo"
    (repo / ".agents" / "rules").mkdir(parents=True)
    (repo / ".agents" / "agents").mkdir(parents=True)
    (repo / ".agents" / "skills").mkdir(parents=True)
    (repo / ".agents" / "rules" / "a.rule.md").write_text(
        '---\ntrigger: always_on\ndescription: "A"\n---\n\n# A\n',
        encoding="utf-8",
    )
    custom_manifest = tmp_path / "state" / "mirror.json"
    assert main(["--root", str(repo), "--manifest", str(custom_manifest), "--sync"]) == 0
    assert custom_manifest.exists()
    assert not (repo / ".claude-mirror-manifest.json").exists()
    assert main(["--root", str(repo), "--manifest", str(custom_manifest), "--check"]) == 0

    # Running packaged script directly from an empty directory without --root must fail closed
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "sync_claude_mirror.py"), "--check"],
        cwd=empty_dir,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "Could not locate a workspace root" in proc.stderr


def test_validate_enforces_agent_rule_and_skill_frontmatter_fields_and_typos(tmp_path: Path):
    def reset_valid():
        import shutil

        if tmp_path.exists():
            for child in list(tmp_path.iterdir()):
                if child.is_dir():
                    shutil.rmtree(child)
                else:
                    child.unlink()
        (tmp_path / ".agents" / "agents" / "helper").mkdir(parents=True)
        (tmp_path / ".agents" / "rules").mkdir(parents=True)
        (tmp_path / ".agents" / "skills" / "demo").mkdir(parents=True)
        (tmp_path / ".agents" / "agents" / "helper" / "agent.md").write_text(
            '---\nname: helper\ndescription: "Helper"\ntools:\n  - read_file\n---\n\n# Helper\n',
            encoding="utf-8",
        )
        (tmp_path / ".agents" / "rules" / "core.rule.md").write_text(
            '---\ntrigger: always_on\ndescription: "Core"\n---\n\n# Core\n',
            encoding="utf-8",
        )
        (tmp_path / ".agents" / "skills" / "demo" / "SKILL.md").write_text(
            '---\nname: demo\ndescription: "Demo skill"\n---\n\n# Demo\n',
            encoding="utf-8",
        )

    reset_valid()
    assert main(["--root", str(tmp_path), "--validate"]) == 0

    # 1. Agent name mismatch vs folder
    (tmp_path / ".agents" / "agents" / "helper" / "agent.md").write_text(
        '---\nname: wrong-name\ndescription: "Helper"\n---\n\n# Helper\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    # 2. Agent typo key (tool: instead of tools:)
    reset_valid()
    (tmp_path / ".agents" / "agents" / "helper" / "agent.md").write_text(
        '---\nname: helper\ndescription: "Helper"\ntool:\n  - read_file\n---\n\n# Helper\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    # 3. Claude agent invalid permissionMode / opposite model / invalid effort
    reset_valid()
    (tmp_path / ".claude" / "agents" / "helper").mkdir(parents=True)
    for bad_fm in (
        'name: helper\ndescription: "H"\npermissionMode: admin\n',
        'name: helper\ndescription: "H"\neffort: extreme\n',
        'name: helper\ndescription: "H"\nmaxTurns: 0\n',
        'name: helper\ndescription: "H"\nisolation: docker\n',
        'name: helper\ndescription: "H"\nbackground: maybe\n',
        'name: helper\ndescription: "H"\nmodel: flash\n',
    ):
        (tmp_path / ".claude" / "agents" / "helper" / "agent.md").write_text(
            f"---\n{bad_fm}---\n\n# Helper\n", encoding="utf-8"
        )
        assert main(["--root", str(tmp_path), "--validate"]) == 1

    # 4. Antigravity always_on rule with globs: & Claude rule with trigger:
    reset_valid()
    (tmp_path / ".agents" / "rules" / "core.rule.md").write_text(
        '---\ntrigger: always_on\nglobs: "*.py"\ndescription: "Core"\n---\n\n# Core\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    reset_valid()
    (tmp_path / ".claude" / "rules").mkdir(parents=True)
    (tmp_path / ".claude" / "rules" / "core.rule.md").write_text(
        '---\ntrigger: always_on\n---\n\n# Core\n', encoding="utf-8"
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    # 5. SKILL.md folder mismatch and typo key
    reset_valid()
    (tmp_path / ".agents" / "skills" / "demo" / "SKILL.md").write_text(
        '---\nname: other\ndescription: "Demo"\n---\n\n# Demo\n', encoding="utf-8"
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    reset_valid()
    (tmp_path / ".agents" / "skills" / "demo" / "SKILL.md").write_text(
        '---\nname: demo\ndescription: "Demo"\ntrigger: always_on\n---\n\n# Demo\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    # 6. Oversized (>64 char) agent name, non-scalar/empty model, opposite model on .agents/, invalid memory
    reset_valid()
    long_slug = "a" * 65
    (tmp_path / ".agents" / "agents" / f"{long_slug}.md").write_text(
        f'---\nname: {long_slug}\ndescription: "Too long"\n---\n\n# Long\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    reset_valid()
    for bad_agents_fm in (
        'name: helper\ndescription: "H"\nmodel: [sonnet]\n',
        'name: helper\ndescription: "H"\nmodel: ""\n',
        'name: helper\ndescription: "H"\nmodel: sonnet\n',
    ):
        (tmp_path / ".agents" / "agents" / "helper" / "agent.md").write_text(
            f"---\n{bad_agents_fm}---\n\n# Helper\n", encoding="utf-8"
        )
        assert main(["--root", str(tmp_path), "--validate"]) == 1
        assert main(["--root", str(tmp_path), "--sync"]) == 1

    reset_valid()
    (tmp_path / ".claude" / "agents" / "helper").mkdir(parents=True)
    for bad_claude_fm in (
        'name: helper\ndescription: "H"\nmodel:\n  - flash\n',
        'name: helper\ndescription: "H"\nmodel: ""\n',
        'name: helper\ndescription: "H"\nmemory: global\n',
    ):
        (tmp_path / ".claude" / "agents" / "helper" / "agent.md").write_text(
            f"---\n{bad_claude_fm}---\n\n# Helper\n", encoding="utf-8"
        )
        assert main(["--root", str(tmp_path), "--validate"]) == 1

    # 7. Flat <name>.md mismatch, .agents/ rule with paths:, non-scalar desc, .claude/ rule with empty paths
    reset_valid()
    (tmp_path / ".agents" / "agents" / "flat.md").write_text(
        '---\nname: other\ndescription: "Flat"\n---\n\n# Flat\n', encoding="utf-8"
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    reset_valid()
    (tmp_path / ".agents" / "rules" / "core.rule.md").write_text(
        '---\ntrigger: glob\nglobs: "*.py"\ndescription:\n  - not scalar\n---\n\n# Core\n',
        encoding="utf-8",
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    reset_valid()
    (tmp_path / ".claude" / "rules").mkdir(parents=True)
    (tmp_path / ".claude" / "rules" / "core.rule.md").write_text(
        "---\npaths: []\n---\n\n# Core\n", encoding="utf-8"
    )
    assert main(["--root", str(tmp_path), "--validate"]) == 1

    # 8. Unindented continuation line containing colons and escaped quotes in parse_markdown
    cont_doc = (
        '---\n'
        'name: worker\n'
        'description: "Hello \\"\n'
        'key_like: continuation"\n'
        '---\n\n# Worker\n'
    )
    parsed_cont = parse_markdown(cont_doc)
    assert parsed_cont.fields["name"] == "worker"
    assert "key_like: continuation" in parsed_cont.fields["description"]
