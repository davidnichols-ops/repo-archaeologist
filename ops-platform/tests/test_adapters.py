"""Tests for per-repo adapters."""

from pathlib import Path

import pytest

from ops_platform.adapters.base import Adapter
from ops_platform.adapters.mif_env_mapper import MifEnvMapperAdapter
from ops_platform.schema import RepoStatus


def test_base_adapter_requires_implementation(tmp_path):
    class Dummy(Adapter):
        name = "dummy"

    with pytest.raises(NotImplementedError):
        Dummy(tmp_path).health()


def test_mif_adapter_marked_missing(tmp_path):
    adapter = MifEnvMapperAdapter(tmp_path / "missing")
    status = adapter.health()
    assert status.name == "mif_env_mapper"
    assert status.status == "error"
    assert "repo not found" in status.errors[0]


def test_mif_snapshot_missing_repo(tmp_path):
    adapter = MifEnvMapperAdapter(tmp_path / "missing")
    status, snap = adapter.snapshot()
    assert status.status == "error"
    assert snap is None
