# Bundle 825 — Importkorrektur, Checkboxfortschritt und Planabdeckung

Der native Checkpoint
`adcc85dd88ad3beedaac980a6f3a6d2ea8a44ab8c278b2cc84a66c249d5ba188`
bindet den tatsächlichen HEAD `acb72826be0765428921cce6a0ec0681de862817`
und den erhaltenen uncommitteten 21.g.C-Stand. Er ist eine Zustandsaufnahme,
kein erfolgreicher Verhaltenstest. Seine vollständigen Snapshotbytes stimmen
mit dem zuvor abgebrochenen Apply-Result
`8d03115147f7acaf346cfd422402be8a0edf4bcc1c755f30b791266fa12ae0f4`
überein. Der manuelle Neustart von diesem nativen Checkpoint wurde ausdrücklich
beauftragt: Der Abbruch hinterließ keinen abschließenden Fehler-Fortschrittsrecord;
die normale Fehlerfortsetzung wurde deshalb korrekt abgelehnt. Kein Footer,
Testnachweis oder erfolgreicher Bundleabschluss wird nachträglich ergänzt.

## Bestätigter Präfix und Reparatur

Aus Bundle 824 sind genau vier weitere Commits bestätigt:

- 21.f.R: `b3a8e3e5ad3f305f995887f2ca9937fbe74678d7`, 26.411 Tests.
- 21.f.C: `192e6ec18860f4e0f92cddd09511f8ede4e08182`, 26.430 Tests.
- 21.g.W: `cddc312bd71835e6860f97ca5fde096ff80d8bfc`, 26.399 Tests.
- 21.g.R: `acb72826be0765428921cce6a0ec0681de862817`, 26.453 Tests.

Damit sind 911/999 Planpositionen bestätigt. 21.g.C ist nicht committed;
Bundle 824 ist nicht vollständig abgeschlossen. Diese vier Commits werden
nicht wiederholt. Der fehlgeschlagene Test
`test_model_validation_right.ModelValidationRightTests.test_validating_does_not_read_files_or_import_adapters`
verbietet Imports während der reinen Validierung. Die C-Extraktion hatte einen
unbedingten lokalen Import in `prerequisite_graph` eingeführt. Die Reparatur
lädt dieselben reinen Hilfsfunktionen auf Modulebene; Algorithmus, Tests und
Fehlerverträge bleiben erhalten. Die gesamte frühere Pflichtauswahl und die
vollständige betroffene Testdatei bleiben verbindlich. Der abgebrochene C-Lauf
ist keine Abnahme, auch wenn einzelne Tests bereits bestanden waren.

## Sieben echte Zustände

Die bestehende Spezifikation 0.2.109, X.6/X.7 und der ungeteilte Plan bestimmen
den Umfang; eine neue normative Detailklärung ist nicht nötig.

- **21.g.C:** vollständigen offenen C-Zustand mit der Importkorrektur abschließen.
- **21.h.W:** feinste Pflichtpunkte einmal zählen, optionale Arbeit getrennt
  ausweisen, leere Gliederung ohne künstlichen Nenner behandeln. Gespeicherte
  Checkboxen, abgeleitete Erledigung, Prüfbedarf und Bereitschaft getrennt
  über reine API und `plan progress TARGET` ausgeben; kein Git-Log-Abgleich.
- **21.h.R:** optionale Vorfahren auch bei Teilbaumauswahl, sämtliche verschachtelten
  Widersprüche, tiefe Bäume, falsche Eigentümer und aktuelle Originalquellen prüfen.
- **21.h.C:** reine Zähl-/Bindungsfunktionen und native Quellenbeobachtung trennen;
  sämtliche W/R-Tests bleiben bytegleich.
- **21.i.W:** konkrete gespeicherte Requirement-Auswahl und Konfiguration binden;
  direkte Zuordnungen, Teilbeiträge, volle Einzelwege und gemeinsame Wege getrennt
  auswerten. `plan coverage TARGET` und die Mehrplan-API verwenden denselben Kern.
  Aktuelle Vollplanung und tatsächlich erledigte Beiträge bleiben getrennte
  Aussagen. 300+250 Zuordnungen mit 50 gemeinsamen ergeben 500/1000=50 Prozent.
- **21.i.R:** Alternativen, wiederholte Auswahl, Parent-/Task-/Mehrplanpfade,
  externe und ungültige Referenzen, leere Nenner und native Varianten vervollständigen.
  Ein erledigter aktueller Weg bleibt gültig, wenn eine andere Alternative offen ist.
- **21.i.C:** Auswahl, Wegauflösung und unterschiedliche Requirement-Mengen in
  reine Helfer aufteilen; sämtliche W/R-Tests bleiben bytegleich.

Scope-Mitgliedschaft allein zählt nicht als Zuordnung; mehrere Teilbeiträge
allein sind kein Vollständigkeitsweg. Prüfbedarf verändert keine Checkbox.
Ungültige oder externe Referenzen vergrößern keinen Nenner. Die APIs gewähren
keine Schreibberechtigung, menschliche Freigabe oder Verification-Evidence.

## Abnahme und Rest

Rotation 0,1,2,0,1,2,0 und Zielzähler 912 bis 918 gelten erst nach dem jeweiligen
Gate und Commit. Jede Stage wird einzeln ausgebracht, mit gefilterter fälliger
N=3-Gruppe plus ungefilterter Pflichtauswahl geprüft und erst danach committed.
Kein vorinstallierter Endstand. Der alte offene Rest 21.g.C steht zuerst;
21.h und 21.i folgen vollständig, ohne neue Klärung oder Scopeaufteilung.

Dev führt nur Syntax-/Bindungsprüfungen, reine Collection und native
Paketvalidierung aus. Keine Testkörper, Fixtures oder Test-Unterprozesse;
alle aktuellen Verhaltensabnahmen sind bis Apply offen. Ressourcenbelege am
endgültigen Build, 21.w/x-Gesamtintegration und menschliche M19/M20-Abnahmen
bleiben offen. Nach erfolgreichem 21.i.C folgt 21.j.W. Ein synthetischer
Reviewhash und ein Checkpoint ersetzen keine fachliche Reviewfreigabe.
