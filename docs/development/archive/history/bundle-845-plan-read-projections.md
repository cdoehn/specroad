# Bundle 845 — native Planprojektionen in bestehenden Lesern

29. November 2026. Result
`62c23d72ec56fc00bfb6cc06ca61fe6dcd14e4fdd526d661fec0e146571bed47`
bestätigt Bundle 844 vollständig: **21.o.C** mit **27.628 bestandenen Tests**,
Commit `091e908814d70ae4acf2d47a7373252ceadac1c6`, sauberer Endstand.
Bestätigt sind **936/999** Produktpositionen; es besteht kein offener Rest.
Die Tests gelten ausschließlich für den damals geprüften Build.

[PLAN-VIEWS-845](../decisions/plan-views-845.md) bindet vorhandene Planprojektionen
und den vorhandenen Fortschrittsprovider an geschlossene lesende Ausgaben.
Die optionale notwendige Klärung ist ein eigener Präfix ohne Produktzählung.
Die vollständige ungeteilte Gruppe 21.p erhält drei echte Zustände:

- **21.p.W:** Native Query-/SRX-Graphen erhalten aus Originalprojektionen
  abgeleitete Planrelationen. Trace/Why bleiben auf dem gemeinsamen Graphen.
  Lokaler und gepinnter Git-Diff lesen ganze Markdownträger und trennen
  Byteänderungen von Felddeltas. Dokumentreferenzen, Querytabellen, Views,
  Traceability, Diagrammdaten, Sprachannotationen und partieller Typfallback
  binden Originale. Berechneter Fortschritt bleibt neben gespeicherten Werten.
  Gespeicherte Dokumentarbeit erhält kompatible v2-Eingaben; v1 bleibt erhalten.
- **21.p.R:** Große vollständige Auswahlen, lange Graphen, konfigurierte
  Zeilen und separate ganze Fortschrittsmengen; partielle native Quellen,
  leere/optionale Arbeitsmengen, fehlende Kontexte, Pointerfehler, verlinkte,
  ungültige und während Capture wechselnde Quellen sowie geschlossene
  gespeicherte Quelleninventare und unverfälschte Belegbindungen.
- **21.p.C:** Typ-/Originalbindungen und Zusammensetzung der Planquelldeltas
  in gemeinsame reine Helfer verschieben. Fachverhalten, Fehler- und
  Seiteneffektverträge sowie alle W/R-Testbytes bleiben unverändert.

Unabhängig verfasste Markdownoriginale und kleine vollständige JSON-Modelle
tragen die normalen Oracles. Der große gezielte Fall prüft jede der 137 Zeilen
und jede Kante; er ist keine Ressourcenbenchmark-Abnahme. Bestehende Profil-,
Glossar-, Impact-, Konfigurations-, SRX-, Query- und Dokumentregressionen bleiben
als Pflichtauswahl erhalten. Die zugeordneten alten Restfälle behalten ihre
Kennungen, historischen Belege und noch offenen übergreifenden Abnahmen;
die neue native Integration erklärt keinen alten Restfall pauschal bestanden.

Dev hat keine Testkörper, Fixtures oder Test-Unterprozesse ausgeführt.
Reine Collection, statische und native Paketprüfung sind keine Verhaltenstests.
Jede der vier Stages erhält ihre eigene fällige gefilterte N=3-Gruppe plus
ungefilterte Pflichtauswahl vor dem Commit. Der Endstand wird nicht vorab
installiert. Neue Testnummern werden angehängt, vorhandene nicht verändert.

Die Zielzähler **937/938/939** gelten erst nach den eigenen erfolgreichen
W/R/C-Gates und Commits. Danach bleibt **21.q.W** der nächste volle Schritt.
Etwa zwei Gruppen sind ein Arbeitsrichtwert: 21.p liefert den vollständigen
zusammenhängenden Lese-/Dokument-Workvertrag; 21.q wird weder angeschnitten
noch aufgeteilt oder als erledigt ausgegeben. Endintegration 21.u/v/w/x,
Sprachkorpus 19.t, finale Ressourcenmessungen nach RESOURCE-FINAL-809 und
menschliche Abnahmen bleiben offen. Keine Freigabe, Messung oder Budgeterneuerung.
