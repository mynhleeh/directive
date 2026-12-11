from pathlib import Path
import json

from adapter_contract import ArtifactRef, HarnessAdapter, NormalizedArtifact
import codex_agents as agent_mapping
import sync_claude_mirror as mirror


def _discover_files(root: Path, folder: Path, kind: str, suffix: str | None):
    if not folder.is_dir():
        return ()
    refs = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or mirror._is_ignored(path, folder):
            continue
        relative = path.relative_to(folder)
        if suffix and path.name.endswith(suffix) is False:
            continue
        if kind == "skill" and len(relative.parts) < 2:
            continue
        refs.append(ArtifactRef(path.relative_to(root).as_posix(), kind, ("vscode",)))
    return tuple(refs)


def discover_vscode(root: Path) -> tuple[ArtifactRef, ...]:
    root = Path(root)
    refs = list(_discover_files(root, root / ".github" / "agents", "agent", ".agent.md"))
    refs.extend(_discover_files(root, root / ".github" / "instructions", "rule", ".instructions.md"))
    refs.extend(_discover_files(root, root / ".github" / "skills", "skill", None))
    guidance = root / ".github" / "copilot-instructions.md"
    if guidance.is_file():
        refs.append(ArtifactRef(".github/copilot-instructions.md", "guidance", ("vscode",)))
    return tuple(sorted(refs, key=lambda ref: ref.path))


def resolve_vscode_path(path: str) -> ArtifactRef | None:
    parts = path.split("/")
    if path == ".github/copilot-instructions.md":
        return ArtifactRef(path, "guidance", ("vscode",))
    if len(parts) >= 3 and parts[:2] == [".github", "agents"] and parts[-1].endswith(".agent.md"):
        return ArtifactRef(path, "agent", ("vscode",))
    if len(parts) >= 3 and parts[:2] == [".github", "instructions"] and parts[-1].endswith(".instructions.md"):
        return ArtifactRef(path, "rule", ("vscode",))
    if len(parts) >= 4 and parts[:2] == [".github", "skills"]:
        return ArtifactRef(path, "skill", ("vscode",))
    return None


def validate_vscode(ref: ArtifactRef, raw: bytes) -> None:
    if ref.kind == "rule":
        normalize_vscode_rule(ref, raw)
        return
    if ref.kind != "agent":
        raise ValueError(f"VS Code {ref.kind} mapping is unverified")
    parsed = mirror.parse_markdown(raw.decode("utf-8"))
    name = agent_mapping.shared_fields(raw, "vscode")["name"]
    expected = Path(ref.path).name.removesuffix(".agent.md")
    if name != expected:
        raise ValueError("Target filename must match agent name")
    agent_mapping.reject_unmapped_restrictions(parsed)


def normalize_vscode_rule(ref: ArtifactRef, raw: bytes) -> NormalizedArtifact:
    parsed = mirror.parse_markdown(raw.decode("utf-8"))
    if set(parsed.fields) - {"applyTo", "description"} or parsed.raw_blocks:
        raise ValueError("VS Code rule contains unverified fields")
    pattern = parsed.fields.get("applyTo")
    if not isinstance(pattern, str) or not pattern.strip():
        raise ValueError("VS Code rule without an applyTo pattern is unverified")
    paths = [part.strip() for part in pattern.split(",")]
    if any(not part or "{" in part or "}" in part for part in paths):
        raise ValueError("Unsupported VS Code rule patterns")
    return NormalizedArtifact("rule", Path(ref.path).stem, {
        "trigger": "glob", "paths": json.dumps(paths),
        "description": parsed.fields.get("description", ""),
        "developer_instructions": parsed.body.strip("\n") + "\n",
    }, None)


def normalize_vscode(ref: ArtifactRef, raw: bytes) -> NormalizedArtifact:
    if ref.kind == "rule":
        return normalize_vscode_rule(ref, raw)
    if ref.kind != "agent":
        return NormalizedArtifact(ref.kind, None, {}, raw)
    validate_vscode(ref, raw)
    fields = agent_mapping.shared_fields(raw, "vscode")
    return NormalizedArtifact("agent", fields["name"], fields, None)


def render_vscode(ref: ArtifactRef, artifact: NormalizedArtifact, existing: bytes | None) -> bytes:
    if artifact.kind == "rule":
        paths = json.loads(artifact.fields.get("paths", "[]"))
        if artifact.fields.get("trigger") != "glob" or not paths or any(
            not isinstance(path, str) or not path or any(c in path for c in ",{}") for path in paths
        ):
            raise ValueError("VS Code always-on or unsupported rule mapping is unverified")
        parsed = mirror.parse_markdown(existing.decode("utf-8")) if existing else None
        fields = dict(parsed.fields) if parsed else {}
        body = artifact.fields["developer_instructions"]
        description = mirror.resolve_rule_description(artifact.fields, fields, body, Path(ref.path).stem)
        fields.update(applyTo=", ".join(paths), description=description)
        result = mirror.render_markdown(
            list(fields.items()),
            parsed.raw_blocks if parsed else {},
            mirror.rule_render_body(body),
            parsed.eol if parsed else "\n",
        )
        return result.encode("utf-8")
    if artifact.kind != "agent":
        raise ValueError(f"VS Code {artifact.kind} mapping is unverified")
    fields = artifact.fields
    if not all(fields.get(key) for key in ("name", "description")):
        raise ValueError("Normalized agent is missing identity or description")
    body = fields.get("developer_instructions")
    if body is None or artifact.identity != fields["name"]:
        raise ValueError("Normalized agent is missing verified instructions")

    parsed = mirror.parse_markdown(existing.decode("utf-8")) if existing else None
    current = agent_mapping.shared_fields(existing, "vscode") if existing else {}
    if current and current["name"] != artifact.identity:
        raise ValueError("Different agent identities at source and target")
    target_fields = dict(parsed.fields) if parsed else {
        "name": fields["name"],
        "description": fields["description"],
    }
    target_fields.update(name=fields["name"], description=fields["description"])
    result = agent_mapping.render_markdown_agent(
        target_fields, parsed, body, parsed.eol if parsed else "\n"
    )
    validate_vscode(ref, result)
    return result


class VSCodeAdapter:
    legacy_agent_conversion = True

    def semantic_value(self, ref: ArtifactRef, raw: bytes):
        parsed = mirror.parse_markdown(raw.decode())
        return [parsed.fields, parsed.raw_blocks, parsed.body]
    system_id = "vscode"

    def discover(self, root: Path) -> tuple[ArtifactRef, ...]:
        return discover_vscode(root)

    def resolve_path(self, root: Path, path: str) -> ArtifactRef | None:
        return resolve_vscode_path(path)

    def normalize(self, ref: ArtifactRef, raw: bytes) -> NormalizedArtifact:
        return normalize_vscode(ref, raw)

    def render(self, ref: ArtifactRef, artifact: NormalizedArtifact, existing: bytes | None) -> bytes:
        return render_vscode(ref, artifact, existing)

    def validate(self, ref: ArtifactRef, raw: bytes) -> None:
        validate_vscode(ref, raw)


ADAPTER: HarnessAdapter = VSCodeAdapter()
