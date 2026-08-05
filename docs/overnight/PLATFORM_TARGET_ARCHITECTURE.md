# Platform Target Architecture

## Vision

The five repositories are latent subsystems of a single **Conformant Autonomous Operations Platform**:

> An engineering substrate where every autonomous agent, every environment it runs in, every external signal it consumes, and every model it deploys is observable, reproducible, and cryptographically accountable.

## Target layers

```
┌─────────────────────────────────────────────────────────────┐
│  Applications                                                │
│  - elonwatch (signal classification)                         │
│  - cvconform (model conformance)                             │
├─────────────────────────────────────────────────────────────┤
│  Trust & Policy                                              │
│  - trustcard (signed manifests, TOFU pinning, guard)         │
├─────────────────────────────────────────────────────────────┤
│  Environment & Reproducibility                              │
│  - mif_env_mapper (system/runtime/package snapshots)         │
├─────────────────────────────────────────────────────────────┤
│  Audit & Intelligence                                        │
│  - repo-archaeologist (static briefing + cross-repo harness) │
└─────────────────────────────────────────────────────────────┘
```

## Component responsibilities

| Component | Responsibility | Primary artifact |
|---|---|---|
| `trustcard` | Prove that a tool/server is the one that was approved. | signed manifest, descriptor, receipt chain |
| `repo-archaeologist` | Explain any repository in 15 minutes and verify health. | `ARCHITECTURE.md`, `SECURITY.md`, `overnight_metrics.json` |
| `mif_env_mapper` | Capture the exact runtime environment so results are reproducible. | `CleanSystemSnapshot` |
| `cvconform` | Detect when a compiled model diverges from its reference. | conformance report |
| `elonwatch` | Classify external signals deterministically. | classified feed + summary |

## Shared interfaces (target state)

1. **`RepoSnapshot` schema** — common JSON shape describing a repo at a commit: name, commit, language mix, entry points, tests, health status. Used by `repo-archaeologist` and `mif_env_mapper`.
2. **`ConformanceReport` schema** — used by `cvconform` and, in future, any model-exporting repo (e.g., an ONNX-exported `brain.py`).
3. **`TrustBundle` schema** — `trustcard` descriptors + pin store, consumable by any repo that exposes an MCP or HTTP server.
4. **`SignalEvent` schema** — `elonwatch` output, timestamped, classified, with provenance.

## Near-term integration targets

1. **`overnight_harness.py` becomes the standard entry point** for cross-repo verification.
2. **`mif_env_mapper` snapshots captured per CI run** and attached as artifacts.
3. **`trustcard` manifest generation** added to `repo-archaeologist` for entry-point scripts.
4. **`cvconform` pre-commit / CI gate** for any repo shipping `.onnx`/`.pt` artifacts.
5. **`elonwatch` ONNX export** and conformance test using `cvconform`.
