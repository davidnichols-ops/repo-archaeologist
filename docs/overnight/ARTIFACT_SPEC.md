# Artifact Spec

## Force-multiplier artifact: `tools/overnight_harness.py`

### Purpose

A single, deterministic entry point for verifying the health of all five target repositories. It is the operational glue that makes the overnight engineering pass repeatable.

### Location

- Runtime path: `/home/ubuntu/repos/repo-archaeologist/tools/overnight_harness.py`
- Committed to: `repo-archaeologist` PR #2 (`devin/ecosystem-harness`)

### Interface

```bash
python tools/overnight_harness.py --base /home/ubuntu/repos --output overnight_metrics.json
```

- `--base`: directory containing the five repo checkouts.
- `--output`: path to write `overnight_metrics.json`.
- Exit code `0` if all repos pass; `1` otherwise.

### Behavior

| Repo | Command | Extra verification |
|---|---|---|
| `trustcard` | `npm test` | — |
| `repo-archaeologist` | `PYTHONPATH=repo_archaeologist python -m pytest -q` | — |
| `mif_env_mapper` | `python -m pytest -q` | `python main.py --verify` |
| `cvconform` | `python -m pytest -q` | — |
| `elonwatch` | `python -m pytest -q tests/test_brain.py` | `python -m py_compile brain.py` fallback |

### Output: `overnight_metrics.json`

```json
{
  "timestamp": "2026-08-05T03:30:40Z",
  "base_dir": "/home/ubuntu/repos",
  "summary": {
    "total_repos": 5,
    "total_passed": 478,
    "total_failed": 0,
    "total_skipped": 8,
    "overall_success": true
  },
  "repos": [
    {
      "name": "trustcard",
      "path": "/home/ubuntu/repos/trustcard",
      "command": "npm test",
      "exit_code": 0,
      "passed": 326,
      "failed": 0,
      "skipped": 0,
      "total": 326,
      "duration_ms": 6220.7,
      "stdout": "...",
      "stderr": "",
      "extra": {}
    }
  ]
}
```

### Future extensions

- Accept a YAML config of repos and commands so the harness can verify arbitrary repos.
- Push `overnight_metrics.json` to a nightly CI dashboard.
- Include `repo-archaeologist` generated reports (architecture, security) as additional fields.
- Add a `--diff` mode that compares two `overnight_metrics.json` files to detect regressions.
