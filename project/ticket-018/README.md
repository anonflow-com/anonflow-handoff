# Ticket 018: Add fail-closed artifact exchange handoff evaluator reusing interaction modality and receipt

- **ID**: ticket-018
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29

## Goal and scope

`SESSION_EXECUTION_AUTHORIZATION`: User requested continuation from Atlas
r6.50 (`adoption/Exchange-Bridge/PLAN.md` P0 & P4,
`atlas-exchange-exchange-receipt` / `tc-12`, `application` workstream).

Scope (repo-relative):
- `src/anonflow_handoff/artifact_exchange.py`: fail-closed artifact exchange handoff evaluator reusing existing `anonflow.interaction/v1`, `anonflow.modality/v1`, and `anonflow.receipt/v1` schemas and helpers from `anonflow_handoff.consolidated`. Enforces separate `read`/`accept`/`export`/`execute=false` permissions, `execution_authorized=false`, `auto_import=false`, `live_bridge_verified=false`, 32 MiB cap, secret detection, expiry/revocation, refusal, digest binding, and `HOLD` on unverified/planned transports (`sse`, `grpc`, `websocket`).
- `tests/test_artifact_exchange_handoff.py`: synthetic fixture tests reusing `tests/fixtures/{interaction,modality,receipt}.json`.

## Acceptance criteria

- [x] AC-01: Valid controlled handoff returns `ACCEPTED_FOR_READBACK` with `execution_authorized=false`, `auto_import=false`, `live_bridge_verified=false`, and separate `read`/`accept`/`export`/`execute=false` authority flags.
- [x] AC-02: User refusal, expired/revoked grant, invalid/mismatched digest, execution/auto-import request, size > 32 MiB, secrets, schema violations, and binding mismatch all fail closed with `DENIED`.
- [x] AC-03: Unverified/planned transports (`sse`, `grpc`, `websocket`) return `HOLD` (`transport_not_verified`).
- [x] AC-04: `PYTHONPATH=src pytest -q tests/`, `./project/governance-check.sh`, and `wellman check` pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
