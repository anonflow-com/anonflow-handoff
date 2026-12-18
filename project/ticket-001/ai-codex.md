# Codex plan — ticket-001

## Purpose

Establish the published WellManifest governance baseline for
`anonflow-com/anonflow-handoff`, so the schema and handoff material can be
delivered later through an owned, reviewable ticket.

## Boundaries

- Use only the published `wellmanifest/new-project` revision recorded in the
  ticket.
- Keep schema drafts and supporting source material out of this ticket.
- Do not change production systems, credentials, or other repositories.
- Do not approve or merge this ticket's PR.

## Steps

1. Copy the adopted governance payload from the primary checkout into this
   ticket worktree without altering managed file bytes.
2. Preserve the supplied README and TODO, and include the version, changelog,
   and ticket index prerequisites.
3. Run `wellman check` and `./project/governance-check.sh --actor agent`.
4. Review the exact diff, commit on this ticket branch, push, and open a PR for
   independent review.

## Validation evidence

- Published source revision: `fbb3607dee7f8048f9b960e6d38a3d64dfb49949`.
- Current target: public GitHub repository `anonflow-com/anonflow-handoff`.
- Required checks: WellManifest and repository governance checks on the exact
  PR head; no test suite is needed for this governance-only change.

## Current state

The user approved this scope by replying "kontynuuj" on 2026-12-18. Governance
files are now copied from the exact adopted payload; implementation and checks
are in progress.
