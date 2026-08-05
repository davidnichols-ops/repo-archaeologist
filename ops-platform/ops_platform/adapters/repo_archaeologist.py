"""Adapter for repo-archaeologist."""

from __future__ import annotations

import re
from pathlib import Path

from ops_platform.adapters.base import Adapter
from ops_platform.schema import CapabilityResult, RepoStatus
from ops_platform.utils import run


class RepoArchaeologistAdapter(Adapter):
    name = "repo-archaeologist"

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

    def audit(self, target: Path | None = None, name: str | None = None) -> RepoStatus:
        status = self._base_status()
        if not status.exists:
            status.status = "error"
            status.errors.append("repo not found")
            return status

        # Audit the supplied target, defaulting to the repo-archaeologist repo itself.
        target = target or self.path
        name = name or target.name
        status.name = name
        status.path = str(target.resolve())
        status.exists = target.is_dir()
        out_dir = Path("/tmp/ops-platform-audit") / name
        out_dir.mkdir(parents=True, exist_ok=True)

        result = run(
            self.path,
            [
                "python",
                "-m",
                "repo_archaeologist.cli",
                "analyze",
                str(target),
                "--out-dir",
                str(out_dir),
            ],
            env=self.env,
            timeout=120,
        )
        status.status = "ok" if result.ok else "error"
        report_files = [str(p.name) for p in out_dir.iterdir() if p.is_file()]
        status.capabilities.append(
            CapabilityResult(
                name="analyze",
                status="ok" if result.ok else "error",
                result=result,
                output={
                    "out_dir": str(out_dir),
                    "report_files": report_files,
                },
            )
        )
        status.summary = self._summarize(out_dir)
        if not result.ok:
            status.errors.append(result.stderr or "repo-archaeologist analyze failed")
        return status

    def _summarize(self, out_dir: Path) -> dict:
        summary: dict = {"report_files": [p.name for p in out_dir.iterdir() if p.is_file()]}
        exec_path = out_dir / "EXECUTIVE_SUMMARY.md"
        if exec_path.is_file():
            text = exec_path.read_text(encoding="utf-8")
            # Extract the first line of the summary if present.
            lines = [l for l in text.splitlines() if l.strip()]
            if lines:
                summary["executive_headline"] = lines[0]
        return summary

    def capability(self, name: str, *args, **kwargs) -> CapabilityResult:
        if name == "analyze":
            target = Path(args[0]) if args else self.path
            audit_status = self.audit(target)
            return CapabilityResult(
                name="analyze",
                status=audit_status.status,
                result=audit_status.capabilities[0].result if audit_status.capabilities else CapabilityResult("", 0).result,
                output=audit_status.summary,
            )
        return CapabilityResult(
            name=name,
            status="error",
            result=run(self.path, ["python", "-m", "repo_archaeologist.cli", "--help"]),
        )
