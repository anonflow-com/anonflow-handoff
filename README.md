# Anonflow — paczka wydzielona / integracja wielointerfejsowa

Stan: 2026-12-18. Publiczne repozytorium `anonflow-com/anonflow-handoff` jest utworzone. To paczka integracyjna, nie odzyskana aplikacja Anonflow ani wdrożenie produkcyjne. Wersja produktu i jego faktyczne API pozostają niepotwierdzone. Nie przypisujemy go automatycznie do uri-pot.

## Cel
Jedno miejsce obsługi interakcji wymagających człowieka i przepływów między systemami: popupy Control, koordynacja zadań, Founder autonomy, autoryzacja, credential leases, tutoriale operacyjne. Jeden kontekst zadania, wiele reprezentacji (WWW, popup, CLI/TUI, MCP, REST, URI, opcjonalnie VUI). Anonflow nie przejmuje statusu Planfile, tożsamości PersonAuth, grantów TellMesh, sekretów Lockerless ani wykonania Cotutorial/UriPot.

## Zawartość
- `sources/anonflow/`: cały znaleziony bezpośredni materiał Anonflow i zgłoszenie właściciela.
- `sources/`: wybrane oryginalne kontrakty i projekty wspierające; indeks pochodzenia i SHA-256.
- `docs/`: specyfikacja, granice zaufania, migracja, walidacja i procedura lokalna.
- `config/`: proponowana mapa zależności i punktów integracji; adresy niepotwierdzone pozostają puste.
- `contracts/`: kontrakt projekcji demonstracyjnej (nie standard upstream).
- `examples/`: zanonimizowane metadane przykładowego zgłoszenia, bez tokenów.
- `scripts/`, `tests/`: lokalna projekcja odczytowa i testy, żadnego wykonywania poleceń dostawców.
- `TODO.md`, `TODO-OWNER.md`, `config/backlog.json`: zadania migracji i zależności.

## Uruchomienie lokalne (Python 3.11+, bez sieci)
```
make check
make test
make demo
```
Otwórz `reports/control-review.html` lokalnie. To statyczna projekcja, nie aktywny panel i nie uprawnienie do zmiany statusu. Stan w przykładzie pochodzi z raportu właściciela, nie z live API. `make demo` tworzy też JSON i tekst z tym samym kontekstem.

## Następny krok
Znajdź rzeczywisty checkout Anonflow zgodnie z TODO-OWNER. Ustal faktyczne kontrakty i przypnij rewizje, przetestuj tryb shadow na syntetycznych danych. Dopiero po niezależnej akceptacji przełącz routing Control i Founder. Nie zamykaj PLF-18648 ani nie wznawiaj ticket-637 na podstawie tej paczki.
