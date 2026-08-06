"""Run adapters and build a unified PlatformReport."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from ops_platform.adapters import (
    CvconformAdapter,
    ElonwatchAdapter,
    MifEnvMapperAdapter,
    RepoArchaeologistAdapter,
    TrustcardAdapter,
)
from ops_platform.config import load_config, repo_env, repo_path
from ops_platform.schema import CapabilityResult, PlatformReport, RepoStatus


ADAPTER_MAP = {
    "trustcard": TrustcardAdapter,
    "repo-archaeologist": RepoArchaeologistAdapter,
    "mif_env_mapper": MifEnvMapperAdapter,
    "cvconform": CvconformAdapter,
    "elonwatch": ElonwatchAdapter,
}


def _make_adapter(name: str, config: Dict) -> Optional[Adapter]:
    path = repo_path(config, name)
    if path is None:
        return None
    cls = ADAPTER_MAP.get(name)
    if cls is None:
        return None
    return cls(path, env=repo_env(config, name))


def health(config: Dict | None = None) -> List[RepoStatus]:
    config = config if config is not None else load_config()
    results: List[RepoStatus] = []
    for name in ADAPTER_MAP:
        adapter = _make_adapter(name, config)
        if adapter is None:
            results.append(
                RepoStatus(
                    name=name,
                    path="",
                    exists=False,
                    status="error",
                    errors=["not configured or missing"],
                )
            )
            continue
        results.append(adapter.health())
    return results


def inspect(config: Dict | None = None) -> List[RepoStatus]:
    """Per-adapter lightweight inspection (CLI / README surface checks)."""
    config = config if config is not None else load_config()
    results: List[RepoStatus] = []
    for name in ADAPTER_MAP:
        adapter = _make_adapter(name, config)
        if adapter is None:
            results.append(
                RepoStatus(
                    name=name,
                    path="",
                    exists=False,
                    status="error",
                    errors=["not configured or missing"],
                )
            )
            continue
        results.append(adapter.audit())
    return results


def cross_audit(config: Dict | None = None) -> List[RepoStatus]:
    """Run repo-archaeologist on every configured repo."""
    config = config if config is not None else load_config()
    arch = _make_adapter("repo-archaeologist", config)
    if arch is None:
        return [
            RepoStatus(
                name=name,
                path=str(repo_path(config, name) or ""),
                exists=bool(repo_path(config, name)),
                status="error",
                errors=["repo-archaeologist not available for cross-audit"],
            )
            for name in ADAPTER_MAP
        ]

    results: List[RepoStatus] = []
    for name in ADAPTER_MAP:
        target = repo_path(config, name)
        if target is None:
            results.append(
                RepoStatus(
                    name=name,
                    path="",
                    exists=False,
                    status="error",
                    errors=["not configured or missing"],
                )
            )
            continue
        results.append(arch.audit(target))
    return results


def snapshot(config: Dict | None = None) -> tuple[RepoStatus, Optional[Dict]]:
    config = config if config is not None else load_config()
    adapter = _make_adapter("mif_env_mapper", config)
    if adapter is None:
        return (
            RepoStatus(
                name="mif_env_mapper",
                path="",
                exists=False,
                status="error",
                errors=["not configured or missing"],
            ),
            None,
        )
    return adapter.snapshot()


def report(config: Dict | None = None) -> PlatformReport:
    """Run health, cross-audit, snapshot, and optional capability checks."""
    config = config if config is not None else load_config()
    timestamp = datetime.now(timezone.utc).isoformat()
    rpt = PlatformReport(timestamp=timestamp, config=config)

    rpt.health = health(config)
    rpt.audit = cross_audit(config)

    snap_status, snap = snapshot(config)
    rpt.snapshot = snap
    if snap_status.status != "ok":
        rpt.errors.extend(snap_status.errors)

    # Optional capability checks when the subsystem is present.
    for name in ("trustcard", "cvconform", "elonwatch"):
        adapter = _make_adapter(name, config)
        if adapter is None:
            continue
        for cap_name in _capabilities(name):
            cap = adapter.capability(cap_name)
            rpt.capabilities.append(cap)

    return rpt


def _capabilities(name: str) -> List[str]:
    return {
        "trustcard": ["keygen"],
        "cvconform": ["verify"],
        "elonwatch": ["classify"],
    }.get(name, [])
