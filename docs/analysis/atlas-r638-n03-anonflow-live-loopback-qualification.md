---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "atlas-r638-n03-anonflow-live-loopback-qualification",
  "kind": "analysis",
  "version": 1,
  "title": "Atlas r6.38 N03 — izolowana kwalifikacja loopback live AnonFlow (HTTP + CLI + Chromium + restart)",
  "status": "proposed",
  "owner": "anonflow-com/anonflow-handoff",
  "scope": "repository",
  "updated": "2026-12-28",
  "source_revision": "74f352bf00dcf9016ce05e6eaf722534cca68f95",
  "priority": "P1",
  "evidence": [
    "repo://docs/analysis/atlas-r638-n03-anonflow-live-loopback-qualification.report.json"
  ]
}
---

# Atlas r6.38 N03 — izolowana kwalifikacja loopback live AnonFlow (`0.5.0.dev1` + `74f352b`)

<!-- docs:section summary -->
## Podsumowanie

Przeprowadzono izolowaną kwalifikację rzeczywistego lokalnego transportu loopback (`127.0.0.1`) łączącą istniejący `anonflow-com/anonflow` (`0.5.0.dev1`, wyłącznie do odczytu) z kontraktami `anonflow-com/anonflow-handoff` (`74f352bf00dcf9016ce05e6eaf722534cca68f95`, Draft 2020-12 + `ConsolidatedGapStore`).

- **Testy `anonflow-handoff` (`74f352b`):** `12/12` OK (`0.377 s`), `test_schemas.py`: `4/4` OK (`0.299 s`).
- **Testy `anonflow 0.5.0.dev1` (read-only):** `run.py demo`: **`10/10` sprawdzeń `true`** (`0.702 s`, `execution_authorized: false`); testy jednostkowe: **`58 passed, 5 skipped, 108 subtests passed in 3.66s`** (5 skipów = opcjonalny MCP SDK niezainstalowany w tym venv).
- **Kwalifikacja live loopback (HTTP + CLI + Playwright Chromium + restart + schematy Draft 2020-12):**
  - `GET /health` (`200`), `GET /api/session` (`200`), `run.py new-demo` → `GET /api/interactions` (`200`).
  - **Playwright Chromium (`/usr/bin/google-chrome`):**
    - `desktop-1280x800`: OK (`title: "Anonflow — centrum interakcji"`, `overflow: false`, `page_errors: 0`, `app_http_errors: []`; `1` ostrzeżenie konsoli 404 od automatycznego żądania `/favicon.ico`).
    - `mobile-390x844`: OK (`overflow: false`, `console_errors: []`, `page_errors: 0`, `http_errors: []`).
  - `run.py respond` + idempotentne ponowienie (`replayed: true`, identyczne `receipt_id`) + faktyczny restart serwera (nowy PID) na tej samej bazie SQLite → `state: "answered"`, `receipt_count: 1`, **`execution_authorized: false`**.
  - Korelacja z `anonflow-handoff` (`ConsolidatedGapStore` + Draft 2020-12):
    - poprawny rekord → `closes_gap: true` (`matched_evidence_for_validator`, `authority: "ADVISORY_EVIDENCE_ONLY"`),
    - uszkodzony digest (`sha256:not-hex`) → odrzucony (`invalid_receipt_schema`),
    - obecność pola sekretu (`token`) → odrzucony (`secret_field_forbidden`),
    - zero kluczy sekretów w rzeczywistych odpowiedziach.

<!-- docs:section boundaries -->
## Granice (`EX-01`–`EX-12`)

- **Zweryfikowane tutaj:** izolowany transport **loopback** `127.0.0.1` (HTTP + CLI + restart + Chromium + walidacja kontraktów `anonflow-handoff`).
- **Nadal `NOT_RUN` / `HOLD`:** zdalny konektor `Dot -> localhost` (`EX-06`), rzeczywista zgoda PersonAuth (`EX-03`/`EX-05`), publikacja `exchange.anonflow.com` (`EX-12`), `execution_authority: false`, `auto_import: false`, `0` nowych kanonicznych ID Atlasu.
- Repozytorium `anonflow-com/anonflow`, obce worktree (`ticket-009`, `010`, `011`) oraz nieśledzony `anonflow.zip` pozostały nietknięte.
