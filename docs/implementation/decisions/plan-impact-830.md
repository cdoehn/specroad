# PLAN-IMPACT-830 — vollständiger Impact und native Neubindung

27. November 2026; Autorität: delegiert gemäß SPECROAD-DECISION-1, Vertrag 4.

Geprüfte Grundlage: aktuelles Result mit SHA-256
`84970db90c4c676d53db4948330fa89173bc59f69eba79f30eeece16c09d6f95`,
Spezifikation 0.2.109 X.4/X.7/X.8/X.11.1, R-80, SR-REQ-0754/0755 und
vollständiger Schritt 21.j. Bundle 829 ist sauber erfolgreich abgeschlossen;
9.418 bestandene Tests einschließlich 1.952 Pflichtfälle bestätigen den
technischen Klärungsvertrag. Produktstand: 918/999; 21.j.W ist offen.
Die geprüfte Control-Releasekopie entspricht dem aktuellen Basiscommit.

Die normative Absicht ist entschieden, jedoch fehlen geschlossene
Rebind-Auswahl, gespeicherte native Zielbindung und ein endlicher eindeutiger
Pfadbeleg für indirekte Planbetroffenheit. Eine reine title/update-Umleitung
würde die explizite Neubindung und ihren Currentnesscheck nicht hinreichend
binden. Frei gelieferte Hashwerte würden unbelegte Bindungen zulassen.
Eine neue persistierte Impactdatenbank würde eine zweite Fachwelt schaffen.

Gewählt ist X.8.1: native IDs, Auswahl vorhandener Bindungen, Pflichtbegründung,
aus dem aktuellen Modell berechnete Zielwerte im bestehenden plan_edit,
erneuter Vergleich beim gespeicherten Apply. Der gemeinsame Originalgraph
einschließlich ausdrücklich gespeicherter Claimbindungen liefert alle erreichbaren
Planstellen und einen deterministischen kürzesten
Beleg je Paar; alle Quellen und Vorher-/Nachherseiten bleiben gebunden.
Alle Pfade enumerieren wäre bei Zyklen unendlich beziehungsweise unnötig
exponentiell; ein willkürlicher Tiefen-/Treffergrenzwert würde Treffer verlieren.
Die gewählte endliche Erreichbarkeit verliert keine betroffene Stelle.

Grenzen 2.4.1: ausschließlich bestätigter 21.j-Umfang; keine neue Requirement,
kein Scope-/Reihenfolgewechsel. Bestehende Formate und Originalbelege bleiben
lesbar; die additive Beobachtung und das neue Kommando erteilen keine
Schreib- oder Reviewbefugnis. Kein Datenverlust, keine externe Faktannahme,
keine Betreiber-/Sessiondaten. Eine spätere Änderung der Auswahlpolitik kann
versioniert erfolgen, ohne vorhandene Originalbelege zu löschen. Checkboxen,
Fachtext, ungewählte Bindungen, Tasks, Humanreviews und finale Ressourcenabnahme
bleiben erhalten. Kein erfolgreicher Produktcommit wird wiederholt.

Abnahmen: vollständige direkte/indirekte Treffer in zwei Plänen mit erledigten
Einträgen und mehreren Tasks; getrennte expected/actual/observed-Befunde;
Änderung ohne Revisionserhöhung, entfernte Kanten, unveränderte Tasks/Bytes,
Auswahl von Relations-/Claim-IDs, Konflikt bei geändertem Requirement, No-op,
Replay, negative Host-/Pfad-/Historiengates und unvollständige Inventur.
W implementiert den gesamten nutzbaren Scope, R vervollständigt Randfälle,
C konsolidiert ohne neue Regeln. Umsetzung und echte Verhaltensabnahme sind
zum Klärungsstand offen; keine menschliche Einzelzustimmung wird behauptet.

## Ergänzende notwendige Detailentscheidung für 21.k

Geprüft: X.8/X.10, SR-REQ-0756, vollständige W/R/C-Abnahmen 21.k sowie
bestehende ScopeSeeds, Applicability, InputSnapshotTask, ReadCommandWork,
private Spool- und ResultReference-Verträge. Auswahlfelder, graphische
Kontextgrenze und große CLI-Lieferung waren bisher nicht geschlossen.
Ein nur paginierter Queryaufruf würde Fachauswahl verlieren; ein neuer
persistenter Planungscache oder eine neue Work-Engine wäre unnötig. Ein
freier Pfadabruf würde die bestehende Sicherheitsgrenze erweitern.

Gewählt ist X.8.2: geschlossenes natives ID-Objekt, vorhandene Release-/Variant-
Semantik, vollständiger gemeinsamer Graph mit expliziten Ausschlussgrenzen,
getrennte semantische Auswahl und physische Planträger. Native Snapshotarbeit
bindet Originalbytes; Darstellung und externe Dateiausgabe folgen erst danach.
Die endliche Erreichbarkeit erhält alle Treffer auch bei Zyklen. 256 KiB ist
nur die versionierte Ausgabeschwelle, keine fachliche Größenbegrenzung.
Sicheres privates Spooling und ResultReference werden wiederverwendet.

Grenzen 2.4.1: bestätigter Schritt ohne neue Requirement, kein Weglassen oder
Umordnen; rein additive API/CLI ohne Bestandsmigration; keine neue Pfad-,
Schreib-, Review- oder Hostbefugnis; Daten/Originalbelege unverändert;
versionierte Ausgabe ohne unverfügbare externe Fakten. Eine spätere Version
kann Auswahl und Darstellung ändern, ohne alte Belege zu überschreiben.
Die notwendigen Detailfestlegungen stehen gemeinsam im einzigen Präfix vor
21.j und 21.k; Implementierung und Apply-Nachweise bleiben an diesem Punkt offen.

21.k-Abnahmen: identische Auswahl trotz Eingabereihenfolge/Duplikaten,
mehrere Requirements und Pläne, Release/Milestone und Configuration, expliziter
Zusatzkontext, Task-/Code-/Test-/Evidencebezüge, Ausschlussgrenzen und vollständiger
Markdownträger; limit=0 und leere Folgeseite ohne fachlichen Verlust; vollständige
große Resultdatei; Änderung nach Capture und nach Auswertung, neue/entfernte
Quelle, unzulässige Pfade, beschädigte Originale, Abbruch/Fortsetzung ohne
Projektwrite. W liefert den vollständigen Befehl, R ergänzt unabhängige
Grenzfalloracles und Robustheit, C konsolidiert bei bytegleichen W/R-Tests.
