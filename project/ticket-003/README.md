# Ticket 003: Publish draft Anonflow v1 schemas

- **ID**: ticket-003
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-18

## Goal and scope

Publish the three draft Anonflow v1 schemas under `api/schemas/`. They were
prepared on 2026-12-11 and were only on one computer until now.

The schema addresses point to this repository, because `anonflow.com` does not
serve the files.

The fifteen synthetic examples and the check script follow in the next ticket.
The size limit of one ticket does not allow them here. The handoff documents
and copied sources are also not part of this ticket.

## Acceptance criteria

- [x] AC-01: The three files are valid JSON Schema 2020-12 documents, and all
  fifteen prepared examples give the expected result.
- [x] AC-02: The files have no secrets, personal data or private addresses.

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
