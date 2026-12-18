# Ticket 004: Add Anonflow schema examples and check

- **ID**: ticket-004
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-18

## Goal and scope

Add the fifteen synthetic examples for the draft schemas of ticket-003 and a
test that checks them. The examples are grouped in one file per schema. Each
one lists the exact validation errors it must give, so a wrong example has to
fail for the right reason.

The test needs the `jsonschema` package and does not run in CI yet.

## Acceptance criteria

- [x] AC-01: All fifteen examples give exactly the listed result.
- [x] AC-02: The examples hold no secret fields, personal data or private
  addresses.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | M |
| Estimated effort | 52 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
