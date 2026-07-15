"""Minimal MCP server for repo-archaeologist — zero external dependencies.

Exposes repo analysis as MCP tools so any MCP-enabled client (MAOS, Claude,
ChatGPT, etc.) can call repo-archaeologist as a tool.

Protocol: JSON-RPC 2.0 over stdio (newline-delimited).
No external dependencies — uses only the Python standard library.

Tools exposed:
  - analyze_repo: Full analysis (4 reports) for a local path or GitHub URL
  - get_structure: Quick structure summary (languages, LOC, entry points)
  - get_security: Security scan findings
  - get_dead_code: Unreferenced module detection

Usage:
  python -m repo_archaeologist.mcp_server
  # or: repo-archaeologist mcp

MCP clients connect via stdio. The server reads JSON-RPC requests from stdin
and writes JSON-RPC responses to stdout.
"""

from __future__ import annotations

import json
import sys
import tempfile
import shutil
from pathlib import Path
from typing import Any

from repo_archaeologist import __version__
from repo_archaeologist.analyzer import AnalysisOptions, analyze
from repo_archaeologist.cli import _is_github_url, _clone

# MCP protocol version we implement.
_PROTOCOL_VERSION = "2024-11-05"

_SERVER_INFO = {
    "name": "repo-archaeologist",
    "version": __version__,
}

_CAPABILITIES = {
    "tools": {},
}

_TOOL_DEFINITIONS = [
    {
        "name": "analyze_repo",
        "description": (
            "Analyze a repository (local path or GitHub URL) and generate "
            "4 opinionated reports: executive summary, architecture, security, "
            "and onboarding guide. Returns all reports as text."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Local directory path or GitHub URL to analyze.",
                },
                "include_security": {
                    "type": "boolean",
                    "description": "Include security scan (default: true).",
                    "default": True,
                },
                "include_dead_code": {
                    "type": "boolean",
                    "description": "Include dead code estimation (default: true).",
                    "default": True,
                },
            },
            "required": ["target"],
        },
    },
    {
        "name": "get_structure",
        "description": (
            "Quick structural summary of a repository: languages, LOC, "
            "entry points, test presence, primary language. Faster than "
            "full analysis — skips security and dead code."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Local directory path or GitHub URL.",
                },
            },
            "required": ["target"],
        },
    },
    {
        "name": "get_security",
        "description": (
            "Security scan of a repository: detects secrets, deprecated "
            "packages, and dangerous function calls. Returns findings "
            "grouped by severity."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Local directory path or GitHub URL.",
                },
            },
            "required": ["target"],
        },
    },
    {
        "name": "get_dead_code",
        "description": (
            "Detect unreferenced modules (dead code) in a repository. "
            "Returns a list of files that are never imported by anything."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Local directory path or GitHub URL.",
                },
            },
            "required": ["target"],
        },
    },
]


def _resolve_target(target_arg: str) -> tuple[Path, bool, str | None]:
    """Resolve a target argument into (path, cloned, tempdir_to_clean)."""
    if _is_github_url(target_arg):
        tmp = tempfile.mkdtemp(prefix="repo-arch-mcp-")
        tail = target_arg.rstrip("/").split("/")[-1]
        if tail.endswith(".git"):
            tail = tail[:-4]
        if not tail:
            tail = "repo"
        clone_dir = Path(tmp) / tail
        _clone(target_arg, clone_dir)
        return clone_dir, True, tmp

    path = Path(target_arg).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"Target does not exist: {path}")
    if not path.is_dir():
        raise NotADirectoryError(f"Target is not a directory: {path}")
    return path, False, None


