"""Configuration loading and repo discovery."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, Optional

import yaml


DEFAULT_REPO_NAMES = [
    "trustcard",
    "repo-archaeologist",
    "mif_env_mapper",
    "cvconform",
    "elonwatch",
]


def _load_yaml(path: Path) -> Dict[str, any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _load_json(path: Path) -> Dict[str, any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_config(path: Optional[Path] = None) -> Dict[str, any]:
    """Load platform.yaml / platform.json or auto-discover sibling repos."""
    if path is None:
        for candidate in ("platform.yaml", "platform.yml", "platform.json"):
            p = Path(candidate)
            if p.is_file():
                path = p
                break

    if path is None:
        return {"repos": auto_discover_repos(Path.cwd())}

    if not path.is_file():
        raise FileNotFoundError(f"config not found: {path}")

    if path.suffix == ".json":
        raw = _load_json(path)
    else:
        raw = _load_yaml(path)

    repos = raw.get("repos", {})
    # Resolve relative paths from the config file's directory.
    base = path.resolve().parent
    resolved = {}
    for name, rel in repos.items():
        if isinstance(rel, str):
            resolved[name] = str((base / rel).resolve())
        elif isinstance(rel, dict):
            resolved[name] = str((base / rel.get("path", ".")).resolve())
    raw["repos"] = resolved
    return raw


def auto_discover_repos(root: Path) -> Dict[str, str]:
    """Look for the five known repo directories under `root`."""
    found: Dict[str, str] = {}
    for name in DEFAULT_REPO_NAMES:
        candidate = root / name
        if candidate.is_dir():
            found[name] = str(candidate.resolve())
    return found


def repo_path(config: Dict[str, any], name: str) -> Optional[Path]:
    """Return the resolved path for a named repo, or None if not configured."""
    p = config.get("repos", {}).get(name)
    if p is None:
        return None
    path = Path(p)
    return path if path.is_dir() else None


def repo_env(config: Dict[str, any], name: str) -> Dict[str, str]:
    """Environment variables for a repo, including PYTHONPATH if needed."""
    env = os.environ.copy()
    p = repo_path(config, name)
    if p is None:
        return env
    # Ensure the repo root is importable for Python repos that expect it.
    env["PYTHONPATH"] = str(p) + os.pathsep + env.get("PYTHONPATH", "")
    return env
