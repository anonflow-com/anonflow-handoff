# Ticket 001: Adopt governed Anonflow handoff repository

- **ID**: ticket-001
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-18

## Goal and scope

Adopt the published `wellmanifest/new-project` governance package at immutable
revision `fbb3607dee7f8048f9b960e6d38a3d64dfb49949` in the public repository
`anonflow-com/anonflow-handoff`. Prepare the repository baseline and its root
metadata for a later, separately scoped ticket that publishes the Anonflow
handoff package and schema drafts.

This ticket covers the generated governance files, the repository README and
TODO supplied with the handoff, `VERSION`, `CHANGELOG.md`, and the managed
ticket index. The schemas and supporting package are not in this ticket's
implementation scope.

SESSION_EXECUTION_AUTHORIZATION: User explicitly requested publication of the prepared Anonflow handoff and schema drafts in anonflow-com/anonflow-handoff.

## Acceptance criteria

- [x] AC-01: Human owner approved this ticket scope by replying "kontynuuj"
      on 2026-12-18.
- [ ] AC-02: Governance files are generated from the pinned published revision
      and the adoption lock identifies `anonflow-com/anonflow-handoff`.
- [ ] AC-03: Root prerequisites and the ticket index are present and match the
      managed project workflow.
- [ ] AC-04: `wellman check` and the repository governance check pass on the
      exact proposed PR head.
- [ ] AC-05: The PR contains no schema drafts or copied supporting sources;
      those remain for the follow-up publication ticket.

## Proposed implementation

1. Copy the exact adopted governance payload from the primary checkout into
   this ticket worktree.
2. Verify and stage only the paths listed in `intent.json`.
3. Run the required governance checks and prepare a reviewable PR.
4. Leave publication and merge to the repository's independent review path.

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
| Estimated effort | 133 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
