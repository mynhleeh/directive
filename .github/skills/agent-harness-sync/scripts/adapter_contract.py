from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class ArtifactRef:
    path: str
    kind: str
    owners: tuple[str, ...]


@dataclass(frozen=True)
class NormalizedArtifact:
    kind: str
    identity: str | None
    fields: Mapping[str, str]
    payload: bytes | None


class HarnessAdapter(Protocol):
    system_id: str

    def discover(self, root: Path) -> Iterable[ArtifactRef]: ...

    def resolve_path(self, root: Path, path: str) -> ArtifactRef | None: ...

    def normalize(self, ref: ArtifactRef, raw: bytes) -> NormalizedArtifact: ...

    def render(
        self,
        ref: ArtifactRef,
        artifact: NormalizedArtifact,
        existing: bytes | None,
    ) -> bytes: ...

    def validate(self, ref: ArtifactRef, raw: bytes) -> None: ...
