"""Adapter for mif_env_mapper."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ops_platform.adapters.base import Adapter
from ops_platform.schema import CapabilityResult, RepoStatus
from ops_platform.utils import run


class MifEnvMapperAdapter(Adapter):
    name = "mif_env_mapper"

    def health(self) -> RepoStatus:
        status = self._base_status()
        if not status.exists:
            status.status = "error"
            status.errors.append("repo not found")
            return status

        result = run(
            self.path,
            ["python", "-m", "pytest", "-q"],
            env=self.env,
            timeout=120,
        )
        m = re.search(r"(\d+) passed", result.stdout + "\n" + result.stderr)
        passed = int(m.group(1)) if m else 0
        status.status = "ok" if result.ok else "error"
        status.capabilities.append(
            CapabilityResult(
                name="pytest",
                status="ok" if result.ok else "error",
                result=result,
                output={"passed": passed},
            )
        )
        if not result.ok:
            status.errors.append(result.stderr or "pytest failed")
        return status

    def audit(self) -> RepoStatus:
        status = self._base_status()
        if not status.exists:
            status.status = "error"
            status.errors.append("repo not found")
            return status

        # Audit is the human-readable README summary.
        readme = self.path / "README.md"
        if readme.is_file():
            text = readme.read_text(encoding="utf-8").splitlines()
            status.summary = {"readme_lines": len(text), "headline": text[0] if text else ""}
        status.status = "ok"
        return status

    def snapshot(self) -> tuple[RepoStatus, dict | None]:
        status = self._base_status()
        if not status.exists:
            status.status = "error"
            status.errors.append("repo not found")
            return status, None

        result = run(
            self.path,
            ["python", "main.py", "--verify"],
            env=self.env,
            timeout=120,
        )
        status.status = "ok" if result.ok else "error"
        parsed: dict = {}
        try:
            parsed = json.loads(result.stdout)
        except json.JSONDecodeError:
            # --verify prints human-readable success, not JSON.
            parsed = {"verify_output": result.stdout, "verify_ok": result.ok}
        status.capabilities.append(
            CapabilityResult(
                name="snapshot --verify",
                status="ok" if result.ok else "error",
                result=result,
                output=parsed,
            )
        )
        if not result.ok:
            status.errors.append(result.stderr or "mif_env_mapper verify failed")

        full = run(
            self.path,
            ["python", "main.py"],
            env=self.env,
            timeout=120,
        )
        snapshot: dict | None = None
        if full.ok:
            try:
                snapshot = json.loads(full.stdout)
            except json.JSONDecodeError:
                snapshot = None
        return status, snapshot
