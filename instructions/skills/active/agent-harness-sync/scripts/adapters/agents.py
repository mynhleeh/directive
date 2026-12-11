import json
from pathlib import Path

from adapter_contract import ArtifactRef, HarnessAdapter, NormalizedArtifact
import codex_agents as agent_mapping
import sync_claude_mirror as mirror


_GROUPS = {
    "agents": "agent",
    "rules": "rule",
    "skills": "skill",
    "hooks": "hook",
}


def legacy_semantic_value(ref: ArtifactRef, raw: bytes):
    parsed = mirror.parse_markdown(raw.decode())
    return [parsed.fields, parsed.raw_blocks, parsed.body]


def resolve_markdown_path(path: str, directory: str, system_id: str) -> ArtifactRef | None:
    if directory == ".claude":
        if path == "CLAUDE.md":
            return ArtifactRef(path, "guidance", (system_id,))
        if path == ".claude/settings.json":
            return ArtifactRef(path, "hook", (system_id,))
    parts = path.split("/")
    if len(parts) < 3 or parts[0] != directory:
        return None

    group = parts[1]
    relative = parts[2:]
    kind = _GROUPS.get(group)
    if kind == "agent" and not (
        len(relative) == 1 and relative[0].endswith(".md")
        or len(relative) == 2 and relative[-1] == "agent.md"
    ):
        return None
    if kind == "rule" and not relative[-1].endswith(".md"):
        return None
    if kind == "skill" and len(relative) < 2:
        return None
    if kind == "hook" and not relative:
        return None
    if kind is None:
        return None

    owners = ("agents", "codex") if directory == ".agents" and kind == "skill" else (system_id,)
    return ArtifactRef(path, kind, owners)


def discover_markdown(root: Path, directory: str, system_id: str) -> tuple[ArtifactRef, ...]:
    root = Path(root)
    refs = []
    for group, kind in _GROUPS.items():
        folder = root / directory / group
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or mirror._is_ignored(path, folder):
                continue
            ref = resolve_markdown_path(path.relative_to(root).as_posix(), directory, system_id)
            if ref:
                refs.append(ref)
    if directory == ".claude":
        for path in ("CLAUDE.md", ".claude/settings.json"):
            ref = resolve_markdown_path(path, directory, system_id)
            if ref and (root / ref.path).is_file():
                refs.append(ref)
    return tuple(sorted(refs, key=lambda ref: ref.path))



def validate_transfer_tools(parsed, system_id):
    declared_tools = mirror._parse_agent_tools(parsed, system_id)
    mapping = mirror.FORWARD_TOOL_MAP if system_id == "agents" else mirror.REVERSE_TOOL_MAP
    unknown = sorted(set(declared_tools or ()) - set(mapping))
    if unknown:
        raise ValueError(f"Unverified agent tools: {unknown}")

def normalize_agent(raw: bytes, system_id: str) -> NormalizedArtifact:
    text = raw.decode("utf-8")
    parsed = mirror.parse_markdown(text)
    unverified = set(parsed.fields) - {"name", "description", "tools", "version"}
    if unverified:
        raise ValueError(f"Unverified agent fields: {sorted(unverified)}")
    validate_transfer_tools(parsed, system_id)
    name, description, tools, body = mirror.extract_shared_agent_canonical(
        text, system_id
    )
    fields = {
        "name": name,
        "description": description,
        "developer_instructions": body,
    }
    if tools is not None:
        fields["tools"] = json.dumps(tools)
    return NormalizedArtifact("agent", name, fields, None)


def normalize_rule(ref: ArtifactRef, raw: bytes, system_id: str) -> NormalizedArtifact:
    trigger, paths, body = mirror.extract_canonical_rule(raw.decode("utf-8"), system_id)
    fields = {
        "trigger": trigger,
        "paths": json.dumps(paths),
        "developer_instructions": body,
    }
    if system_id == "agents":
        fields["description"] = mirror._parse_agents_rule(raw.decode("utf-8"))[2]
    return NormalizedArtifact("rule", Path(ref.path).stem, fields, None)


def normalize_markdown(ref: ArtifactRef, raw: bytes, system_id: str) -> NormalizedArtifact:
    if ref.kind == "agent":
        return normalize_agent(raw, system_id)
    if ref.kind == "rule":
        return normalize_rule(ref, raw, system_id)
    return NormalizedArtifact(ref.kind, None, {}, raw)


def mapped_tools(fields: dict[str, str], parsed, system_id: str):
    source_tools = json.loads(fields.get("tools", "null"))
    if source_tools is not None and not isinstance(source_tools, list):
        raise ValueError("Normalized agent tools must be a list or null")
    existing = mirror._parse_agent_tools(parsed, system_id) if parsed else None
    if source_tools is None:
        if existing is not None:
            raise ValueError("Cannot remove tools while the destination still declares them")
        return None

    tools = source_tools if system_id == "agents" else [
        mirror.FORWARD_TOOL_MAP[tool]
        for tool in source_tools
        if tool in mirror.FORWARD_TOOL_MAP
    ]
    if not tools:
        raise ValueError(f"No verified tools can be represented on {system_id}")
    default_tools = (
        ["Skill", "Glob", "Grep"]
        if system_id == "claude" and set(tools) & {"Read", "Bash"}
        else []
    )
    is_mapped = (
        (lambda tool: tool in mirror.FORWARD_TOOL_MAP)
        if system_id == "agents"
        else (lambda tool: tool in mirror.REVERSE_TOOL_MAP)
    )
    merged = mirror._merge_tools_preserving_order(existing, tools, is_mapped, default_tools)
    if not merged:
        raise ValueError(f"Rendered tools are empty on {system_id}")
    return merged


