# Bundle 867 — Einzelbilanz der alten Abnahmen, 21.v.W

1. Dezember 2026. Das native Result
`c197ea1c5d1c5ab5d99bbf9407487c06a06061b6ef6329068172639588e24614`
bestätigt Bundle 866 vollständig und sauber. 21.u.R wurde mit 27.293 Tests
und Commit `a414d66bdf2c8b32d9236b877db9d3e05159afde` abgeschlossen;
21.u.C mit 27.294 Tests und Commit `451af0484702cda910400632f58b43ce793b7047`.
Die Läufe dauerten 4.174,08 und 4.728,32 Sekunden. Es sind getrennte
N=3-plus-Pflichtgates verschiedener Builds, kein gemeinsamer Vollsuitenbeleg.
Bestätigt sind 954/999 Produktpositionen. Die zehn Testoptimierungen und
ihre unverkleinerten großen Referenzfälle bleiben erhalten.

Alle 742 Zeilen der alten Übergabematrix wurden einzeln gegen das darin
gebundene ursprüngliche Result
`0eeb7eb12c5dae70a26bcdb3b4f909519b909edbff66cd5a7132d957ed76bfa0`
geprüft: Originalmanifestbytes, Status, Zahl offener Punkte und Fachgruppe.
Die ursprünglichen Hashes stimmen für jede ID. `legacy_acceptance` im
jeweiligen Manifest erhält diese Herkunft und zusätzlich den exakten
Manifest-/Beobachtungsbezug zum bestätigten 21.u.C. Historische und neue
Belege werden nicht vermischt. Originalmanifeste und frühere Berichte werden
nicht umgeschrieben. Bestehende Test-IDs und offene Abnahmen bleiben erhalten.

Von 57 bislang testlosen Altfällen erhalten 36 reale ausführbare Zuordnungen
zu ihren bereits implementierten Fachgruppen. Die Katalog-Oracles benennen
den belegbaren Umfang; Bibliotheksverhalten belegt keine fehlende CLI-Funktion.
14 Fälle bleiben ausschließlich menschliche Darstellungs-/Dokumentabnahmen,
sieben ausschließlich echte finale Referenzmessungen. Die zusätzlichen
finalen Mess-/Reviewpflichten der Fälle 496 und 720 bleiben ebenfalls offen.
Damit besitzen 721 Altfälle eine aktuelle ausführbare Verhaltenszuordnung.
Keine pauschale Hochstufung auf implemented oder Releasefreigabe erfolgt.

Der vollständige W-Ausschnitt verbindet die fehlenden nativen Lesewege
`render --document`, View-JSON/CSV und `validate --format sarif` mit ihren
bestehenden Prüfkernen. Partielle Views behalten ihre originale Mitgliedsgrenze;
der öffentliche Vollexport akzeptiert weiterhin ausschließlich TargetModel.
Kleine native Projekte prüfen Werte, Originalbytes, Formatadmission,
Mehrdeutigkeiten und HTML-Injektions-/Ressourcengrenzen. Sie testen keine
Darstellung, Konsolenformulierung oder menschliche Freigabe.

Nach jedem normalen Apply-Gate kann `verify_apply_commit.py` eine separate
`acceptance.json` erzeugen. Sie bindet jede aktuelle Katalog-ID an die tatsächlich
ausgeführten Tests dieses Builds, Originalreport-Hashes, Oracle und offene
Abnahmen. Vollständig beobachteter Teilumfang, teilweise/unbeobachtete Fälle
und testlose Abschlüsse bleiben verschieden. Ein erfolgreiches gemapptes
Testset schließt keine weiter offene Implementierung. Der bestehende volle
Abnahmevertrag und der geschlossene Commit-Gate-Beleg werden nicht ersetzt.
Der Apply-Log nennt Hash und relativen Pfad des erhaltenen Einzelberichts.

Dieses Bundle enthält genau den vollständigen nächsten Schritt 21.v.W.
Der neue Bericht und alle 742 Einzelbindungen benötigen zunächst sein eigenes
Originalgate. 21.v.R übernimmt danach die belegten Laufzustände, präzisiert
prepared/stale-Reste und behebt die konkret erfassten echten Produktlücken:
fehlende CLI-Gruppen laut SR-TC-0179, lint/SARIF und die übrigen benannten
Randfälle. Diese Arbeit ist nicht als erledigt markiert oder aus 21.v entfernt.
21.v.C, die gemeinsame Matrix 21.w, echte Distributionsparität 21.x und die
finalen menschlichen/Ressourcenabnahmen bleiben in ihrer priorisierten Folge.
Die Gruppe wird nicht aufgeteilt; kein Klärungspräfix ist erforderlich.

Die ungefilterte Pflichtauswahl enthält alle gemappten Altfälle sowie sämtliche
neuen/geänderten Testdateien und betroffenen Helferregressionen. Die native
Vereinigung mit N=3 führt jede Identität einmal aus. Das neue Gate-Testprojekt
enthält vier Tests; eine echte Auswahl von drei Fällen prüft beobachtete,
unbeobachtete, partielle und menschliche Zustände sowie manipulierte Belege.
Dev hat keine Testkörper, Fixtures oder Test-Unterprozesse ausgeführt.
Collection, Syntax und native Paketprüfung sind keine Verhaltensabnahme.
Zielzähler 955/999 und nächste Position 21.v.R gelten erst nach erfolgreichem
eigenem Gate und Commit. RESOURCE-FINAL-809 bleibt pending.
