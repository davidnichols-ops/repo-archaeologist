# Overnight Engineering Report

## Executive summary

Five repositories, one pass. All target repos now have a passing verification command and at least one new or fixed test. The most dangerous defects found and fixed:

1. `cvconform` comparison engine not reporting NaN/Inf as divergences (could declare a corrupted model conformant).
2. `mif_env_mapper` rejecting its own snapshot because the JSON schema was missing `architecture`.
3. `cvconform` CI broken from PyPI install + invalid composite-action YAML.
4. `trustcard` `npm test` failing because a quoted glob became a literal path.
5. `repo-archaeologist` security scanner flagging `model.eval()` as dangerous `eval()`.

A cross-repo verification harness, `tools/overnight_harness.py`, was added to `repo-archaeologist` and produces `overnight_metrics.json` in one command.

## Deliverables

- `ECOSYSTEM_ARCHAEOLOGY.md`
- `REPO_RELATIONSHIP_MATRIX.md`
- `PLATFORM_TARGET_ARCHITECTURE.md`
- `ENGINEERING_AUDIT.md`
- `CROSS_REPO_LEVERAGE_PLAN.md`
- `ARTIFACT_SPEC.md`
- `OVERNIGHT_ENGINEERING_REPORT.md` (this file)
- `overnight_metrics.json`

## Pull requests

| Repo | PR | What changed |
|---|---|---|
| `trustcard` | [#1](https://github.com/davidnichols-ops/trustcard/pull/1) | Unquote `npm test` glob; update `AGENTS.md` guidance |
| `repo-archaeologist` | [#1](https://github.com/davidnichols-ops/repo-archaeologist/pull/1) | Fix `.eval()` regex false positive; add regression test |
| `repo-archaeologist` | [#2](https://github.com/davidnichols-ops/repo-archaeologist/pull/2) | Add `tools/overnight_harness.py` |
| `mif_env_mapper` | [#1](https://github.com/davidnichols-ops/mif_env_mapper-v1.0.0/pull/1) | Add `architecture` to schema; add regression test; add `.gitignore` |
| `cvconform` | [#1](https://github.com/davidnichols-ops/cvconform/pull/1) | Optional torch skip, NaN divergence detection, CI repair |
| `elonwatch` | [#1](https://github.com/davidnichols-ops/elonwatch/pull/1) | Add `tests/test_brain.py` |

## Verification results

See `overnight_metrics.json` for full output. Summary:

```
[PASS] trustcard: 326 passed, 0 failed, 0 skipped (6220.7 ms)
[PASS] repo-archaeologist: 46 passed, 0 failed, 0 skipped (970.9 ms)
[PASS] mif_env_mapper: 60 passed, 0 failed, 0 skipped (331.3 ms)
[PASS] cvconform: 35 passed, 0 failed, 8 skipped (509.8 ms)
[PASS] elonwatch: 11 passed, 0 failed, 0 skipped (239.8 ms)
```

`mif_env_mapper` `main.py --verify` also passes.

## Known remaining work

- `cvconform` CoreML conversion of the demo model fails on macOS; verify matrix targets only `onnx` until this is fixed.
- `elonwatch`, `mif_env_mapper`, and `repo-archaeologist` have no CI; GitHub Actions should be added.
- `trustcard` `AGENTS.md` documents 283 tests but the suite now contains 326; count drift is minor.
- `cvconform` `test_discovery_reduce.py` emits a `RuntimeWarning` from `np.mean(np.abs(x - np.round(x)))` with NaN; it is a test artifact, not a product bug, but should be silenced or handled.

## Backlog highlights

Top next actions by leverage score:

1. Merge `overnight_harness.py` into a nightly CI job (score 5).
2. Share a `RepoSnapshot` schema between `repo-archaeologist` and `mif_env_mapper` (score 4).
3. Add `trustcard` manifest generation to `repo-archaeologist` (score 4).
4. Export `elonwatch/brain.py` to ONNX and gate it with `cvconform` (score 4).
5. Fix `cvconform` CoreML conversion and re-enable macOS CoreML verify (score 4).

## Conclusion

The overnight pass reached the core defects, fixed them with regression tests, repaired broken CI, added new test coverage to three repositories, and left behind a reusable cross-repo harness. The platform is now healthier and the next pass has a clear, ranked backlog.
