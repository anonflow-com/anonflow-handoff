# Ticket 016: Atlas r6.38 N03 AnonFlow loopback live HTTP CLI and browser qualification

- **ID**: ticket-016
- **Owner**: agent:antigravity (requested by human owner continuation in session)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-28
- **Authorization**: `SESSION_EXECUTION_AUTHORIZATION` — explicit continuation of Atlas r6.38 (`N03` / `anonflow-com/anonflow-handoff/tc-12`) in isolated loopback mode with zero remote transport and zero modifications to `anonflow-com/anonflow` or foreign worktrees.

## Goal and scope

Execute a real, isolated loopback live qualification connecting `anonflow-com/anonflow` (`0.5.0.dev1`, read-only) over HTTP + CLI + process restart + Playwright Chromium (`desktop 1280x800` and `mobile 390x844`) with the `anonflow-com/anonflow-handoff` (`74f352b`) Draft 2020-12 schemas and `ConsolidatedGapStore` receipt matcher.

Allowed paths:
- `docs/analysis/atlas-r638-n03-anonflow-live-loopback-qualification.md`
- `docs/analysis/atlas-r638-n03-anonflow-live-loopback-qualification.report.json`

Explicit boundaries:
- Loopback (`127.0.0.1`) live transport verification does **NOT** prove remote `Dot -> localhost` connector availability (`HOLD` / `UNKNOWN`).
- Zero new canonical Atlas IDs; `execution_authority: false`; `auto_import: false`; `production: HOLD`.
- Foreign worktrees (`ticket-009`, `010`, `011`), `anonflow.zip`, and `anonflow-com/anonflow` preserved untouched.

## Acceptance criteria

- [x] AC-01: Disjoint `integration` ticket allocated via `./project/new-ticket.sh`.
- [ ] AC-02: `anonflow-handoff` unit tests + schema checks pass on `74f352b`.
- [ ] AC-03: `anonflow 0.5.0.dev1` `demo` and test suite executed read-only with exact counts recorded.
- [ ] AC-04: Live loopback HTTP + CLI + Playwright Chromium (`desktop` + `mobile`) + restart + Draft 2020-12 & `ConsolidatedGapStore` receipt correlation pass (including tampered-digest rejection and zero secret keys).
- [ ] AC-05: `./project/governance-check.sh` and `wellman check` pass with `0` errors; PR submitted for independent Validator review.
