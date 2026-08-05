"""Base adapter interface."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from ops_platform.schema import CapabilityResult, RepoStatus


class Adapter:
    """Every subsystem adapter implements these hooks."""

    name: str = ""

    def __init__(self, path: Path, env: Dict[str, str] | None = None) -> None:
        self.path = path
        self.env = env or {}

    def health(self) -> RepoStatus:
        """Return the canonical health check for this subsystem."""
        raise NotImplementedError

    def audit(self) -> RepoStatus:
        """Return an audit/inspection result for this subsystem."""
        raise NotImplementedError

    def capability(self, name: str, *args: Any, **kwargs: Any) -> CapabilityResult:
        """Exercise a specific named capability, if it exists."""
        raise NotImplementedError

    def _base_status(self) -> RepoStatus:
        return RepoStatus(
            name=self.name,
            path=str(self.path),
            exists=self.path.is_dir(),
            adapter=self.__class__.__name__,
        )
