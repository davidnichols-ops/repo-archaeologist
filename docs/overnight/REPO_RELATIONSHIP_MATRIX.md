# Repo Relationship Matrix

## Relationship map

| Source | Target | Relationship | Data/Trigger | Coupling |
|---|---|---|---|---|
| `repo-archaeologist` | all repos | audits / briefs | reads source, produces `EXECUTIVE_SUMMARY.md`, `ARCHITECTURE.md`, `SECURITY.md`, `FIRST_15_MINUTES.md` | loose, read-only |
| `mif_env_mapper` | all repos | environment context | produces `CleanSystemSnapshot` that could parameterize CI/agent runs | loose, data feed |
| `trustcard` | MCP servers / clients | trust policy enforcement | signed manifests, descriptors, receipts | runtime guard, tight where adopted |
| `cvconform` | model artifacts | conformance verification | `.pt`/`.onnx`/`.mlmodel` differential reports | artifact-driven, loose |
| `elonwatch` | external web sources | signal ingestion | scraped HTML/text → `brain.py` classification | external, brittle |
| `cvconform` | `elonwatch` | potential future: validate any ML classifier exported from watch signals | could verify `brain.py` heuristics if converted to ONNX | none today |
| `trustcard` | `repo-archaeologist` | audit target | security scan output feeds trust decisions | none today, future integration |

## Coupling summary

- **trustcard** is a standalone horizontal capability (cryptographic trust) that every other repo could consume via manifests or the guard middleware.
- **repo-archaeologist** is a meta-tool: it reads any repo and should be able to audit the others. The new `overnight_harness.py` makes it the orchestrator for cross-repo verification.
- **mif_env_mapper** produces environment snapshots. In a future platform, it could feed `trustcard` (which runtime is running), `cvconform` (runtime package hashes), and `repo-archaeologist` (audit context).
- **cvconform** and **elonwatch** are the two AI-facing subsystems. They do not share code today, but both need deterministic, testable behavior and could share a model-card / conformance schema.
- **elonwatch** is the most isolated and least tested; its `brain.py` classifier is a good next target for property-based tests and an ONNX export conformance check.

## Integration seams to strengthen

1. **Common schema for snapshot/report:** `mif_env_mapper` snapshots and `repo-archaeologist` reports both describe a repository at a point in time. A shared `RepoSnapshot` schema would let them compose.
2. **Trust manifest generation:** `repo-archaeologist` could emit a `trustcard` descriptor for the entry-point scripts of each audited repo.
3. **Conformance gate:** `cvconform` could become a CI step for any repo that ships a model artifact, including `elonwatch` if a lightweight classifier is exported.
