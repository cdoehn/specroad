# Bundle 871 — vollständiger Korrekturrest 21.v.R/C nach 870

2. Dezember 2026. Maßgeblich ist das native Fehler-Result
`f46c343849402fa9a94d005ad6f2a2430c1c42b5986b83c49b5f1146bb73887d`.
Bundle 870 hat keinen Commit erzeugt: 21.v.R scheiterte mit elf gemeldeten
Fehlern bei 28.223 bestandenen Tests; die Tests meldeten 4.874,01 Sekunden.
21.v.C wurde nicht installiert. Bestätigt bleiben 955/999 Produktpositionen
bis 21.v.W. Der erfolgreiche Klärungspräfix LEGACY-CLI-868 mit
`e2ae1e989bcb7773ca542466ed7e327da6a744b2` bleibt unverändert erhalten.

Die Korrektur führt die vollständigen offenen IDs 21.v.R und 21.v.C mit ihren
ursprünglichen Rollen `implementation` und Commitnachrichten fort. Sie bindet
den ursprünglichen öffentlichen Plan
`287691c506541b93515bff1b7e65adbe9e9a0e436aa6db57c9c3739f3e7b980f`
und sämtliche aktuellen Vorherbytes einschließlich aller 838 erhaltenen
Änderungspfade. Bereits erfolgreiche Commits werden nicht wiederholt.
Spezifikation, X.14 und aktive Katalogbindungen bleiben unverändert:
Es besteht keine neue normative Lücke und kein zusätzlicher Klärungscommit.

Zwei falsche Testerwartungen werden an die bestehenden Verträge angeglichen:

- Alle zehn echten CPython-3.10–3.14-/Modul-/Zipapp-Rundläufe erwarteten noch
  fehlende Dokument-/Konfigurationsgates. Seit deren nativer Anbindung in 870
  liefert das gültige Transportprojekt vollständig geprüft Code 0. Die Matrix
  prüft jetzt die vollständige ID-Menge, erfolgreiche Fachgates, leere Diagnosen,
  fehlende Schreib-/Freigabeautorität und unveränderte Projektbytes.
- Der negative Verfügbarkeitsfall bleibt in jeder Matrixzeile erhalten. Ein
  zusätzliches minimales natives Projekt mit genau einer hashgebundenen Quelle
  und kleinem vollständigem Sprachregister benötigt einen tatsächlich fehlenden
  Originalquellenprovider. Erwartet werden Code 5, unvollständiges Ergebnis,
  die genaue Providerdiagnose mit Quellenidentität, keine Mutation und keine
  erfundene Fachvalidierung oder Freigabe. Kein Netzwerkzugriff oder simuliertes
  Erfolgsgate ersetzt die fehlenden Originalbytes.
- Der Dokumentrollentest erwartet für eine technisch vollständig ausgeführte
  Fachprüfung mit Befund Code 1 gemäß 11.5/11.8. Zusätzlich verlangt er genau
  den fehlgeschlagenen Dokumentgate, beide geprüften Dokumentidentitäten,
  `document_primary_multiple` am Pointer `/document_role`, vollständige Checks,
  fehlende Freigabeautorität und unveränderte Dateien. Ein beliebiger Fehler,
  Schemafehler, fehlender Provider oder technischer Abbruch genügt nicht.

Alle vorhandenen Test-IDs und Parametervarianten bleiben erhalten. Die positive
Goal-Prüfung, Query/Rendering, das echte Offline-Export-/Importverfahren und der
getrennte native Host-Review mit tatsächlichen Interpreter-/Artefaktbindungen
bleiben vollständig. Zusätzliche Daten sind auf die eine notwendige Quelle
beschränkt; keine Skips, künstlichen Zeitgrenzen oder verkürzten Oracles.
Die Reparaturen aus 870 werden vollständig übernommen, ohne neue Core-Regeln.

C übernimmt dieselben Testbytes und behält seine eigenständige strukturelle
Extraktion der eingehenden Ressourcen. Der vollständige alte Pflichtumfang,
alle geänderten Testdateien und ihre notwendigen Verbraucher sind vor jedem
Commit ungefiltert verpflichtend, zusätzlich zur jeweils fälligen N=3-Gruppe.
Dev prüft ausschließlich statisch, Syntax, native Collection und Paketvertrag;
Testkörper, Fixtures und Test-Unterprozesse wurden nicht ausgeführt.

Diese ZIP schließt zunächst den belegten offenen Abnahmerest. Die vollständige
Gruppe 21.w bleibt als nächste Priorität erhalten. Ziel 956 nach R und 957
nach C gilt ausschließlich nach dem jeweiligen erfolgreichen Apply-Commit;
vorbereitete Zielmarkierungen sind keine Erfolgsnachweise. Alle 742 alten
Einzelbilanzen, menschlichen Originalreviews und RESOURCE-FINAL-809 bleiben
verbindlich und offen, soweit nicht durch eigene Originalbelege abgeschlossen.
