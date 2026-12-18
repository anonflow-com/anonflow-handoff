# TODO — migracja Anonflow

Propozycje ticketów, nie utworzone tickety Planfile. Nie importować automatycznie do live przed mapowaniem do aktualnego kontraktu Planfile.

| ID | Priorytet | Zależności | Zadanie | Definition of Done |
|---|---|---|---|---|
| AF-001 | P0 | — | Ustalić rzeczywiste repo Anonflow i źródła conformance | Potwierdzony checkout, commit, lokalizacja skryptów lub jawna lista braków |
| AF-002 | P0 | AF-001 | Inwentaryzacja Core/Founder i wszystkich popupów | Lista handlerów, triggerów, efektów, powrotów i dwóch produkcyjnych ścieżek menu |
| AF-003 | P0 | AF-001 | Przypiąć kontrakty upstream i granice SSOT | Zweryfikowane schematy, SHA, zgodność Wellmanifest; brak nowych silników |
| AF-004 | P0 | AF-002, AF-003 | Read-only bridge Planfile/Control i status kontrolera | Odczyt live z oznaczeniem świeżości, status i lease pozostają w Planfile |
| AF-005 | P0 | AF-003 | PersonAuth session / callback | Sprawdzony issuer, audience, tenant, CSRF, replay i poprawny callback wg upstream |
| AF-006 | P0 | AF-003, AF-005 | TellMesh admission/grants | Owner admission, expiry, revoke, scope i negatywne testy; bez self-approval |
| AF-007 | P0 | AF-006 | Lockerless credentials lease | Referencje zamiast sekretów, prawidłowy origin, lease revoke i zero wycieku |
| AF-008 | P0 | AF-003, AF-006 | Cotutorial human gate i receipts | Odnaleziony converter, jawny expect_exit, regresja false passed i read-back |
| AF-009 | P0 | AF-004, AF-005 | Wspólna projekcja WWW/popup/CLI/TUI | Parity ID, stanu i granic; brak tokenów w URL; brak uprawnień od renderera |
| AF-010 | P1 | AF-009, AF-006 | MCP, REST i URI bindings; NL/VUI jako propozycja | Odczyt zgodny ze scope; mutacje tylko przez istniejących uprawnionych providerów |
| AF-011 | P0 | AF-004, AF-006, AF-007, AF-008 | Bezpieczny przepływ ticket-637/Plesk/Cotutorial | Świeże admission, aktualny lease, binding i read-back przed nowym grantem |
| AF-012 | P0 | AF-009, AF-011 | Shadow migration Control i Founder autonomy | Stare linki kompatybilne, bez open redirect, efekty niezdublowane |
| AF-013 | P0 | AF-012 | Testy niezależne wielu interfejsów | ACL, replay, revoked grant, timeout, lost response, false green, no secret exposure |
| AF-014 | P1 | AF-013 | Wdrożenie Plesk z feature flag i rollback | Obie rzeczywiste ścieżki menu działają, test sesji i efektów, potwierdzony rollback routingu |
| AF-015 | P1 | AF-014 | Wygasić stare popup emitters | Parity potwierdzone; zachowane źródła prawdy i dowody; brak zmian niezwiązanych z ticketem |
| AF-016 | P2 | AF-010, AF-013 | UriTask / UriPot / Urtlog handoff | Bezpieczne wznowienie po reconcile; brak nowego runtime i event store |
