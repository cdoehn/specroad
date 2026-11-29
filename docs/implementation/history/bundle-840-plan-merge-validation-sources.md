# Bundle 840 — vollständige Bytebindung der Mergevalidierung

29. November 2026. Das native Result
`dd35e33e6794f8cea485197ffea9c395f388b5b2c8c3a4eec5d91a872dd2fc08`
bestätigt **21.m.W/R/C** aus [Bundle 839](bundle-839-plan-merge-sources.md).
Die drei Gates bestanden mit **26.735**, **26.758** und **26.783** Tests;
der bestätigte HEAD ist `0e94f72e96fd0981b5bf49eb5e9d4a30d19d81ad`.
Damit sind **930/999** Produktpositionen abgeschlossen. Anschließend scheiterte
**21.n.W** mit **vier Fehlern und 26.664 bestandenen Tests**, ohne neuen Commit.
Diese Ergebnisse belegen die damaligen Stände, nicht die folgende Reparatur.

Die vier Fehler betreffen Einzel-/Sammelauflösung, explizite Abwesenheit und
gemischte Spec-/Planpublikation. Die native Zielvalidierung band die vollständigen
Markdown-Originale bereits im Bericht; der anschließende Diagnoseabgleich erhielt
jedoch nur die JSON-Dokumente. Er wies deshalb die unvollständige Quellenmenge ab.
Beide Aufrufer — virtuelle Merge-Zielprüfung und erneute Publikationsprüfung —
verwenden jetzt die vorhandenen `validation_documents`: vollständige physische
JSON- und Markdownquellen aus demselben geprüften Zielmodell. Der strenge
Hashvergleich, native Modellprüfung und negative Befunde bleiben erhalten.
Keine Ausnahme wird in einen Erfolg oder eine Schreibfreigabe umgewandelt.

Alle bisherigen Tests bleiben bytegleich, insbesondere die vier Fehlerfälle.
Vier zusätzliche Fälle prüfen Ziel- und Publikationspfad: ein Originalträger
bindet beide Projektionen; ein gültiger Bericht über andere Markdownbytes mit
identischen Projektionen wird abgewiesen. Kleine vollständige native Projekte
verwenden die echten Parser und Validatoren. Die neuen Fälle starten keinen
Worker, kein CLI und keine Ressourcenmessung; ihre Ausführung gehört zu Apply.
Die bestehenden echten Writer-, Force-, Work-, Replay- und Sicherheitsfälle
bleiben vollständig in der Pflichtauswahl.

Fortgesetzt wird genau der offene Rest **21.n.W, 21.n.R, 21.n.C** mit den
ursprünglichen Rollen `implementation`, Nachrichten, Umfängen und Abnahmen.
`correction_of` bindet den alten Plan
`d680f58f2572ec25f680402d0e42b5c1fd596379226a685a29875d22ecd316ca`
und diese drei IDs. Der bestätigte Klärungscommit PLAN-MERGE-838 und 21.m.W/R/C
werden nicht wiederholt. Alle abhängigen Zustände enthalten dieselbe Reparatur;
R erhält die ursprünglichen Randfälle, C die ursprüngliche Strukturänderung
und identische W/R-Testbytes. Es gibt keine zusätzliche Klärung.

Jede Stage hat ein eigenes Apply-Gate vor dem Commit: fällige gefilterte
N=3-Gruppe plus vollständige ungefilterte Pflichtauswahl. Alle ursprünglich
gebundenen Pflicht-IDs bleiben erhalten. Die **31.087** bereits vergebenen
Testnummern bleiben unverändert; neue Identitäten werden je Stage angehängt.
Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Collection,
Syntax und native Paketvalidierung sind keine Verhaltensabnahme.

Die Zielzähler **931/932/933** gelten erst nach den jeweiligen erfolgreichen
Gates und Commits. Anschließend folgt der unveränderte vollständige Schritt
**21.o.W** (Plan-Spracherkennung); er wird durch diese Korrektur nicht als
implementiert markiert. Gesamtintegration 21.v/w/x, RESOURCE-FINAL-809 und
menschliche Endabnahmen bleiben offen. Keine Produktfreigabe, Messwerte oder
Budgeterneuerung werden behauptet.
