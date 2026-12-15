"""Parity and contract checks for the KTCT DeepSeek Harness preset.

The bundle in ``.dsh/ktct-lecturer`` is generated, not hand written: the persona prefix
is the agent body, the three always-on rule bodies, and a course resource index that
points at the live study workspace. These tests fail when any copy drifts from its
source or when the two deployed trees stop being byte-identical.
"""
from pathlib import Path

import pytest
import re
import yaml


ROOT = Path(__file__).resolve().parents[3]
LIBRARY = ROOT / "instructions/workspaces/archive/kinh-te-chinh-tri-mac-lenin"
LIVE = Path("G:/My Drive/02-modules/kinh-te-chinh-tri-mac-lenin")
BUNDLE = Path(".dsh/ktct-lecturer")
PATCH = BUNDLE / "cordis.patch.yml"
PACKAGE = BUNDLE / "package.json"

EXPECTED_PACKAGE = "@local/dsh-ktct-lecturer-config"
EXPECTED_PRESET_ID = "ktct-lecturer"
EXPECTED_PRESET_NAME = "KTCT Lecturer"
EXPECTED_ROW_ID = "preset-ktct-lecturer"

AGENT_SOURCE = Path(".agents/agents/ktct-lecturer/agent.md")
RULE_SOURCES = [
    Path(".agents/rules/chat-issue-presentation.rule.md"),
    Path(".agents/rules/core-collaboration-charter.rule.md"),
    Path(".agents/rules/knowledge-grounding-and-citation.rule.md"),
]
REFERENCE_SOURCES = [
    Path(".agents/agents/ktct-lecturer/references/pedagogy-and-practice.md"),
    Path(".agents/agents/ktct-lecturer/references/syllabus-map.md"),
]
TOOLKIT_SOURCE = Path(".agents/agents/ktct-lecturer/scripts/ktct_toolkit.py")
FORMAT_LOCK_MARKER = "# Format Lock (read before every assessment turn)"
PRE_SEND_MARKER = "# Pre-Send Gate for `ask_user_question`"
CONTRACT_MARKER = "# Toolkit Contract"
LIVE_ROOT_TEXT = "G:\\My Drive\\02-modules\\kinh-te-chinh-tri-mac-lenin"
INDEXED_PATHS = [
    "coursebook/coursebook.pdf",
    "coursebook/coursebook.md",
    "mcqs/nqc",
    "mcqs/465.pdf",
    "mcqs/689.pdf",
    "mcqs/1-6.pdf",
    "knowledge-logs/chapter1.md",
    "knowledge-logs/chapter6.md",
    "knowledge-logs/review-queue.json",
    ".agents/agents/ktct-lecturer/references/pedagogy-and-practice.md",
    ".agents/agents/ktct-lecturer/references/syllabus-map.md",
    ".agents/agents/ktct-lecturer/scripts/ktct_toolkit.py",
    ".agents/agents/ktct-lecturer/tests",
]
MIRRORED = [Path("AGENTS.md"), PACKAGE, PATCH]

# The union of the shipped standard and cordis (Creator) presets, identical to the
# directive-architect preset. The persona row is checked separately because its body
# differs; the PTC executor stays out so direct tool calls remain the executor.
EXPECTED_PLUGIN_NAMES = [
    "@deepseek-ai/dsh-persona",
    "@deepseek-ai/dsh-agent-instructions",
    "@deepseek-ai/dsh-time-context",
    "@deepseek-ai/dsh-tool-bash",
    "@deepseek-ai/dsh-tool-pwsh",
    "@deepseek-ai/dsh-tool-fs",
    "@deepseek-ai/dsh-tool-fs-search",
    "@deepseek-ai/dsh-tool-jobs",
    "@deepseek-ai/dsh-tool-schedule",
    "@deepseek-ai/dsh-skill-filesystem",
    "@deepseek-ai/dsh-tool-skill",
    "@deepseek-ai/dsh-command-goal",
    "@deepseek-ai/dsh-tool-goal",
    "cordis:group",
    "cordis:group",
    "cordis:group",
    "@deepseek-ai/dsh-tool-ask-user",
    "@deepseek-ai/dsh-tool-todo",
    "@deepseek-ai/dsh-tool-web",
    "@deepseek-ai/dsh-tool-cordis",
    "@deepseek-ai/dsh-tool-present",
    "@deepseek-ai/dsh-tool-office",
    "@deepseek-ai/dsh-plugin-manager/tools",
    "@deepseek-ai/dsh-plugin-market/tools",
]

