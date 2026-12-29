---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "atlas-r652-anonflow-synthetic-roundtrip-and-dockuri-qualification",
  "kind": "analysis",
  "version": 1,
  "title": "Atlas r6.52: AnonFlow P2 synthetic roundtrip, DockURI catalog, 8-repo 3-URN parity, and 18-op invocation matrix",
  "status": "proposed",
  "owner": "anonflow-com/anonflow-handoff",
  "scope": "repository",
  "created": "2026-12-29",
  "updated": "2026-12-29",
  "review_after": "2027-03-29",
  "source_revision": "771a780aa25fe6b9c5c4c19ffce2ac6b1a942ea4",
  "affected_repositories": [
    "anonflow-com/anonflow-handoff",
    "wellmanifest/scope",
    "wellmanifest/report",
    "semcod/planfile",
    "wellmanifest/conversation-protocol",
    "wellmanifest/conversation-atlas",
    "uritime/urireactor",
    "wellmanifest/urg",
    "wellmanifest/uriprocess",
    "wellmanifest/registry"
  ],
  "evidence": [
    "repo://docs/analysis/atlas-r652-anonflow-synthetic-roundtrip-and-dockuri-qualification.report.json",
    "repo://operations/dockuri.json",
    "repo://src/anonflow_handoff/artifact_exchange.py",
    "https://github.com/anonflow-com/anonflow-handoff/pull/15"
  ]
}
---

# Atlas r6.52 — kwalifikacja AnonFlow P2, katalog DockURI, parytet `42/42` `logic_urn` i macierz `18` syntetycznych wywołań

<!-- docs:section question -->
## Pytanie
Jaki jest rzeczywisty wynik syntetycznego wywołania operacji katalogowych (`callable` ≠ realne wykonanie) w `9` repozytoriach ekosystemu Atlas r6.52 (`8` istniejących katalogów + nowy katalog `anonflow-handoff`), jak wygląda zgodność dwóch resolverów 3-URN (`wellmanifest/registry` vs `wellmanifest/uriprocess`) oraz jakie ograniczenia obowiązują dla `AnonFlow` P2 (`live_bridge_verified: false`, brak execution grant)?

<!-- docs:section scope -->
## Zakres
Odczytowa kwalifikacja w ramach `ticket-019` (`anonflow-com/anonflow-handoff @ 771a780aa25fe6b9c5c4c19ffce2ac6b1a942ea4`). Wykorzystano istniejący moduł `anonflow_handoff.artifact_exchange` (PR `#15`) bez tworzenia nowego transportu i bez powielania prac równoległych w `wellmanifest/registry` (`ticket-016`, `ticket-017` / `#17`, `ticket-019`).

**0 nowych kanonicznych ID Atlasu.** `execution_authority: false`, `auto_import: false`, `acceptance_granted: false`, `live_bridge_verified: false`, `production_gate: HOLD`.

<!-- docs:section method -->
## Metoda
1. Utworzenie zamkniętego katalogu `operations/dockuri.json` (`4` czyste operacje `proc://anonflow-handoff/.../v1`).
2. Porównanie `8/8` istniejących katalogów `operations/dockuri.json` (`42` operacje) przez `wellmanifest/registry` (`cross_repo.resolve_cross_repo_registry` poprzez cienki adapter w pamięci) oraz `wellmanifest/uriprocess/operations/registry_resolver.py:resolve_registry_manifests`.
3. Uruchomienie **`18` izolowanych podprocesów Pythona** (`2` operacje × `9` repozytoriów), pobierając dokładne `runtimeRef` z manifestów `operations/dockuri.json` i sprawdzając zachowanie fail-closed oraz flagi `execution_allowed` / `execution_authorized`.

<!-- docs:section evidence -->
## Dowody
- Załącznik maszynowy: [atlas-r652-anonflow-synthetic-roundtrip-and-dockuri-qualification.report.json](atlas-r652-anonflow-synthetic-roundtrip-and-dockuri-qualification.report.json).
- Katalog `operations/dockuri.json` (`anonflow-handoff`): `4` czyste operacje (`effects: ["pure"]`), `grants_execution_authority: false`, `authority: "catalog_only_no_execution_grant"`.
- **Parytet dwóch resolverów 3-URN (`8/8` katalogów, `42` operacje):**
  - `wellmanifest/registry`: `status: "COMPLETE"`, `resolved: 42`, `gaps: 0`, `conflicts: 0`, `invalid: 0`, `grants_execution_authority: false`, `projections_sha256: sha256:35d8966c9a6e1f1631208711d6fa7654bd43b9e2f4f814e3267f4dbad5f5d255`.
  - `wellmanifest/uriprocess`: `status: "PASS"`, `valid: true`, `manifest_count: 8`, `operation_count: 42`, `logical_name_collisions: {}`, `findings: []`, `execution_allowed: false`, `resolution_digest: sha256:2136fa95123d194e27fcfc21de15d29fc16f5ca2a270d444471bd80736e7d6e9`.
  - Zgodność `logic_urn`: **`42/42` (`100%`)**, `0` rozbieżności.
