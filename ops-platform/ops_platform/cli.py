"""ops-platform CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from ops_platform import __version__
from ops_platform.config import load_config
from ops_platform.runner import cross_audit, health, report, snapshot


def _write_json(data: dict, out: Path) -> None:
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


def _fmt_repo(status) -> str:
    caps = ", ".join(f"{c.name}={c.status}" for c in status.capabilities)
    return f"  {status.name:18} {status.status:6}  {status.path}  [{caps}]"


def cmd_status(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config) if args.config else None)
    print("ops-platform", __version__)
    print("configured repos:")
    for name, path in config.get("repos", {}).items():
        print(f"  {name:18} {path}")
    return 0


def cmd_health(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config) if args.config else None)
    results = health(config)
    ok = True
    for r in results:
        print(_fmt_repo(r))
        if r.status != "ok":
            ok = False
    if args.output:
        _write_json({"health": [r.__dict__ for r in results]}, Path(args.output))
    return 0 if ok else 1


def cmd_audit(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config) if args.config else None)
    results = cross_audit(config)
    ok = True
    for r in results:
        print(_fmt_repo(r))
        if r.status != "ok":
            ok = False
    if args.output:
        _write_json({"audit": [r.__dict__ for r in results]}, Path(args.output))
    return 0 if ok else 1


def cmd_snapshot(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config) if args.config else None)
    status, snap = snapshot(config)
    print(_fmt_repo(status))
    if snap is not None and args.output:
        _write_json(snap, Path(args.output))
        print(f"[snapshot] written to {args.output}")
    return 0 if status.status == "ok" else 1


def cmd_report(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config) if args.config else None)
    rpt = report(config)
    out = Path(args.output) if args.output else Path("platform_report.json")
    _write_json(rpt.to_dict(), out)
    print(f"[report] written to {out}")
    ok = (
        all(h.status == "ok" for h in rpt.health)
        and all(a.status == "ok" for a in rpt.audit)
        and not rpt.errors
    )
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ops-platform",
        description="Platform integration layer for the five target repositories.",
    )
    parser.add_argument("--version", action="version", version=f"ops-platform {__version__}")
    parser.add_argument(
        "--config",
        default=None,
        help="Path to platform.yaml / platform.json (default: auto-discover)",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--output",
        "-o",
        default=None,
        help="Output file for this command",
    )

    sub.add_parser("status", help="Show configured repos")
    sub.add_parser("health", parents=[shared], help="Run canonical health checks")
    sub.add_parser("audit", parents=[shared], help="Run repo-archaeologist on every configured repo")
    sub.add_parser("snapshot", parents=[shared], help="Capture a MIF environment snapshot")
    sub.add_parser("report", parents=[shared], help="Run health, audit, snapshot and write platform_report.json")
    return parser


def main(argv: Optional[list] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    commands = {
        "status": cmd_status,
        "health": cmd_health,
        "audit": cmd_audit,
        "snapshot": cmd_snapshot,
        "report": cmd_report,
    }
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
