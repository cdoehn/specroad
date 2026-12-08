# Bundle 832 — vollständige Planquellen im Proposalcheck

Das native Fehler-Result
`1f6e054c592666950f034f60fe51451c10017b7084158cc66c5bd80b96588c85`
bestätigt **21.j.W** in `e59083f10dc87a73cefaeacfef8e9be35f3a1728`
mit **26.787 bestandenen Tests**. **21.j.R** scheiterte anschließend mit
**einem Fehler bei 26.705 bestandenen Tests**. Der erhaltene R-Arbeitsstand
ist die vollständige Korrekturbasis; bestätigt sind **919/999** Positionen.
Dies aktualisiert den damaligen Ausgangsstand aus
[Bundle 831](bundle-831-impact-contracts.md), dessen historische Aussagen
unverändert bleiben.

Der fehlgeschlagene native Proposalcheck verwendet eine vollständige
Zwei-Plan-Fixture. Authoring bindet deren Markdownquellen in der festen
Proposalbasis. Der Check erfasste jedoch beim Original und bei beiden
isolierten Kopien nur JSON-Dateien: `InspectionSnapshot` wählt ohne
`include_plan_sources=True` den JSON-Inventarleser. Damit fehlen dieselben
Planträger beim Vergleich mit der bereits gebundenen Basis. Die Korrektur
aktiviert an allen drei Lesestellen den vorhandenen vollständigen
Modellleser; Parser, Basis-/Zielvergleich, vollständige Qualifikation und
abschließende Byte-/Inventarprüfung bleiben unverändert aktiv.

Der ursprüngliche Erfolgsfall und alle bisherigen Assertions bleiben
erhalten. Zusätzlich prüft er die vier konkreten Planstellen, beide
vollständigen Validierungsberichte sowie Originalhashes und Projektionen
beider Planträger. Fünf neue Verhaltensfälle prüfen konkurrierende Änderungen,
neue/entfernte Planquellen und manipulierte isolierte Basis-/Zielträger.
Sie verwenden die nativen Prüfer; nur echte Dateieingriffe werden an der
I/O-Grenze eingefügt. Keine ersetzten Validierungsergebnisse oder gelockerten
Oracles. Erfolgreiche Prüfung erteilt weiterhin keine Schreib-/Reviewbefugnis.

Der gesamte offene Rest bleibt **21.j.R, 21.j.C, 21.k.W, 21.k.R, 21.k.C**,
mit den ursprünglichen Rollen `implementation`, vollständigem Umfang und
jeweils eigenem Gate. `correction_of` bindet genau diesen Rest des Plans
`e4d4881799a632b267669a13328e607edf1e039434cfdcd87b0ff2e564d2226c`.
Der erfolgreiche W-Commit und die frühere Klärung werden nicht wiederholt.
Alle abhängigen Zustände enthalten dieselbe Korrektur; C erhält die
Testbytes der vorausgehenden W/R-Stände unverändert. Keine neue Klärung,
Planaufteilung oder vorgezogene Gesamtumsetzung von 21.l.

Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Syntax,
reine Collection und native Bundlevalidierung sind Vorbereitung, keine
Verhaltensabnahme. Alle ursprünglichen Pflichtauswahlen, der Fehlerfall,
die neuen/geänderten Tests und einschlägige Proposal-/Quellenregressionen
bleiben verpflichtend. Testnummern behalten ihren vollständigen bisherigen
Präfix; neue IDs werden je Stage angehängt. N=3 und Laufzeithistorie bleiben.

Die Zielzähler **920 bis 924** gelten erst nach dem jeweiligen erfolgreichen
Apply-Gate und Commit; danach folgt **21.l.W**. Gesamtintegration 21.w/x,
finale Ressourcenabnahme nach RESOURCE-FINAL-809 und menschliche Reviews
bleiben offen. Keine Ressourcenmessung, Dienstaktion, Budgetänderung oder
neue Produktfreigabe ist Bestandteil dieses Bundles.
