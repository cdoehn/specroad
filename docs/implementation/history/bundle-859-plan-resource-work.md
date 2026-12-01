# Bundle 859 — vollständige Planarbeit im nativen Work-Journal

1. Dezember 2026. Das native Result
`6cb04b2eededfa5ea07b826921a1da65aae270a87d27bb215a14b21e1cf5ef93`
bestätigt Bundle 858 vollständig und sauber. 21.t.R wurde als
`8111962bae4c28e9ce875c5b45edf95996f02b68` mit 27.235 bestandenen Tests
committed; 21.t.C als `1b43678763b5ba36e1f6ee8da1731f35d5ae6ae7`
mit 27.262 bestandenen Tests. Bestätigt sind **951/999** Produktpositionen.
Es gibt keinen offenen Korrekturrest. Diese Originalbelege gelten nur für
jene Builds, nicht für die neue Planarbeit.

Die vollständige nächste Gruppe 21.u bleibt ungeteilt:

- W verbindet plan.context/progress/coverage/impact mit dem vorhandenen
  nativen Work-Journal. Vollständiges Eingangsverzeichnis, guarded 64-KiB-
  Originalblöcke, separate Quellenprüfung, Versiegelung, Lexikfenster,
  vollständige Trägerprojektion und globale Auswertung bleiben getrennte
  Pflichtphasen. Der Kontext behält seine tatsächliche Graphfrontier samt
  Kantenposition; Paging beschränkt nur die Anzeige. Planparser und
  Projektionen bleiben dieselben nativen Kerne für Merge und Analyzer.
  Große unabhängige native Fixtures prüfen alle vier Befehle, vollständige
  Kontextknoten, Merge/Analyzer, unveränderte Originale und kleinsten Fortschritt.
- R behält zusätzlich die genaue Byteposition und einen offenen Metadaten-
  Zaun über Lexikfenster. Geschlossene Datensätze werden nur einmal gespeichert;
  nur der offene Datensatz wird weitergeführt. Fehlende Quellen und ungültig
  gewordene Konfiguration vor der Versiegelung sind Konflikte. Unversiegelte
  Workdaten sind kein selbstenthaltenes Exportpaket. Echte Export-/Restore-
  Aufrufe, verlorene Ursprungspfade, spätere Quellenänderung, tiefe Listen,
  späte Syntaxfehler und große extern gelieferte Ergebnisse erhalten eigene
  Verhaltenstests. Kein Teilparser darf eine gültige leere Projektion liefern.
- C trennt passive Datenvertragsprüfung, eigene Originalbytes und exakte
  Journalsukzessoren vom ausführenden Adapter. Alle W/R-Testdateien bleiben
  bytegleich zu R, die fachlichen Ergebnisse und Fehlerverträge unverändert.

Die [Kernel- und Fortschrittsbeschreibung](../../development/Plan_Resource_Work.md)
benennt auch die verbleibenden unteilbaren nativen Abschlusskerne. Es wird
weder konstante Gesamtspeichernutzung noch eine schon gemessene Ressourcen-
freigabe behauptet. Der Workdatenvertrag bleibt der vorhandene native
work-manifest-segments-v1; gespeicherte Messwerte werden nicht erfunden.
Die bestehende normative Grundlage X.10/X.13 und O/P deckt diese Integration;
für dieses Bundle ist keine neue Detailentscheidung erforderlich. Es enthält
keinen Klärungspräfix und ändert weder Spezifikation noch Entscheidungsvertrag.

Die 96 dieser Gruppe zugewiesenen alten IDs bleiben einzeln im technischen
Zuordnungsbericht verification/plan_resource_work_coverage.json sichtbar.
Bestehende Testbindungen und offene menschliche, Runtime- und Ressourcen-
nachweise werden erhalten; zusätzliche Planfälle belegen nur ihren konkreten
Erweiterungsumfang. Keine pauschale Hochstufung auf implemented.

Jede Stage hat ein eigenes Apply-Gate aus fälliger gefilterter N=3-Gruppe und
vollständiger ungefilterter Pflichtauswahl. Alle geänderten Testdateien,
betroffenen Helferkonsumenten, Plan-/Work-/Merge-/Analyzer-Regressionen und
bestehenden Tests der zugeordneten alten IDs bleiben Pflicht. Die Zielzähler
**952, 953, 954** gelten erst nach ihrem jeweiligen erfolgreichen Commit.
Erfolgreiche Vorgängercommits werden nicht wiederholt.

Die anschließende vollständige Gruppe 21.v benötigt den Einzelabgleich aller
742 alten IDs mit tatsächlichem Code und Originalresults, einschließlich des
noch ausstehenden Apply-Results dieser Integration. Sie bleibt als nächste
Gruppe offen; es wird kein unvollständiger Dokumentteil als Umsetzung vorgezogen.
21.w/x, finale menschliche Abnahmen und RESOURCE-FINAL-809 bleiben verbindlich.

Dev führt nur statische Prüfung, reine Collection und native Paketvalidierung
aus. Keine Testkörper, Fixtures, Test-Unterprozesse, Messung, Dienste oder
Git-Commits werden in Dev gestartet. Eine vorbereitete ZIP ist kein bestandener
Verhaltenstest und keine Produkt- oder Releasefreigabe.
