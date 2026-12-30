# Ticket 022: Close remaining four outputSchemas in operations/dockuri.json

- **ID**: ticket-022
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Close the remaining four non-closed `outputSchema` definitions in `operations/dockuri.json` (`evaluate_artifact_exchange_handoff`, `load_handoff_json`, `consolidate_gap_question`, `match_receipt_to_gap`) without modifying `src/*`, `tests/*`, `api/*`, or `inputSchema` definitions (`integration` workstream).

## Acceptance criteria

- [x] AC-01: All four operations declare closed `outputSchema` definitions matching exact live return shapes of `src/anonflow_handoff/{artifact_exchange,consolidated}.py` and non-authority constants (`execute: false`, `execution_authorized: false`, `auto_import: false`, `live_bridge_verified: false`, `authority: ADVISORY_EVIDENCE_ONLY`).
- [x] AC-02: CoTutorial `repo-registry --include-dockuri-v1 --partitioned` reports `4/4` closed (`nonClosedOperationCount: 0`).
- [x] AC-03: Unit tests pass (`0` skips), `./project/governance-check.sh` returns `GOV-PASS`, and `wellman check` reports `0` errors.

## Verification evidence

- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`: `Ran 28 tests in 0.898s`, `OK` (`0` skips).
- Live return-shape + `jsonschema.Draft202012Validator` check passed for all 4 operations:
  - `evaluate_artifact_exchange_handoff`: 15 keys exact match + non-authority `false` constants.
  - `load_handoff_json`: typed `additionalProperties` dict.
  - `consolidate_gap_question`: `tuple(10 keys, bool)` exact match.
  - `match_receipt_to_gap`: 9 keys exact match + `authority: ADVISORY_EVIDENCE_ONLY`.
- CoTutorial `repo-registry --include-dockuri-v1 --partitioned`: `operations: 4, closed: 4, openObject: 0, openArray: 0, bareObject: 0, missing: 0, nonClosedOperationCount: 0`, `partitionDigest: sha256:6f728961ba926de41e3adc2a2f43f525c9503c00db3e6f4bc6cfe9a04c3b064a`.
- `./project/governance-check.sh`: `GOV-PASS: passed (0 errors, 0 warnings)`.
- `wellman check`: `0 error(s), 2 warning(s)` (pre-commit dirty worktree + `GOV-SECRET-PATTERN-003`).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
