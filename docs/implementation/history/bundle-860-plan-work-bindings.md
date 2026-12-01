# Bundle 860 — verlustfreie Dateibindungen und vollständiger Plan-Work-Rest

1. Dezember 2026. Das native Result
`ac59e96dcc9d3446fc9374c63e9643c56efe636a0fb5542e0bba9355bb95731d`
belegt das fehlgeschlagene W-Gate von Bundle 859: 16 Fehlmeldungen in
13 verschiedenen Test-IDs, 27.251 bestandene Tests, 107 Warnungen. Kein
Commit wurde erzeugt. Bestätigt bleiben **951/999** und
`1b43678763b5ba36e1f6ee8da1731f35d5ae6ae7`. Der vollständige erhaltene
W-Arbeitsstand ist die neue Vorherbasis; die bestandenen Einzelfälle
sind keine Abnahme für den reparierten Build.

Die acht frühen Plan-Work-Fehlfälle gaben Modellcode 3 vor dem erwarteten
Checkpoint beziehungsweise der erwarteten Pfadprüfung zurück. Die
Codeanalyse zeigt: Die erste kanonische Serialisierung des Steuerdokuments
enthält native st_mtime_ns/st_ctime_ns als JSON-Zahlen. Die bestehende
strenge JCS-Zahlenprüfung lehnt deren Präzisionsverlust ab. Die Korrektur
speichert Geräte-/Inodeidentität und sämtliche Signaturbestandteile als
exakten Dezimaltext, prüft dessen geschlossene Struktur und vergleicht
weiter dieselben ursprünglichen Signaturen. Die globale JSON-Prüfung
bleibt unverändert; keine Rundung oder verkürzte Zeitauflösung. In R
belegt ein zusätzlicher echter Dateifall den Start mit nicht verlustfrei
als binary64 darstellbaren Nanosekunden und den Quellenkonflikt nach
Änderung um eine Nanosekunde bei bytegleichem Inhalt.

Der große native Merge-Fall scheiterte vorher an seinem nicht angelegten
Elternverzeichnis. Nur dieses Verzeichnis wird in der Fixture vorbereitet;
echte native Quellen, 26 Planprojektionen, unabhängige Änderungen und die
Gleichheit von fortgesetztem und ungeteiltem Merge bleiben verpflichtend.

Die übrigen sieben Fehlmeldungen stammen aus veralteten Erwartungen in
Capabilities, Ressourcenpolicy und Command-Description. Die vier bereits
in 21.u.W implementierten lesenden Planbefehle müssen ihre tatsächliche
Workfähigkeit ausweisen. Die positiven Einzelregistries werden ausdrücklich
geprüft, die negative Registry entfernt auch genau diese vier Adapter.
Beschreibung, Budgets, Code 8 und externe Workeffekte sind gebunden; alle
nicht unterstützten Schreib-/Actor-/Resumeoptionen bleiben Negativfälle.
Testnamen, bisherige Identitäten, Assertions außerhalb dieser notwendigen
Vertragserweiterung und alte Testnummern bleiben erhalten.

Die ZIP setzt exakt **21.u.W, 21.u.R, 21.u.C** mit unveränderten Rollen
implementation und Commitnachrichten fort. correction_of bindet diesen
vollständigen Präfix an den alten Planhash
`c702a7b724f3b82f7e19c49e77eca44e575361f74885fb743377720d1d257def`.
Alle Reparaturen gelten auch in den abhängigen R/C-Zuständen. C behält
seine eigenständige Strukturkonsolidierung und sämtliche R-Tests bytegleich.
Kein erfolgreicher Commit wird wiederholt, kein finaler Stand vorinstalliert.
Jede Stage behält ihr eigenes N=3-plus-Pflichtauswahl-Gate vor dem Commit.
Die Ziele 952–954 gelten erst nach ihren jeweiligen erfolgreichen Gates.

Der ganze ursprüngliche Scope bleibt erhalten: Parser, Kontext/Graph,
Coverage/Progress/Impact, Merge und Analyzer, vollständige Originale,
Partial-Parse, Quellenwechsel, Relokation und Ergebnisspooling. Alle alten
Pflicht-IDs, die 13 fehlgeschlagenen Test-IDs, vollständige geänderte
Testdateien und relevante Helferkonsumenten werden weiter ausgewählt.
Die 96 zugeordneten Altfallbindungen behalten ihre offenen Abnahmen.

21.v bleibt die nächste vollständige Gruppe. Ihr Einzelabgleich aller
742 alten IDs benötigt Originalresults der noch ungeprüften 21.u-Folge;
es wird kein Teil ihres Audits als abgeschlossene Umsetzung angehängt.
Keine normative Detaillücke, kein Klärungspräfix, keine Budgetänderung.
Historische Belege, Spezifikation und RESOURCE-FINAL-809 bleiben unverändert.
Dev prüft statisch, sammelt Tests ohne deren Ausführung und validiert die
ZIP nativ. Verhaltenstests und drei Commitgates erfolgen ausschließlich
in Apply; finale Messungen und menschliche Abnahmen bleiben offen.
