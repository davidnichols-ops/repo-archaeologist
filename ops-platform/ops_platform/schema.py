"""Shared dataclasses for ops-platform reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class CommandResult:
    """The result of running one external command."""

    command: str
    returncode: int
    stdout: str = ""
    stderr: str = ""
    duration_ms: float = 0.0
    parsed: Dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.returncode == 0


@dataclass
class CapabilityResult:
    """One capability exercised by an adapter."""

    name: str
    status: str  # ok, skipped, error
    result: CommandResult = field(default_factory=lambda: CommandResult("", 0))
    output: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RepoStatus:
    """Status of a single subsystem."""

    name: str
    path: str
    exists: bool = False
    adapter: str = ""
    status: str = "unknown"  # unknown, ok, error
    capabilities: List[CapabilityResult] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


@dataclass
class PlatformReport:
    """Aggregated cross-repo platform report."""

    timestamp: str
    config: Dict[str, Any] = field(default_factory=dict)
    health: List[RepoStatus] = field(default_factory=list)
    audit: List[RepoStatus] = field(default_factory=list)
    snapshot: Optional[Dict[str, Any]] = None
    capabilities: List[CapabilityResult] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "config": self.config,
            "health": [
                {
                    "name": r.name,
                    "path": r.path,
                    "status": r.status,
                    "capabilities": [
                        {
                            "name": c.name,
                            "status": c.status,
                            "output": c.output,
                            "command": c.result.command,
                            "returncode": c.result.returncode,
                        }
                        for c in r.capabilities
                    ],
                    "summary": r.summary,
                    "errors": r.errors,
                }
                for r in self.health
            ],
            "audit": [
                {
                    "name": r.name,
                    "path": r.path,
                    "status": r.status,
                    "capabilities": [
                        {
                            "name": c.name,
                            "status": c.status,
                            "output": c.output,
                        }
                        for c in r.capabilities
                    ],
                    "errors": r.errors,
                }
                for r in self.audit
            ],
            "snapshot": self.snapshot,
            "capabilities": [
                {
                    "name": c.name,
                    "status": c.status,
                    "output": c.output,
                    "command": c.result.command,
                    "returncode": c.result.returncode,
                }
                for c in self.capabilities
            ],
            "errors": self.errors,
        }