- **AnonFlow `pytest` (`PYTHONPATH=src`):** `24 passed, 84 subtests passed in 0.87s`.

<!-- docs:section facts -->
## Fakty
Izolowana macierz `18` syntetycznych wywołań (`9` repozytoriów × `2` operacje):

| Repozytorium | Operacja | Wynik | Zaobserwowany inwariant / luka |
| --- | --- | --- | --- |
| `wellmanifest/scope` | `read_project_scope_revision` | `PASS` | fail-closed `ScopeError: SCOPE-VISIBILITY-001` |
| `wellmanifest/scope` | `criterion_readback` | **`GAP (TypeError)`** | wymaga callbacków Pythona `reader`, `evaluate` (nieserializowalne w JSON `inputSchema`) |
| `wellmanifest/report` | `validate_report_v2` | `PASS` | fail-closed `findings=1` |
| `wellmanifest/report` | `validate_return_package` | `PASS` | fail-closed `valid=False, status=FAIL, findings=1` |
| `semcod/planfile` | `read_ticket_proposals` | `PASS` (callable) | `planfile/proposal_reconcile.py:read_local_proposal_bindings` |
| `semcod/planfile` | `compare_three_snapshots` | `PASS` (fail-closed) | `ValueError: snapshot schema` na pustym schemacie |
| `wellmanifest/conversation-protocol` | `validate_event` | `PASS` | fail-closed `ConversationError: INVALID_EVENT` |
| `wellmanifest/conversation-protocol` | `evaluate_exchange_lifecycle` | `PASS` (fail-closed) | `ConversationError: INVALID_MANIFEST: at least one manifest is required` |
| `wellmanifest/conversation-atlas` | `validate_view` | `PASS` | fail-closed `findings=12` |
| `wellmanifest/conversation-atlas` | `project_journal` | `PASS` | fail-closed `view_is_none=True, status=HOLD, exec=False` |
| `uritime/urireactor` | `verify_process_graph` | `PASS` | `status=REJECTED, gate=HOLD` |
| `uritime/urireactor` | `build_uribench_signals` | `PASS` | `drift=False, fails=0, schema_err=0` |
| `wellmanifest/urg` | `validate_gap` | `PASS` | fail-closed `UrgError: URG-SHAPE-001` |
| `wellmanifest/urg` | `read_evidence_gaps` | `PASS` (fail-closed) | `status=FAIL, exec=False, gate=HOLD` |
| `wellmanifest/uriprocess` | `resolve_registry_manifests` | `PASS` | `status=PASS, ops=0, exec=False` |
| `wellmanifest/uriprocess` | `validate_process_contract` | `PASS` | fail-closed `ConformanceError: URP-IDENTITY-001` |
| `anonflow-com/anonflow-handoff` | `load_handoff_json` | `PASS` | `keys=['schema']` |
| `anonflow-com/anonflow-handoff` | `evaluate_artifact_exchange_handoff` | `PASS` | `status=DENIED, exec=False, auto_import=False, live=False` |

<!-- docs:section hypotheses -->
## Hipotezy
1. Różnica między `callable` a pełnym wykonaniem przez JSON `inputSchema` dotyczy realnie operacji przyjmujących obiekty/callbacki Pythona (jak `wellmanifest/scope:criterion_readback`), które wymagają cienkiego wrappera JSON-safe przed ekspozycją przez `DockURI`.
2. Utrzymanie `anonflow-handoff` bez własnego transportu i wyłącznie z `live_bridge_verified: false` pozwala bezpiecznie kwalifikować wymianę artefaktów w oparciu o `SHA-256` i jawne odmowy przed jakąkolwiek próbą live.

<!-- docs:section limitations -->
## Ograniczenia
- Testy obejmują wyłącznie dane syntetyczne i zachowania fail-closed; **`live_bridge_verified: false`** (`HOLD`).
- Pre-istniejący plik `docs/analysis/atlas-r638-n03-anonflow-live-loopback-qualification.md` zgłasza `4` zastane ostrzeżenia `wellmanifest/docs` poza zakresem tego biletu (nie modyfikowano).
- `0` nowych kanonicznych ID Atlasu; `production_gate: HOLD`, `execution_authority: false`, `auto_import: false`.

<!-- docs:section recommendations -->
## Rekomendacje
1. **Nie tworzyć nowego transportu** dla `AnonFlow` — dodać testy syntetycznego roundtripu i zgodności `operations/dockuri.json` w osobnym bilecie `application`.
2. **Dodać JSON-safe wrapper** (lub oznaczyć jako `python_callback_only`) dla `wellmanifest/scope:criterion_readback`, aby `inputSchema` wiernie odzwierciedlał wymagane argumenty `reader`/`evaluate`.
3. **Utrzymać `HOLD`** dla mostu live i `grants_execution_authority: false` we wszystkich katalogach DockURI.
