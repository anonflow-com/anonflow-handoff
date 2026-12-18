# Ticket 002: Adopt new-project governance 0.20.177

- **ID**: ticket-002
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-18

## Goal and scope

Adopt the published `wellmanifest/new-project` release 0.20.177, revision
`979fd2f77478cdd85b0880671ec61baba47de52f`, in this repository. The owner asked
for this on 2026-12-18.

This replaces ticket-001 and PR #1, which adopted 0.20.176. That version fails
at "Set up Python" in repositories without Python dependency files
(wellmanifest/new-project#775).

The schemas and source material stay out of this ticket. A later ticket
delivers them.

## Acceptance criteria

- [x] AC-01: The managed files match the release, as `create_adoption_lock.py
  --check` confirms.
- [x] AC-02: The repository governance check passes on the ticket commit.
- [x] AC-03: The change contains no schemas and no copied sources.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 68/100 |
| Complexity | L |
| Estimated effort | 130 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
