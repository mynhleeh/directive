import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[2]


def run_hook(tmp_path, source, guidance, shell=None):
    config = ROOT / ".codex/hooks.json"
    assert config.is_file(), "SessionStart hook has not been registered"
    groups = json.loads(config.read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    handlers = [hook for group in groups if re.search(group["matcher"], source)
                for hook in group["hooks"]]
    assert len(handlers) == 1
    repo = tmp_path / "repo with spaces"
    nested = repo / "nested"
    nested.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    shutil.copytree(ROOT / ".codex/hooks", repo / ".codex/hooks")
    if guidance is not None:
        (repo / "AGENTS.md").write_text(guidance, encoding="utf-8")
    hook = handlers[0]
    argv = (["powershell", "-NoProfile", "-Command", hook.get("commandWindows", hook["command"])]
            if os.name == "nt" else ["sh", "-c", hook["command"]])
    if shell == "cmd":
        argv = [os.environ["COMSPEC"], "/d", "/c", hook["commandWindows"]]
        # Pass the registered command verbatim after /c.
        argv = subprocess.list2cmdline(argv[:3]) + " " + argv[3]
    return subprocess.run(argv, cwd=nested, input=json.dumps({"source": source}),
                          capture_output=True, text=True, timeout=15)


@pytest.mark.parametrize("source", ["startup", "resume", "compact"])
def test_session_context(tmp_path, source):
    marker = "Workspace instruction: dùng dữ liệu thử."
    result = run_hook(tmp_path, source, marker)
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["hookEventName"] == "SessionStart"
    context = output["additionalContext"]
    assert marker in context
    assert ("pending step" in context) == (source != "startup")


def test_missing_guidance_is_visible(tmp_path):
    result = run_hook(tmp_path, "startup", None)
    assert result.returncode != 0
    assert "AGENTS.md" in result.stderr


@pytest.mark.skipif(os.name != "nt", reason="Windows command interpreter")
def test_windows_default_shell(tmp_path):
    result = run_hook(tmp_path, "resume", "Windows workspace guidance", shell="cmd")
    assert result.returncode == 0, result.stderr
    assert "Windows workspace guidance" in result.stdout
