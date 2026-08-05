"""Tests for ops_platform.config."""

import os
from pathlib import Path

import pytest

from ops_platform.config import auto_discover_repos, load_config, repo_env, repo_path


def test_auto_discover_repos(tmp_path):
    (tmp_path / "trustcard").mkdir()
    (tmp_path / "cvconform").mkdir()
    found = auto_discover_repos(tmp_path)
    assert "trustcard" in found
    assert "cvconform" in found
    assert "elonwatch" not in found


def test_load_config_from_yaml(tmp_path):
    (tmp_path / "trustcard").mkdir()
    config_path = tmp_path / "platform.yaml"
    config_path.write_text("repos:\n  trustcard: ./trustcard\n", encoding="utf-8")
    config = load_config(config_path)
    assert config["repos"]["trustcard"] == str(tmp_path / "trustcard")


def test_repo_path_missing():
    assert repo_path({}, "trustcard") is None


def test_repo_env_adds_pythonpath(tmp_path, monkeypatch):
    (tmp_path / "repo").mkdir()
    env = repo_env({"repos": {"repo": str(tmp_path / "repo")}}, "repo")
    assert str(tmp_path / "repo") in env["PYTHONPATH"]
