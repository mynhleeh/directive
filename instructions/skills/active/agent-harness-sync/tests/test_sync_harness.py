import hashlib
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


def decision(root, source, target, **extra):
    return dict(source=source, target=target, source_hash=signature(root / source),
                target_hash=signature(root / target), **extra)


def apply(root, *choices, ok=True):
    file = put(root, "choices.json", json.dumps({"systems": ["agents", "claude", "codex"],
                                                 "changes": choices}))
    return cli(root, "apply", "--decisions", str(file), ok=ok)


def test_inspect_shared_and_missing_baseline(tmp_path):
    skill = ".agents/skills/demo/SKILL.md"
    put(tmp_path, skill, "---\nname: demo\ndescription: Example\n---\n")
    report = cli(tmp_path, "inspect")
    assert report["files"][skill]["systems"] == ["agents", "codex"]
    assert report["files"][skill]["status"] == "unbased"
    assert not (tmp_path / ".agent-harness-sync.json").exists()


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
            sync.apply_decisions(tmp_path, choices)
    before = (tmp_path / CODEX).read_bytes()
    assert sync.apply_decisions(tmp_path, choices) == {"changed": []}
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







