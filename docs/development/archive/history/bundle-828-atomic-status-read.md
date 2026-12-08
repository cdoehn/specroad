# Bundle 828 — Atomar ersetzte Teststatusdateien sicher lesen

## Bestätigter Ausgangspunkt am 27. November 2026

Der aktuelle native Startcheckpoint
`03f27e5be2d833cbb796f4005f4fd13e857b5246f14dd4e7dc680b652d3ea5a6`
enthält denselben vollständigen Commit- und Arbeitsstand wie das Fehler-Result
`83f5f2a752a65222c74fa50a837a6bb4c55e834a11f5f4e8fa1b84dbc9b3aac1`.
Der Checkpoint führt keine Tests aus; sein erfolgreicher Snapshot ist kein
bestandener Apply. Die native Prüfung vergleicht beide vollständigen Snapshots.

Bundle 827
`ce69f56199a2bbb98c411db2c860019968862fc43d67103698e4aed708d48c0b`
hat ausschließlich **21.h.W** mit 26.501 bestandenen Tests committed:
`eb03e09d12b33f0ac44bfa8927b90e0b440dccbc`. Damit sind **913/999**
Planpositionen bestätigt. Der öffentliche ursprüngliche Plan mit Hash
`48ff144a5e1ad6983bff91459f04ceafa9b55e160432b60f024432e1a68a9a92`
und sein abschließender Fehlerrecord belegen den vollständigen Rest
**21.h.R, 21.h.C, 21.i.W, 21.i.R, 21.i.C**, jeweils `implementation`.

Die neue Übergabe bindet ausschließlich den Startcheckpoint nach
Spezifikation 2.4.3.7. Dessen native Erfolgs-/Snapshotklassifikation verlangt
`correction_of: null`; ein Fehler-Result wird nicht fingiert. Zusätzlich werden
die ursprüngliche Restfolge, Rollen, vollständigen Umfänge, Pflichtauswahlen
und der erhaltene erfolgreiche Präfix nativ gegen die alten Fehlerbelege
geprüft. Kein erfolgreicher Commit wird wiederholt, kein neuer Klärungspräfix
eingefügt und kein Budget geändert.

## Belegter Fehler und begrenzte Reparatur

21.h.R endete mit **26.534 bestandenen und einem fehlgeschlagenen Test**.
Betroffen ist
`tests/test_test_control_live_right_integration.py::test_two_native_applies_share_atomic_slots_but_keep_distinct_measurements`.
Der Trace zeigt `st_nlink=0` am bereits geöffneten privaten regulären
Statusdeskriptor: Zwischen `open` und `fstat` hatte der native Publisher
die Statusdatei atomar ersetzt. Der alte vollständige Inhalt blieb lesbar;
die pauschale Einzel-Hardlink-Prüfung verwarf ihn dennoch.

Der Leser prüft zuerst den benannten regulären privaten Einzel-Hardlink.
Er öffnet ohne Symlinkverfolgung und ohne Blockieren an einer ausgetauschten
FIFO und gleicht Device/Inode ab. Nur für genau diesen zuvor geprüften Inode
ist anschließend Linkzahl null zulässig. Ersetzt der Publisher die Datei
bereits zwischen Pfadprüfung und Öffnen, wird der ungeprüfte Deskriptor
geschlossen und eine neue Generation geprüft; dieser Öffnungsversuch ist
auf acht Anläufe begrenzt. Fortdauernder Wechsel bleibt ein Fehler.

Eigentümer, private Rechte und regulärer Dateityp werden vor und nach dem
Lesen geprüft. Zusätzliche Hardlinks bleiben verboten. Größe, Länge und
Änderungszeit sichern weiterhin gegen Änderungen innerhalb derselben Datei.
Der normale Lockprüfer bleibt strikt bei genau einem Hardlink. Ein blinder
Retry des Integrationstests oder die pauschale Freigabe verwaister Dateien
würden die Ursache beziehungsweise Sicherheitsgrenze nicht erhalten.
Die bestehende fachliche Spezifikation 0.2.109 benötigt keine neue Klärung.

27 neue deterministische Verhaltenstests erzeugen echte atomare Ersetzungen
vor/nach dem Öffnen sowie während des Lesens. Native Status-/Requestverbraucher,
Symlinks, Hardlinks, private Rechte, Eigentümer, Sonderdateien, Inhaltswechsel,
Größengrenze, begrenzter Generationswechsel und Deskriptorabschluss sind
abgedeckt. Vorhandene Integrations- und Sicherheitsprüfungen bleiben bytegleich.

## Vollständiger Rest und offene Abnahme

Alle fünf vollständigen ursprünglichen Stages behalten Reihenfolge, IDs,
Rollen, Commitnachrichten, Fachumfang und bisherige Pflichtauswahl. Die
Korrektur wird in 21.h.R und sämtlichen abhängigen Folgezuständen vorbereitet.
C erhält jeweils die R-Tests bytegleich. Neue Testidentitäten werden nur
hinten an die tatsächlich beobachteten Testnummern angehängt.

Der fehlgeschlagene Integrationstest, alle neuen Fälle und die betroffenen
Leser-/Pool-/Monitorregressionen gehören zur ungefilterten Pflichtauswahl.
Pro Zustand läuft im Apply genau die Vereinigung aus fälliger gefilterter
N=3-Gruppe und Pflichtauswahl. Erst nach eigenem erfolgreichen Gate wird
committed und anschließend der nächste Zustand installiert.
Zielzähler **914 bis 918** und Rotation **2,0,1,2,0** sind noch nicht abgenommen.

Dev führt nur statische Prüfungen, reine Collection und native Paketvalidierung
aus; keine Verhaltenstests oder Ressourcenmessungen. Finale Ressourcenbelege,
Gesamtintegration 21.w/x und menschliche M19/M20-Abnahmen bleiben offen.
Nach erfolgreichem 21.i.C folgt **21.j.W**.
