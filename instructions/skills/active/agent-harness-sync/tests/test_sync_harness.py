import hashlib
import importlib
import itertools
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest


CLI = Path(__file__).resolve().parents[1] / "scripts" / "sync_harness.py"
AGENTS = ".agents/agents/reviewer/agent.md"
CLAUDE = ".claude/agents/reviewer.md"
CODEX = ".codex/agents/other-name.toml"
MARKDOWN = '---\nname: reviewer\ndescription: Review work\n---\nCheck "quoted" paths.\n'
TOML = 'name = "reviewer"\ndescription = "Review work"\ndeveloper_instructions = \'Check "quoted" paths.\'\nmodel = "custom"\n'


def put(root, rel, data):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode())
    return path


def cli(root, *args, ok=True):
    proc = subprocess.run([sys.executable, str(CLI), *args, "--root", str(root)],
                          capture_output=True, text=True)
    assert (proc.returncode == 0) == ok, proc.stderr
    return json.loads(proc.stdout) if ok else proc.stderr


def signature(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def fixture_evidence(choice):
    """Declare synthetic mapping evidence for behavior fixtures, never production use."""
    targets = [item["path"] for item in choice.get("targets", [])]
    targets += [choice[key] for key in ("source", "target") if key in choice]
    return dict(choice, mapping_evidence=[dict(
        target=target, fields=["*"], status="documentation-verified",
        reference="synthetic test fixture, not vendor or runtime evidence",
        source_version="fixture", target_version="fixture", scope="isolated test workspace",
    ) for target in dict.fromkeys(targets)])


def fixture_decisions(decisions):
    return dict(decisions, changes=[fixture_evidence(choice) for choice in decisions["changes"]])


def decision(root, source, target, **extra):
    return fixture_evidence(dict(source=source, target=target, source_hash=signature(root / source),
                                 target_hash=signature(root / target), **extra))


def apply(root, *choices, ok=True):
    file = put(root, "choices.json", json.dumps({"systems": ["agents", "claude", "codex"],
                                                 "changes": [fixture_evidence(choice) for choice in choices]}))
    return cli(root, "apply", "--decisions", str(file), ok=ok)


def apply_vscode(root, source, target, ok=True, **options):
    choice = decision(root, source, target, **options)
    file = put(root, "choices.json", json.dumps({
        "systems": ["agents", "vscode"], "changes": [choice],
    }))
    return cli(root, "apply", "--decisions", str(file), ok=ok)


def apply_targets(root, source, targets, systems, ok=True, **options):
    choice = dict(
        source=source,
        source_hash=signature(root / source),
        targets=[{"path": target, "hash": signature(root / target)} for target in targets],
        **options,
    )
    file = put(root, "choices.json", json.dumps({"systems": systems, "changes": [fixture_evidence(choice)]}))
    return cli(root, "apply", "--decisions", str(file), ok=ok)


def test_inspect_shared_and_missing_baseline(tmp_path):
    skill = ".agents/skills/demo/SKILL.md"
    put(tmp_path, skill, "---\nname: demo\ndescription: Example\n---\n")
    report = cli(tmp_path, "inspect")
    assert report["files"][skill]["systems"] == ["agents", "codex"]
    assert report["files"][skill]["status"] == "unbased"
    assert not (tmp_path / ".agent-harness-sync.json").exists()


def test_inspect_vscode_customizations_with_existing_manifest(tmp_path):
    state = {"version": 1, "systems": ["agents", "claude"],
             "files": {}, "partial": {}}
    put(tmp_path, ".agent-harness-sync.json", json.dumps(state))
    agent = ".github/agents/reviewer.agent.md"
    rule = ".github/instructions/docs.instructions.md"
    guidance = ".github/copilot-instructions.md"
    put(tmp_path, agent, MARKDOWN)
    put(tmp_path, rule, "---\napplyTo: 'docs/**'\n---\nRead docs.\n")
    put(tmp_path, guidance, "Project guidance.\n")
    report = cli(tmp_path, "inspect")
    assert report["systems"] == ["agents", "claude"]
    assert "vscode" in report["present"]
    for path in (agent, rule, guidance):
        assert report["files"][path]["systems"] == ["vscode"]
        assert report["files"][path]["status"] == "unbased"


def test_unverified_vscode_always_on_conversion_does_not_write(tmp_path):
    target = ".github/instructions/docs.instructions.md"
    source = ".agents/rules/docs.rule.md"
    put(tmp_path, source, "---\ntrigger: always_on\n---\nRead docs.\n")
    choices = {"systems": ["agents", "vscode"],
               "changes": [decision(tmp_path, source, target)]}
    file = put(tmp_path, "choices.json", json.dumps(choices))
    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)
    assert "unverified" in error.lower()
    assert not (tmp_path / target).exists()


def test_inspect_vscode_skill_package_includes_resources(tmp_path):
    skill = ".github/skills/demo/SKILL.md"
    resource = ".github/skills/demo/references/guide.md"
    put(tmp_path, skill, "---\nname: demo\ndescription: Example\n---\n")
    put(tmp_path, resource, "Supporting guide.\n")

    report = cli(tmp_path, "inspect")

    assert "vscode" in report["present"]
    for path in (skill, resource):
        assert report["files"][path]["systems"] == ["vscode"]
        assert report["files"][path]["status"] == "unbased"


def test_unverified_vscode_skill_conversion_does_not_write(tmp_path):
    source = ".agents/skills/demo/SKILL.md"
    target = ".github/skills/demo/SKILL.md"
    put(tmp_path, source, "---\nname: demo\ndescription: Example\n---\n")
    choices = {"systems": ["agents", "vscode"],
               "changes": [decision(tmp_path, source, target)]}
    file = put(tmp_path, "choices.json", json.dumps(choices))

    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)

    assert "unverified" in error.lower()
    assert not (tmp_path / target).exists()


