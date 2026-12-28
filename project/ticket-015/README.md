# Ticket 015: Adopt wellmanifest/docs standard (.governance/docs.json)

- **ID**: ticket-015
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-28

## Goal and scope

Pin `wellmanifest/docs` adoption in `.governance/docs.json` at revision
`3c44d73f5c8c80d4db7c46777b9fc82439343d3f`
(`policy_sha256: 40744f7fadc83d1b38ddd370f6dabd7de13d7b0ee718aaad79057a929b4c1239`),
following the merge of `docs/README.md` in `ticket-014` (`#11`).

No runtime code, tests, schemas, or `docs/` files are modified. Live transfer
gate (`N03`) remains `HOLD`.

## Deliverables

- `.governance/docs.json`

## Acceptance criteria

- [x] AC-01: `.governance/docs.json` validates as JSON and pins the trusted revision and policy digest.
- [x] AC-02: `wellmanifest/docs` `check.py` returns `"ok": true, "findings": []` after commit.
- [x] AC-03: `unittest`, `./project/governance-check.sh`, and `wellman check` pass with 0 errors.

## Verification

- `python3 -m json.tool .governance/docs.json >/dev/null`
- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests -v`
- `python3 "$WELLMANIFEST_DOCS/docs/standard/check.py" --root . --standard-revision 3c44d73f5c8c80d4db7c46777b9fc82439343d3f`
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
