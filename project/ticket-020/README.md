# Ticket 020: Add DockURI conformance and P2 synthetic private artifact roundtrip tests

- **ID**: ticket-020
- **Workstream**: application
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29

## Goal and scope

Add `tests/test_synthetic_roundtrip_and_dockuri.py` complementing PR `#16`
(`operations/dockuri.json`) and PR `#15` (`tests/test_artifact_exchange_handoff.py`):

- `AnonflowDockuriManifestTests`: strict JSON, zero local paths or secrets,
  `authority: "catalog_only_no_execution_grant"`, `grants_execution_authority: false`,
  4 unique `proc://anonflow-handoff/.../v1` `pure` operations, and live callable
  `runtimeRef` imports.
- `SyntheticPrivateArtifactRoundtripTests`: real SHA-256 bound synthetic JSON payload
  roundtrip across all 4 verified transports (`offline`, `http`, `mqtt`, `ssh`),
  `HOLD` on unverified transports (`ws`, `nats`), and fail-closed `DENIED` on tampered
  digest, `permissions.execute=True`, secret literal, and oversized payload (`> 32 MiB`).

## Non-goals

- Do not modify `src/`, `api/`, `operations/dockuri.json`, or `docs/`.
- Do not claim a verified live bridge (`live_bridge_verified: false`).

## Acceptance criteria

- [ ] AC-01: `ruff check` passes, `PYTHONPATH=src python3 -m pytest -q` passes with 0 skipped.
- [ ] AC-02: `wellman check` reports 0 errors and `./project/governance-check.sh` reports `GOV-PASS`.