def test_vscode_agent_roundtrip_preserves_platform_model(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".github/agents/reviewer.agent.md"
    put(tmp_path, source, MARKDOWN)

    apply_vscode(tmp_path, source, target)
    target_text = (tmp_path / target).read_text()
    assert target_text.startswith(
        '---\nname: reviewer\ndescription: "Review work"\n---\n'
    )
    assert "developer_instructions:" not in target_text
    assert "version:" not in target_text

    vscode_text = (tmp_path / target).read_text()
    vscode_text = vscode_text.replace(
        'description: "Review work"\n', 'description: "Review tests"\nmodel: custom\n'
    ).replace('Check "quoted" paths.', "Write tests.")
    (tmp_path / target).write_text(vscode_text)
    apply_vscode(tmp_path, target, source, fields=["description", "developer_instructions"])
    assert 'description: "Review tests"' in (tmp_path / source).read_text()
    assert "Write tests." in (tmp_path / source).read_text()
    assert "model:" not in (tmp_path / source).read_text()


def test_vscode_model_is_preserved_when_common_field_changes(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".github/agents/reviewer.agent.md"
    put(tmp_path, source, MARKDOWN)
    apply_vscode(tmp_path, source, target)
    vscode_text = (tmp_path / target).read_text().replace(
        'description: "Review work"\n', 'description: "Review work"\nmodel: custom\n'
    )
    (tmp_path / target).write_text(vscode_text)
    source_text = (tmp_path / source).read_text().replace(
        "description: Review work", "description: Follow-up review"
    )
    (tmp_path / source).write_text(source_text)
    apply_vscode(tmp_path, source, target, fields=["description"])
    target_text = (tmp_path / target).read_text()
    assert 'description: "Follow-up review"' in target_text
    assert "model: custom" in target_text
    assert 'Check "quoted" paths.' in target_text


def test_vscode_agent_conversion_blocks_unmapped_tool_restrictions(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".github/agents/reviewer.agent.md"
    put(tmp_path, source, MARKDOWN.replace(
        "description:", "tools:\n  - run_command\ndescription:"
    ))

    error = apply_vscode(tmp_path, source, target, ok=False)

    assert "restriction" in error.lower()
    assert not (tmp_path / target).exists()


def test_vscode_agent_merge_preserves_destination_fields(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".github/agents/reviewer.agent.md"
    put(tmp_path, source, MARKDOWN)
    put(tmp_path, target, MARKDOWN.replace(
        "Review work", "VS Code edit"
    ).replace('Check "quoted" paths.', "Keep this local instruction."))

    apply_vscode(tmp_path, source, target, fields=["description"],
                 merged_fields={"description": "Reviewed merge"})

    target_text = (tmp_path / target).read_text()
    assert 'description: "Reviewed merge"' in target_text
    assert "Keep this local instruction." in target_text


def test_github_workflows_alone_do_not_indicate_vscode_configuration(tmp_path):
    put(tmp_path, ".github/workflows/build.yml", "name: build\n")
    report = cli(tmp_path, "inspect")
    assert "vscode" not in report["present"]


@pytest.mark.parametrize("source,target", list(itertools.permutations([AGENTS, CLAUDE, CODEX], 2)))
def test_agent_roundtrip(tmp_path, source, target):
    put(tmp_path, source, TOML if source == CODEX else MARKDOWN)
    apply(tmp_path, decision(tmp_path, source, target))
    dest = tmp_path / target
    assert "reviewer" in dest.read_text()
    dest.write_text(dest.read_text().replace("Review work", "Review tests"))
    apply(tmp_path, decision(tmp_path, target, source, fields=["description"]))
    assert "Review tests" in (tmp_path / source).read_text()
    if source == CODEX:
        assert tomllib.loads((tmp_path / source).read_text())["model"] == "custom"


def test_apply_stale_and_permissions(tmp_path):
    source = put(tmp_path, CLAUDE, MARKDOWN)
    choice = decision(tmp_path, CLAUDE, CODEX)
    source.write_text(MARKDOWN.replace("name:", "permissionMode: plan\nname:"))
    assert "changed" in apply(tmp_path, choice, ok=False)
    assert "restriction" in apply(tmp_path, decision(tmp_path, CLAUDE, CODEX), ok=False)
    assert not (tmp_path / CODEX).exists()


def test_apply_skill_and_reviewed_guidance(tmp_path):
    src = ".claude/skills/demo/scripts/sample.py"
    dst = ".agents/skills/demo/scripts/sample.py"
    put(tmp_path, src, "print(1)")
    apply(tmp_path, decision(tmp_path, src, dst))
    assert (tmp_path / dst).read_text() == "print(1)"
    rule = ".agents/rules/docs.rule.md"
    put(tmp_path, rule, "---\ntrigger: always_on\n---\nRead docs.")
    put(tmp_path, "AGENTS.md", "# My project\n")
    merged = "# My project\n\nRead docs.\n"
    apply(tmp_path, decision(tmp_path, rule, "AGENTS.md", content=merged))
    assert (tmp_path / "AGENTS.md").read_text() == merged


def test_delete_requires_explicit_confirmation(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    apply(tmp_path, decision(tmp_path, CLAUDE, AGENTS))
    (tmp_path / CLAUDE).unlink()
    item = decision(tmp_path, CLAUDE, AGENTS, action="delete")
    assert "confirm_delete" in apply(tmp_path, item, ok=False)
    apply(tmp_path, dict(item, confirm_delete=True))
    assert not (tmp_path / AGENTS).exists()


def test_recover_pending_after_external_edit(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    put(tmp_path, AGENTS, MARKDOWN.replace("Review work", "Old text"))
    original = decision(tmp_path, CLAUDE, AGENTS)
    token = hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest()
    state = {"version": 1, "systems": ["agents", "claude"], "files": {},
             "pending": {"token": token, "target": AGENTS, "result_hash": "interrupted"}}
    put(tmp_path, ".agent-harness-sync.json", json.dumps(state))
    put(tmp_path, AGENTS, MARKDOWN.replace("Review work", "Concurrent edit"))
    assert cli(tmp_path, "inspect")["pending"]["token"] == token
    apply(tmp_path, decision(tmp_path, CLAUDE, AGENTS, supersedes=token))
    assert "Review work" in (tmp_path / AGENTS).read_text()


def test_inspect_semantic_and_git(tmp_path):
    root = tmp_path
    put(root, CLAUDE, MARKDOWN)
    apply(root, decision(root, CLAUDE, CODEX))
    path = root / CODEX
    path.write_bytes(b"# formatted\n" + path.read_bytes())
    item = cli(root, "inspect", "--history", CODEX)
    assert item["files"][CODEX]["semantic_status"] == "equivalent"
    assert item["history"][CODEX]["commits"] is None


def test_legacy_manifest_hash(tmp_path):
    put(tmp_path, AGENTS, MARKDOWN)
    put(tmp_path, ".claude-mirror-manifest.json", json.dumps({"version": 1, "entries": {
        "agents/reviewer/agent.md": {"agents_path": AGENTS, "claude_path": CLAUDE,
                                    "agents_sha256": signature(tmp_path / AGENTS), "claude_sha256": "abc"}
    }}))
    report = cli(tmp_path, "inspect")
    assert report["files"][AGENTS]["status"] == "unchanged"
    assert report["files"][CLAUDE]["hash"] is None


def test_replay_without_changes(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    choices = decision(tmp_path, CLAUDE, CODEX)
    apply(tmp_path, choices)
    state = (tmp_path / ".agent-harness-sync.json").read_bytes()
    assert apply(tmp_path, choices)["changed"] == []
    assert (tmp_path / ".agent-harness-sync.json").read_bytes() == state


def test_independent_partial_receipts(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    put(tmp_path, CODEX, TOML)
    for key in ["description", "developer_instructions"]:
        apply(tmp_path, decision(tmp_path, CLAUDE, CODEX, fields=[key]))
    records = cli(tmp_path, "inspect")["partial"][CLAUDE + " -> " + CODEX]
    assert set(records) == {"description", "developer_instructions"}


def test_inherited_permission_review(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    put(tmp_path, ".claude/settings.json", '{"permissions":{"deny":["Bash"]}}')
    choice = decision(tmp_path, CLAUDE, CODEX)
    assert "restriction" in apply(tmp_path, choice, ok=False)
    assert not (tmp_path / CODEX).exists()


def test_independent_items_continue_after_restriction(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN.replace("name:", "permissionMode: plan\nname:"))
    src = ".claude/skills/demo/sample.txt"
    dst = ".agents/skills/demo/sample.txt"
    put(tmp_path, src, "approved")
    apply(tmp_path, decision(tmp_path, CLAUDE, CODEX), decision(tmp_path, src, dst), ok=False)
    assert (tmp_path / dst).read_text() == "approved"


def test_guidance_cannot_create_command_policy(tmp_path):
    src = ".agents/rules/docs.rule.md"
    put(tmp_path, src, "---\ntrigger: always_on\n---\nReview changes.")
    dst = ".codex/rules/docs.rules"
    assert "policy" in apply(tmp_path, decision(tmp_path, src, dst, content="invalid"), ok=False)
    assert not (tmp_path / dst).exists()


def test_hook_requires_structure(tmp_path):
    src = ".claude/settings.json"
    put(tmp_path, src, '{"hooks":{}}')
    dst = ".codex/hooks.json"
    assert "hooks" in apply(tmp_path, decision(tmp_path, src, dst, content="[]"), ok=False)
    assert not (tmp_path / dst).exists()


def test_three_system_fanout_and_scoped_preference(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    apply(tmp_path, decision(tmp_path, CLAUDE, CODEX), decision(tmp_path, CLAUDE, AGENTS))
    put(tmp_path, AGENTS, MARKDOWN.replace("Review work", "Repository requirement"))
    put(tmp_path, CODEX, TOML.replace('Check "quoted" paths.', "Run verified checks."))
    apply(tmp_path, decision(tmp_path, AGENTS, CLAUDE, fields=["description"]))
    apply(tmp_path, decision(tmp_path, CODEX, CLAUDE, fields=["developer_instructions"]))
    merged = (tmp_path / CLAUDE).read_text()
    assert "Repository requirement" in merged and "Run verified checks." in merged
    assert cli(tmp_path, "inspect")["systems"] == ["agents", "claude", "codex"]


def test_resume_verified_write_after_crash(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(CLI.parent))
    import sync_harness as sync

    put(tmp_path, CLAUDE, MARKDOWN)
    choices = {"systems": ["claude", "codex"], "changes": [decision(tmp_path, CLAUDE, CODEX)]}
    original = sync.save_state

    def stop_before_commit(root, state):
        if "pending" not in state:
            raise OSError("injected interruption")
        original(root, state)

    with monkeypatch.context() as context:
        context.setattr(sync, "save_state", stop_before_commit)
        with pytest.raises(OSError, match="interruption"):
            sync.apply_decisions(tmp_path, fixture_decisions(choices))
    before = (tmp_path / CODEX).read_bytes()
    assert sync.apply_decisions(tmp_path, fixture_decisions(choices)) == {"changed": []}
    assert (tmp_path / CODEX).read_bytes() == before
    assert cli(tmp_path, "inspect")["pending"] is None


def test_codex_identity_collision(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    put(tmp_path, CODEX, TOML)
    duplicate = ".codex/agents/new-name.toml"
    assert "Duplicate" in apply(tmp_path, decision(tmp_path, CLAUDE, duplicate), ok=False)
    assert not (tmp_path / duplicate).exists()


def test_reviewed_command_policy_pair(tmp_path):
    permissions = ".claude/settings.json"
    policy = ".codex/rules/review.rules"
    put(tmp_path, permissions, '{"permissions":{"ask":["git status"]},"other":"keep"}')
    body = 'prefix_rule(pattern=["git", "status"], decision="prompt")\n'
    apply(tmp_path, decision(tmp_path, permissions, policy, content=body))
    assert (tmp_path / policy).read_text() == body
    reverse = '{"permissions":{"ask":["git status"]},"other":"keep"}'
    apply(tmp_path, decision(tmp_path, policy, permissions, content=reverse))
    assert json.loads((tmp_path / permissions).read_text())["other"] == "keep"
    assert "policy" in apply(tmp_path, decision(tmp_path, permissions, policy, content="garbage()"), ok=False)


def test_reviewed_restriction_loss_is_explicit_and_scoped(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN.replace("name:", "permissionMode: plan\nname:"))
    apply(tmp_path, decision(tmp_path, CLAUDE, CODEX, accepted_unmapped=["permissionMode"]))
    assert "permissionMode" not in (tmp_path / CODEX).read_text()
    assert "permissionMode" in (tmp_path / CLAUDE).read_text()


def test_merge_passages_with_two_verified_sources(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    put(tmp_path, AGENTS, MARKDOWN.replace("Check", "Record"))
    put(tmp_path, CODEX, TOML)
    text = 'Check "quoted" paths.\nRecord evidence.\n'
    choice = decision(tmp_path, CLAUDE, CODEX, fields=["developer_instructions"],
                      merged_fields={"developer_instructions": text},
                      inputs={AGENTS: signature(tmp_path / AGENTS)})
    apply(tmp_path, choice)
    assert tomllib.loads((tmp_path / CODEX).read_text())["developer_instructions"] == text
    put(tmp_path, AGENTS, MARKDOWN)
    assert "changed" in apply(tmp_path, choice, ok=False)


def test_selected_hook_and_handler(tmp_path):
    src = ".claude/settings.json"
    settings = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python handler.py"}]}]}}
    put(tmp_path, src, json.dumps(settings))
    script = ".claude/hooks/handler.py"
    code = "print('selected handler')\n"
    put(tmp_path, script, code)
    dst = ".codex/hooks/handler.py"
    settings["hooks"]["SessionStart"][0]["hooks"][0]["command"] = "python .codex/hooks/handler.py"
    apply(tmp_path, decision(tmp_path, script, dst, content=code),
          decision(tmp_path, src, ".codex/hooks.json", content=json.dumps(settings)))
    proc = subprocess.run([sys.executable, dst], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert proc.stdout.strip() == "selected handler"


def test_git_commit_diff_and_untracked(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    tracked = put(tmp_path, CLAUDE, MARKDOWN)
    subprocess.run(["git", "-C", str(tmp_path), "add", CLAUDE], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Fixture", "-c",
                    "user.email=fixture@example.invalid", "commit", "-qm", "baseline"], check=True)
    tracked.write_text(MARKDOWN.replace("Review work", "Working tree"))
    put(tmp_path, CODEX, TOML)
    info = cli(tmp_path, "inspect", "--history", CLAUDE, "--history", CODEX)["history"]
    assert "baseline" in info[CLAUDE]["commits"]
    assert "Working tree" in info[CLAUDE]["diff"]
    assert "??" in info[CODEX]["status"]


def load_adapter(name, monkeypatch):
    monkeypatch.syspath_prepend(str(CLI.parent))
    module_path = CLI.parent / "adapters" / f"{name}.py"
    if not module_path.is_file():
        pytest.fail(f"{name} adapter is not implemented")
    module = importlib.import_module(f"adapters.{name}")
    contract = importlib.import_module("adapter_contract")
    return module.ADAPTER, contract


def test_agents_adapter_discovers_shared_skill_owners(tmp_path, monkeypatch):
    skill = ".agents/skills/demo/SKILL.md"
    put(tmp_path, skill, "---\nname: demo\ndescription: Example\n---\n")
    adapter, _ = load_adapter("agents", monkeypatch)

    discovered = {ref.path: ref for ref in adapter.discover(tmp_path)}

    assert discovered[skill].kind == "skill"
    assert discovered[skill].owners == ("agents", "codex")


def test_claude_adapter_round_trips_verified_fields(tmp_path, monkeypatch):
    adapter, contract = load_adapter("claude", monkeypatch)
    ref = contract.ArtifactRef(CLAUDE, "agent", ("claude",))
    normalized = adapter.normalize(ref, MARKDOWN.encode())

    rendered = adapter.render(ref, normalized, None)
    adapter.validate(ref, rendered)

    assert normalized.identity == "reviewer"
    assert normalized.fields == {
        "name": "reviewer",
        "description": "Review work",
        "developer_instructions": 'Check "quoted" paths.\n',
    }


def test_claude_adapter_discovers_root_guidance(tmp_path, monkeypatch):
    put(tmp_path, "CLAUDE.md", "Project instructions.")
    adapter, _ = load_adapter("claude", monkeypatch)

    discovered = {ref.path: ref for ref in adapter.discover(tmp_path)}

    assert discovered["CLAUDE.md"].kind == "guidance"


def test_vscode_adapter_preserves_destination_owned_fields(monkeypatch):
    adapter, contract = load_adapter("vscode", monkeypatch)
    ref = contract.ArtifactRef(".github/agents/reviewer.agent.md", "agent", ("vscode",))
    artifact = contract.NormalizedArtifact(
        "agent",
        "reviewer",
        {
            "name": "reviewer",
            "description": "Updated review",
            "developer_instructions": "Write focused tests.\n",
        },
        None,
    )
    existing = MARKDOWN.replace(
        "description: Review work", "description: Review work\nmodel: custom"
    ).encode()

    rendered = adapter.render(ref, artifact, existing)
    adapter.validate(ref, rendered)

    assert b"model: custom" in rendered
    assert b'description: "Updated review"' in rendered
    assert b"Write focused tests." in rendered


def test_skill_resource_payload_is_copied_byte_for_byte(monkeypatch):
    adapter, contract = load_adapter("claude", monkeypatch)
    ref = contract.ArtifactRef(
        ".claude/skills/demo/scripts/tool.bin", "skill", ("claude",)
    )
    raw = b"\x00\xffresource\r\n"

    normalized = adapter.normalize(ref, raw)
    rendered = adapter.render(ref, normalized, None)

    assert rendered == raw


def test_vscode_adapter_rejects_unverified_rule_and_skill_mappings(monkeypatch):
    adapter, contract = load_adapter("vscode", monkeypatch)
    refs = (
        contract.ArtifactRef(
            ".github/instructions/docs.instructions.md", "rule", ("vscode",)
        ),
        contract.ArtifactRef(
            ".github/skills/demo/SKILL.md", "skill", ("vscode",)
        ),
    )

    for ref in refs:
        with pytest.raises(ValueError, match="unverified"):
            adapter.validate(ref, b"")


def test_codex_adapter_preserves_platform_owned_fields(monkeypatch):
    adapter, contract = load_adapter("codex", monkeypatch)
    ref = contract.ArtifactRef(CODEX, "agent", ("codex",))
    normalized = adapter.normalize(ref, TOML.encode())
    existing = TOML.replace('model = "custom"', 'model = "destination-model"').encode()

    rendered = adapter.render(ref, normalized, existing)
    adapter.validate(ref, rendered)

    assert tomllib.loads(rendered.decode())["model"] == "destination-model"
    assert normalized.identity == "reviewer"


def test_codex_adapter_rejects_unmapped_restrictions(monkeypatch):
    adapter, contract = load_adapter("codex", monkeypatch)
    ref = contract.ArtifactRef(CODEX, "agent", ("codex",))
    restricted = TOML.replace('model = "custom"', 'sandbox_mode = "danger-full-access"')

    with pytest.raises(ValueError, match="Unverified"):
        adapter.validate(ref, restricted.encode())


def test_codex_identity_collision_is_rejected(tmp_path, monkeypatch):
    adapter, _ = load_adapter("codex", monkeypatch)
    put(tmp_path, CODEX, TOML)
    put(tmp_path, ".codex/agents/duplicate.toml", TOML)

    with pytest.raises(ValueError, match="Duplicate Codex agent identity"):
        adapter.discover(tmp_path)


def load_sync_module(monkeypatch):
    monkeypatch.syspath_prepend(str(CLI.parent))
    return importlib.import_module("sync_harness"), importlib.import_module("adapter_contract")


def test_inspect_uses_discovered_adapters_not_static_systems(tmp_path, monkeypatch):
    sync, contract = load_sync_module(monkeypatch)
    ref = contract.ArtifactRef("custom/config.txt", "guidance", ("custom",))
    (tmp_path / ref.path).parent.mkdir(parents=True)
    (tmp_path / ref.path).write_text("Project config")
    adapter = type("FixtureAdapter", (), {
        "system_id": "custom",
        "discover": lambda self, root: (ref,),
    })()
    monkeypatch.setattr(sync, "load_adapters", lambda: (adapter,), raising=False)

    report = sync.inspect_workspace(tmp_path)

    assert report["files"][ref.path]["systems"] == ["custom"]
    assert report["present"] == ["custom"]


def test_unknown_adapter_is_reported(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    monkeypatch.setattr(sync, "load_adapters", lambda: (), raising=False)

    with pytest.raises(ValueError, match="Unknown adapter system"):
        sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["missing"], "changes": []}))


def test_apply_rejects_unselected_shared_owner(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    source = ".agents/skills/demo/SKILL.md"
    target = ".agents/skills/demo/references/guide.md"
    put(tmp_path, source, "---\nname: demo\ndescription: Example\n---\n")
    choice = decision(tmp_path, source, target)

    with pytest.raises(ValueError, match="Unselected adapter owner") as error:
        sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["agents"], "changes": [choice]}))
    assert target in str(error.value)


def test_legacy_manifest_keeps_existing_baselines(tmp_path):
    source = put(tmp_path, AGENTS, MARKDOWN)
    source_hash = signature(source)
    put(tmp_path, ".claude-mirror-manifest.json", json.dumps({
        "version": 1,
        "entries": {
            "agents/reviewer/agent.md": {
                "agents_path": AGENTS,
                "claude_path": CLAUDE,
                "agents_sha256": source_hash,
                "claude_sha256": "legacy-target-hash",
            },
        },
    }))

    report = cli(tmp_path, "inspect")

    assert report["files"][AGENTS]["baseline"] == source_hash
    assert report["files"][AGENTS]["status"] == "unchanged"
    assert report["files"][CLAUDE]["baseline"] == "legacy-target-hash"


def test_inspect_does_not_mutate_state(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    state = {"version": 1, "systems": ["agents"], "files": {AGENTS: "baseline"}, "partial": {}}
    state_path = put(tmp_path, ".agent-harness-sync.json", json.dumps(state))
    before = state_path.read_bytes()

    sync.inspect_workspace(tmp_path)

    assert state_path.read_bytes() == before


def test_single_source_fans_out_to_selected_peers(tmp_path):
    targets = [AGENTS, CODEX]
    put(tmp_path, CLAUDE, MARKDOWN)

    result = apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"])

    assert result["changed"] == targets
    assert "Review work" in (tmp_path / AGENTS).read_text()
    assert tomllib.loads((tmp_path / CODEX).read_text())["developer_instructions"] == (
        'Check "quoted" paths.\n'
    )


def test_unselected_peer_is_untouched(tmp_path):
    target = ".agents/agents/reviewer/agent.md"
    put(tmp_path, CLAUDE, MARKDOWN)
    original_peer = put(tmp_path, CODEX, TOML).read_bytes()

    result = apply_targets(tmp_path, CLAUDE, [target], ["agents", "claude"])

    assert result["changed"] == [target]
    assert (tmp_path / CODEX).read_bytes() == original_peer


def test_fanout_rejects_unmapped_agent_restrictions(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN.replace(
        "description:", "tools:\n  - run_command\ndescription:"
    ))

    error = apply_targets(tmp_path, source, [CODEX], ["agents", "codex"], ok=False)

    assert "unverified" in error.lower()
    assert not (tmp_path / CODEX).exists()


def test_fanout_rejects_unmapped_permission_mode(tmp_path):
    source = CLAUDE
    put(tmp_path, source, MARKDOWN.replace("name:", "permissionMode: plan\nname:"))

    error = apply_targets(tmp_path, source, [CODEX], ["claude", "codex"], ok=False)

    assert "unverified" in error.lower()
    assert not (tmp_path / CODEX).exists()


def test_fanout_rejects_stale_merge_inputs(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    input_path = put(tmp_path, AGENTS, MARKDOWN)
    choice = decision(tmp_path, CLAUDE, CODEX)
    choice["targets"] = [{"path": CODEX, "hash": None}]
    choice["inputs"] = {AGENTS: signature(input_path)}
    input_path.write_text(MARKDOWN.replace("Review work", "Changed peer"))
    choices = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [choice],
    }))

    error = cli(tmp_path, "apply", "--decisions", str(choices), ok=False)

    assert "merge input changed" in error.lower()
    assert not (tmp_path / CODEX).exists()


def test_prepare_failure_writes_no_peer(tmp_path, monkeypatch):
    put(tmp_path, CLAUDE, MARKDOWN)
    peer = put(tmp_path, AGENTS, MARKDOWN.replace("Review work", "Existing peer"))
    choice = decision(tmp_path, CLAUDE, CODEX)
    choice["targets"] = [
        {"path": AGENTS, "hash": signature(peer)},
        {"path": CODEX, "hash": "stale-target-hash"},
    ]
    choices = {"systems": ["agents", "claude", "codex"], "changes": [choice]}

    sync, _ = load_sync_module(monkeypatch)
    with pytest.raises(ValueError, match="Target changed"):
        sync.apply_decisions(tmp_path, fixture_decisions(choices))

    assert peer.read_text().startswith("---\nname: reviewer\ndescription: Existing peer")
    assert not (tmp_path / CODEX).exists()


def test_fanout_resume_after_interruption(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    put(tmp_path, CLAUDE, MARKDOWN)
    choice = decision(tmp_path, CLAUDE, AGENTS)
    choice.pop("target")
    choice.pop("target_hash")
    choice["targets"] = [
        {"path": target, "hash": signature(tmp_path / target)}
        for target in [AGENTS, CODEX]
    ]
    choices = {"systems": ["agents", "claude", "codex"], "changes": [choice]}
    original_write = sync.atomic_write

    def interrupt_before_second(path, raw):
        if path == tmp_path / CODEX:
            raise OSError("injected interruption")
        original_write(path, raw)

    with monkeypatch.context() as context:
        context.setattr(sync, "atomic_write", interrupt_before_second)
        with pytest.raises(OSError, match="interruption"):
            sync.apply_decisions(tmp_path, fixture_decisions(choices))

    assert sync.load_state(tmp_path)["pending"]["targets"][0]["status"] == "verified"
    result = sync.apply_decisions(tmp_path, fixture_decisions(choices))

    assert result == {"changed": [CODEX]}
    assert (tmp_path / AGENTS).is_file()
    assert (tmp_path / CODEX).is_file()
    assert sync.load_state(tmp_path).get("pending") is None


def test_concurrent_edit_blocks_remaining_targets(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    source = put(tmp_path, CLAUDE, MARKDOWN)
    choice = decision(tmp_path, CLAUDE, AGENTS)
    choice.pop("target")
    choice.pop("target_hash")
    choice["targets"] = [
        {"path": target, "hash": signature(tmp_path / target)}
        for target in [AGENTS, CODEX]
    ]
    choices = {"systems": ["agents", "claude", "codex"], "changes": [choice]}
    original_write = sync.atomic_write

    def edit_source_after_first(path, raw):
        original_write(path, raw)
        if path == tmp_path / AGENTS:
            source.write_text(MARKDOWN.replace("Review work", "Concurrent source edit"))

    monkeypatch.setattr(sync, "atomic_write", edit_source_after_first)

    with pytest.raises(ValueError, match="Source changed"):
        sync.apply_decisions(tmp_path, fixture_decisions(choices))

    assert not (tmp_path / CODEX).exists()
    assert sync.load_state(tmp_path)["pending"]["status"] == "pending"


def test_only_verified_targets_advance_baselines(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    put(tmp_path, CLAUDE, MARKDOWN)
    choice = decision(tmp_path, CLAUDE, AGENTS)
    choice.pop("target")
    choice.pop("target_hash")
    choice["targets"] = [
        {"path": target, "hash": signature(tmp_path / target)}
        for target in [AGENTS, CODEX]
    ]
    choices = {"systems": ["agents", "claude", "codex"], "changes": [choice]}
    original_write = sync.atomic_write

    def interrupt_before_second(path, raw):
        if path == tmp_path / CODEX:
            raise OSError("injected interruption")
        original_write(path, raw)

    monkeypatch.setattr(sync, "atomic_write", interrupt_before_second)
    with pytest.raises(OSError, match="interruption"):
        sync.apply_decisions(tmp_path, fixture_decisions(choices))

    state = sync.load_state(tmp_path)
    assert AGENTS in state["files"]
    assert CODEX not in state["files"]


def test_independent_fields_merge_with_baseline_evidence(tmp_path):
    targets = [AGENTS, CODEX]
    put(tmp_path, CLAUDE, MARKDOWN)
    apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"])
    source = (tmp_path / CLAUDE).read_text().replace(
        "description: Review work", "description: Updated from source"
    )
    (tmp_path / CLAUDE).write_text(source)
    peer = (tmp_path / AGENTS).read_text().replace(
        'Check "quoted" paths.', "Peer-specific verified steps."
    )
    (tmp_path / AGENTS).write_text(peer)

    apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"])

    assert "Updated from source" in (tmp_path / AGENTS).read_text()
    assert "Peer-specific verified steps." in (tmp_path / AGENTS).read_text()
    assert "Updated from source" in (tmp_path / CODEX).read_text()
    assert "Peer-specific verified steps." in (tmp_path / CODEX).read_text()
    assert "Peer-specific verified steps." in (tmp_path / CLAUDE).read_text()


@pytest.mark.parametrize("after_replace", [False, True])
def test_merge_resumes_around_source_replacement(tmp_path, monkeypatch, after_replace):
    sync, _ = load_sync_module(monkeypatch)
    put(tmp_path, CLAUDE, MARKDOWN)
    apply_targets(tmp_path, CLAUDE, [AGENTS, CODEX], ["agents", "claude", "codex"])
    (tmp_path / CLAUDE).write_text(MARKDOWN.replace("Review work", "Source edit"))
    peer = (tmp_path / AGENTS)
    peer.write_text(peer.read_text().replace('Check "quoted" paths.', "Peer edit."))
    choice = {"source": CLAUDE, "source_hash": signature(tmp_path / CLAUDE),
              "targets": [{"path": path, "hash": signature(tmp_path / path)}
                          for path in [AGENTS, CODEX]]}
    choices = {"systems": ["agents", "claude", "codex"], "changes": [choice]}
    original_write = sync.atomic_write

    def interrupt_source(path, raw):
        if path == tmp_path / CLAUDE:
            if after_replace:
                original_write(path, raw)
            raise OSError("source interruption")
        original_write(path, raw)

    with monkeypatch.context() as context:
        context.setattr(sync, "atomic_write", interrupt_source)
        with pytest.raises(OSError, match="source interruption"):
            sync.apply_decisions(tmp_path, fixture_decisions(choices))
    sync.apply_decisions(tmp_path, fixture_decisions(choices))
    assert "Source edit" in (tmp_path / CLAUDE).read_text()
    assert "Peer edit." in (tmp_path / CLAUDE).read_text()
    assert "Peer edit." in (tmp_path / AGENTS).read_text()
    assert "Peer edit." in (tmp_path / CODEX).read_text()
    state = sync.load_state(tmp_path)
    assert state.get("pending") is None
    assert state["files"][CLAUDE] == signature(tmp_path / CLAUDE)


def test_merge_rejects_concurrent_source_edit_before_replacement(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    source = put(tmp_path, CLAUDE, MARKDOWN)
    apply_targets(tmp_path, CLAUDE, [AGENTS, CODEX], ["agents", "claude", "codex"])
    source.write_text(MARKDOWN.replace("Review work", "Source edit"))
    peer = tmp_path / AGENTS
    peer.write_text(peer.read_text().replace('Check "quoted" paths.', "Peer edit."))
    choice = {"source": CLAUDE, "source_hash": signature(source),
              "targets": [{"path": path, "hash": signature(tmp_path / path)}
                          for path in [AGENTS, CODEX]]}
    original_write = sync.atomic_write

    def edit_after_second(path, raw):
        original_write(path, raw)
        if path == tmp_path / CODEX:
            source.write_text(MARKDOWN.replace("Review work", "Concurrent edit"))

    monkeypatch.setattr(sync, "atomic_write", edit_after_second)
    with pytest.raises(ValueError, match="Source changed"):
        sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["agents", "claude", "codex"], "changes": [choice]}))
    assert "Concurrent edit" in source.read_text()


def test_partial_merge_resume_preserves_unselected_fields(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    source = put(tmp_path, CLAUDE, MARKDOWN)
    apply_targets(tmp_path, CLAUDE, [AGENTS, CODEX], ["agents", "claude", "codex"])
    source.write_text(MARKDOWN.replace("Review work", "Source description"))
    peer = tmp_path / AGENTS
    peer.write_text(peer.read_text().replace('Check "quoted" paths.', "Peer edit."))
    choice = {"source": CLAUDE, "source_hash": signature(source),
              "targets": [{"path": path, "hash": signature(tmp_path / path)}
                          for path in [AGENTS, CODEX]], "fields": ["developer_instructions"]}
    choices = {"systems": ["agents", "claude", "codex"], "changes": [choice]}
    original_write = sync.atomic_write

    def interrupt_source(path, raw):
        if path == source:
            raise OSError("source interruption")
        original_write(path, raw)

    with monkeypatch.context() as context:
        context.setattr(sync, "atomic_write", interrupt_source)
        with pytest.raises(OSError, match="source interruption"):
            sync.apply_decisions(tmp_path, fixture_decisions(choices))
    sync.apply_decisions(tmp_path, fixture_decisions(choices))
    assert "Source description" in source.read_text()
    assert "Peer edit." in source.read_text()
    assert "Review work" in peer.read_text()
    assert 'description = "Review work"' in (tmp_path / CODEX).read_text()


def test_same_field_conflict_writes_nothing(tmp_path):
    targets = [AGENTS, CODEX]
    put(tmp_path, CLAUDE, MARKDOWN)
    apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"])
    (tmp_path / CLAUDE).write_text(MARKDOWN.replace("Review work", "Source edit"))
    (tmp_path / AGENTS).write_text(MARKDOWN.replace("Review work", "Peer edit"))
    before = {(tmp_path / target).read_bytes() for target in targets}

    error = apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"], ok=False)

    assert "conflict" in error.lower()
    assert {(tmp_path / target).read_bytes() for target in targets} == before


def test_ambiguous_rename_remains_pending(tmp_path):
    targets = [AGENTS, CODEX]
    put(tmp_path, CLAUDE, MARKDOWN)
    apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"])
    (tmp_path / CLAUDE).write_text(MARKDOWN.replace("name: reviewer", "name: renamed"))
    before = {(tmp_path / target).read_bytes() for target in targets}

    error = apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"], ok=False)

    assert any(term in error.lower() for term in ("identity", "rename", "filename"))
    assert {(tmp_path / target).read_bytes() for target in targets} == before
    assert cli(tmp_path, "inspect")["pending"] is not None









def test_semantic_hash_uses_adapter_legacy_representation(monkeypatch):
    sync, contract = load_sync_module(monkeypatch)

    class CustomAdapter:
        system_id = "custom"
        legacy_agent_conversion = True

        def semantic_value(self, ref, raw):
            return json.loads(raw)

    adapter = CustomAdapter()
    ref = contract.ArtifactRef("custom/reviewer.json", "agent", ("custom",))
    first = sync.semantic_hash(ref, b'{"name":"reviewer"}', adapter)
    second = sync.semantic_hash(ref, b'{ "name": "reviewer" }', adapter)
    assert first == second


def test_legacy_conversion_rejects_unverified_vscode_skill(monkeypatch):
    monkeypatch.syspath_prepend(str(CLI.parent))
    try:
        conversion = importlib.import_module("legacy_conversion")
    except ModuleNotFoundError as error:
        pytest.fail(f"Legacy conversion helper unavailable: {error}")
    with pytest.raises(ValueError, match="unverified"):
        conversion.preflight("agents", "skill", "vscode", "skill")


@pytest.mark.parametrize(("name", "raw", "expected"), [
    ("agents", b'---\nname: reviewer\ndescription: Review work\n---\nCheck work.\n',
     "f5ab6e0cb27725b4f55c30c6c0bf00ce744026bb416e886f24a97e070165583f"),
    ("claude", b'---\nname: reviewer\ndescription: Review work\n---\nCheck work.\n',
     "f5ab6e0cb27725b4f55c30c6c0bf00ce744026bb416e886f24a97e070165583f"),
    ("vscode", b'---\nname: reviewer\ndescription: Review work\n---\nCheck work.\n',
     "f5ab6e0cb27725b4f55c30c6c0bf00ce744026bb416e886f24a97e070165583f"),
    ("codex", b'name = "reviewer"\ndescription = "Review work"\ndeveloper_instructions = "Check work."\n',
     "4312f776413a86e8e91c8772fe797165d7c75ce981d4c35adbe2091b14daaf1e"),
])
def test_semantic_hash_preserves_existing_baselines(monkeypatch, name, raw, expected):
    sync, contract = load_sync_module(monkeypatch)
    adapter = importlib.import_module("adapters." + name).ADAPTER
    path = ".github/agents/reviewer.agent.md" if name == "vscode" else "x"
    ref = contract.ArtifactRef(path, "agent", (name,))
    assert sync.semantic_hash(ref, raw, adapter) == expected


@pytest.mark.parametrize("fanout", [False, True], ids=["legacy", "fanout"])
def test_json_adapters_write_and_record_baseline(tmp_path, monkeypatch, fanout):
    sync, contract = load_sync_module(monkeypatch)

    class JsonAdapter:
        def __init__(self, name):
            self.system_id = name

        def discover(self, root):
            folder = root / self.system_id
            return tuple(self.resolve_path(root, p.relative_to(root).as_posix())
                         for p in folder.glob("*.json")) if folder.exists() else ()

        def resolve_path(self, root, path):
            return (contract.ArtifactRef(path, "agent", (self.system_id,))
                    if path.startswith(self.system_id + "/") and path.endswith(".json") else None)

        def validate(self, ref, raw):
            value = json.loads(raw)
            if not all(isinstance(value.get(key), str) for key in
                       ("name", "description", "developer_instructions")):
                raise ValueError("Invalid JSON agent")

        def normalize(self, ref, raw):
            self.validate(ref, raw)
            value = json.loads(raw)
            return contract.NormalizedArtifact("agent", value["name"], value, None)

        def render(self, ref, artifact, existing):
            return json.dumps(dict(artifact.fields), sort_keys=True).encode()

    adapters = (JsonAdapter("source_json"), JsonAdapter("target_json"))
    monkeypatch.setattr(sync, "load_adapters", lambda: adapters)
    source, target = "source_json/reviewer.json", "target_json/reviewer.json"
    put(tmp_path, source, json.dumps({"name": "reviewer", "description": "Review work",
                                     "developer_instructions": "Check changes."}))
    choice = decision(tmp_path, source, target)
    if fanout:
        choice["targets"] = [{"path": choice.pop("target"), "hash": choice.pop("target_hash")}]

    sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["source_json", "target_json"], "changes": [choice]}))

    assert json.loads((tmp_path / target).read_text()) == {
        "name": "reviewer", "description": "Review work", "developer_instructions": "Check changes."}
    report = sync.inspect_workspace(tmp_path)["files"]
    assert report[target]["status"] == "unchanged"
    assert report[source]["semantic_status"] == "equivalent"


@pytest.mark.parametrize("fanout", [False, True], ids=["legacy", "fanout"])
def test_custom_adapter_cannot_drop_tool_restrictions(tmp_path, monkeypatch, fanout):
    sync, contract = load_sync_module(monkeypatch)
    vscode = importlib.import_module("adapters.vscode").ADAPTER

    class CustomAdapter:
        system_id = "custom"

        def resolve_path(self, root, path):
            return contract.ArtifactRef(path, "agent", ("custom",)) if path.startswith("custom/") else None

        def validate(self, ref, raw):
            json.loads(raw)

        def normalize(self, ref, raw):
            fields = json.loads(raw)
            return contract.NormalizedArtifact("agent", fields["name"], fields, None)

    raw = json.dumps({"name": "reviewer", "description": "Review",
                      "developer_instructions": "Read only.", "tools": "[\"read_file\"]"}).encode()
    choice = {"source": "custom/reviewer.json", "target": ".github/agents/reviewer.agent.md"}

    if fanout:
        put(tmp_path, choice["source"], raw.decode())
        choice.update(source_hash=signature(tmp_path / choice["source"]),
                      targets=[{"path": choice.pop("target"), "hash": None}])
        monkeypatch.setattr(sync, "load_adapters", lambda: (CustomAdapter(), vscode))
        with pytest.raises(ValueError, match="(?i)(unmapped|unverified|restriction|preserv)"):
            sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["custom", "vscode"], "changes": [choice]}))
        assert not (tmp_path / ".github/agents/reviewer.agent.md").exists()
    else:
        with pytest.raises(ValueError, match="(?i)(unmapped|unverified|restriction|preserv)"):
            sync.output_for(tmp_path, choice, raw, None, (CustomAdapter(), vscode))


def test_legacy_decision_supports_new_json_rule_adapters(tmp_path, monkeypatch):
    sync, contract = load_sync_module(monkeypatch)

    class JsonRuleAdapter:
        def __init__(self, name):
            self.system_id = name

        def resolve_path(self, root, path):
            return (contract.ArtifactRef(path, "rule", (self.system_id,))
                    if path.startswith(self.system_id + "/") else None)

        def discover(self, root):
            folder = root / self.system_id
            return tuple(self.resolve_path(root, p.relative_to(root).as_posix())
                         for p in folder.glob("*.json")) if folder.exists() else ()

        def validate(self, ref, raw):
            if not isinstance(json.loads(raw).get("body"), str):
                raise ValueError("Invalid JSON rule")

        def normalize(self, ref, raw):
            self.validate(ref, raw)
            return contract.NormalizedArtifact("rule", None, {"body": json.loads(raw)["body"]}, None)

        def render(self, ref, artifact, existing):
            return json.dumps({"body": artifact.fields["body"]}).encode()

    monkeypatch.setattr(sync, "load_adapters", lambda: (JsonRuleAdapter("source_json"), JsonRuleAdapter("target_json")))
    source, target = "source_json/rule.json", "target_json/rule.json"
    put(tmp_path, source, '{"body": "Review every change."}')

    sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["source_json", "target_json"],
                                    "changes": [decision(tmp_path, source, target)]}))

    assert json.loads((tmp_path / target).read_text()) == {"body": "Review every change."}
    report = sync.inspect_workspace(tmp_path)["files"]
    assert report[target]["status"] == "unchanged"
    assert report[source]["semantic_status"] == "equivalent"


def test_fanout_requires_review_of_inherited_permissions(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    put(tmp_path, ".claude/settings.json", '{"permissions":{"deny":["Bash"]}}')

    error = apply_targets(tmp_path, CLAUDE, [CODEX], ["claude", "codex"], ok=False)

    assert "restriction" in error.lower()
    assert not (tmp_path / CODEX).exists()


def test_custom_adapter_to_codex_requires_inherited_permission_review(tmp_path, monkeypatch):
    sync, contract = load_sync_module(monkeypatch)
    codex = importlib.import_module("adapters.codex").ADAPTER

    class CustomAdapter:
        system_id = "custom"

        def resolve_path(self, root, path):
            return contract.ArtifactRef(path, "agent", ("custom",)) if path.startswith("custom/") else None

        def validate(self, ref, raw):
            json.loads(raw)

        def normalize(self, ref, raw):
            fields = json.loads(raw)
            return contract.NormalizedArtifact("agent", fields["name"], fields, None)

    put(tmp_path, ".claude/settings.json", '{"permissions":{"deny":["Bash"]}}')
    raw = json.dumps({"name": "reviewer", "description": "Review",
                      "developer_instructions": "Read only."}).encode()
    choice = {"source": "custom/reviewer.json", "target": CODEX}

    with pytest.raises(ValueError, match="inherited restrictions"):
        sync.output_for(tmp_path, choice, raw, None, (CustomAdapter(), codex))


def test_fanout_rechecks_inherited_permission_hash_before_each_write(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    put(tmp_path, CLAUDE, MARKDOWN)
    config = put(tmp_path, ".claude/settings.json", '{"permissions":{"deny":["Bash"]}}')
    choice = {"source": CLAUDE, "source_hash": signature(tmp_path / CLAUDE),
              "targets": [{"path": AGENTS, "hash": None}, {"path": CODEX, "hash": None}],
              "reviewed_config_hashes": {".claude/settings.json": signature(config)}}
    original_write = sync.atomic_write

    def change_config_after_first(path, raw):
        original_write(path, raw)
        if path == tmp_path / AGENTS:
            config.write_text('{"permissions":{"deny":["Read"]}}')

    monkeypatch.setattr(sync, "atomic_write", change_config_after_first)
    with pytest.raises(ValueError, match="inherited restrictions"):
        sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["agents", "claude", "codex"], "changes": [choice]}))
    assert (tmp_path / AGENTS).is_file()
    assert not (tmp_path / CODEX).exists()
    assert sync.load_state(tmp_path)["pending"]["status"] == "pending"


