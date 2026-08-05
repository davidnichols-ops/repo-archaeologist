# Cross-Repo Leverage Plan

## Goal

Turn the five independent repositories into a coherent, testable, auditable platform with minimal new code and no speculative rewrites.

## Leverage score scale

| Score | Meaning |
|---|---|
| 5 | Unlocks a new platform-wide capability or removes a systemic blocker |
| 4 | Removes a repeated footgun or automates cross-repo verification |
| 3 | Improves one repo and has a clear pattern for the others |
| 2 | Useful but local |
| 1 | Cosmetic |

## Ranked next actions

| Rank | Action | Expected leverage | Owner repo(s) | Effort |
|---|---|---|---|---|
| 1 | Merge `overnight_harness.py` and run it in a nightly CI job that posts `overnight_metrics.json` | 5 | `repo-archaeologist` + all | 1 day |
| 2 | Define and share a `RepoSnapshot` JSON schema across `repo-archaeologist` and `mif_env_mapper` | 4 | `repo-archaeologist`, `mif_env_mapper` | 2 days |
| 3 | Add `trustcard` manifest generation to `repo-archaeologist` for audited repo entry points | 4 | `repo-archaeologist`, `trustcard` | 2 days |
| 4 | Export `elonwatch/brain.py` to ONNX and add a `cvconform` conformance gate | 4 | `elonwatch`, `cvconform` | 3 days |
| 5 | Fix `cvconform` CoreML conversion for the demo model and re-enable CoreML in verify matrix | 4 | `cvconform` | 2–3 days |
| 6 | Add CI to `repo-archaeologist`, `mif_env_mapper`, and `elonwatch` | 3 | all three | 1–2 days |
| 7 | Make `cvconform` comparison engine report per-output node attribution for NaN/Inf divergences | 3 | `cvconform` | 1 day |
| 8 | Harden `repo-archaeologist` security scanner against more regex false positives (`exec`, `pickle`, shell calls) | 3 | `repo-archaeologist` | 1 day |
| 9 | Add environment-snapshot artifact to every repo's CI using `mif_env_mapper` | 3 | `mif_env_mapper` + all | 2 days |
| 10 | Standardize commit/branch conventions and `AGENTS.md` across all repos | 2 | all | 1 day |

## Already delivered leverage

1. **`overnight_harness.py`** — one command verifies all five repos and emits `overnight_metrics.json`.
2. **Cross-repo fixes** — the same `.eval(`-regex and `additionalProperties: False` bugs likely exist in other codebases; the patterns applied here are reusable.
3. **CI repair pattern** — fixing composite-action YAML and local editable install in `cvconform` is a playbook for the other repos.
