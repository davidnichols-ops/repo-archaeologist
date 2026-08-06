"""Small helpers used by adapters."""

from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from ops_platform.schema import CommandResult


def run(
    cwd: Path,
    command: List[str],
    env: Optional[Dict[str, str]] = None,
    timeout: int = 180,
) -> CommandResult:
    """Run a command and return a CommandResult."""
    start = time.time()
    try:
        proc = subprocess.run(
            command,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as e:
        return CommandResult(
            command=" ".join(command),
            returncode=1,
            stdout=e.stdout or "",
            stderr=f"timed out after {timeout}s",
            duration_ms=timeout * 1000.0,
        )
    except FileNotFoundError as e:
        return CommandResult(
            command=" ".join(command),
            returncode=127,
            stdout="",
            stderr=str(e),
            duration_ms=0.0,
        )
    duration = (time.time() - start) * 1000.0
    return CommandResult(
        command=" ".join(command),
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        duration_ms=duration,
    )


def parse_pytest_counts(text: str) -> Dict[str, int]:
    """Parse pytest summary line for passed/failed/skipped."""
    m = re.search(
        r"(\d+) passed(?:,\s*(\d+) failed)?(?:,\s*(\d+) skipped)?",
        text,
    )
    if m:
        return {
            "passed": int(m.group(1) or 0),
            "failed": int(m.group(2) or 0),
            "skipped": int(m.group(3) or 0),
        }
    return {"passed": 0, "failed": 0, "skipped": 0}


def parse_node_counts(text: str) -> Dict[str, int]:
    """Parse Node --test reporter summary."""
    tests = re.search(r"# tests\s+(\d+)", text)
    passed = re.search(r"# pass\s+(\d+)", text)
    failed = re.search(r"# fail\s+(\d+)", text)
    return {
        "passed": int(passed.group(1)) if passed else 0,
        "failed": int(failed.group(1)) if failed else 0,
        "skipped": 0,
        "total": int(tests.group(1)) if tests else 0,
    }
