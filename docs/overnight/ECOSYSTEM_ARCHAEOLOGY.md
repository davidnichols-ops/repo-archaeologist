# Ecosystem Archaeology

## Scope

This document captures the first-pass archaeology of the five target repositories that form the latent engineering platform. It is based on static analysis (`repo-archaeologist`), manual README/config inspection, and executed test/verify commands.

## Repositories

### 1. `trustcard`

- **Language / runtime:** Node.js, ESM, no external dependencies (pure stdlib).
- **Purpose:** Cryptographic trust infrastructure for MCP servers. Content-addressed tool identity, Ed25519-signed manifests, TOFU pinning, trust-state machine, enforcement guard, signed receipts.
- **Entry points:** `bin/mcp-trustcard.js`, `bin/mcp-proxy.js`, `bin/mcp-http-proxy.js`.
- **Test surface:** 326 Node built-in tests across `test/*.test.js`.
- **Key invariants found:**
  - `canon.js` must be byte-exact (RFC 8785 / JCS).
  - `interfaceDigest()` must remain byte-equal to `toolDigest()` for v1 compatibility.
  - Fail-closed everywhere: bad signature, key drift, binding mismatch → denied with reason.
- **Health:** High. Tests are thorough. CI is present and was passing. A single `package.json` glob quoting issue prevented `npm test` from running locally.

### 2. `repo-archaeologist`

- **Language / runtime:** Python 3.10+, no heavy runtime deps.
- **Purpose:** Static repo briefing generator: architecture reports, security scans, dead-code estimates, first-15-minutes runbooks.
- **Entry point:** `repo_archaeologist/cli.py`.
- **Test surface:** 46 pytest tests.
- **Key modules:** `collectors/security.py`, `collectors/structure.py`, `collectors/dead_code.py`, `reports/architecture.py`.
- **Health:** Good. The security collector had a regex false positive (`model.eval()` flagged as `eval()`). Fixed and regression-tested.

### 3. `mif_env_mapper`

- **Language / runtime:** Python, hand-rolled JSON schema validator.
- **Purpose:** Environment snapshot / discovery engine. Produces `CleanSystemSnapshot` with system metadata, packages, runtimes.
- **Entry points:** `main.py`, `run.py`, `easy_main.py`.
- **Test surface:** 60 unit tests; `python main.py --verify` exercises the full pipeline.
- **Key invariants found:**
  - Schema `SYSTEM_SNAPSHOT_SCHEMA` must accept every field emitted by `DiscoveryEngine`.
  - `additionalProperties: False` on `system_metadata` caused a real validation failure because `architecture` was not declared.
- **Health:** Solid after schema fix. No CI present.

### 4. `cvconform`

- **Language / runtime:** Python, PyTorch/ONNX/CoreML optional runtimes.
- **Purpose:** Differential conformance for CV/AI models: is this compiled/deployed model still the same as the reference?
- **Entry point:** `cvconform/cli.py` (`cvconform verify`).
- **Test surface:** 35 passing, 8 skipped (PyTorch/CoreML artifact tests require optional extras). `test_fault_injection.py` needs `torch`.
- **Key invariants found:**
  - NaN/Inf outputs in a target runtime must be reported as divergences.
  - CI was broken: PyPI install of unpublished package, invalid composite-action YAML, no model artifact for verify workflow.
- **Health:** Moderate. Core comparison engine is sound; CI and CoreML export paths have known rough edges.

### 5. `elonwatch`

- **Language / runtime:** Python + shell, TUI and menubar app.
- **Purpose:** Rule-based scraper/classifier for Elon Musk-related signals. No external test coverage before this pass.
- **Entry points:** `tui.py`, `menubar.py`, `scrape_worker.py`.
- **Test surface:** 11 new pytest tests for `brain.py`.
- **Health:** Lowest. No pre-existing tests, no CI, mixed shell/Python. `brain.py` is deterministic and now has regression coverage.

## Common Footguns

- Quoted globs in `package.json` scripts (Node literal path interpretation).
- Hand-rolled JSON schemas with `additionalProperties: False` but incomplete property lists.
- Security scanners using naive word-boundary regexes (`\beval\s*\(` matching `.eval(`).
- CI that installs packages from PyPI before the package is published.
- Composite actions with heredocs inside YAML literal blocks.
- Test modules importing optional heavy dependencies at module scope without `pytest.importorskip`.
