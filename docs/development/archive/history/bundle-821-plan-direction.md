# Bundle 821 — Richtung des internen Relationslesers

Maßgebliche Quelle ist das native Fehler-Result
`1a860581bc3ef53c034160b54fb2bcbe6ed253219ef06ad6987d8962d25e4bd9`.
Bundle 820 endete im W-Gate mit **26.386** bestandenen Tests und **einem**
Fehler, ohne Skip/XFail, Timeout oder Abbruch. Kein Commit entstand; alle
sechs Stages 21.f.W/R/C und 21.g.W/R/C bleiben offen. Bestätigt bleiben
906/999 Positionen. Der aktuelle uncommittete W-Snapshot wird vollständig
als Vorherstand gebunden; die Markdown-Lesekorrektur aus 820 bleibt erhalten.

## Diagnose und Reparatur

Im Fall `test_shared_inventory_has_exact_stored_edges_and_one_carrier_binding`
bestanden jetzt die Graphinventar-, Kanten- und Trägerhash-Assertions.
Erst der anschließende interne Relationsaufruf scheiterte mit
`invalid_relation_view_direction`: Der Test übergab die öffentliche
Trace-Kurzform `in`. Der interne Projektleser und beide vorhandenen
Relationsprovider verlangen `incoming`, `outgoing` oder `both`.
Der zweite frühere Fehlerfall für die öffentlichen Show-/Tracewege bestand.

Der Aufruf verwendet jetzt `incoming`. Zusätzlich wird innerhalb desselben
Falles die identische eingehende Auswahl ausdrücklich mit `strategy='scan'`
verglichen. Der vorhandene Vergleich mit der Standardauswahl `both` bleibt
ebenso erhalten wie sämtliche unabhängigen Erwartungen für Kanten,
Relation-IDs, inverse Richtung, Originalhash und Schreibfreiheit. Die
Testdaten enthalten an den betrachteten Tasks keine ausgehenden Kanten.
Die gültigen öffentlichen Trace-Aufrufe mit `in` und `out` bleiben unverändert.
Der native API-Vertrag und die Produktimplementierung werden nicht erweitert
oder abgeschwächt, keine Assertion wird entfernt und kein Test übersprungen.

Die Korrektur wird in allen sechs abhängigen Zielständen fortgeführt. Alle
übrigen Tests, Helfer, IDs, Nummern, Katalogbindungen und Produktdateien bleiben
gegenüber den angekündigten Stages bytegleich. Die vollständige geänderte
Testdatei und alle bisherigen Pflichtmengen werden je Stage erneut gebunden.
Spezifikation 0.2.109 ist eindeutig; eine neue Detailklärung ist nicht nötig.

## Fortsetzung

`correction_of` bindet den vollständigen offenen Rest aus Bundle 820:
**21.f.W → 21.f.R → 21.f.C → 21.g.W → 21.g.R → 21.g.C**.
Die sechs ursprünglichen implementation-Rollen, Commitnachrichten und
vollständigen W/R/C-Umfänge bleiben erhalten. C behält jeweils die R-Tests
bytegleich. Keine erfolgreiche Stage wird wiederholt oder neue angehängt.
Jeder Zustand wird erst vor seinem eigenen Apply-Gate ausgebracht und erst
bei dessen Erfolg committed. Die Rotation bleibt 1, 2, 0, 1, 2, 0; Zielzähler
907 bis 912 gelten erst nach dem jeweiligen Gate und Commit. Danach folgt
21.h.W. Finale Ressourcen- und menschliche Abnahmen bleiben offen.

Dev führt ausschließlich statische Prüfung, reine Collection und native
Paketvalidierung aus. Die erneute Verhaltensabnahme erfolgt ausschließlich
in Apply und wird durch diese Vorbereitung nicht als bestanden behauptet.
