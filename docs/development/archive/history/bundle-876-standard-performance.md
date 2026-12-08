# Bundle 876 — Standardperformance-Instrumentierung

Das saubere native Result vom 2. Dezember 2026 mit SHA-256
`e292331cf80b8b11637ee5d0ccca726cb5f1e3755ce47d833d4439646cf0fb3f`
bestätigt sämtliche sechs Stages 21.y.W/R/C und 21.z.W/R/C aus Bundle 875.
Der letzte Commit ist `2a4de2f2c9edcaebc37f0518a6806eba846fd857`;
969/999 Produktpositionen sind bestätigt. Es gibt keinen Korrekturrest.

Die vollständige Gruppe 20.i wird in drei echten Zuständen vorbereitet:

- W erweitert die Messplätze aus 21.y um getrennte Standardabfragen
  (validate, show, vollständige Query, Trace Tiefe 3, direktes Impact),
  natives Planparsing, Mehrplan-Progress/Coverage/Impact und echte Planwrites.
  Jeder Fall besitzt normale und Force-Ausführung sowie vollständige
  CPU-/Wall-/RSS-/Ausgabegrößen. Schreibfälle erhalten vor dem kalten
  Prozessstart eine eigene bytegleiche synthetische Projektkopie.
- R prüft Originalinventare, Plan-/Build-/Fixture-/Methoden-/Runtimebindung,
  vollständige Ergebnisse, echte Write-Ziele, GNU-time-Rohwerte und
  beobachtete Messfenster erneut. Fehlende, doppelte, unendliche oder
  manipulierte Messungen sind keine Abnahme. Median und Einzellaufgrenzen
  sind getrennt; RSS berücksichtigt jeden Versuch einschließlich Warm-up.
- C extrahiert ausschließlich die unveränderten Fallkonstruktion und
  Ergebnisauswertung. Alle W/R-Tests, Signaturen und Funktionen bleiben.

Die numerischen Grenzen sind die bestehenden §14/SR-REQ-0210–0213-Ziele.
Plan-/Force-Zusatzfälle werden separat beobachtet; ihnen werden keine neuen
Zielwerte erfunden. Es gibt keinen Test- oder Produkt-Hardtimeout und keinen
Retry, der einen fehlerhaften Versuch durch einen günstigeren ersetzt.

Die technischen Tests verwenden drei oder vier native Artefakte, höchstens
zwei kurze Pläne und einen unveränderlichen Build pro Worker/Modul. Der
Collector wird mit einem kleinen echten Query-Prozess geprüft; parallele
Hostlast darf sein Messfenster ausdrücklich ungültig machen. Solche
Instrumentierungsbelege sind keine isolierten Referenzbenchmarks.
Die großen Referenzfixtures bleiben unverändert 1000/5000/10 MiB bzw.
10000/50000/100 MiB; viele Pläne, tiefe Hierarchien und Überlappungen bleiben.
Vorhandene Tests/IDs, Pflichtregressionen und originale Messdaten bleiben.

RESOURCE-FINAL-809 verschiebt weiterhin sämtliche neuen realen finalen
Ressourcenmessungen/Zielwertabnahmen bis 20.n am endgültigen Build. Die sechs
aktiven Standardperformance-Requirements bleiben deshalb partial und besitzen
weiter ihre maschinenlesbare offene finale Messpflicht. Kein vorbereiteter
Adapter, grüner Teiltest, Force-Ergebnis oder alter Buildbeleg akzeptiert die
Requirements oder erteilt eine menschliche beziehungsweise Releasefreigabe.
Die öffentliche CLI nutzt weiterhin ihren nativen cache-off-Standard; es wird
kein vorhandener --cache-Schalter oder bestandener Cache-Matrixlauf behauptet.

Dev führt nur statische/Syntaxprüfung, reine Collection und native
Paketvalidierung aus. Jede Stage erhält ihre eigene begründete Pflichtauswahl
zusammen mit der fälligen N=3-Gruppe vor dem Commit im Apply. Die vorbereiteten
Zielstände 970–972/999 gelten erst nach ihren eigenen erfolgreichen Gates und
Commits. Danach folgt 20.j.W, anschließend 20.m und der bestehende menschliche
Abschlussblock; keine dieser Abnahmen wird vorweggenommen.
