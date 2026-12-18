# Anonflow — szkice kontraktów i plan integracji

Anonflow to proponowana wspólna warstwa dla spraw, w których system potrzebuje człowieka: pytań, potwierdzeń, logowania kodem QR i zgód. Jedna sprawa ma mieć ten sam stan niezależnie od tego, czy ktoś widzi ją na stronie, w terminalu czy na telefonie.

**Stan: szkic.** Nie ma tu działającej aplikacji, a żadna usługa nie korzysta jeszcze z tych schematów. Mogą się zmienić.

## Zawartość

- `api/schemas/`: trzy szkice schematów JSON.
  - `anonflow.interaction/v1`: jedno pytanie do osoby lub urządzenia, z kanałem, terminem i stanem.
  - `anonflow.modality/v1`: co kanał potrafi pokazać i odebrać oraz czy wymaga zgody.
  - `anonflow.receipt/v1`: co dostarczono i jaka była odpowiedź.
- `tests/`: piętnaście zmyślonych przykładów i test, który je sprawdza.
- `TODO.md`: propozycje zadań dla integracji z innymi systemami.
- `project/` i `.governance/`: zasady pracy w repozytorium.

## Sprawdzenie schematów

```
pip install jsonschema
python3 tests/test_schemas.py
```

## Granice

Anonflow opisuje rozmowę z człowiekiem, ale nie nadaje uprawnień. Stan zadań pozostaje w Planfile, tożsamość w PersonAuth, zgody w TellMesh, a sekrety w Lockerless. Dokumenty Anonflow zawierają tylko odnośniki do sekretów, nigdy ich wartości.

Adres `$id` każdego schematu prowadzi do pliku w tym repozytorium, bo domena `anonflow.com` ich nie udostępnia.
