# Documentation Index

## Overview and Planning
- [README.md](../README.md) — contract sketches, boundaries, and verification overview
- [TODO.md](../TODO.md) — integration backlog proposals

## Contract Schemas (Draft)
- [anonflow.interaction/v1](../api/schemas/anonflow.interaction.v1.schema.json)
- [anonflow.modality/v1](../api/schemas/anonflow.modality.v1.schema.json)
- [anonflow.receipt/v1](../api/schemas/anonflow.receipt.v1.schema.json)

## Analyses
- [Atlas r6.52: AnonFlow P2 synthetic roundtrip, DockURI catalog, 8-repo 3-URN parity, and 18-op invocation matrix](analysis/atlas-r652-anonflow-synthetic-roundtrip-and-dockuri-qualification.md) ([JSON](analysis/atlas-r652-anonflow-synthetic-roundtrip-and-dockuri-qualification.report.json))

## Boundaries
Anonflow describes human interaction contracts only (draft schemas, advisory
authority). It grants no execution or approval authority, stores no secret
values, and no live transport is confirmed (`N03` live transfer gate: `HOLD`).