def _tool_analyze_repo(args: dict[str, Any]) -> str:
    """Run full analysis and return all reports as text."""
    target_arg = args["target"]
    include_security = args.get("include_security", True)
    include_dead_code = args.get("include_dead_code", True)

    target, cloned, tmp = _resolve_target(target_arg)
    try:
        out_dir = Path(tempfile.mkdtemp(prefix="repo-arch-reports-"))
        opts = AnalysisOptions(
            dead_code=include_dead_code,
            security=include_security,
        )
        result = analyze(target, out_dir=out_dir, options=opts)

        # Read all generated reports and combine them.
        sections = []
        for report_path in sorted(result.reports):
            content = report_path.read_text()
            sections.append(f"## {report_path.name}\n\n{content}")

        facts = result.facts
        header = (
            f"Repository: {target.name}\n"
            f"Files: {facts.structure.source_file_count} | "
            f"LOC: {facts.structure.total_loc:,} | "
            f"Primary: {facts.structure.primary_language or 'N/A'}\n"
        )
        return header + "\n" + "\n\n---\n\n".join(sections)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _tool_get_structure(args: dict[str, Any]) -> str:
    """Quick structure summary."""
    target, cloned, tmp = _resolve_target(args["target"])
    try:
        from repo_archaeologist.collectors import structure as struct_collector
        from repo_archaeologist.collectors import dependencies as dep_collector

        s = struct_collector.collect(target)
        d = dep_collector.collect(target)

        lines = [
            f"Repository: {target.name}",
            f"Source files: {s.source_file_count}",
            f"Total LOC: {s.total_loc:,}",
            f"Primary language: {s.primary_language or 'N/A'}",
            f"Languages: {', '.join(s.languages.keys()) if s.languages else 'none'}",
            f"Entry points: {', '.join(s.entry_points) if s.entry_points else 'none detected'}",
            f"Has tests: {'yes' if s.has_tests else 'no'}",
            f"Dependencies: {d.count}",
        ]
        if d.deps:
            lines.append("Top dependencies:")
            for dep in d.deps[:10]:
                lines.append(f"  - {dep.name}" + (f" ({dep.version_spec})" if dep.version_spec else ""))
        return "\n".join(lines)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _tool_get_security(args: dict[str, Any]) -> str:
    """Security scan findings."""
    target, cloned, tmp = _resolve_target(args["target"])
    try:
        from repo_archaeologist.collectors import security as security_collector

        report = security_collector.collect(target)
        if not report or not report.findings:
            return f"No security findings in {target.name}."

        lines = [f"Security scan: {target.name}", f"Total findings: {len(report.findings)}", ""]
        by_severity: dict[str, list] = {}
        for f in report.findings:
            by_severity.setdefault(f.severity, []).append(f)
        for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
            if sev in by_severity:
                lines.append(f"### {sev} ({len(by_severity[sev])})")
                for finding in by_severity[sev]:
                    lines.append(f"  - [{finding.category}] {finding.message}")
                    if finding.relpath:
                        loc = finding.relpath
                        if finding.line:
                            loc += f":{finding.line}"
                        lines.append(f"    Location: {loc}")
                lines.append("")
        return "\n".join(lines)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _tool_get_dead_code(args: dict[str, Any]) -> str:
    """Unreferenced module detection."""
    target, cloned, tmp = _resolve_target(args["target"])
    try:
        from repo_archaeologist.collectors import dead_code as dead_code_collector

        report = dead_code_collector.collect(target)
        if not report or not report.modules:
            return f"No dead code detected in {target.name}."

        lines = [
            f"Dead code analysis: {target.name}",
            f"Unreferenced modules: {len(report.modules)}",
            f"Total modules scanned: {report.total_modules}",
            "",
        ]
        for m in report.modules[:30]:
            lines.append(f"  - {m.relpath} ({m.language})")
        if len(report.modules) > 30:
            lines.append(f"  ... and {len(report.modules) - 30} more")
        return "\n".join(lines)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


_TOOL_HANDLERS = {
    "analyze_repo": _tool_analyze_repo,
    "get_structure": _tool_get_structure,
    "get_security": _tool_get_security,
    "get_dead_code": _tool_get_dead_code,
}


def _send(msg: dict[str, Any]) -> None:
    """Write a JSON-RPC message to stdout (newline-delimited)."""
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def _error(id: Any, code: int, message: str) -> None:
    """Send a JSON-RPC error response."""
    _send({"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": message}})


def _handle_request(req: dict[str, Any]) -> None:
    """Process a single JSON-RPC request."""
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params", {})

    if method == "initialize":
        _send({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": _PROTOCOL_VERSION,
                "capabilities": _CAPABILITIES,
                "serverInfo": _SERVER_INFO,
            },
        })
    elif method == "notifications/initialized":
        # Notification — no response needed.
        pass
    elif method == "tools/list":
        _send({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": _TOOL_DEFINITIONS},
        })
    elif method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments", {})
        handler = _TOOL_HANDLERS.get(tool_name)
        if not handler:
            _error(req_id, -32601, f"Unknown tool: {tool_name}")
            return
        try:
            result_text = handler(tool_args)
            _send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": result_text}],
                },
            })
        except Exception as e:
            _send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {e}"}],
                    "isError": True,
                },
            })
    elif method == "ping":
        _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
    else:
        _error(req_id, -32601, f"Method not found: {method}")


def serve() -> None:
    """Run the MCP server, reading from stdin and writing to stdout."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        _handle_request(req)


if __name__ == "__main__":
    serve()