def test_fanout_rejects_duplicate_codex_agent_identity(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    put(tmp_path, ".codex/agents/already-there.toml", TOML)

    error = apply_targets(tmp_path, CLAUDE, [CODEX], ["claude", "codex"], ok=False)

    assert "duplicate" in error.lower()
    assert not (tmp_path / CODEX).exists()


def test_legacy_rechecks_permissions_after_preparing_write(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    put(tmp_path, CLAUDE, MARKDOWN)
    config = put(tmp_path, ".claude/settings.json", '{"permissions":{"deny":["Bash"]}}')
    choice = decision(tmp_path, CLAUDE, CODEX,
                      reviewed_config_hashes={".claude/settings.json": signature(config)})
    original_write = sync.atomic_write

    def change_config_after_pending(path, raw):
        original_write(path, raw)
        if path == tmp_path / sync.STATE:
            config.write_text('{"permissions":{"deny":["Read"]}}')

    monkeypatch.setattr(sync, "atomic_write", change_config_after_pending)
    with pytest.raises(ValueError, match="inherited restrictions"):
        sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["claude", "codex"], "changes": [choice]}))
    assert not (tmp_path / CODEX).exists()


@pytest.mark.parametrize("fanout", [False, True], ids=["legacy", "fanout"])
def test_custom_skill_adapter_layouts(tmp_path, monkeypatch, fanout):
    sync, contract = load_sync_module(monkeypatch)

    class SkillAdapter:
        def __init__(self, name):
            self.system_id = name

        def resolve_path(self, root, path):
            return contract.ArtifactRef(path, "skill", (self.system_id,)) if path.startswith(self.system_id + "/") else None

        def validate(self, ref, raw):
            if not raw:
                raise ValueError("Empty skill payload")

        def normalize(self, ref, raw):
            self.validate(ref, raw)
            return contract.NormalizedArtifact("skill", "demo", {}, raw)

        def render(self, ref, artifact, existing):
            return artifact.payload

    adapters = (SkillAdapter("source_native"), SkillAdapter("target_native"))
    monkeypatch.setattr(sync, "load_adapters", lambda: adapters)
    source = "source_native/skills/demo/content.dat"
    target = "target_native/deep/packages/demo/content.dat"
    put(tmp_path, source, "independent resource")

    choice = decision(tmp_path, source, target)
    if fanout:
        choice["targets"] = [{"path": choice.pop("target"), "hash": choice.pop("target_hash")}]
    sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["source_native", "target_native"],
                                    "changes": [choice]}))

    assert (tmp_path / target).read_text() == "independent resource"


