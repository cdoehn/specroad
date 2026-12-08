# Bundle 829 — Regressionskatalog im gebundenen Klärungspräfix

## Bestätigte Basis und begrenzter Reparaturauftrag

Das native erfolgreiche saubere Apply-Result
`5b80a2a4ebb431ef3e2a7b8595667235ebb0916486d2351c16cc49c013ffb61d`
bestätigt sämtliche fünf Restcommits aus Bundle 828 bis **21.i.C**,
Commit `af75f9129d7278d60b6f5211a527aaf2abd629ae`.
Damit sind **918/999** Produktpositionen abgeschlossen; **21.j.W** bleibt offen.
Keine erfolgreiche Stage wird wiederholt und kein Korrekturrest erfunden.

Die Vorbereitung von 21.j zeigte eine technische Vertragsinkonsistenz:
Spezifikation 2.4.3.1 fordert aktive Katalogbindungen im Klärungspräfix,
aber dessen geschlossene Pfadprüfung weist `verification/regressions.json`
ab. Ohne diesen Katalog wäre die Spezifikationsbindung unvollständig.
Eine alte installierte Control-Version kann zusätzlich die bereits im
Quellstand vorhandene M21-Pfadfreigabe noch nicht prüfen.

Der ausdrücklich freigegebene Reparaturauftrag setzt zuerst genau einen
vollständigen technischen FIX nach BD-001 um:
`CLARIFICATION-CATALOG-829`, Rolle `correction`, Commitnachricht
`OFF-PLAN CLARIFICATION-CATALOG-829 fix(apply): Regressionskatalog im Klaerungspraefix sicher binden`.
Status `patch_ready`, kein Klärungscommit, kein Produktfortschrittszuwachs.
Die vorhandene normative Regel genügt; Spezifikation 0.2.109 und ihre
aktiven Katalogbytes bleiben in dieser Reparatur unverändert.

## Umsetzung und erhaltene Grenzen

Apply-Vorbereitung, live ausgeführtes Apply und passive Control-Rekonstruktion
akzeptieren den exakten zusätzlichen Pfad nur mit vorhandenem gebundenem
Katalog und mitgebundener Spezifikation. Der neue Kataloghash muss den neuen
Spezifikationsbytes entsprechen. Gegen die tatsächlichen vollständigen
Vorherbytes darf ausschließlich der Wert des obersten Felds
`specification_sha256` ersetzt sein. IDs, Testzuordnungen, Abnahmen, Reihenfolge,
Formatierung und sämtliche übrigen Bytes bleiben unverändert. Doppelte
JSON-Schlüssel, zusätzliche Hüllfelder und nichtendliche Zahlen werden abgelehnt.

Eine bloße Pfadfreigabe wäre zu weit; eine globale Ersetzung gleichlautender
Hashes könnte andere Vertragsdaten verändern. Eine neue ABI oder übertragene
Testnachweise sind unnötig. Der eng begrenzte Vergleich erfolgt vor jeder
Installation und bei der passiven Übergabeprüfung. Öffentliche Fortschritts-
records enthalten weiterhin keine Payloads; Control prüft zusätzlich die
Original-ZIP und die vollständigen nativen Snapshots.

Nach einem teilweise ausgebrachten Präfix werden die tatsächlichen Vorherbytes
neu gebunden. Auch wenn die neue Spezifikation bereits vorliegt, bleiben
noch alte Katalogbytes zulässig als Vorzustand; das ursprüngliche Klärungsziel
muss bytegleich fortgesetzt werden. Rollen, Restfolge, Einzelgates, bestehende
Budgets und abgeschlossene Commits werden nicht geändert. M22 und beliebige
andere Präfixpfade bleiben ausgeschlossen.

## Eigenes Gate und folgende Schritte

Die neuen Verhaltenstests prüfen alle drei Byte-Prüfstellen, unveränderte
andere Hashvorkommen, manipulierte Abnahmen und Test-IDs, ungültige Hüllen,
fehlende Originalbindungen, vollständige native Übergaben sowie einen nur
teilweise installierten Präfix. Die vollständige Control-Suite und die
betroffenen Apply-/Katalog-/Lösch-/Fortsetzungsregressionen gehören zusammen
mit sämtlichen neuen Fällen zur ungefilterten Pflichtauswahl. Testnummern
werden ausschließlich angehängt. Vor dem einzigen Commit läuft im Apply die
Vereinigung mit der fälligen gefilterten N=3-Gruppe.

Dev führt nur Syntax-/statische Prüfungen, reine Collection und native
Paketvalidierung aus. Dieser vorbereitete Stand ist noch keine Verhaltensabnahme.
Der Zielwert `last_completed_numbered_bundle: 829` gilt erst nach seinem Gate.
Produktstand **918/999**, nächste Position **21.j.W**, finale Ressourcenabnahme
und menschliche Abnahmen bleiben unverändert offen.

Erst das erfolgreiche saubere Result dieser Reparatur erlaubt die getrennte
Offline-Installation der geprüften Control-Releasekopie. Sie erhält bestehende
Konfiguration, History und Budgets und startet keine Automatik. Danach wird
21.j auf dem neuen tatsächlichen Result neu gebunden; die bisherige private
Vorbereitung ist keine gültige Übergabe und kein Testnachweis.
