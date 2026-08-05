# Engineering Audit

## Methodology

- Cloned all five repos into `/home/ubuntu/repos`.
- Ran `repo-archaeologist` against each to generate `ARCHITECTURE.md`, `SECURITY.md`, `EXECUTIVE_SUMMARY.md`.
- Ran canonical tests/verification for each repo and captured machine-readable results in `overnight_metrics.json`.
- Inspected `AGENTS.md`, `README.md`, `pyproject.toml`, `package.json`, and CI configs.
- Applied adversarial reasoning to security scanners, JSON schemas, and test collection.

## Commands executed and results

| Repo | Command | Result |
|---|---|---|
| `trustcard` | `npm test` | 326 passed, 0 failed (after glob fix) |
| `repo-archaeologist` | `PYTHONPATH=repo_archaeologist python -m pytest -q` | 46 passed, 0 failed |
| `mif_env_mapper` | `python -m pytest -q` | 60 passed, 0 failed |
| `mif_env_mapper` | `python main.py --verify` | verification successful |
| `cvconform` | `python -m pytest -q` | 35 passed, 8 skipped (torch/coreml artifact tests) |
| `elonwatch` | `python -m pytest -q tests/test_brain.py` | 11 passed, 0 failed |

## Findings

### A. trustcard — `package.json` test glob quoting

- **Severity:** medium (local dev + CI footgun)
- **Evidence:** `npm test` failed with `Could not find '/home/ubuntu/repos/trustcard/test/*.test.js'`.
- **Root cause:** `"test": "node --test \"test/*.test.js\""` passes the literal string to Node instead of shell-expanded paths.
- **Fix:** Remove quotes so shell expands the glob: `"test": "node --test test/*.test.js"`.
- **Test:** 326 tests pass.
- **Also fixed:** Updated `AGENTS.md` to stop documenting the quoted form.

### B. repo-archaeologist — security scanner false positives on `.eval(`

- **Severity:** medium (audit noise)
- **Evidence:** `SECURITY.md` reported `Use of eval()` for `model.eval()` / `self.model.eval()` lines.
- **Root cause:** `_PY_EVAL_RE = re.compile(r"\beval\s*\(")` matches `.eval(` because `.` is a non-word boundary.
- **Fix:** Use `\b(?<!\.)eval\s*\(` to ignore method-style `.eval(` calls.
- **Test:** Added `test_model_eval_not_flagged_as_dangerous_call`.

### C. mif_env_mapper — schema mismatch for `architecture`

- **Severity:** high (pipeline broken)
- **Evidence:** `python main.py --verify` failed with `$.system_metadata: Unknown property 'architecture'`.
- **Root cause:** `DiscoveryEngine` emits `architecture` but `SYSTEM_SNAPSHOT_SCHEMA` has `additionalProperties: False` and omits it.
- **Fix:** Add `"architecture": {"type": "string"}` to schema properties.
- **Test:** Added `test_snapshot_with_architecture_passes`.

### D. cvconform — test collection fails without optional PyTorch

- **Severity:** medium (test suite unusable on minimal installs)
- **Evidence:** `pytest` raised `ModuleNotFoundError: No module named 'torch'` during collection.
- **Root cause:** `tests/test_fault_injection.py` imports `demo_model` unconditionally.
- **Fix:** Add `torch = pytest.importorskip("torch")` before the import.
- **Result:** Suite collects and skips fault-injection tests cleanly when torch absent.

### E. cvconform — NaN/Inf not reported as divergences

- **Severity:** high (silent conformance failure)
- **Evidence:** `test_fault_detected[weight_nan]` failed because `res.divergences` was empty despite NaN outputs.
- **Root cause:** `comparison.build_divergences` only checked `max_abs_err`, `mean_abs_err`, `match_rate`, and `agreement`; it ignored `nan_tgt`/`inf_tgt`.
- **Fix:** Emit `nan_inf` divergence when target contains NaN/Inf, and treat non-finite `max_abs_err` as a divergence.
- **Test:** Added `test_nan_target_emits_divergence`.

### F. cvconform — CI workflows broken

- **Severity:** high (CI cannot pass)
- **Evidence:**
  - `ci.yml` ran `pip install "cvconform[core]"` from PyPI.
  - `.github/actions/verify/action.yml` used heredocs inside a YAML literal block, failing the composite-action parser.
  - `verify` workflow had no model artifact and targeted CoreML on non-macOS runners.
- **Fix:**
  - Install local checkout with `pip install -e ".[...]"`.
  - Replace inline heredocs with `python -c` and `comment.py`.
  - Generate demo model in verify action and target `onnx` on all runners (CoreML conversion currently fails on the demo model).

### G. elonwatch — no test coverage

- **Severity:** medium (undeclared behavior)
- **Evidence:** `repo-archaeologist` reported `Tests | not detected`.
- **Fix:** Added `tests/test_brain.py` with 11 regression tests covering domain classification, GLAZE negative case, signals, urgency, sentiment, and summaries.

## Audit conclusion

All five repositories now have at least one passing test/verify command. The most dangerous issue was the `cvconform` NaN divergence gap: it could have declared a corrupted model conformant because divergences were not emitted. The second most dangerous was the `mif_env_mapper` schema rejection, which made the full pipeline unusable.
