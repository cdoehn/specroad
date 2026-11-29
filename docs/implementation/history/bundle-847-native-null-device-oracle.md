# Bundle 847 — natives Nullgerät im Schreibschutz-Orakel

29. November 2026. Das maßgebliche native Result
`de509a3839fee032cce607adca80fc94211c3bd3e71ece2134235aac460f2935`
belegt **einen fehlgeschlagenen und 26.781 bestandene Tests** im Gate
**21.p.W** von Bundle 846. Der Git-Fall von
`test_public_diff_reports_stored_checkbox_and_complete_original_binding`
scheitert in der Testhilfe: Python öffnet für `stdin=DEVNULL` das native
Nullgerät mit `O_RDWR`; der Schreibschutz erlaubt bislang nur Prozess-Pipes.
Der Git-Leser selbst benötigt seinen geschlossenen Standardeingang weiterhin.

Kein W/R/C-Commit entstand. Bestätigt bleiben **936/999** Produktpositionen
und der bereits übernommene Klärungsstand **PLAN-VIEWS-845** in
`510fc0600f31aa585eb3c82ad99c56c74ceacef1`. Die tatsächlichen uncommitteten
W-Bytes bilden die neue Basis. Die früheren Fehlerkorrekturen bleiben erhalten;
der damalige Teilerfolg ersetzt keine Abnahme eines neuen Builds.

Die Korrektur betrifft ausschließlich das gemeinsame Testorakel und seine
Verhaltensfälle. Bei ausdrücklich erlaubten Unterprozessen darf genau das
native Nullgerät ohne erzeugende oder verändernde Flags geöffnet werden.
Der feste native Pfad, Gerätetyp und die Identität des geöffneten Deskriptors
werden geprüft. Reguläre Dateien, Links, zusätzliche Schreibflags und
ersetzte Pfade bleiben gesperrt; ein nicht bestätigter Deskriptor wird
geschlossen. Standardmäßig bleiben auch Prozessstarts gesperrt. Die übrigen
Datei- und Netzsperren sowie die vollständigen Inventurprüfungen bleiben.
Produktquellen, Git-Leser, Spezifikation und Ressourcenpolicy werden gegenüber
den jeweiligen vorbereiteten Stages von Bundle 846 nicht geändert.

Der vollständige offene Rest **21.p.W/R/C** behält alle Kennungen, Rollen
`implementation`, Commitnachrichten, ursprünglichen Änderungen und Abnahmen.
**W** ergänzt die vorhandenen echten Prozessfälle um geschlossenen
Standardeingang, sowohl binär als auch im Textmodus. **R** erhält sämtliche
ursprünglichen Plan-Randfälle und ergänzt elf Grenzfälle des Schreibschutzes.
**C** bleibt die ursprüngliche reine Strukturkonsolidierung mit bytegleichen
R-Testdateien. Alle ursprünglichen Pflichtmengen, der fehlgeschlagene Test
und alle transitiven Verbraucher der geänderten Testhilfe bleiben in jedem
Apply-Gate verpflichtend. Vorhandene Testnummern werden nicht verändert;
die zusätzlichen Fälle erhalten neue Nummern hinter dem bisherigen R-Bestand.

Keine neue normative Detailentscheidung ist nötig; der Klärungscommit wird
nicht wiederholt. Jedes W/R/C-Ziel wird erst nach seinem eigenen erfolgreichen
N=3-plus-Pflichtauswahl-Gate committed. Die vorbereiteten Zielzähler
**937/938/939** sind bis dahin keine bestätigten Ergebnisse. Kein Endstand
wird vorab installiert. Dev führt keine Testkörper, Fixtures oder
Test-Unterprozesse aus; Collection, Syntax und native Paketvalidierung sind
keine bestandenen Verhaltenstests.

Diese Übergabe führt zunächst den vollständigen offenen Korrekturrest fort.
Die nächste zusammenhängende Gruppe **21.q.W/R/C** mit Baseline-, Varianten-
und Releaseintegration bleibt in der priorisierten Planfolge. Gemeinsame
Endintegration 21.u/v/w/x, Sprachkorpus 19.t, die finale Ressourcenmessung
nach RESOURCE-FINAL-809 und menschliche Abnahmen bleiben offen. Keine neue
Messung, keine Übertragung alter Buildnachweise und keine Budgetänderung.
