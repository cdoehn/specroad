# Bundle 861 — vollständiges 21.u.W und gezielte Testlaufzeitoptimierungen

1. Dezember 2026. Das native Abschlussresult
`7a731f6b1a1e0f44754f89ebf7353a527f11dedc0841e58c3e5fb7b3981fcc37`
belegt nach dem ausdrücklich beauftragten kontrollierten Testabbruch vier
fehlgeschlagene Vergleichsvarianten (progress, coverage, impact, context),
27.319 bestandene Tests und zwei unterbrochene offene Fälle. Es wurde kein
Commit erzeugt. Bestätigt bleiben **951/999** bis 21.t.C. Ein unterbrochener
Lauf und seine bestandenen Einzelfälle sind kein Gate für den reparierten Build.

Der ausdrückliche manuelle Auftrag ersetzt für diese Übergabe die angekündigte
Dreistufenlieferung aus Bundle 860 durch **genau einen OFF-PLAN-Commit**:
`OFF-PLAN-TEST-EFFICIENCY-21U` mit der Nachricht
`OFF-PLAN fix(plan): 21.u.W reparieren und Testlaufzeiten reduzieren`. Er enthält das **vollständige korrigierte 21.u.W** und sämtliche
vorbereiteten kleinen Laufzeitoptimierungen. Es wird kein W-Teil ausgelassen
und kein R/C-Endstand vorinstalliert. W zählt nach seinem erfolgreichen Gate
genau einmal als Produktposition; die Optimierungen zählen keine zusätzliche.

Der neue native manuelle Checkpoint
`b0dbc0a515d131bf46cafcc1c5d3c0b023706b518083dd5a5d71cade3eae4aa1`
enthält exakt denselben vollständigen Arbeitsstand wie das Fehlerresult;
HEAD, Vorherbytes und Zustandsbindung bleiben erhalten. Die ursprüngliche
Fehlerfolge und ihr Planhash
`017288003d0143dae146d3eb2b0b179e7904cee137bf0f3c54ba58fc0ccb8590`
bleiben unverändert als historische Belege. Die neue manuelle Liefergrenze
wird nicht als unveränderter correction_of-Präfix der alten drei Stages
ausgegeben. Es werden keine erfolgreichen Commits wiederholt oder Tests
nachträglich erfolgreich markiert.

Alle vier Fehler endeten nach Fortsetzung mit Modellcode 3. Die statische
Analyse belegt Tupel in den Zeichenpositionen und offenen Code-Fences des
Scan-Cursors, die der strikte kanonische JSON-Serializer beim Checkpoint
ablehnt. Diese Zustände verwenden jetzt JSON-Listen. Vier neue Roundtripfälle
binden Unicode, Überschriften/Listen und beide Fencezeichen. Ein erfolgreicher
Reparaturnachweis entsteht erst im neuen Apply-Gate.

Die Beschleunigungen entfernen wiederholte reine Arbeit innerhalb derselben
Operation: Proposal-Dekodierung mit exaktem Bytes-/Pfadschlüssel im bestehenden
begrenzten Cache und tief kopierten Rückgaben; Wiederverwendung des soeben
validierten Proposal-Ziels und der frisch eingelesenen Planquellen; ein
frisches Modell je Proposal-Testvorbereitung. Ein zusätzlicher Testleser wird
innerhalb desselben Tests wiederverwendet. Öffentliche Resume-Aufrufe und die
abschließende unabhängige Ergebnisprüfung öffnen weiterhin frisch.

Innerhalb jeder Checkpoint-Kettenlesung wird jedes Manifest vollständig einmal
validiert und danach jeder bisherige Vorgängerübergang geprüft. Nur die zweite
vollständige Dekodierung desselben gerade geprüften Werts entfällt. Kanonische
Indexbytes werden nur innerhalb derselben Kettenlesung und nur bei bereits
erfolgter Aufnahme in den bestehenden begrenzten Bytecache wiedererkannt.
Gewöhnliche Nutzdatenlektüre beweist keine kanonischen Metadaten. Bereits
erzeugte und hashgeprüfte Manifestbytes werden bei der Rückgabe wiederverwendet.
Frische Dateibindungen, Größen-/Strukturprüfungen, Sperren, fsync und sämtliche
Publikationsbarrieren bleiben erhalten. Neue Regressionen prüfen die
Cache-/Kopiergrenzen und gespeicherte ungültige Vorgängerübergänge.

Nur der gezielte partielle Scanfall erhält ein kleines vollständiges Projekt
mit genügend echten Textzeilen für die unveränderte Partial-/Endabnahme.
Die vollständigen vier Vergleichsfälle, der Graphfall mit 160 Requirements
und 16 Plänen, der große Mergefall und die Analyzerreferenz bleiben erhalten.
Alle künstlich kleinen Resume-Fenster und die Ergebnis-/Seiteneffektoracles
bleiben bestehen. Keine Aufteilung eines Tests auf mehrere Worker, keine
Skips und keine reduzierte Pflichtauswahl. Laufzeitgewinn ist noch ungemessen.

Die getrennten Stages **21.u.R** und **21.u.C** bleiben mit ihren ursprünglichen
IDs, Rollen implementation, Commitnachrichten, Umfängen und eigenen Gates
vollständig offen. Ihre spätere Vorbereitung übernimmt sämtliche hier
eingeführten Reparaturen, Optimierungen und Regressionen aus dem dann
maßgeblichen Result; die alten vorbereiteten R/C-Dateien dürfen diese nicht
überschreiben. Erst danach folgt 21.v.W. Die
[maschinenlesbare Zuordnung](bundle-861-plan-work-speed.json) hält den Rest fest.

Dieses Bundle erhält genau ein vollständiges N=3-plus-Pflichtauswahl-Gate vor
seinem Commit. Das Ziel **952/999**, die W-Checkliste und die nächste Position
21.u.R werden erst durch diesen erfolgreichen Commit wirksam. Alle ursprünglichen
W-Pflichten, vier Fehler und zwei unterbrochene Fälle, geänderte Testdateien,
neun neue Regressionen und betroffene Helferkonsumenten sind verpflichtend.
Dev hat nur Syntax, Sammlung, Kataloge und Paketbindung geprüft, keine
Verhaltenstests oder Benchmarks ausgeführt. Spezifikation, historische Belege,
RESOURCE-FINAL-809 und abschließende menschliche Abnahmen bleiben unverändert.
Es gibt keine neue normative Klärung und keine Änderung von Control-Budgets.