def test_fanout_rejects_duplicate_codex_source_identity(tmp_path):
    put(tmp_path, CODEX, TOML)
    put(tmp_path, ".codex/agents/duplicate.toml", TOML)
    error = apply_targets(tmp_path, CODEX, [CLAUDE], ["codex", "claude"], ok=False)
    assert "duplicate" in error.lower()
    assert not (tmp_path / CLAUDE).exists()


def test_fanout_does_not_silently_drop_unknown_source_tools(tmp_path):
    put(tmp_path, AGENTS, MARKDOWN.replace("description:", "tools:\n  - read_file\n  - custom_tool\ndescription:"))
    error = apply_targets(tmp_path, AGENTS, [CLAUDE], ["agents", "claude"], ok=False)
    assert "unverified" in error.lower() or "unmapped" in error.lower()
    assert not (tmp_path / CLAUDE).exists()


def test_fanout_does_not_create_agent_from_partial_selection(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    error = apply_targets(tmp_path, CLAUDE, [CODEX], ["claude", "codex"], ok=False, fields=["description"])
    assert "new agent" in error.lower() or "partial" in error.lower()
    assert not (tmp_path / CODEX).exists()


def test_legacy_does_not_silently_drop_unknown_source_tools(tmp_path):
    put(tmp_path, AGENTS, MARKDOWN.replace("description:", "tools:\n  - read_file\n  - custom_tool\ndescription:"))
    error = apply(tmp_path, decision(tmp_path, AGENTS, CLAUDE), ok=False)
    assert "unverified" in error.lower() or "unmapped" in error.lower()
    assert not (tmp_path / CLAUDE).exists()


def test_fanout_does_not_copy_unreviewed_hook(tmp_path):
    source = ".claude/hooks/check.sh"
    target = ".agents/hooks/check.sh"
    put(tmp_path, source, "echo unreviewed\n")

    error = apply_targets(tmp_path, source, [target], ["claude", "agents"], ok=False)

    assert "review" in error.lower() or "unverified" in error.lower()
    assert not (tmp_path / target).exists()


@pytest.mark.parametrize("changed_peer", ["target", "source"])
def test_fanout_detects_concurrent_edit_before_finalization(tmp_path, monkeypatch, changed_peer):
    sync, _ = load_sync_module(monkeypatch)
    put(tmp_path, CLAUDE, MARKDOWN)
    choice = {"source": CLAUDE, "source_hash": signature(tmp_path / CLAUDE),
              "targets": [{"path": AGENTS, "hash": None}, {"path": CODEX, "hash": None}]}
    original_write = sync.atomic_write

    def edit_completed_peer(path, raw):
        if path == tmp_path / CODEX:
            changed = AGENTS if changed_peer == "target" else CLAUDE
            (tmp_path / changed).write_text("Concurrent user edit")
        original_write(path, raw)

    monkeypatch.setattr(sync, "atomic_write", edit_completed_peer)
    with pytest.raises(ValueError, match="(?i)(changed|concurrent)"):
        sync.apply_decisions(tmp_path, fixture_decisions({"systems": ["agents", "claude", "codex"], "changes": [choice]}))
    changed = AGENTS if changed_peer == "target" else CLAUDE
    assert (tmp_path / changed).read_text() == "Concurrent user edit"
    assert sync.load_state(tmp_path)["pending"]["status"] == "pending"


def test_fanout_accepts_reviewed_input_that_is_also_target(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    targets = [AGENTS, CODEX]
    apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"])
    inputs = {AGENTS: signature(tmp_path / AGENTS)}

    apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"],
                  fields=["developer_instructions"],
                  merged_fields={"developer_instructions": "Reviewed combined instructions.\n"},
                  inputs=inputs)

    for target in [CLAUDE, AGENTS, CODEX]:
        assert "Reviewed combined instructions." in (tmp_path / target).read_text()


def test_fanout_resumes_when_reviewed_input_is_also_written_target(tmp_path, monkeypatch):
    sync, _ = load_sync_module(monkeypatch)
    put(tmp_path, CLAUDE, MARKDOWN)
    targets = [AGENTS, CODEX]
    apply_targets(tmp_path, CLAUDE, targets, ["agents", "claude", "codex"])
    choice = {"source": CLAUDE, "source_hash": signature(tmp_path / CLAUDE),
              "targets": [{"path": t, "hash": signature(tmp_path / t)} for t in targets],
              "inputs": {AGENTS: signature(tmp_path / AGENTS)},
              "fields": ["developer_instructions"],
              "merged_fields": {"developer_instructions": "Reviewed combined instructions.\n"}}
    decisions = {"systems": ["agents", "claude", "codex"], "changes": [choice]}
    original_write = sync.atomic_write

    def interrupt_second(path, raw):
        if path == tmp_path / CODEX:
            raise OSError("interrupted")
        original_write(path, raw)

    with monkeypatch.context() as context:
        context.setattr(sync, "atomic_write", interrupt_second)
        with pytest.raises(OSError, match="interrupted"):
            sync.apply_decisions(tmp_path, fixture_decisions(decisions))
    sync.apply_decisions(tmp_path, fixture_decisions(decisions))
    for path in [CLAUDE, AGENTS, CODEX]:
        assert "Reviewed combined instructions." in (tmp_path / path).read_text()


@pytest.mark.parametrize("fanout", [False, True])
@pytest.mark.parametrize("status", [None, "unverified"])
def test_cli_blocks_missing_or_unverified_mapping_evidence(tmp_path, fanout, status):
    put(tmp_path, AGENTS, MARKDOWN)
    choice = dict(source=AGENTS, source_hash=signature(tmp_path / AGENTS))
    if fanout:
        choice["targets"] = [{"path": CLAUDE, "hash": None}, {"path": CODEX, "hash": None}]
    else:
        choice.update(target=CLAUDE, target_hash=None)
    if status:
        choice["mapping_evidence"] = [dict(
            target=CLAUDE, fields=["*"], status=status, reference="synthetic fixture",
            source_version="fixture", target_version="fixture", scope="fixture workspace",
        )]
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [choice],
    }))
    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)
    assert "mapping evidence" in error.lower()
    assert CLAUDE in error
    assert not (tmp_path / CLAUDE).exists()
    assert not (tmp_path / CODEX).exists()
    state_file = tmp_path / ".agent-harness-sync.json"
    if state_file.exists():
        state = json.loads(state_file.read_text())
        assert not state.get("files")
        assert not state.get("partial")
        assert not state.get("applied")


