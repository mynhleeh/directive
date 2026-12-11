from pathlib import Path
import hashlib
import json
import tomllib

from adapter_contract import ArtifactRef, HarnessAdapter, NormalizedArtifact
import codex_agents as agent_format
import sync_claude_mirror as mirror
from adapters.agents import normalize_rule, render_rule, validate_markdown, validate_transfer_tools


_CODEX_OWNED_FIELDS = {"model", "model_reasoning_effort", "nickname_candidates"}


def _discover_files(root: Path, folder: Path, kind: str, suffix: str):
    if not folder.is_dir():
        return ()
    refs = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and not mirror._is_ignored(path, folder) and path.name.endswith(suffix):
            refs.append(ArtifactRef(path.relative_to(root).as_posix(), kind, ("codex",)))
    return tuple(refs)


def validate_codex_agent(raw: bytes) -> dict[str, object]:
    data = agent_format.read_agent(raw)
    unsupported = set(data) - set(agent_format.FIELDS) - _CODEX_OWNED_FIELDS
    if unsupported:
        raise ValueError(f"Unverified Codex agent fields: {sorted(unsupported)}")
    return data


def discover_codex(root: Path) -> tuple[ArtifactRef, ...]:
    root = Path(root)
    refs = list(_discover_files(root, root / ".codex" / "agents", "agent", ".toml"))
    refs.extend(_discover_files(root, root / ".codex" / "directives" / "agents", "main_agent", ".md"))
    refs.extend(_discover_files(root, root / ".codex" / "directives" / "rules", "rule", ".rule.md"))
    refs.extend(_discover_files(root, root / ".codex" / "rules", "policy", ".rules"))
    refs.extend(_discover_files(root, root / ".codex" / "hooks", "hook", ""))
    hooks = root / ".codex" / "hooks.json"
    if hooks.is_file():
        refs.append(ArtifactRef(".codex/hooks.json", "hook", ("codex",)))
    guidance = root / "AGENTS.md"
    if guidance.is_file():
        refs.append(ArtifactRef("AGENTS.md", "guidance", ("codex",)))

    identities = {}
    for ref in refs:
        if ref.kind != "agent":
            continue
        name = validate_codex_agent((root / ref.path).read_bytes())["name"]
        if name in identities:
            raise ValueError(f"Duplicate Codex agent identity: {name}")
        identities[name] = ref.path
    return tuple(sorted(refs, key=lambda ref: ref.path))


def resolve_codex_path(path: str) -> ArtifactRef | None:
    if path == "AGENTS.md":
        return ArtifactRef(path, "guidance", ("codex",))
    if path == ".codex/hooks.json":
        return ArtifactRef(path, "hook", ("codex",))

    parts = path.split("/")
    if len(parts) < 3 or parts[0] != ".codex":
        return None
    if len(parts) >= 4 and parts[1:3] == ["directives", "agents"] and parts[-1].endswith(".md"):
        return ArtifactRef(path, "main_agent", ("codex",))
    if len(parts) >= 4 and parts[1:3] == ["directives", "rules"] and parts[-1].endswith(".rule.md"):
        return ArtifactRef(path, "rule", ("codex",))
    group = parts[1]
    if group == "agents" and len(parts) == 3 and parts[-1].endswith(".toml"):
        return ArtifactRef(path, "agent", ("codex",))
    if group == "rules" and len(parts) >= 3 and parts[-1].endswith(".rules"):
        return ArtifactRef(path, "policy", ("codex",))
    if group == "hooks" and len(parts) >= 3:
        return ArtifactRef(path, "hook", ("codex",))
    return None


class CodexAdapter:
    legacy_agent_conversion = True
    system_id = "codex"

    def validate_transfer(self, ref: ArtifactRef, raw: bytes) -> None:
        if ref.kind == "main_agent":
            validate_transfer_tools(mirror.parse_markdown(raw.decode("utf-8")), "agents")

    def semantic_value(self, ref: ArtifactRef, raw: bytes):
        if ref.kind == "agent":
            return agent_format.read_agent(raw)
        parsed = mirror.parse_markdown(raw.decode())
        return [parsed.fields, parsed.raw_blocks, parsed.body]

    def validate_legacy_identity(self, ref: ArtifactRef, raw: bytes) -> None:
        agent_format.read_agent(raw)

    def validate_in_workspace(self, root: Path, ref: ArtifactRef, raw: bytes) -> None:
        if ref.kind != "agent":
            return
        name = validate_codex_agent(raw)["name"]
        target = root / ref.path
        for other in (root / ".codex/agents").glob("*.toml"):
            if other != target and agent_format.read_agent(other.read_bytes())["name"] == name:
                raise ValueError(f"Duplicate Codex agent identity: {name}")

    def review_context(self, root: Path, choice: dict) -> None:
        configs = {}
        for rel in (".claude/settings.json", ".claude/settings.local.json", ".codex/config.toml"):
            path = root / rel
            if path.resolve() != path or not path.resolve().is_relative_to(root):
                raise ValueError(f"Linked path outside sync scope: {rel}")
            if path.exists():
                raw = path.read_bytes()
                config = tomllib.loads(raw.decode()) if rel.endswith(".toml") else json.loads(raw)
                if set(config) & {"permissions", "sandbox", "sandbox_mode", "approval_policy",
                                  "hooks", "mcp_servers", "profiles", "sandbox_workspace_write"}:
                    configs[rel] = hashlib.sha256(raw).hexdigest()
        if configs and choice.get("reviewed_config_hashes") != configs:
            raise ValueError(f"Review inherited restrictions at these exact revisions: {configs}")

    def discover(self, root: Path) -> tuple[ArtifactRef, ...]:
        return discover_codex(root)

    def resolve_path(self, root: Path, path: str) -> ArtifactRef | None:
        return resolve_codex_path(path)

    def normalize(self, ref: ArtifactRef, raw: bytes) -> NormalizedArtifact:
        if ref.kind == "rule":
            return normalize_rule(ref, raw, "agents")
        if ref.kind != "agent":
            return NormalizedArtifact(ref.kind, None, {}, raw)
        data = validate_codex_agent(raw)
        fields = {key: data[key] for key in agent_format.FIELDS}
        return NormalizedArtifact("agent", data["name"], fields, None)

    def render(self, ref: ArtifactRef, artifact: NormalizedArtifact, existing: bytes | None) -> bytes:
        if ref.kind == "rule":
            return render_rule(ref, artifact, existing, "agents")
        if artifact.kind != "agent":
            if artifact.payload is None:
                raise ValueError("Opaque artifact payload is required")
            return artifact.payload
        if artifact.identity != artifact.fields.get("name"):
            raise ValueError("Normalized Codex agent identity is inconsistent")
        unsupported = set(artifact.fields) - set(agent_format.FIELDS)
        if unsupported:
            raise ValueError(f"Unverified Codex agent fields: {sorted(unsupported)}")
        rendered = agent_format.render_agent(dict(artifact.fields), existing)
        self.validate(ref, rendered)
        return rendered

    def validate(self, ref: ArtifactRef, raw: bytes) -> None:
        if ref.kind == "agent":
            validate_codex_agent(raw)
        elif ref.kind == "rule":
            validate_markdown(ref, raw, "agents")


ADAPTER: HarnessAdapter = CodexAdapter()
