# Bundle 848 — nativer Fehlervertrag des Plan-View-Tests

29. November 2026. Das native Result
`d064c80a6331f5f1c6d8a469c6236e21ecde8ed2615c554d31c07bcab960b18b`
bestätigt **21.p.W** in Commit
`8ecb6edf65b3ab4124ff9a96410331209a1d5d06` nach **26.764 bestandenen Tests**.
Das anschließende Gate **21.p.R** endete mit **einem fehlgeschlagenen und
26.849 bestandenen Tests**. R wurde nicht committed. Bestätigt sind damit
**937/999** Produktpositionen; der tatsächliche R-Arbeitsstand ist die Basis
der Korrektur. Die früheren W-Ergebnisse gelten nur für ihren damaligen Build.

Der neue Test
`test_incomplete_prerequisite_and_requirement_context_never_yield_ready_or_approved`
erwartet bei fehlenden externen Graphzielen irrtümlich `ModelError` aus dem
View-Aufruf. Der bestehende Query-/View-Graphvertrag meldet stattdessen
`SrxError` mit `reason=graph_model_invalid`, `actual=missing_relation_target`
und `/graph`. Bereits vorhandene View-/Diagramm-Randfälle bewahren diese
native SRX-Fehlergrenze. Die Eingabe wird zu Recht zurückgewiesen; ein
Produktfehler oder eine neue normative Detaillücke ist damit nicht belegt.

**R** erhält die vollständige ursprüngliche Implementierung und alle
bisherigen Tests. Der betroffene Test prüft die konkrete native Fehlerklasse,
den Grund, Kontext, Pointer, Regel-ID und Diagnosecode; seine ursprünglichen
Bereitschafts-, Prüfbedarfs- und Nichtfreigabe-Assertions bleiben erhalten.
Zusätzlich prüft er dieselbe Zurückweisung am Diagrammaufruf. Beide Aufrufe
stehen unter dem Schreibschutz-Orakel und müssen sämtliche Quellbytes erhalten.
Keine Fehlerklasse wird pauschal zugelassen, kein fehlendes Ziel ergänzt und
keine Fehlerprüfung abgeschwächt. Alle bestehenden Test-IDs und ihre Nummern
bleiben unverändert; sämtliche bisherigen Pflichtmengen und der fehlgeschlagene
Test bleiben ungefiltert verpflichtend.

**C** erhält die ursprünglich geplante reine Strukturkonsolidierung, zusammen
mit bytegleichen R-Testdateien. Die Produktquellen beider Stages bleiben
jeweils bytegleich zu den ursprünglichen Zwischenständen aus Bundle 847.
Der erfolgreiche W-Commit und der Klärungscommit PLAN-VIEWS-845 werden nicht
wiederholt. Der vollständige offene Präfix **21.p.R/C** behält beide IDs,
Rollen `implementation`, Commitnachrichten und eigene Apply-Gates.

Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Collection,
Syntax- und native Paketprüfungen sind keine Verhaltensabnahme. Die vorbereiteten
Zielstände **938/939** gelten erst nach den eigenen erfolgreichen Gates und
Commits; der C-Endstand wird nicht vorab installiert. Die nächsten vollständigen
Gruppen 21.q und 21.r bleiben in der priorisierten Planfolge. Gemeinsame
Endintegration, Sprachkorpus 19.t, finale Ressourcenmessung nach
RESOURCE-FINAL-809 und menschliche Abnahmen bleiben offen. Bestehende
Originalbelege, Spezifikation und Katalogbindungen bleiben erhalten; keine
neue Messung, neue Klärung oder Budgetänderung.
