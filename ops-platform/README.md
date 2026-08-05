# ops-platform

Platform integration layer for the five target repositories:

- `trustcard`
- `repo-archaeologist`
- `mif_env_mapper`
- `cvconform`
- `elonwatch`

`ops-platform` does not add new features to any repo. It exposes a single CLI and a shared `PlatformReport` so the five repositories behave like one system.

## Install

```bash
cd ops-platform
pip install -e .
```

All work is delegated to the sibling repositories by path. Install the repos you want to use in editable mode, or just point `platform.yaml` at them.

## Configure

Create a `platform.yaml` in the directory where you run `ops-platform`:

```yaml
repos:
  trustcard:          ../trustcard
  repo-archaeologist: ../repo-archaeologist
  mif_env_mapper:     ../mif_env_mapper
  cvconform:          ../cvconform
  elonwatch:          ../elonwatch
```

If the file is omitted, the CLI tries to discover the repos in the current working directory by name.

## Usage

```bash
# Run the canonical health check for every configured repo
ops-platform health

# Run repo-archaeologist on every configured repo and aggregate the briefings
ops-platform audit

# Capture a MIF environment snapshot
ops-platform snapshot

# Run health, audit, and snapshot, then emit platform_report.json
ops-platform report
```

## Shared report

`ops-platform report` writes a `platform_report.json` containing:

- `timestamp` and `config`
- `health` — per-repo test/verify results
- `audit` — `repo-archaeologist` summaries
- `snapshot` — `mif_env_mapper` environment data
- `capabilities` — optional outputs from `cvconform`, `elonwatch`, and `trustcard` when they are healthy

## Design principles

- **No new features in the subsystems.** Adapters only call existing CLIs and parse existing outputs.
- **Subprocess-first.** The integration layer does not import subsystem internals unless a repo has no CLI.
- **Fail-soft.** A failing subsystem does not stop the report; it is recorded as `status: error` with a reason.
