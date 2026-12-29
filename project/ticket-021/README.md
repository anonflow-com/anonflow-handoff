# Ticket 021: Publish versioned criterion evidence PR-14.json for TC-12

- **ID**: ticket-021
- **Owner**: tom-sapletta-com
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29

## Goal and scope

Publish versioned read-only criterion evidence `docs/evidence/PR-14.json` (`wellmanifest.urg/criterion-evidence-record/v1alpha1`) binding both `anonflow-com/anonflow-handoff/tc-12` `P05` criteria (`#primary:b7e2ef20711f2a8f` and `#r68-residual:ed4102072086de3c`) to merged PR #14 (`7ee5dbff3cd82f282097110f3586745be0010c07`, `app/ifuri-validator-agent` review `PRR_kwDOWYk6os8AAAABhamp5w`), pinning `src/anonflow_handoff/consolidated.py` SHA-256 without granting execution authority or formal acceptance (`production_gate: HOLD`).

## Acceptance criteria

- [x] AC-01: `docs/evidence/PR-14.json` passes strict duplicate-key JSON, SHA-256 pin, distinct verifier, and `HOLD` flag checks.
- [x] AC-02: Existing unit test suite (`28` tests) passes with 0 failures.
- [x] AC-03: `./project/governance-check.sh` and `wellman check` pass with 0 errors.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
