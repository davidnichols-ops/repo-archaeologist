#!/usr/bin/env python3
"""Cross-repo overnight verification harness.

Runs the canonical test/verify commands for the five target repositories,
collects machine-readable results, and writes `overnight_metrics.json`.

Usage:
    python tools/overnight_harness.py --base /home/ubuntu/repos --output overnight_metrics.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List


@dataclass
class RepoResult:
    name: str
    path: str
    command: str
    exit_code: int
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    total: int = 0
    duration_ms: float = 0.0
    stdout: str = ""
    stderr: str = ""
    extra: Dict[str, str] = field(default_factory=dict)


def run_command(
    cwd: Path,
    command: List[str],
    env: Dict[str, str] | None = None,
    timeout: int = 600,
) -> subprocess.CompletedProcess:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    start = time.time()
    proc = subprocess.run(
        command,
        cwd=cwd,
        env=merged_env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    duration = (time.time() - start) * 1000.0
    proc.duration_ms = duration  # type: ignore[attr-defined]
    return proc


def parse_pytest(stdout: str, stderr: str) -> Dict[str, int]:
    text = stdout + "\n" + stderr
    m = re.search(r"(\d+) passed(?:,\s*(\d+) failed)?(?:,\s*(\d+) skipped)?", text)
    if m:
        return {
            "passed": int(m.group(1) or 0),
            "failed": int(m.group(2) or 0),
            "skipped": int(m.group(3) or 0),
        }
    return {"passed": 0, "failed": 0, "skipped": 0}


def parse_node(stdout: str, stderr: str) -> Dict[str, int]:
    text = stdout + "\n" + stderr
    # Node --test reporter: "# tests 326" / "# pass 326" / "# fail 0"
    tests = re.search(r"# tests\s+(\d+)", text)
    passed = re.search(r"# pass\s+(\d+)", text)
    failed = re.search(r"# fail\s+(\d+)", text)
    return {
        "passed": int(passed.group(1)) if passed else 0,
        "failed": int(failed.group(1)) if failed else 0,
        "skipped": 0,
        "total": int(tests.group(1)) if tests else 0,
    }


def parse_generic(stdout: str, stderr: str, exit_code: int) -> Dict[str, int]:
    text = stdout + "\n" + stderr
    m = re.search(r"(\d+) passed(?:,\s*(\d+) failed)?(?:,\s*(\d+) skipped)?", text)
    if m:
        return {
            "passed": int(m.group(1) or 0),
            "failed": int(m.group(2) or 0),
            "skipped": int(m.group(3) or 0),
        }
    if "Successfully compiled" in text or exit_code == 0:
        return {"passed": 1, "failed": 0, "skipped": 0}
    return {"passed": 0, "failed": 1, "skipped": 0}


REPO_COMMANDS: List[Dict[str, any]] = [
    {
        "name": "trustcard",
        "command": ["npm", "test"],
        "parser": "node",
    },
    {
        "name": "repo-archaeologist",
        "command": ["python", "-m", "pytest", "-q"],
        "env": {"PYTHONPATH": "repo_archaeologist"},
        "parser": "pytest",
    },
    {
        "name": "mif_env_mapper",
        "command": ["python", "-m", "pytest", "-q"],
        "parser": "pytest",
        "extras": [["python", "main.py", "--verify"]],
    },
    {
        "name": "cvconform",
        "command": ["python", "-m", "pytest", "-q"],
        "parser": "pytest",
    },
    {
        "name": "elonwatch",
        "command": ["python", "-m", "pytest", "-q", "tests/test_brain.py"],
        "parser": "pytest",
        "fallback": ["python", "-m", "py_compile", "brain.py"],
    },
]


def run_repo(base_dir: Path, spec: Dict[str, any]) -> List[RepoResult]:
    results: List[RepoResult] = []
    repo_path = base_dir / spec["name"]
    if not repo_path.is_dir():
        return [RepoResult(spec["name"], str(repo_path), "", 1, stderr=f"repo not found: {repo_path}")]

    command = spec["command"]
    env = spec.get("env")
    parser_name = spec.get("parser", "generic")
    proc = run_command(repo_path, command, env=env)

    parsed = {"passed": 0, "failed": 0, "skipped": 0, "total": 0}
    if parser_name == "pytest":
        parsed = parse_pytest(proc.stdout, proc.stderr)
    elif parser_name == "node":
        parsed = parse_node(proc.stdout, proc.stderr)
    else:
        parsed = parse_generic(proc.stdout, proc.stderr, proc.returncode)

    results.append(
        RepoResult(
            name=spec["name"],
            path=str(repo_path),
            command=" ".join(command),
            exit_code=proc.returncode,
            passed=parsed.get("passed", 0),
            failed=parsed.get("failed", 0),
            skipped=parsed.get("skipped", 0),
            total=parsed.get("total", parsed.get("passed", 0) + parsed.get("failed", 0) + parsed.get("skipped", 0)),
            duration_ms=getattr(proc, "duration_ms", 0.0),
            stdout=proc.stdout,
            stderr=proc.stderr,
        )
    )

    # Run extra verification commands and surface their output as "extra".
    extras = spec.get("extras") or []
    if proc.returncode != 0 and spec.get("fallback"):
        extras.append(spec["fallback"])
    for extra_cmd in extras:
        eproc = run_command(repo_path, extra_cmd, env=env)
        results[-1].extra[" ".join(extra_cmd)] = (
            f"exit={eproc.returncode}\n{eproc.stdout}\n{eproc.stderr}"
        )

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-repo overnight verification harness")
    parser.add_argument("--base", default="/home/ubuntu/repos", help="Directory containing target repos")
    parser.add_argument("--output", default="overnight_metrics.json", help="Metrics output path")
    args = parser.parse_args()

    base_dir = Path(args.base)
    all_results: List[RepoResult] = []
    for spec in REPO_COMMANDS:
        all_results.extend(run_repo(base_dir, spec))

    total_passed = sum(r.passed for r in all_results)
    total_failed = sum(r.failed for r in all_results)
    total_skipped = sum(r.skipped for r in all_results)
    any_failed = any(r.exit_code != 0 for r in all_results)

    metrics = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "base_dir": str(base_dir),
        "summary": {
            "total_repos": len(REPO_COMMANDS),
            "total_passed": total_passed,
            "total_failed": total_failed,
            "total_skipped": total_skipped,
            "overall_success": not any_failed,
        },
        "repos": [asdict(r) for r in all_results],
    }

    output_path = Path(args.output)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"Wrote {output_path}")

    for r in all_results:
        status = "PASS" if r.exit_code == 0 else "FAIL"
        print(
            f"[{status}] {r.name}: {r.passed} passed, {r.failed} failed, {r.skipped} skipped "
            f"({r.duration_ms:.1f} ms)"
        )

    return 1 if any_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
