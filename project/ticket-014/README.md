# Ticket 014: Add docs README index for wellmanifest/docs adoption

- **ID**: ticket-014
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-28

## Goal and scope

Add the tracked documentation index `docs/README.md` linking repository overview
documents and draft contract schemas as the `integration` workstream
prerequisite for adopting `wellmanifest/docs`
(`3c44d73f5c8c80d4db7c46777b9fc82439343d3f`).

No runtime code, tests, schemas, or `.governance/` files are modified. Live
transfer gate (`N03`) remains `HOLD`.

## Deliverables

- `docs/README.md`

## Acceptance criteria

- [x] AC-01: `docs/README.md` indexes existing overview docs and all 3 draft schemas without claiming live transport or authority.
- [x] AC-02: `unittest`, `./project/governance-check.sh`, and `wellman check` pass with 0 errors.

## Verification

- `PYTHONPATH=src python3 -m unittest discover -s tests -v`
- `./project/governance-check.sh`
- `wellman check`

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 32/100 |
| Complexity | S |
| Estimated effort | 27 min |
| Planning budget | 30 min |
| Split recommended | no |

Diagnostics: RADAR-ACCEPTANCE-MISSING.
<!-- ticket-radar:end -->
