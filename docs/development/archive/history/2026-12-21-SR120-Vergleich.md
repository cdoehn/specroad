# SR120 · Freigabeprüfung mit gespeicherten und externen Belegen

Am 21. Dezember 2026 bestätigte der [Größenvergleich](../../implementation/Release_1.2.0.md#abnahme)
die strikte Auswertung von `release readiness` am Stand
`bcb57aa58f73f1ea3b5c85ea4df74f87f14df8fb` (03.C). Nach Angleichung
der beiden Angaben zum Projektpfad in `project` und `summary.preflight`
war der vollständige JSON-Bericht bytegleich mit dem von 1.1.1
(`c0218bc08cdce96f3c71fafd84084322c5f8b0ac`) und dem archivierten
Original. Mit `--explain` kam die Erklärung hinzu. Alle bisherigen
Ergebnisfelder und Diagnosen blieben gleich.

## Welche Entscheidungen bleiben offen?

Der Vergleich verwendete die Originalprotokolle von 148 Paketabnahmen.
Sie belegen 652 Zuordnungen zu Anforderungen und Fachbereichen. Ein Lauf
kann mehrere Zuordnungen erfüllen. Beide Verfahren prüften alle 652
Zuordnungen erfolgreich. Beide meldeten `ready=false` und Exitcode 3.

| Prüfgegenstand | Gespeicherte Belege | Externe Belege |
|---|---:|---:|
| Artefakte im Umfang | 724 | 576 |
| Offene Artefaktfreigaben | 576 | 576 |
| Beziehungen ohne aktuelles Review | 3.414 | 3.266 |
| Offene Risikoentscheidungen | 3 | 3 |
| Fehlende technische Prüfungen | 0 | 0 |

Für den externen Lauf enthielt die Kopie dieselbe gespeicherte
Releaseauswahl. Die 148 Testrevisionen blieben auf dem ursprünglichen
Stand. Der Aufrufer reichte die Belege separat ein. So entfielen die
148 temporären Evidence-Artefakte und ihre neu erzeugten
`produces`-Beziehungen. Jede dieser Beziehungen ließ sich über
Test, Lauf und Protokollhash den maschinell verifizierten Zuordnungen
zuordnen. Bei den übrigen 3.266 Beziehungen stimmten ID, Quelle, Typ
und Ziel einzeln überein. Für jede steht ein menschliches Review aus.

Die 576 offenen Artefaktfreigaben umfassen 368 direkt zugeordnete und
208 weitere Artefakte. Davon verlangen 213 die Rolle `human_reviewer`
und 363 die Rolle `approver`. Die drei offenen Risiken zählen bereits
zu den Artefakten. Über das Restrisiko muss jeweils ein authentifizierter
Mensch gesondert entscheiden. Die Zahlen beschreiben unterschiedliche
Pflichten, die sich auf dasselbe Artefakt beziehen können.

## Aufwand der vier Aufrufe

Jeder Aufruf lief einmal in einem eigenen Prozess auf demselben Linux-Rechner
mit CPython 3.14.4. Getrennte Projektkopien, identische Produktdateien,
Konfiguration, Laufauswahl und Bewertungszeit ermöglichten den Vergleich.
Die Zeiten enthalten die JSON-Ausgabe. Der Spitzenwert bezeichnet den
maximalen residenten Speicher des jeweiligen Prozesses.

| Aufruf | Dauer in Sekunden | Spitzenwert in KiB | JSON-Bytes |
|---|---:|---:|---:|
| 1.1.1, Standard | 1.528,92 | 1.869.272 | 146.486.826 |
| 03.C, Standard | 1.461,26 | 1.869.784 | 146.486.826 |
| 03.C, `--explain` | 1.449,80 | 1.869.760 | 148.849.722 |
| 03.C, `--explain --external-runs FILE` | 1.600,42 | 2.402.852 | 281.208.913 |

Das separate Vorbereiten der externen Belege dauerte 649,15 Sekunden
bei einem Spitzenwert von 783.408 KiB. Der externe Weg sparte hier
menschliche Reviews für reine Laufdaten. Er benötigte mehr Rechenzeit
und Speicher und erzeugte einen größeren Bericht. Einzelmessungen
erlauben keine allgemeine Laufzeitprognose.

Ein isolierter Host simulierte die technische Autorisierung für die
archivierten Originale und den historischen Bewertungszeitpunkt.
Der Vergleich erteilte keine Freigabe. Die Prüfungen der Versionspakete
auf `dev` und `main` folgen separat.
