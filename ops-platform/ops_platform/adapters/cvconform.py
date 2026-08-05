"""Adapter for cvconform."""

from __future__ import annotations

import re
from pathlib import Path

from ops_platform.adapters.base import Adapter
from ops_platform.schema import CapabilityResult, RepoStatus
from ops_platform.utils import run


class CvconformAdapter(Adapter):
    name = "cvconform"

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
            timeout=180,
        )
        m = re.search(r"(\d+) passed(?:,\s*(\d+) failed)?(?:,\s*(\d+) skipped)?", result.stdout + "\n" + result.stderr)
        passed = int(m.group(1)) if m else 0
        skipped = int(m.group(3)) if m and m.group(3) else 0
        status.status = "ok" if result.ok else "error"
        status.capabilities.append(
            CapabilityResult(
                name="pytest",
                status="ok" if result.ok else "error",
                result=result,
                output={"passed": passed, "skipped": skipped},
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

        result = run(
            self.path,
            ["python", "-m", "cvconform.cli", "--help"],
            env=self.env,
            timeout=30,
        )
        status.status = "ok" if result.ok else "error"
        status.capabilities.append(
            CapabilityResult(
                name="cli help",
                status="ok" if result.ok else "error",
                result=result,
                output={"help_lines": result.stdout.count("\n")},
            )
        )
        if not result.ok:
            status.errors.append(result.stderr or "cvconform CLI help failed")
        return status

    def capability(self, name: str, *args, **kwargs) -> CapabilityResult:
        if name == "verify":
            model = kwargs.get("model", "")
            if not model:
                return CapabilityResult(
                    name="verify",
                    status="skipped",
                    result=run(self.path, ["python", "-m", "cvconform.cli", "--help"]),
                    output={"reason": "no model configured"},
                )
            result = run(self.path, ["python", "-m", "cvconform.cli", "verify", model], env=self.env, timeout=120)
            return CapabilityResult(
                name="verify",
                status="ok" if result.ok else "error",
                result=result,
            )
        return CapabilityResult(
            name=name,
            status="error",
            result=run(self.path, ["python", "-m", "cvconform.cli", "--help"]),
        )
