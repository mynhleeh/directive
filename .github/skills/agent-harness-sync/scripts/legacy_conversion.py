"""Legacy format-specific conversion and review guards."""
import ast
import json
from pathlib import Path

import codex_agents as agents
import sync_claude_mirror as mirror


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


def manifest_baseline(root, checked):
    baseline = {}
    for entry in mirror._load_manifest(checked(root, ".claude-mirror-manifest.json")).values():
        for side in ("agents", "claude"):
            baseline[entry[side + "_path"]] = entry[side + "_sha256"]
    return baseline


def preflight(source_side, source_kind, target_side, target_kind):
    if "vscode" in (source_side, target_side) and (
        source_kind != "agent" or target_kind != "agent"
    ):
        raise ValueError("VS Code rule and skill conversion is unverified")


def convert(root, choice, raw, old, adapters, source_adapter, source_ref,
            target_adapter, target_ref, validate_identity):
    src, dst = choice["source"], choice["target"]
    source_side, source_kind = source_adapter.system_id, source_ref.kind
    target_side, target_kind = target_adapter.system_id, target_ref.kind
    if source_kind == target_kind == "agent":
        validate_transfer = getattr(source_adapter, "validate_transfer", None)
        if validate_transfer is not None:
            validate_transfer(source_ref, raw)
        validate_identity(root, src, raw, adapters)
        fields = choice.get("fields", agents.FIELDS)
        if not fields or set(fields) - set(agents.FIELDS):
            raise ValueError("Invalid agent field selection")
        result = agents.convert_agent(raw, source_side, target_side, old, fields,
                                      choice.get("accepted_unmapped", ()), choice.get("merged_fields"))
        validate_identity(root, dst, result, adapters)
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

