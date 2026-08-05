"""Tests for ops_platform.runner."""

from pathlib import Path

from ops_platform.runner import health, report


def test_health_with_missing_repos(tmp_path):
    config = {"repos": {}}
    results = health(config)
    names = {r.name for r in results}
    assert names == {"trustcard", "repo-archaeologist", "mif_env_mapper", "cvconform", "elonwatch"}
    for r in results:
        assert r.status == "error"


def test_report_with_missing_repos(tmp_path):
    config = {"repos": {}}
    rpt = report(config)
    assert rpt.timestamp
    assert all(h.status == "error" for h in rpt.health)
    assert rpt.snapshot is None