@pytest.mark.parametrize("fanout", [False, True])
def test_cli_evidence_failure_allows_independent_choice(tmp_path, fanout):
    put(tmp_path, AGENTS, MARKDOWN)
    blocked = dict(source=AGENTS, source_hash=signature(tmp_path / AGENTS),
                   target=CLAUDE, target_hash=None)
    if fanout:
        blocked.pop("target")
        blocked.pop("target_hash")
        blocked["targets"] = [{"path": CLAUDE, "hash": None}]
    approved = fixture_evidence(dict(source=AGENTS, source_hash=signature(tmp_path / AGENTS),
                                    target=CODEX, target_hash=None))
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [blocked, approved],
    }))
    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)
    assert CLAUDE in error and "mapping evidence" in error.lower()
    assert not (tmp_path / CLAUDE).exists()
    assert (tmp_path / CODEX).exists()
    state = json.loads((tmp_path / ".agent-harness-sync.json").read_text())
    assert CLAUDE not in state["files"]
    assert CODEX in state["files"]


def test_cli_fanout_requires_evidence_for_each_target(tmp_path):
    put(tmp_path, AGENTS, MARKDOWN)
    choice = fixture_evidence(dict(source=AGENTS, source_hash=signature(tmp_path / AGENTS),
        targets=[{"path": CLAUDE, "hash": None}, {"path": CODEX, "hash": None}]))
    choice["mapping_evidence"] = [record for record in choice["mapping_evidence"]
                                  if record["target"] != CODEX]
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [choice],
    }))
    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)
    assert CODEX in error and "mapping evidence" in error.lower()
    assert not (tmp_path / CLAUDE).exists()
    assert not (tmp_path / CODEX).exists()


