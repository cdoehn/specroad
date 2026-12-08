# Bundle 827 — Speicherfehler und geordneter Worker-Startabbruch

Das native Fehler-Result
`49e1a109336221f7b2edbe4bc38ede404539de0f20ffa4f14f3ed0478e1839f0`
gehört zu Bundle 826
`19db092e40f6478d94d0ffdecd33e16ca6f5b6d20b0bf3f2bc24b1686f1ebbba`.
Der vollständige Fehler-Fortschrittsrecord bindet den bisherigen Plan
`52253fa78d3b1a43525eb4540bb812d42c192e91f66aa66e825e9546bd3535d8`.
Keine Stage von 826 wurde committed. Der erfolgreiche 21.g.C-Commit
`e4d70ae65e5c5cc567835fa508d9d2b733332bcc` bleibt unverändert erhalten;
**912/999** Planpositionen sind bestätigt. Der tatsächlich erhaltene dirty
21.h.W-Stand ist die vollständige Vorherbasis, kein neuer Checkpoint.

## Befund und Korrektur

Das Gate meldete 26.098 bestandene Tests, 24 fehlgeschlagene Tests und
287 Fehler; ein weiterer ausgewählter Test blieb ungestartet. Alle 311
nicht erfolgreichen Testversuche stammen von vier Workern desselben Hosts.
Der Originaltrace belegt einen vollen Datenträger (`ENOSPC`) beim Anlegen
des privaten Supervisorsockets. Die anschließende fehlgeschlagene
execnet-Startkennung löste einen unbehandelten `AssertionError` aus und
unterbrach die Ausgabe der einzelnen Testfehler. Deshalb sind nicht alle
311 Einzelfehler kausal bewiesen; kein Fehler wird als bestanden umgedeutet.

Der Reparaturauftrag umfasst die gezielte betriebliche Bereinigung nachweislich
abgeschlossener Test-Scratchverzeichnisse unter freien nativen Hostslots.
Original-Results, Quellen, Gatebelege, Messhistorie und der aktuelle Fehlerstand
bleiben erhalten. Die konkreten Hostpfade und Betriebsprotokolle bleiben lokal.

Im Runner werden ausschließlich `AssertionError` und `EOFError` am nativen
Ersatzworker-Start in den vorhandenen geordneten Fehlerweg überführt. Der
Originalfehler bleibt als Ursache erhalten. Der Gate-Abbruch erhält die
bisherigen Berichte, Grants, Auswahl und nicht gestartete Arbeit; er wiederholt
keinen Test und startet nach dem Fehler keinen weiteren Ersatzworker.
Andere Programmierfehler werden nicht pauschal abgefangen. Elf neue
Verhaltenstests decken Tick-/Permission-Wege, Handshake-/EOF-/Speicher- und
Vertragsfehler, Ursachenerhaltung und den erfolgreichen Start ab.

Die Produktkorrekturen aus [Bundle 826](bundle-826-plan-observation-correction.md)
bleiben vollständig erhalten. Produktcode, bestehende Tests und normative
Spezifikation 0.2.109 werden durch diese Runnerkorrektur nicht verändert.
Eine neue fachliche Klärung ist nicht erforderlich.

## Vollständiger Rest und Abnahme

21.h.W/R/C und 21.i.W/R/C behalten IDs, Rollen `implementation`, Reihenfolge,
Commitnachrichten, fachlichen Umfang und alle bisherigen Pflichtauswahlen.
Die vollständigen 311 fehlgeschlagenen Testidentitäten, der ungestartete Fall,
die neuen Regressionen und betroffene Runnerverbraucher sind verpflichtend.
Die bereits im Fehlerstand vergebenen Testnummern bleiben unverändert;
neue Identitäten werden nur angehängt. C behält die Tests seines R-Stands
bytegleich. Der vollständige Zustand jeder Stage wird erst nach dem
vorherigen erfolgreichen Gate und Commit installiert.

Zielzähler **913 bis 918** und Rotation **1,2,0,1,2,0** sind erst nach den
jeweiligen Apply-Gates bestätigt. Gefilterte fällige N=3-Gruppe und
ungefilterte Pflichtauswahl laufen je Stage als eine Vereinigung.
Dev führt ausschließlich statische Prüfung, reine Collection und native
Paketvalidierung aus. Keine Verhaltenstests in Dev, keine Skips oder
ausgelassenen Fehler. Alle reparierten Zustände warten auf ihre Apply-Abnahme.
Finale Ressourcenmessungen, Gesamtintegration 21.w/x und menschliche
M19/M20-Abnahmen bleiben offen. Nach erfolgreichem 21.i.C folgt **21.j.W**.
