# Ticket 012: Reject invalid receipt times before returning tc-12 evidence

- **ID**: ticket-012
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-28

## Goal and scope

Reproduce the two bad receipt clocks that reach the tc-12 evidence matcher.
Enforce the existing date-time rules before returning advisory evidence or
storing a consolidated question, even with a minimal jsonschema installation.
Preserve existing delivery, consent, silence and revision checks.

## Acceptance criteria

- [x] AC-01: Reject impossible or incomplete receipt times without releasing an answer.
- [x] AC-02: Reject malformed question times before persistence and accept valid timestamps with zones.
- [x] AC-03: Verify unavailable validation fails closed. Keep restart idempotence and all existing cases.

## Tracking boundary

Bounded local defect follow-up to ticket-007 and the existing Planfile item.
No customer data, delivery privileges, real exchange, service changes or deployment.

## Verification

The unpatched matcher accepted both malformed receipt clocks. The new tests
reproduced 16 failing assertions on the base version. All 10 tests pass with
the minimal jsonschema environment and with its optional RFC 3339 checker.
Both standalone test entry points pass. The local synthetic readback checks
preserve silence, stale revision, read-only and valid answer outcomes.

## Delivery

Submit the fix and regression tests to the independent Validator against
the current main branch. Keep this ticket in progress pending the protected
merge receipt. The synthetic checks use only the repository examples.