def test_cli_source_merge_requires_destination_evidence(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    apply_targets(tmp_path, CLAUDE, [AGENTS, CODEX], ["agents", "claude", "codex"])
    peer = tmp_path / AGENTS
    peer.write_text(peer.read_text().replace('Check "quoted" paths.', "Peer contribution."))
    choice = fixture_evidence(dict(source=CLAUDE, source_hash=signature(tmp_path / CLAUDE),
        targets=[{"path": path, "hash": signature(tmp_path / path)} for path in [AGENTS, CODEX]]))
    choice["mapping_evidence"] = [record for record in choice["mapping_evidence"]
                                  if record["target"] != CLAUDE]
    before = {path: (tmp_path / path).read_bytes() for path in [AGENTS, CLAUDE, CODEX]}
    baseline = (tmp_path / ".agent-harness-sync.json").read_bytes()
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [choice],
    }))
    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)
    assert CLAUDE in error and "mapping evidence" in error.lower()
    assert all((tmp_path / path).read_bytes() == raw for path, raw in before.items())
    assert (tmp_path / ".agent-harness-sync.json").read_bytes() == baseline


@pytest.mark.parametrize("fanout", [False, True])
def test_cli_resume_rechecks_missing_mapping_evidence(tmp_path, monkeypatch, fanout):
    sync, _ = load_sync_module(monkeypatch)
    put(tmp_path, AGENTS, MARKDOWN)
    choice = dict(source=AGENTS, source_hash=signature(tmp_path / AGENTS))
    state = sync.load_state(tmp_path)
    if fanout:
        choice["targets"] = [{"path": CLAUDE, "hash": None}, {"path": CODEX, "hash": None}]
        adapters, _ = sync.adapter_catalog()
        prepared = sync.prepare_fanout(tmp_path, fixture_evidence(choice),
            ["agents", "claude", "codex"], adapters, state)
        token = sync.digest(json.dumps(choice, sort_keys=True).encode())
        sync.save_prepared_fanout(tmp_path, state, token, prepared[3], {}, prepared[5], prepared[6])
    else:
        choice.update(target=CLAUDE, target_hash=None)
        put(tmp_path, CLAUDE, MARKDOWN)
        state["pending"] = dict(token=sync.digest(json.dumps(choice, sort_keys=True).encode()),
                                target=CLAUDE, result_hash=signature(tmp_path / CLAUDE))
        sync.save_state(tmp_path, state)
    baseline = (tmp_path / ".agent-harness-sync.json").read_bytes()
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [choice],
    }))
    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)
    assert CLAUDE in error and "mapping evidence" in error.lower()
    assert (tmp_path / ".agent-harness-sync.json").read_bytes() == baseline
    assert not (tmp_path / CODEX).exists()


