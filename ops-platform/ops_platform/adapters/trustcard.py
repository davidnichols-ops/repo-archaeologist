"""Adapter for trustcard."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from ops_platform.adapters.base import Adapter
from ops_platform.schema import CapabilityResult, RepoStatus
from ops_platform.utils import parse_node_counts, run


class TrustcardAdapter(Adapter):
    name = "trustcard"

    def health(self) -> RepoStatus:
        status = self._base_status()
        if not status.exists:
            status.status = "error"
            status.errors.append("repo not found")
            return status

        result = run(self.path, ["npm", "test"], env=self.env, timeout=120)
        parsed = parse_node_counts(result.stdout + "\n" + result.stderr)
        status.status = "ok" if result.ok and parsed["failed"] == 0 else "error"
        status.capabilities.append(
            CapabilityResult(
                name="npm test",
                status="ok" if status.status == "ok" else "error",
                result=result,
                output=parsed,
            )
        )
        if not result.ok:
            status.errors.append(result.stderr or "npm test failed")
        return status

    def audit(self) -> RepoStatus:
        status = self._base_status()
        if not status.exists:
            status.status = "error"
            status.errors.append("repo not found")
            return status

        # Trustcard is a pure library; its audit is the help/CLI surface check.
        result = run(
            self.path,
            ["node", "bin/mcp-trustcard.js", "--help"],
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
            status.errors.append(result.stderr or "trustcard CLI help failed")
        return status

    def capability(self, name: str, *args, **kwargs) -> CapabilityResult:
        if name == "keygen":
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False
            ) as tmp:
                out = tmp.name
            try:
                result = run(
                    self.path,
                    ["node", "bin/mcp-trustcard.js", "keygen", "--out", out],
                    env=self.env,
                    timeout=30,
                )
                cap = CapabilityResult(name="keygen", status="error", result=result)
                if result.ok and Path(out).is_file():
                    try:
                        raw = json.loads(Path(out).read_text(encoding="utf-8"))
                        # Never persist privateKey in platform reports.
                        cap.output = {
                            k: v
                            for k, v in raw.items()
                            if k not in ("privateKey", "secretKey")
                        }
                        cap.status = "ok"
                    except json.JSONDecodeError:
                        cap.status = "error"
                        cap.output = {"error": "key file not valid JSON"}
                return cap
            finally:
                Path(out).unlink(missing_ok=True)

        return CapabilityResult(
            name=name,
            status="error",
            result=run(self.path, ["node", "bin/mcp-trustcard.js", "--help"]),
        )
