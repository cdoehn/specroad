# Bundle 826 — Planabfragen, Projektidentität und Bootstrap

Das nativ geprüfte Fehler-Result
`18d022b9bb08556ce00eee963c3678ba50b06dd3e403a9300e82eaffe98059ac`
belegt den erfolgreichen Abschluss von **21.g.C** in Bundle 825:
Commit `e4d70ae65e5c5cc567835fa508d9d2b733332bcc`, 26.495 bestandene Tests,
Rotationsgruppe 0. Dieser Commit bleibt erhalten. Damit sind **912/999**
Planpositionen bestätigt; Bundle 825 ist als Ganzes nicht abgeschlossen.

Das anschließende 21.h.W-Gate endete mit sechs Fehlern und 26.404 bestandenen
Tests. Der abschließende native Fortschrittsrecord weist genau
**21.h.W/R/C und 21.i.W/R/C** als offen aus. Die reguläre Korrekturbindung
verweist auf den ursprünglichen Plan
`51ca33559b0b565805a6b78b5952e8f8eebd5b4446997c0d283639da6cc2d2a7`.
Die im Result erhaltenen uncommitteten W-Dateien sind die vollständigen
Vorherbytes der ersten Korrekturstufe. Es gibt keinen neuen Checkpoint,
keine Wiederholung des erfolgreichen Präfixes und keinen neuen Klärungscommit.

## Drei Ursachen und ihre Korrektur

1. Das veröffentlichte Beispiel für `plan.progress` verlor die Projekt-ID
   im gemeinsamen CommandResult. Die Abfrage und ihre Projektmetadaten
   verwenden nun dieselbe native ProjectSource samt bestehender abschließender
   Quellenprüfung. Die öffentliche Lese-API behält ihre Signatur und ihr
   Ergebnisformat. Die unabhängige Beispielabnahme bleibt unverändert;
   die bestehenden Raw-/Request-Fälle prüfen zusätzlich ID, Root und Parität.
2. Die zwei unabhängigen vollständigen Befehlsinventare in Registry- und
   Request-Tests enthielten das neue `plan.progress` noch nicht. Ihre exakten
   Sollmengen werden um diesen Befehl ergänzt; ab 21.i.W zusätzlich um
   `plan.coverage`. Negative Tests für nicht verfügbare Befehle und die
   vollständige Gleichheitsprüfung bleiben bestehen.
3. Eager Imports des neuen Adapters luden beim Registrieren Modell-/Security-
   Dienste auch für Hilfe und Version. Die fachlichen Imports erfolgen nun
   erst im Abfragehandler. Die drei bestehenden Bootstrap-/Identitätsprüfungen
   behalten ihre Import-, Datei- und Effektverbote unverändert.

Alle Ursachen werden in jedem abhängigen Zielzustand korrigiert. Reine
Zählalgorithmen, Requirement-Kontexte, aktuelle Quellenprüfungen, Fehlgrenzen,
keine Git-Auswertung und keine Schreibeffekte bleiben erhalten. Die
Spezifikation 0.2.109 und der vollständige Scope aus
[Bundle 825](bundle-825-plan-observations.md) bleiben maßgeblich.

## Vollständiger Rest und Abnahme

Die sechs echten Stages behalten ihre ursprünglichen IDs, Commitnachrichten,
Rollen `implementation`, W/R/C-Unterschiede und sämtliche vorherigen
Pflicht-Testdateien und -IDs. In jedem Gate sind außerdem die vollständigen
fünf betroffenen Testdateien für Beschreibung, Registry, Requests, Bootstrap
und Identität enthalten. C behält alle Tests seines R-Standes bytegleich.

Die Zielzähler **913 bis 918** gelten erst nach dem jeweils eigenen
erfolgreichen Apply-Gate und Commit; Rotation **1,2,0,1,2,0**. Ein Fehler
schaltet die Rotation nicht weiter. Vor jedem Commit laufen die gefilterte
fällige N=3-Gruppe und die ungefilterte Pflichtauswahl als eine Vereinigung.
Der nächste Zustand wird erst nach dem Commit ausgebracht.

Dev führt ausschließlich statische Prüfung, reine Collection und native
Paketvalidierung durch. Kein Verhaltenstest wurde in Dev ausgeführt. Der
reparierte Stand ist bis zu seinen Apply-Gates nicht abgenommen.
Die finalen Ressourcenmessungen, 21.w/x-Gesamtintegration und menschlichen
M19/M20-Abnahmen bleiben offen. Nach erfolgreichem 21.i.C folgt **21.j.W**.