def render_agent(ref: ArtifactRef, artifact: NormalizedArtifact, existing: bytes | None, system_id: str):
    fields = artifact.fields
    name = fields.get("name")
    description = fields.get("description")
    body = fields.get("developer_instructions")
    if not name or not description or body is None or artifact.identity != name:
        raise ValueError("Normalized agent is missing verified identity or content")

    parsed = mirror.parse_markdown(existing.decode("utf-8")) if existing else None
    current = agent_mapping.shared_fields(existing, system_id) if existing else {}
    if current and current["name"] != name:
        raise ValueError("Different agent identities at source and target")
    target_fields = dict(parsed.fields) if parsed else {"name": name, "description": description}
    target_fields.update(name=name, description=description)
    if system_id == "agents" and parsed is None:
        target_fields["version"] = "1.0.0"
    tools = mapped_tools(dict(fields), parsed, system_id)
    if tools is not None:
        target_fields["tools"] = tools
    rendered_body = mirror.translate_body_tools(body, to_claude=system_id == "claude")
    result = mirror.render_markdown(
        list(target_fields.items()),
        parsed.raw_blocks if parsed else {},
        rendered_body,
        parsed.eol if parsed else "\n",
        raw_inline=parsed.raw_inline if parsed else {},
    ).encode()
    validate_markdown(ref, result, system_id)
    return result


def render_rule(ref: ArtifactRef, artifact: NormalizedArtifact, existing: bytes | None, system_id: str):
    fields = artifact.fields
    trigger = fields.get("trigger")
    paths = json.loads(fields.get("paths", "[]"))
    body = fields.get("developer_instructions")
    if trigger not in ("always_on", "glob") or body is None:
        raise ValueError("Normalized rule is missing its trigger or instructions")
    if trigger == "glob" and not paths:
        raise ValueError("Glob rules require at least one path")

    parsed = mirror.parse_markdown(existing.decode("utf-8")) if existing else None
    rendered_body = mirror.translate_body_tools(body, to_claude=system_id == "claude")
    if system_id == "agents":
        props = dict(parsed.fields) if parsed else {}
        description = mirror.resolve_rule_description(fields, props, body, Path(ref.path).stem)
        props.update(trigger=trigger, description=description)
        if trigger == "glob":
            props["globs"] = paths
        else:
            props.pop("globs", None)
    else:
        props = dict(parsed.fields) if parsed else {}
        if trigger == "glob":
            props["paths"] = paths
        else:
            props.pop("paths", None)
    result = mirror.render_markdown(
        list(props.items()),
        parsed.raw_blocks if parsed else {},
        mirror.rule_render_body(rendered_body) if props else rendered_body.lstrip("\n"),
        parsed.eol if parsed else "\n",
        raw_inline=parsed.raw_inline if parsed else {},
    ).encode()
    validate_markdown(ref, result, system_id)
    return result


def validate_markdown(ref: ArtifactRef, raw: bytes, system_id: str) -> None:
    text = raw.decode("utf-8")
    if ref.kind == "agent":
        name = mirror._require_agent_identity(mirror.parse_markdown(text), system_id)[0]
        expected = mirror._expected_agent_name_from_key(ref.path.split("/", 1)[1])
        if not expected or name != expected:
            raise ValueError("Target filename must match agent name")
        mirror._parse_agent_tools(mirror.parse_markdown(text), system_id)
    elif ref.kind == "rule":
        mirror.extract_canonical_rule(text, system_id)
    elif ref.kind == "skill" and Path(ref.path).name == "SKILL.md":
        mirror._validate_skill_frontmatter(Path(ref.path).parent.name, text, ref.path)


class AgentsAdapter:
    legacy_agent_conversion = True
    system_id = "agents"

    semantic_value = staticmethod(legacy_semantic_value)

    def validate_transfer(self, ref: ArtifactRef, raw: bytes) -> None:
        if ref.kind == "agent":
            validate_transfer_tools(mirror.parse_markdown(raw.decode()), self.system_id)

    def discover(self, root: Path) -> tuple[ArtifactRef, ...]:
        return discover_markdown(root, ".agents", self.system_id)

    def resolve_path(self, root: Path, path: str) -> ArtifactRef | None:
        return resolve_markdown_path(path, ".agents", self.system_id)

    def normalize(self, ref: ArtifactRef, raw: bytes) -> NormalizedArtifact:
        return normalize_markdown(ref, raw, self.system_id)

    def render(self, ref: ArtifactRef, artifact: NormalizedArtifact, existing: bytes | None) -> bytes:
        if artifact.kind == "agent":
            return render_agent(ref, artifact, existing, self.system_id)
        if artifact.kind == "rule":
            return render_rule(ref, artifact, existing, self.system_id)
        if artifact.payload is None:
            raise ValueError("Opaque artifact payload is required")
        return artifact.payload

    def validate(self, ref: ArtifactRef, raw: bytes) -> None:
        validate_markdown(ref, raw, self.system_id)


ADAPTER: HarnessAdapter = AgentsAdapter()
