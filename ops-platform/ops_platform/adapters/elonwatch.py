"""Adapter for elonwatch."""

from __future__ import annotations

import re
from pathlib import Path

from ops_platform.adapters.base import Adapter
from ops_platform.schema import CapabilityResult, RepoStatus
from ops_platform.utils import run


class ElonwatchAdapter(Adapter):
    name = "elonwatch"

    def health(self) -> RepoStatus:
        status = self._base_status()
        if not status.exists:
            status.status = "error"
            status.errors.append("repo not found")
            return status

        result = run(
            self.path,
            ["python", "-m", "pytest", "-q", "tests/test_brain.py"],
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

        readme = self.path / "README.md"
        if readme.is_file():
            text = readme.read_text(encoding="utf-8").splitlines()
            status.summary = {"readme_lines": len(text), "headline": text[0] if text else ""}
        status.status = "ok"
        return status

    def capability(self, name: str, *args, **kwargs) -> CapabilityResult:
        if name == "classify":
            text = kwargs.get("text", "spacex launch starship")
            script = (
                "import brain; "
                "print(brain.classify_domain('" + text.replace("'", "\\'") + "'))"
            )
            result = run(
                self.path,
                ["python", "-c", script],
                env=self.env,
                timeout=30,
            )
            cap = CapabilityResult(
                name="classify",
                status="ok" if result.ok else "error",
                result=result,
            )
            cap.output = {"domain": result.stdout.strip() if result.ok else ""}
            return cap

        return CapabilityResult(
            name=name,
            status="error",
            result=run(self.path, ["python", "-c", "import brain; print('ok')"]),
        )
