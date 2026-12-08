# LEGACY-CLI-868 — explizite Eingaben für bestehende CLI-Verträge

2. Dezember 2026. Autorität: delegiert gemäß SPECROAD-DECISION-1, Vertrag 4;
keine behauptete persönliche Einzelzustimmung oder Reviewentscheidung.
Betroffen ist der ungeteilte Schritt 21.v.R; C erhält nur Strukturarbeit.

Das native Result `21f199df64e97b098eb1446629072c94654fda742348526fdc53dd50243be350`
bestätigt 21.v.W am Commit `7e730aca5fa2643bf26827c3fcd8d5e8d81b2509` sauber.
Die vorhandenen APIs für Proposal-Erklärungen, Verification-Rollen und
Rohimport benötigen präzise Eingabedaten, deren CLI-Dateiform noch nicht
festgelegt war. Der Codeaudit aus Bundle 867 benennt diese realen Lücken;
Library-Tests und registrierte Namen allein erfüllen sie nicht.

Geprüft sind Spec 10.7/10.8.1/10.12/10.17, 11.2/11.3/11.10, Anhang O/P,
ReqIF-/NDJSON-/Mappingverträge, X.10/X.12/X.13, die 742 originalgebundenen
Katalogfälle sowie native Codec-, Target-, Qualification- und Writer-APIs.
Normative Zielregel ist ausschließlich [X.14](../../../../specification/SpecRoad_Spezifikation.md#x14-explizite-cli-eingaben-der-bestehenden-abnahmeverträge).

| Lücke | Geprüfte Alternativen | Gewählte kleinste konsistente Regel |
|---|---|---|
| Proposal-Operation plus notwendige Erläuterung | Erklärungen erraten; viele parallele Flags; ein geschlossenes Dokument | Ein versioniertes Dokument, vorhandene native Operation/Erklärung, keine zweite Zielquelle. |
| Evaluation ohne tatsächliche Eingaberollen | Rollen aus Namen ableiten; neuen Reviewstore einführen; explizite Dateien/Rollen | Kleine passive Dateiliste; Originalevaluation bleibt unabhängig gebunden, keine Autorität aus Dateien. |
| Native Rohimporte | Auf einen privaten Kandidatenreport vertrauen; IDs/Struktur erraten; explizite native Hüllen | Echte vorhandene Codecs und Mappings, geschlossene Metadaten und Quellenreread, keine stillen Default-Reviews. |
| Eingehende Anhänge und Typregistry | Freie Dateiwrites; Pfade aus Extensions erraten; begrenzte native Operationen | Exakte Anhangbytes/Deskriptoren und native Registry mit Vorherhash; voller gemeinsamer Writer, keine Löschung. |
| Platzhalterprojektion | Alle JSON-Strings linten; nur Titel prüfen; feste normative Felder | Explizite Prosefelder zusätzlich zu bestehenden Literal-/SRX-Projektionen. |

Die Wahl liegt vollständig im bestätigten Befehls-/Import-/Anhangumfang.
Bestehende Requirements, Produktpositionen und Architekturbefugnisse bleiben
unverändert. Neue Felder/Formate sind additiv und versioniert; bestehende
Bytes bleiben gültig. Daten bleiben passiv; weder Review-/Hostautorität noch
Fachfakten werden angenommen. Rücknahme benötigt einen neuen normalen
versionierten Änderungsschritt mit erhaltenen Originalen, keinen Reset oder
Löschauftrag. Die Klärung benötigt keine privaten oder nicht verfügbaren
externen Fakten. Keine Scopeverkleinerung oder neue Budgetregel entsteht.

Verbindliche R-Abnahmen: echte öffentliche Positiv- und Negativwege für
sämtliche fehlenden Gruppen, ausgewählte/mehrere IDs, SARIF, komplette
Abhängigkeiten und Quellenwechsel, unveränderte Read-only-Inventare; reale
CSV/NDJSON/ReqIF/ReqIFZ-Eingaben, Mapping-/Vorher-/Payloadkonflikte, vollständige
Zielprüfung, originale Receipts und Request-Replay; explizite Proposal-Drafts
mit erhaltener Reihenfolge und Humangrenze. Kleine vollständige Fixtures,
keine Erfolgsvalidatoren, Skips oder entfernten Referenzoracles. Alle bisherigen
W- und R-Regressionen bleiben Pflicht. C ändert keine Testbytes oder Semantik.

Klärung, 21.v.R und 21.v.C erhalten getrennte Gates in derselben ZIP. Der
Präfix zählt keine Produktposition. Umsetzung und Apply-Erfolg sind bis zum
jeweiligen Gate offen. 21.w/x, menschliche Reviews und RESOURCE-FINAL-809
bleiben in der bestätigten Folge; frühere Builds werden nicht umetikettiert.