@pytest.mark.parametrize("fanout", [False, True])
def test_cli_requires_evidence_for_each_selected_field(tmp_path, fanout):
    put(tmp_path, AGENTS, MARKDOWN)
    put(tmp_path, CLAUDE, MARKDOWN)
    choice = fixture_evidence(dict(source=AGENTS, source_hash=signature(tmp_path / AGENTS),
                                  fields=["description", "developer_instructions"]))
    if fanout:
        choice["targets"] = [{"path": CLAUDE, "hash": signature(tmp_path / CLAUDE)}]
    else:
        choice.update(target=CLAUDE, target_hash=signature(tmp_path / CLAUDE))
    choice["mapping_evidence"] = [dict(choice["mapping_evidence"][0], target=CLAUDE,
                                        fields=["description"])]
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [choice],
    }))
    before = (tmp_path / CLAUDE).read_bytes()
    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)
    assert "developer_instructions" in error and "mapping evidence" in error.lower()
    assert (tmp_path / CLAUDE).read_bytes() == before
    assert not (tmp_path / ".agent-harness-sync.json").exists()


@pytest.mark.parametrize("fanout", [False, True])
def test_cli_reports_applied_and_pending_evidence_choices(tmp_path, fanout):
    put(tmp_path, AGENTS, MARKDOWN)
    blocked = dict(source=AGENTS, source_hash=signature(tmp_path / AGENTS))
    if fanout:
        blocked["targets"] = [{"path": CLAUDE, "hash": None}]
    else:
        blocked.update(target=CLAUDE, target_hash=None)
    approved = fixture_evidence(dict(source=AGENTS, source_hash=signature(tmp_path / AGENTS),
                                    target=CODEX, target_hash=None))
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [blocked, approved],
    }))
    proc = subprocess.run([sys.executable, str(CLI), "apply", "--root", str(tmp_path),
                           "--decisions", str(file)], capture_output=True, text=True)
    assert proc.returncode != 0
    assert proc.stdout.strip(), "Partial success must report applied and pending choices as JSON"
    report = json.loads(proc.stdout)
    assert report["changed"] == [CODEX]
    assert report["pending"][0]["target"] == CLAUDE
    assert "mapping evidence" in report["pending"][0]["reason"].lower()
    assert "mapping evidence" in proc.stderr.lower()


def test_cli_reports_successful_prefix_when_later_legacy_hash_is_stale(tmp_path):
    put(tmp_path, AGENTS, MARKDOWN)
    approved = decision(tmp_path, AGENTS, CODEX)
    stale = dict(decision(tmp_path, AGENTS, CLAUDE), target_hash="stale")
    untouched = ".claude/agents/later.md"
    later = decision(tmp_path, AGENTS, untouched)
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [approved, stale, later],
    }))
    proc = subprocess.run([sys.executable, str(CLI), "apply", "--root", str(tmp_path),
                           "--decisions", str(file)], capture_output=True, text=True)
    assert proc.returncode == 1
    assert (tmp_path / CODEX).exists()
    assert not (tmp_path / CLAUDE).exists()
    assert not (tmp_path / untouched).exists()
    report = json.loads(proc.stdout)
    assert report["changed"] == [CODEX]
    assert report["pending"][0]["target"] == CLAUDE
    assert "Target changed" in report["pending"][0]["reason"]


def test_cli_whole_rule_write_cannot_use_field_only_evidence(tmp_path):
    source, target = ".agents/rules/docs.rule.md", ".claude/rules/docs.md"
    put(tmp_path, source, "---\ntrigger: always_on\n---\nCheck docs.\n")
    choice = decision(tmp_path, source, target, fields=["description"])
    choice["mapping_evidence"] = [dict(record, fields=["description"])
                                  for record in choice["mapping_evidence"]]
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude"], "changes": [choice],
    }))
    proc = subprocess.run([sys.executable, str(CLI), "apply", "--root", str(tmp_path),
                           "--decisions", str(file)], capture_output=True, text=True)
    assert proc.returncode == 1
    assert "mapping evidence" in proc.stderr.lower()
    assert not (tmp_path / target).exists()
    assert not (tmp_path / ".agent-harness-sync.json").exists()


def test_cli_agent_deletion_requires_whole_artifact_evidence(tmp_path):
    put(tmp_path, CLAUDE, MARKDOWN)
    choice = decision(tmp_path, AGENTS, CLAUDE, fields=["description"],
                      action="delete", confirm_delete=True)
    choice["mapping_evidence"] = [dict(record, fields=["description"])
                                  for record in choice["mapping_evidence"]]
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude"], "changes": [choice],
    }))
    error = cli(tmp_path, "apply", "--decisions", str(file), ok=False)
    assert "mapping evidence" in error.lower()
    assert (tmp_path / CLAUDE).read_text() == MARKDOWN
    assert not (tmp_path / ".agent-harness-sync.json").exists()


def test_fanout_error_reports_target_written_before_concurrent_source_edit(tmp_path, monkeypatch, capsys):
    sync, _ = load_sync_module(monkeypatch)
    source = put(tmp_path, AGENTS, MARKDOWN)
    choice = fixture_evidence(dict(source=AGENTS, source_hash=signature(source),
        targets=[{"path": CLAUDE, "hash": None}, {"path": CODEX, "hash": None}]))
    write = sync.atomic_write

    def change_source_after_first_target(path, content):
        write(path, content)
        if path == tmp_path / CLAUDE:
            source.write_text(MARKDOWN + "Concurrent edit.\n")

    monkeypatch.setattr(sync, "atomic_write", change_source_after_first_target)
    file = put(tmp_path, "choices.json", json.dumps({
        "systems": ["agents", "claude", "codex"], "changes": [choice],
    }))
    monkeypatch.setattr(sys, "argv", [str(CLI), "apply", "--root", str(tmp_path),
                                      "--decisions", str(file)])
    with pytest.raises(SystemExit) as failure:
        sync.main()
    assert failure.value.code == 1
    assert (tmp_path / CLAUDE).exists()
    assert not (tmp_path / CODEX).exists()
    assert "Concurrent edit." in source.read_text()
    output = capsys.readouterr()
    report = json.loads(output.out)
    assert report["changed"] == [CLAUDE]
    assert report["pending"][0]["targets"] == [CLAUDE, CODEX]
    assert "Source changed" in report["pending"][0]["reason"]
    assert "Source changed" in output.err


def test_inspect_discovers_codex_main_agent_and_behavioral_rules(tmp_path):
    main = ".codex/directives/agents/directive-architect/agent.md"
    rule = ".codex/directives/rules/docs.rule.md"
    put(tmp_path, main, "---\nname: directive-architect\ndescription: Project role\n---\nGuide work.\n")
    put(tmp_path, rule, "---\ntrigger: glob\nglobs: docs/**\n---\nReview docs.\n")
    report = cli(tmp_path, "inspect")
    assert report["files"][main]["systems"] == ["codex"]
    assert report["files"][rule]["systems"] == ["codex"]


def test_codex_adapter_resolves_discovered_directive_paths(tmp_path, monkeypatch):
    main = ".codex/directives/agents/directive-architect/agent.md"
    rule = ".codex/directives/rules/docs.rule.md"
    put(tmp_path, main, MARKDOWN)
    put(tmp_path, rule, "---\ntrigger: always_on\n---\nFollow rules.\n")
    adapter, _ = load_adapter("codex", monkeypatch)
    discovered = {ref.path: ref for ref in adapter.discover(tmp_path)}
    assert adapter.resolve_path(tmp_path, main) == discovered[main]
    assert adapter.resolve_path(tmp_path, rule) == discovered[rule]
    assert adapter.resolve_path(tmp_path, ".codex/directives/rules/docs.rules") is None


def test_codex_behavior_rule_sync_round_trip(tmp_path):
    source = ".agents/rules/docs.rule.md"
    target = ".codex/directives/rules/docs.rule.md"
    put(tmp_path, source, "---\ntrigger: glob\nglobs: docs/**\ndescription: Documentation\n---\nReview docs.\n")
    apply(tmp_path, decision(tmp_path, source, target))
    assert "Review docs." in (tmp_path / target).read_text(encoding="utf-8")
    put(tmp_path, target, "---\ntrigger: glob\nglobs: docs/**\ndescription: Documentation\n---\nReview changed docs.\n")
    apply(tmp_path, decision(tmp_path, target, source))
    assert "Review changed docs." in (tmp_path / source).read_text(encoding="utf-8")


def test_codex_main_agent_sync_round_trip(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN)
    apply(tmp_path, decision(tmp_path, source, target))
    assert "Review work" in (tmp_path / target).read_text(encoding="utf-8")
    put(tmp_path, target, MARKDOWN.replace("Review work", "Review revisions"))
    apply(tmp_path, decision(tmp_path, target, source))
    assert "Review revisions" in (tmp_path / source).read_text(encoding="utf-8")


def test_codex_main_agent_preserves_destination_fields_and_blocks_tool_changes(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN)
    original = MARKDOWN.replace("---\nCheck", "custom: retained\n---\nCheck")
    put(tmp_path, target, original)
    apply(tmp_path, decision(tmp_path, source, target))
    assert "custom: retained" in (tmp_path / target).read_text(encoding="utf-8")
    put(tmp_path, source, MARKDOWN.replace("---\nCheck", "tools: [read_file]\n---\nCheck"))
    before = (tmp_path / target).read_bytes()
    error = apply(tmp_path, decision(tmp_path, source, target), ok=False)
    assert "tool restrictions need review" in error
    assert (tmp_path / target).read_bytes() == before


def test_codex_rule_fanout_preserves_glob_and_body(tmp_path):
    source = ".codex/directives/rules/docs.rule.md"
    target = ".agents/rules/docs.rule.md"
    put(tmp_path, source, "---\ntrigger: glob\nglobs: docs/**\ndescription: Documentation\n---\nReview docs.\n")
    apply_targets(tmp_path, source, [target], ["codex", "agents"])
    result = (tmp_path / target).read_text(encoding="utf-8")
    assert "docs/**" in result
    assert "Review docs." in result


def test_codex_main_agent_sync_blocks_foreign_runtime_dependencies(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN + "Load .agents/rules/ for startup.\n")
    error = apply(tmp_path, decision(tmp_path, source, target), ok=False)
    assert "foreign runtime dependency" in error
    assert not (tmp_path / target).exists()


def test_codex_main_agent_sync_accepts_reviewed_independent_content(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN + "Load .agents/rules/ for startup.\n")
    reviewed = MARKDOWN + "Load .codex/directives/rules/ for startup.\n"
    apply(tmp_path, decision(tmp_path, source, target, content=reviewed))
    assert (tmp_path / target).read_text(encoding="utf-8") == reviewed


def test_codex_main_agent_sync_reviews_inherited_restrictions(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN)
    put(tmp_path, ".codex/config.toml", 'sandbox_mode = "read-only"\n')
    error = apply(tmp_path, decision(tmp_path, source, target), ok=False)
    assert "Review inherited restrictions" in error
    assert not (tmp_path / target).exists()


