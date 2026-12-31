from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


VALID_TYPES = ("skill", "agent")
VALID_STATUSES = ("draft", "quarantine", "active", "archived")
VALID_MODEL_TIERS = ("fast", "balanced", "reasoning")
VALID_PROVIDERS = (
    "claude",
    "codex",
    "antigravity",
    "gemini",
    "jarvis",
    "ultron",
    "cursor",
    "copilot",
    "windsurf",
)


@dataclass
class PandoraPack:
    id: str
    name: str
    description: str = ""
    skills: list[str] = field(default_factory=list)
    agents: list[str] = field(default_factory=list)
    providers: list[str] = field(default_factory=lambda: ["claude", "codex", "antigravity"])
    tags: list[str] = field(default_factory=list)
    file_path: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "skills": list(self.skills),
            "agents": list(self.agents),
            "providers": list(self.providers),
            "tags": list(self.tags),
            "filePath": self.file_path,
            "updatedAt": self.updated_at,
        }


@dataclass
class OriginInfo:
    kind: str = "local"  # local | github | gist | url | adopted
    source_url: str | None = None
    source_ref: str | None = None
    source_provider: str | None = None
    cloned_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "OriginInfo":
        if not isinstance(data, dict):
            return cls()
        return cls(
            kind=str(data.get("kind") or "local"),
            source_url=data.get("source_url"),
            source_ref=data.get("source_ref"),
            source_provider=data.get("source_provider"),
            cloned_at=data.get("cloned_at"),
        )


@dataclass
class ScanFinding:
    rule_id: str
    severity: str  # low | medium | high
    message: str
    file: str = ""
    line: int | None = None
    snippet: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScanReport:
    safe: bool
    risk_level: str  # clean | low | medium | high
    findings: list[ScanFinding] = field(default_factory=list)
    executable_files: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "safe": self.safe,
            "riskLevel": self.risk_level,
            "findings": [f.to_dict() for f in self.findings],
            "executableFiles": list(self.executable_files),
        }


@dataclass
class PandoraItem:
    id: str
    name: str
    type: str  # skill | agent
    status: str = "active"  # draft | quarantine | active | archived
    version: str = "1.0.0"
    description: str = ""
    body: str = ""
    tags: list[str] = field(default_factory=list)
    triggers: list[str] = field(default_factory=list)
    compatible_providers: list[str] = field(default_factory=lambda: ["all"])
    # Agent-specific fields
    model_tier: str = "balanced"  # fast | balanced | reasoning
    readonly: bool = False
    tools: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    # Jarvis/extra hints
    area: str = "custom"
    stages: list[str] = field(default_factory=list)
    origin: OriginInfo = field(default_factory=OriginInfo)
    extra_files: dict[str, str] = field(default_factory=dict)
    file_path: str = ""
    updated_at: str = ""

    def to_dict(self, include_body: bool = True) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "status": self.status,
            "version": self.version,
            "description": self.description,
            "tags": list(self.tags),
            "triggers": list(self.triggers),
            "compatibleProviders": list(self.compatible_providers),
            "modelTier": self.model_tier,
            "readonly": self.readonly,
            "tools": list(self.tools),
            "skills": list(self.skills),
            "area": self.area,
            "stages": list(self.stages),
            "origin": self.origin.to_dict(),
            "extraFiles": sorted(self.extra_files.keys()),
            "filePath": self.file_path,
            "updatedAt": self.updated_at,
        }
        if include_body:
            payload["body"] = self.body
            payload["extraFileContents"] = dict(self.extra_files)
        return payload


@dataclass
class CompiledFile:
    relative_path: str
    content: str
    mode: str = "file"  # file | managed_block
    marker_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "relativePath": self.relative_path,
            "content": self.content,
            "mode": self.mode,
            "markerId": self.marker_id,
        }
