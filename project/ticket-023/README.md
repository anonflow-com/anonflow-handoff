# Ticket 023: Notify the owner when TellMesh waits for a consent

- **ID**: ticket-023
- **Owner**: agent:claude
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2027-01-01

## Goal and scope

The Coding Agent starts new work only with a consent of the owner in TellMesh. Nobody tells the owner that a request waits there, so it can expire unseen.

## Acceptance criteria

- [x] AC-01: Each pending request of the Coding Agent gives one push notification with a link to its plan, and one reminder before the time limit.
- [x] AC-02: The notification does not contain the plan or the text of the request.
- [x] AC-03: The module cannot approve: it refuses a credential that can decide and only reads the register.
- [x] AC-04: The state is kept as anonflow.interaction/v1 and anonflow.receipt/v1, which pass the existing schemas.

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
