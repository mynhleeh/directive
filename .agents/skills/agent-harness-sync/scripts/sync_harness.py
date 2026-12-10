"""Inspect project harnesses and apply hash-bound user decisions. Python 3.11+."""
import argparse
import ast
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tomllib
import subprocess
import sys
import tempfile

import codex_agents as agents
import sync_claude_mirror as mirror


SYSTEMS = ("agents", "claude", "codex")
STATE = ".agent-harness-sync.json"
LEGACY = ".claude-mirror-manifest.json"


def digest(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else None


def checked(root, rel):
    if not isinstance(rel, str) or not rel or any(
        part in ("", ".", "..") or ":" in part or "\\" in part
        for part in rel.split("/")
    ):
        raise ValueError(f"Invalid relative path: {rel!r}")
    path = root / rel
    if path.resolve() != path or not path.resolve().is_relative_to(root):
        raise ValueError(f"Linked path outside sync scope: {rel}")
    return path


def load_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def atomic_write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        if path.exists():
            temp.chmod(path.stat().st_mode)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def load_state(root):
    state = load_json(checked(root, STATE), {"version": 1, "systems": [], "files": {}, "partial": {}})
    if state.get("version") != 1 or not isinstance(state.get("files"), dict):
        raise ValueError("Invalid agent-harness-sync manifest")
    return state


def save_state(root, state):
    path = checked(root, STATE)
    raw = (json.dumps(state, indent=2, sort_keys=True) + "\n").encode()
    if not path.exists() or path.read_bytes() != raw:
        atomic_write(path, raw)


def artifact(rel):
    if rel in ("CLAUDE.md", "AGENTS.md"):
        return ("claude" if rel == "CLAUDE.md" else "codex"), "guidance"
    parts = rel.split("/")
    side = parts[0][1:]
    if not parts[0].startswith(".") or side not in SYSTEMS or len(parts) < 2:
        raise ValueError(f"Outside project harnesses: {rel}")
    group = parts[1]
    if group == "agents" and len(parts) >= 3:
        valid = (len(parts) == 3 and rel.endswith(".toml")) if side == "codex" else (
            len(parts) == 3 and rel.endswith(".md") or len(parts) == 4 and parts[-1] == "agent.md")
        if valid:
            return side, "agent"
    if group == "skills" and len(parts) >= 4 and side != "codex":
        return side, "skill"
    if group == "rules" and len(parts) >= 3 and rel.endswith(".rules" if side == "codex" else ".md"):
        return side, "policy" if side == "codex" else "rule"
    if rel == ".codex/hooks.json" or (side in ("codex", "claude") and group == "hooks" and len(parts) >= 3):
        return side, "hook"
    if rel == ".claude/settings.json":
        return side, "hook"
    raise ValueError(f"Unsupported artifact: {rel}")


def owners(rel):
    side, kind = artifact(rel)
    return ["agents", "codex"] if side == "agents" and kind == "skill" else [side]


def git(root, *args):
    try:
        run = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                             encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    return run.stdout.strip() if run.returncode == 0 else None


def semantic_hash(rel, raw):
    if raw is None:
        return None
    side, kind = artifact(rel)
    if kind == "agent" and side == "codex":
        value = agents.read_agent(raw)
    elif kind in ("agent", "rule"):
        parsed = mirror.parse_markdown(raw.decode())
        value = [parsed.fields, parsed.raw_blocks, parsed.body]
    else:
        return digest(raw)
    return digest(json.dumps(value, sort_keys=True, default=str).encode())


def inspect_workspace(root, history=()):
    state = load_state(root)
    baseline = {}
    for entry in mirror._load_manifest(checked(root, LEGACY)).values():
        for side in ("agents", "claude"):
            baseline[entry[side + "_path"]] = entry[side + "_sha256"]
    baseline.update(state["files"])
    paths = set(baseline)
    for dirname in (".agents", ".claude", ".codex"):
        base = checked(root, dirname)
        for group in ("agents", "rules", "skills", "hooks"):
            folder = checked(root, f"{dirname}/{group}")
            for path in folder.rglob("*"):
                if path.is_file() and not mirror._is_ignored(path, folder):
                    paths.add(path.relative_to(root).as_posix())
    for rel in ("AGENTS.md", "CLAUDE.md", ".codex/hooks.json", ".claude/settings.json"):
        if checked(root, rel).is_file():
            paths.add(rel)
    files = {}
    for rel in sorted(paths):
        try:
            sides = owners(rel)
        except ValueError:
            continue
        path = checked(root, rel)
        exists = path.is_file()
        raw = path.read_bytes() if exists else None
        current = digest(raw)
        status = "unbased" if rel not in baseline else "unchanged" if baseline[rel] == current else "changed"
        files[rel] = dict(systems=sides, hash=current, baseline=baseline.get(rel), status=status,
                          modified=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
                          if exists else None)
        if rel in state.get("semantic", {}):
            try:
                equivalent = semantic_hash(rel, raw) == state["semantic"][rel]
                files[rel]["semantic_status"] = "equivalent" if equivalent else "different"
            except (UnicodeError, ValueError) as error:
                files[rel]["parse_error"] = str(error)
    histories = {}
    for rel in history:
        checked(root, rel)
        if rel not in files:
            raise ValueError(f"Unknown history path: {rel}")
        histories[rel] = dict(commits=git(root, "log", "-5", "--format=%h %aI %s", "--", rel),
                              status=git(root, "status", "--porcelain", "--", rel),
                              diff=git(root, "diff", "HEAD", "--", rel))
    return dict(files=files, systems=state["systems"], partial=state.get("partial", {}),
                pending=state.get("pending"),
                present=[s for s in SYSTEMS if (root / ("." + s)).is_dir()
                         or s == "codex" and (root / "AGENTS.md").exists()
                         or s == "claude" and (root / "CLAUDE.md").exists()],
                git_shallow=git(root, "rev-parse", "--is-shallow-repository"), history=histories)


def validate_identity(root, target, raw):
    side, _ = artifact(target)
    name = agents.shared_fields(raw, side)["name"]
    if side != "codex" and name != mirror._expected_agent_name_from_key(target.split("/", 1)[1]):
        raise ValueError("Target filename must match agent name")
    if side == "codex":
        for other in (root / ".codex/agents").glob("*.toml"):
            if other != root / target and agents.read_agent(other.read_bytes())["name"] == name:
                raise ValueError(f"Duplicate Codex agent identity: {name}")


def validate_policy(text):
    """Validate the documented literal prefix_rule subset without executing it."""
    try:
        nodes = ast.parse(text).body
        for node in nodes:
            call = node.value if isinstance(node, ast.Expr) else None
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != "prefix_rule" or call.args:
                raise ValueError("Expected a literal prefix_rule")
            args = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
            pattern = args.get("pattern")
            if (len(args) != len(call.keywords) or set(args) - {"pattern", "decision", "justification", "match", "not_match"}
                    or args.get("decision", "allow") not in ("allow", "prompt", "forbidden")
                    or not isinstance(pattern, list) or not pattern
                    or not all(isinstance(token, str) and token for token in pattern)):
                raise ValueError("Unsupported prefix_rule fields or pattern")
            if "justification" in args and not isinstance(args["justification"], str):
                raise ValueError("Invalid justification")
            for key in ("match", "not_match"):
                if key in args and not (isinstance(args[key], list) and all(isinstance(x, str) for x in args[key])):
                    raise ValueError(f"Invalid {key} examples")
    except (SyntaxError, ValueError, TypeError) as error:
        raise ValueError(f"Invalid or unsupported command policy: {error}") from error


def output_for(root, choice, raw, old):
    src, dst = choice["source"], choice["target"]
    source_side, source_kind = artifact(src)
    target_side, target_kind = artifact(dst)
    if choice.get("action", "write") == "delete":
        if choice.get("confirm_delete") is not True:
            raise ValueError("Deletion requires confirm_delete")
        if raw is not None:
            raise ValueError("Deletion source still exists")
        return None
    if choice.get("action", "write") != "write" or raw is None:
        raise ValueError("Missing write source or unknown action")
    if source_kind == target_kind == "agent":
        if "codex" in (source_side, target_side):
            configs = {}
            for rel in (".claude/settings.json", ".claude/settings.local.json", ".codex/config.toml"):
                path = checked(root, rel)
                if path.exists():
                    data = path.read_bytes()
                    config = tomllib.loads(data.decode()) if rel.endswith(".toml") else json.loads(data)
                    if set(config) & {"permissions", "sandbox", "sandbox_mode", "approval_policy",
                                      "hooks", "mcp_servers", "profiles", "sandbox_workspace_write"}:
                        configs[rel] = digest(data)
            if configs and choice.get("reviewed_config_hashes") != configs:
                raise ValueError(f"Review inherited restrictions at these exact revisions: {configs}")
        validate_identity(root, src, raw)
        fields = choice.get("fields", agents.FIELDS)
        if not fields or set(fields) - set(agents.FIELDS):
            raise ValueError("Invalid agent field selection")
        result = agents.convert_agent(raw, source_side, target_side, old, fields,
                                      choice.get("accepted_unmapped", ()), choice.get("merged_fields"))
        validate_identity(root, dst, result)
        return result
    if source_kind == target_kind == "skill":
        if src.split("/", 2)[2] != dst.split("/", 2)[2]:
            raise ValueError("Skill paths differ")
        if dst.endswith("/SKILL.md"):
            mirror._validate_skill_frontmatter(Path(dst).parent.name, raw.decode(), dst)
        return raw
    if source_kind == target_kind == "rule" and "content" not in choice:
        convert = mirror.transform_rule_to_claude if target_side == "claude" else mirror.transform_rule_to_agents
        return convert(raw.decode(), old.decode() if old else None).encode()
    if {source_kind, target_kind} <= {"rule", "policy", "hook", "guidance"} and isinstance(choice.get("content"), str):
        result = choice["content"]
        if "policy" in (source_kind, target_kind):
            if {src, dst}.isdisjoint({".claude/settings.json"}):
                raise ValueError("Only command permissions can map to a command policy")
            if target_kind == "policy":
                if not isinstance(json.loads(raw).get("permissions"), dict):
                    raise ValueError("Source lacks command permissions for policy review")
                validate_policy(result)
            else:
                validate_policy(raw.decode())
                previous = json.loads(old) if old else {}
                config = json.loads(result)
                if not isinstance(config, dict) or not isinstance(config.get("permissions"), dict):
                    raise ValueError("Destination policy requires a permissions object")
                if {k: v for k, v in config.items() if k != "permissions"} != {
                    k: v for k, v in previous.items() if k != "permissions"
                }:
                    raise ValueError("Command policy edit affects unrelated Claude settings")
            return result.encode()
        if dst.endswith(".json"):
            config = json.loads(result)
            if not isinstance(config, dict) or not isinstance(config.get("hooks"), dict):
                raise ValueError("Expected a hooks object in the reviewed configuration")
            for groups in config["hooks"].values():
                if not isinstance(groups, list) or any(
                    not isinstance(group, dict) or not isinstance(group.get("hooks"), list)
                    or any(not isinstance(hook, dict) or not hook.get("type")
                           for hook in group["hooks"]) for group in groups
                ):
                    raise ValueError("Invalid hooks event handlers")
            if old and dst == ".claude/settings.json":
                previous = json.loads(old)
                if {k: v for k, v in config.items() if k != "hooks"} != {
                    k: v for k, v in previous.items() if k != "hooks"
                }:
                    raise ValueError("Reviewed hook changes affect unrelated Claude settings")
        if target_kind == "rule":
            mirror.extract_canonical_rule(result, target_side)
        return result.encode()
    raise ValueError("Explicitly review the full destination content for this mapping")


@contextmanager
def writer_lock(root):
    """OS releases the advisory writer lock even after a process crash."""
    key = digest(str(root).casefold().encode())
    with (Path(tempfile.gettempdir()) / f"agent-harness-{key}.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def apply_decisions(root, decisions):
    changes = decisions["changes"]
    with writer_lock(root):
        state = load_state(root)
        systems = decisions.get("systems", state["systems"])
        if not systems or set(systems) - set(SYSTEMS):
            raise ValueError("Choose participating systems")
        changed = []
        errors = []
        for choice in changes:
            src, dst = choice["source"], choice["target"]
            source, target = checked(root, src), checked(root, dst)
            if not all(set(owners(rel)) & set(systems) for rel in (src, dst)):
                raise ValueError("Decision outside selected systems")
            evidence = {}
            for rel, expected in choice.get("inputs", {}).items():
                path = checked(root, rel)
                if not set(owners(rel)) & set(systems):
                    raise ValueError(f"Input outside selected systems: {rel}")
                data = path.read_bytes() if path.is_file() else None
                if digest(data) != expected:
                    raise ValueError(f"Merge input changed: {rel}")
                evidence[path] = data
            raw = source.read_bytes() if source.exists() else None
            old = target.read_bytes() if target.exists() else None
            token = digest(json.dumps(choice, sort_keys=True).encode())
            pending = state.get("pending", {})
            if digest(raw) != choice["source_hash"]:
                raise ValueError(f"Source changed: {src}")
            resumed = pending.get("token") == token and pending.get("result_hash") == digest(old)
            superseded = pending and choice.get("supersedes") == pending.get("token") and pending.get("target") == dst
            if superseded and digest(old) == choice["target_hash"]:
                state.pop("pending")
                pending = {}
            if pending and pending.get("token") != token:
                # A completed prefix can be rechecked while replaying the original decisions.
                if state.get("applied", {}).get(token) == [digest(raw), digest(old)]:
                    continue
                raise ValueError("Resume the pending decision or inspect before recovery")
            if not resumed:
                if digest(old) != choice["target_hash"]:
                    if state.get("applied", {}).get(token) == [digest(raw), digest(old)]:
                        continue
                    raise ValueError(f"Target changed: {dst}")
                try:
                    result = output_for(root, choice, raw, old)
                except ValueError as error:
                    errors.append(f"{dst}: {error}")
                    continue
                if result != old:
                    state["pending"] = dict(token=token, result_hash=digest(result), target=dst)
                    save_state(root, state)
                    for path, before in ((source, raw), (target, old), *evidence.items()):
                        if (path.read_bytes() if path.exists() else None) != before:
                            raise ValueError(f"Input changed: {path}")
                    if result is None:
                        target.unlink()
                    else:
                        atomic_write(target, result)
                    if (target.read_bytes() if target.exists() else None) != result:
                        raise ValueError(f"Verification failed: {dst}")
                    changed.append(dst)
            after = digest(target.read_bytes()) if target.exists() else None
            state.pop("pending", None)
            if "fields" in choice or "content" in choice or "merged_fields" in choice:
                receipts = state.setdefault("partial", {}).setdefault(src + " -> " + dst, {})
                for field in choice.get("fields", ["reviewed_content"]):
                    receipts[field] = dict(source_hash=digest(raw), target_hash=after)
            else:
                state["files"].update({src: digest(raw), dst: after})
                state.setdefault("semantic", {}).update({
                    src: semantic_hash(src, raw),
                    dst: semantic_hash(dst, target.read_bytes() if target.exists() else None),
                })
            state.setdefault("applied", {})[token] = [digest(raw), after]
            save_state(root, state)
        if not errors or changed:
            state["systems"] = decisions.get("remember_systems", state["systems"] or systems)
            save_state(root, state)
        if errors:
            raise ValueError("\n".join(errors))
    return {"changed": changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inspect", "apply"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--history", action="append", default=[])
    parser.add_argument("--decisions", type=Path)
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if args.mode == "inspect":
            report = inspect_workspace(root, args.history)
        elif args.decisions:
            report = apply_decisions(root, load_json(args.decisions, {}))
        else:
            parser.error("apply needs --decisions")
        print(json.dumps(report, indent=2, ensure_ascii=True))
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
