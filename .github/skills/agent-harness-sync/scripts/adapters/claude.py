from pathlib import Path
import sync_claude_mirror as mirror

from adapter_contract import ArtifactRef, HarnessAdapter, NormalizedArtifact
from .agents import (
    discover_markdown,
    legacy_semantic_value,
    normalize_markdown,
    render_agent,
    render_rule,
    resolve_markdown_path,
    validate_markdown,
    validate_transfer_tools,
)


class ClaudeAdapter:
    legacy_agent_conversion = True
    system_id = "claude"

    semantic_value = staticmethod(legacy_semantic_value)

    def validate_transfer(self, ref: ArtifactRef, raw: bytes) -> None:
        if ref.kind == "agent":
            validate_transfer_tools(mirror.parse_markdown(raw.decode()), self.system_id)

    def discover(self, root: Path) -> tuple[ArtifactRef, ...]:
        return discover_markdown(root, ".claude", self.system_id)

    def resolve_path(self, root: Path, path: str) -> ArtifactRef | None:
        return resolve_markdown_path(path, ".claude", self.system_id)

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


ADAPTER: HarnessAdapter = ClaudeAdapter()