needs_live = pytest.mark.skipif(not LIVE.is_dir(), reason="live workspace unavailable")


class PatchLoader(yaml.SafeLoader):
    """SafeLoader that tolerates Cordis ``!!js`` expression scalars."""


def _construct_js(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


PatchLoader.add_multi_constructor("tag:yaml.org,2002:", _construct_js)


def _body(path):
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        return text.strip("\n")
    closing = next(i for i, line in enumerate(lines[1:], start=1) if line == "---")
    return "\n".join(lines[closing + 1:]).strip("\n")


def _patch_text():
    return (LIBRARY / PATCH).read_text(encoding="utf-8")


def _preset():
    data = yaml.load(_patch_text(), Loader=PatchLoader)
    assert isinstance(data, list) and len(data) == 1, "patch must hold one operation"
    rows = data[0]["insert"]
    assert len(rows) == 1, "insert must declare exactly one preset"
    return rows[0]


def _plugins():
    return _preset()["config"]["plugins"]


def _prefix():
    return _plugins()[0]["config"]["prefix"]


def test_dsh_folder_holds_only_the_bundle():
    base = LIBRARY / ".dsh"
    assert sorted(p.name for p in base.iterdir()) == ["ktct-lecturer"], "unexpected .dsh content"
    assert sorted(p.name for p in (LIBRARY / BUNDLE).iterdir()) == ["cordis.patch.yml", "package.json"]


def test_package_manifest_points_at_the_patch():
    package = yaml.safe_load((LIBRARY / PACKAGE).read_text(encoding="utf-8"))
    assert package["name"] == EXPECTED_PACKAGE
    assert package["private"] is True
    assert package["dsh"]["bundle"]["patch"] == "./cordis.patch.yml"
    assert (LIBRARY / BUNDLE / "cordis.patch.yml").is_file()


def test_preset_contract_names_the_lecturer():
    row, config = _preset(), _preset()["config"]
    assert row["id"] == EXPECTED_ROW_ID
    assert row["name"] == "@deepseek-ai/dsh-agent-preset"
    assert config["id"] == EXPECTED_PRESET_ID
    assert config["name"] == EXPECTED_PRESET_NAME
    assert isinstance(config["order"], int)
    assert config["description"]


def test_plugin_rows_copy_the_full_union():
    plugins = _plugins()
    ids = [plugin["id"] for plugin in plugins]
    assert len(ids) == len(set(ids)), "plugin ids must be unique"
    assert [plugin["name"] for plugin in plugins] == EXPECTED_PLUGIN_NAMES
    assert set(plugins[0]["config"]) == {"prefix"}
    assert set(plugins[1]["config"]) == {"maxBytes"}


def test_persona_opens_with_the_format_lock():
    prefix = _prefix()
    assert prefix.startswith(FORMAT_LOCK_MARKER), "the format lock must be read first"
    assert "`Fill-in-blank`" in prefix, "the lock must name the forbidden format"
    assert "`Multi-select MCQ` only" in prefix


def test_persona_carries_the_pre_send_gate():
    prefix = _prefix()
    assert PRE_SEND_MARKER in prefix, "the pre-send gate must be present"
    assert "verify all four" in prefix
    assert "`điền từ`" in prefix, "the gate must name the Vietnamese fill-in phrasing"


def test_persona_starts_with_the_agent_body_after_the_lock():
    agent_body = _body(LIBRARY / AGENT_SOURCE)
    prefix = _prefix()
    assert agent_body in prefix, "persona must embed the unmodified agent body"
    assert prefix.count(agent_body) == 1
    assert prefix.index(agent_body) < prefix.index("# Workspace Rules (always-on)")


def test_persona_embeds_each_reference_body():
    prefix = _prefix()
    for source in REFERENCE_SOURCES:
        body = _body(LIBRARY / source)
        assert prefix.count(body) == 1, f"{source} must be embedded exactly once"


def _toolkit_commands():
    text = (LIBRARY / TOOLKIT_SOURCE).read_text(encoding="utf-8")
    parsers = dict(re.findall(r"(\w+) = sub\.add_parser\(\"([^\"]+)\"", text))
    return {
        name: re.findall(rf"{re.escape(variable)}\.add_argument\(\s*\"(--[a-z0-9-]+)\"", text)
        for variable, name in parsers.items()
    }


def test_toolkit_contract_lists_every_command_and_flag():
    prefix = _prefix()
    commands = _toolkit_commands()
    assert len(commands) >= 13, f"expected 13 commands, parsed {sorted(commands)}"
    assert CONTRACT_MARKER in prefix
    for command, flags in commands.items():
        assert f"\n## {command}\n" in prefix, f"contract omits command {command}"
        missing = [flag for flag in flags if flag not in prefix]
        assert missing == [], f"contract omits {command} flags {missing}"
    assert prefix.count("JSON:") >= len(commands), "every command needs an output shape"


def test_persona_embeds_each_rule_body_once_in_order():
    prefix = _prefix()
    positions = []
    for source in RULE_SOURCES:
        body = _body(LIBRARY / source)
        assert prefix.count(body) == 1, f"{source} must appear exactly once"
        positions.append(prefix.index(body))
    assert positions == sorted(positions), "rule bodies must keep the declared order"


def test_persona_points_at_the_live_workspace_not_the_library():
    prefix = _prefix()
    assert LIVE_ROOT_TEXT in prefix, "persona must name the live workspace root"
    assert str(LIBRARY) not in prefix, "persona must not name the library path"


def test_persona_indexes_every_course_resource():
    prefix = _prefix()
    missing = [rel for rel in INDEXED_PATHS if rel not in prefix]
    assert missing == [], f"index omits {missing}"


@needs_live
def test_indexed_paths_exist_in_the_live_workspace():
    missing = [rel for rel in INDEXED_PATHS if not (LIVE / rel).exists()]
    assert missing == [], f"live workspace lacks {missing}"


@needs_live
def test_toolkit_source_is_mirrored():
    library_text = (LIBRARY / TOOLKIT_SOURCE).read_text(encoding="utf-8")
    live_text = (LIVE / TOOLKIT_SOURCE).read_text(encoding="utf-8")
    assert library_text == live_text, "the contract was generated from a diverged toolkit"


@needs_live
@pytest.mark.parametrize("relative", MIRRORED)
def test_live_mirror_is_byte_identical(relative):
    library_file, live_file = LIBRARY / relative, LIVE / relative
    assert live_file.is_file(), f"live workspace has no {relative}"
    assert library_file.read_bytes() == live_file.read_bytes(), f"{relative} drifted"


def test_patch_encoding_is_plain_lf_utf8():
    raw = (LIBRARY / PATCH).read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "patch must not start with a BOM"
    assert b"\r\n" not in raw, "patch must use LF endings"
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n"), "patch needs one trailing newline"


def test_no_dsh_entry_file_is_deployed():
    assert not (LIBRARY / ".dsh/AGENTS.md").exists(), "the .dsh folder carries no entry file"
    assert not (LIVE / ".dsh/AGENTS.md").exists(), "the live .dsh folder carries no entry file"


@needs_live
def test_root_entry_file_is_mirrored_and_harness_neutral():
    library_text = (LIBRARY / "AGENTS.md").read_text(encoding="utf-8")
    assert library_text == (LIVE / "AGENTS.md").read_text(encoding="utf-8")
    for harness in ("Antigravity", "DeepSeek Harness", "Codex"):
        assert harness in library_text, f"entry file omits {harness}"
