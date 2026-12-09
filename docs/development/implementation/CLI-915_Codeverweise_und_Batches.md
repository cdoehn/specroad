# Implementierungsplan für CLI-Codeverweise und Batch-Änderungen

```yaml
plan: CLI-915
voraussetzung: abgeschlossener Basisplan mit 999 Positionen
reihenfolge: [CLI-915.W, CLI-915.R, CLI-915.C]
bestaetigte_positionen_bei_uebergabe: 0
naechste_position_bei_uebergabe: CLI-915.W
```

Dieser Folgeplan erweitert den [archivierten Basisplan](../archive/implementation/SpecRoad_Implementierungsplan.md). Maßgeblich sind [H.4 und X.14.1 der Produktspezifikation](../../specification/SpecRoad_Spezifikation.md) und die [Testregeln](../Testing.md). Abnahmen erfolgen pro Zustand im Apply-Gate.

| Position | Lieferumfang | Abnahme |
|---|---|---|
| CLI-915.W | Registrierte CLI für Erfassung, Beobachtung, kontrollierte Aktualisierung und kompakten Batch. Gemeinsamer Change Plan, Proposal-Umleitung, Hilfe und Referenz. | Ein kleiner Quelltext wird mit Anforderung und Test verknüpft. Eine eindeutige Verschiebung erhält alle Identitäten. Zwei im Batch erzeugte Artefakte werden verbunden. Änderung und Ersatz einer Kante laufen atomar über den nativen Writer. |
| CLI-915.R | Bindung der Quellbeobachtungen vor Publikation, Konflikte, Indexdiagnosen und kontrollierte Neuauswahl absichern. | Mehrdeutige oder fehlende Selektion, falscher Digest oder Revision, ungültige Aliase und spätere Batchfehler hinterlassen keine Teiländerungen. Ein AI-Draft ist isoliert und wiederholbar; der kompakte Bericht liefert seine vergebenen IDs. |
| CLI-915.C | CLI-Projektion, Auswahl- und Schreiblogik nach Zuständigkeit ordnen. | Gleiche Felder und Zustände, gleiche Fehler und Gates; die Regressionen aus W und R bleiben verpflichtend. |