def test_codex_main_agent_rejects_unverified_tools_on_new_target(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN.replace("---\nCheck", "tools: [mystery_tool]\n---\nCheck"))
    error = apply(tmp_path, decision(tmp_path, source, target), ok=False)
    assert "Unverified agent tools" in error
    assert not (tmp_path / target).exists()


def test_codex_main_agent_sync_blocks_codex_references_in_other_harness(tmp_path):
    source = ".codex/directives/agents/reviewer/agent.md"
    target = ".agents/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN + "Load .codex/directives/rules/ for startup.\n")
    error = apply(tmp_path, decision(tmp_path, source, target), ok=False)
    assert "foreign runtime dependency" in error
    assert not (tmp_path / target).exists()


def test_codex_main_agent_rejects_mismatched_destination_identity(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/unrelated/agent.md"
    put(tmp_path, source, MARKDOWN)
    error = apply(tmp_path, decision(tmp_path, source, target), ok=False)
    assert "identity" in error.lower()
    assert not (tmp_path / target).exists()


def test_codex_main_agent_rejects_unverified_tools_when_exported(tmp_path):
    source = ".codex/directives/agents/reviewer/agent.md"
    target = ".agents/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN.replace("---\nCheck", "tools: [mystery_tool]\n---\nCheck"))
    error = apply(tmp_path, decision(tmp_path, source, target), ok=False)
    assert "Unverified agent tools" in error
    assert not (tmp_path / target).exists()


def test_codex_main_agent_fanout_supports_mixed_agent_kinds(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN)
    apply_targets(tmp_path, source, [target], ["agents", "codex"])
    assert "Review work" in (tmp_path / target).read_text(encoding="utf-8")


def test_codex_main_agent_fanout_exports_to_agents(tmp_path):
    source = ".codex/directives/agents/reviewer/agent.md"
    target = ".agents/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN)
    apply_targets(tmp_path, source, [target], ["agents", "codex"])
    assert "Review work" in (tmp_path / target).read_text(encoding="utf-8")


def test_codex_main_agent_fanout_blocks_partial_field_writes(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN.replace('Check "quoted" paths.', 'New body.'))
    original = MARKDOWN.replace('Check "quoted" paths.', 'Keep body.')
    put(tmp_path, target, original)
    error = apply_targets(tmp_path, source, [target], ["agents", "codex"], ok=False, fields=["description"])
    assert "partial" in error.lower()
    assert (tmp_path / target).read_text(encoding="utf-8") == original


def test_codex_main_agent_fanout_rejects_merged_fields(tmp_path):
    source = ".agents/agents/reviewer/agent.md"
    target = ".codex/directives/agents/reviewer/agent.md"
    put(tmp_path, source, MARKDOWN)
    error = apply_targets(tmp_path, source, [target], ["agents", "codex"], ok=False, merged_fields={"description": "Merged reviewed"})
    assert "partial" in error.lower()
    assert not (tmp_path / target).exists()


def test_vscode_glob_rule_round_trip(tmp_path):
    source = ".agents/rules/docs.rule.md"
    target = ".github/instructions/docs.instructions.md"
    put(tmp_path, source, "---\ntrigger: glob\nglobs: docs/**\ndescription: Documentation\n---\nReview docs.\n")
    apply_vscode(tmp_path, source, target)
    content = (tmp_path / target).read_text(encoding="utf-8")
    assert "docs/**" in content and "Review docs." in content
    put(tmp_path, target, content.replace("Review docs.", "Review revised docs."))
    apply_vscode(tmp_path, target, source)
    assert "Review revised docs." in (tmp_path / source).read_text(encoding="utf-8")


def test_vscode_rule_rejects_unmapped_restrictions(tmp_path):
    source = ".github/instructions/docs.instructions.md"
    target = ".agents/rules/docs.rule.md"
    put(tmp_path, source, "---\napplyTo: docs/**\nexcludeAgent: code-review\n---\nReview docs.\n")
    error = apply_vscode(tmp_path, source, target, ok=False)
    assert "unverified" in error.lower()
    assert not (tmp_path / target).exists()


def test_vscode_rule_rejects_existing_unmapped_restrictions(tmp_path):
    source = ".agents/rules/docs.rule.md"
    target = ".github/instructions/docs.instructions.md"
    put(tmp_path, source, "---\ntrigger: glob\nglobs: docs/**\n---\nReview docs.\n")
    old = "---\napplyTo: docs/**\nexcludeAgent: code-review\n---\nOld.\n"
    put(tmp_path, target, old)
    error = apply_vscode(tmp_path, source, target, ok=False)
    assert "unverified" in error.lower()
    assert (tmp_path / target).read_text(encoding="utf-8") == old


def test_vscode_all_files_pattern_round_trips_as_glob(tmp_path):
    source = ".github/instructions/all.instructions.md"
    target = ".agents/rules/all.rule.md"
    put(tmp_path, source, "---\ndescription: Everywhere\napplyTo: '**'\n---\nApply everywhere.\n")
    apply_vscode(tmp_path, source, target)
    result = (tmp_path / target).read_text(encoding="utf-8")
    assert "trigger: glob" in result
    assert "always_on" not in result
    assert "Apply everywhere." in result


def test_vscode_all_files_glob_renders_documented_pattern(tmp_path):
    source = ".agents/rules/all.rule.md"
    target = ".github/instructions/all.instructions.md"
    put(tmp_path, source, "---\ntrigger: glob\nglobs:\n  - '**/*'\ndescription: Everywhere\n---\nApply everywhere.\n")
    apply_vscode(tmp_path, source, target)
    content = (tmp_path / target).read_text(encoding="utf-8")
    assert "**/*" in content
    assert "**/" not in content.split("applyTo:")[1].split("\n")[0].replace("**/*", "")


def test_vscode_always_on_rule_needs_reviewed_project_guidance(tmp_path):
    source = ".agents/rules/docs.rule.md"
    target = ".github/copilot-instructions.md"
    put(tmp_path, source, "---\ntrigger: always_on\n---\nApply always.\n")
    error = apply_vscode(tmp_path, source, target, ok=False)
    assert "review" in error.lower()
    assert not (tmp_path / target).exists()


def test_vscode_always_on_rule_writes_reviewed_project_guidance(tmp_path):
    source = ".agents/rules/docs.rule.md"
    target = ".github/copilot-instructions.md"
    put(tmp_path, source, "---\ntrigger: always_on\n---\nApply always.\n")
    put(tmp_path, target, "# Project\n\nKeep this section.\n")
    reviewed = "# Project\n\nKeep this section.\n\n## Always\n\nApply always.\n"
    apply_vscode(tmp_path, source, target, content=reviewed)
    assert (tmp_path / target).read_text(encoding="utf-8") == reviewed


def test_vscode_glob_rule_cannot_claim_project_guidance(tmp_path):
    source = ".agents/rules/docs.rule.md"
    target = ".github/copilot-instructions.md"
    put(tmp_path, source, "---\ntrigger: glob\nglobs: docs/**\n---\nReview docs.\n")
    error = apply_vscode(tmp_path, source, target, ok=False, content="# Project\n\nReview docs.\n")
    assert "always on" in error.lower() or "always-on" in error.lower() or "always_on" in error.lower()
    assert not (tmp_path / target).exists()


def test_vscode_project_guidance_cannot_map_back_to_rule(tmp_path):
    source = ".github/copilot-instructions.md"
    target = ".agents/rules/docs.rule.md"
    put(tmp_path, source, "# Project\n\nApply always.\n")
    error = apply_vscode(tmp_path, source, target, ok=False, content="---\ntrigger: always_on\n---\nApply always.\n")
    assert "unverified" in error.lower()
    assert not (tmp_path / target).exists()

def test_vscode_rule_with_blank_line_after_frontmatter_maps_to_agents(tmp_path):
    source = ".github/instructions/all.instructions.md"
    target = ".agents/rules/all.rule.md"
    put(tmp_path, source, "---\ndescription: Everywhere\napplyTo: '**'\n---\n\n# Always On\n\nApply everywhere.\n")
    apply_vscode(tmp_path, source, target)
    result = (tmp_path / target).read_text(encoding="utf-8")
    assert result.endswith("---\n\n# Always On\n\nApply everywhere.\n")


def test_rule_render_keeps_one_blank_line_after_frontmatter(tmp_path):
    source = ".agents/rules/all.rule.md"
    target = ".github/instructions/all.instructions.md"
    put(tmp_path, source, "---\ntrigger: glob\nglobs: '**'\ndescription: Everywhere\n---\n\n# Always On\n\nApply everywhere.\n")
    apply_vscode(tmp_path, source, target)
    result = (tmp_path / target).read_text(encoding="utf-8")
    assert "\n---\n\n# Always On" in result


def test_claude_rule_propagation_keeps_the_vscode_description(tmp_path):
    source = ".claude/rules/docs.md"
    target = ".github/instructions/docs.instructions.md"
    put(tmp_path, source, "---\npaths: docs/**\n---\n\n# Docs\n\nReview docs.\n")
    put(
        tmp_path,
        target,
        "---\ndescription: Curated documentation rule\napplyTo: docs/**\n---\n\n# Docs\n\nReview docs.\n",
    )
    choices = put(
        tmp_path,
        "choices.json",
        json.dumps({"systems": ["claude", "vscode"], "changes": [decision(tmp_path, source, target)]}),
    )
    cli(tmp_path, "apply", "--decisions", str(choices))
    result = (tmp_path / target).read_text(encoding="utf-8")
    assert "Curated documentation rule" in result
    assert 'description: "Docs"' not in result
    assert "Review docs." in result


def test_claude_rule_round_trip_preserves_glob_and_always_on(tmp_path):
    always, claude_always = ".agents/rules/all.rule.md", ".claude/rules/all.md"
    scoped, claude_scoped = ".agents/rules/docs.rule.md", ".claude/rules/docs.md"
    put(tmp_path, always, "---\ntrigger: always_on\ndescription: Everywhere\n---\nApply everywhere.\n")
    put(tmp_path, scoped, "---\ntrigger: glob\nglobs:\n  - '**/*'\ndescription: Docs\n---\nReview docs.\n")

    apply(tmp_path, decision(tmp_path, always, claude_always), decision(tmp_path, scoped, claude_scoped))
    assert "paths" not in (tmp_path / claude_always).read_text(encoding="utf-8")
    assert "**/*" in (tmp_path / claude_scoped).read_text(encoding="utf-8")

    apply(tmp_path, decision(tmp_path, claude_always, always), decision(tmp_path, claude_scoped, scoped))
    restored = (tmp_path / always).read_text(encoding="utf-8")
    assert "trigger: always_on" in restored
    assert "Apply everywhere." in restored
    scoped_result = (tmp_path / scoped).read_text(encoding="utf-8")
    assert "trigger: glob" in scoped_result
    assert "**/*" in scoped_result
    assert "always_on" not in scoped_result