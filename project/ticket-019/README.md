# Ticket 019: Add read-only DockURI catalog and Atlas r6.52 synthetic roundtrip report

- **ID**: ticket-019
- **Workstream**: integration
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29

## Goal and scope

1. Declare closed, read-only `operations/dockuri.json` (`wellmanifest.dockuri/manifest/v1`,
   `authority: "catalog_only_no_execution_grant"`, `grants_execution_authority: false`)
   for `anonflow-handoff` binding the 4 existing pure callables.
2. Publish governed `wellmanifest/docs` v1 analysis report
   `docs/analysis/atlas-r652-anonflow-synthetic-roundtrip-and-dockuri-qualification.{md,report.json}`
   (linked from `docs/README.md`) recording the P2 synthetic private artifact boundary,
   8-repo `42/42` `logic_urn` cross-resolver parity, and 18-operation isolated synthetic
   invocation matrix (explicitly surfacing the `criterion_readback` callable-arg gap).

## Non-goals

- Do not create a new transport or claim a live verified bridge (`live_bridge_verified: false`).
- Do not modify `src/`, `tests/`, `api/`, or pre-existing `docs/analysis/atlas-r638-n03-*`.
- Do not grant execution, auto-import, acceptance, or production authority.

## Acceptance criteria

- [ ] AC-01: `operations/dockuri.json` parses strictly, declares 4 unique pure `proc://anonflow-handoff/.../v1` operations, and every `runtimeRef` imports as a callable.
- [ ] AC-02: Existing pytest passes (`24 passed, 84 subtests`), zero new doc findings, `wellman check` reports `0` errors, and `./project/governance-check.sh` reports `GOV-PASS`.
