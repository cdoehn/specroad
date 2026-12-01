# Bundle 862 — kleiner nativer Mehrfenster-Graph und manueller Einzellauf

1. Dezember 2026. Das native Abschlussresult
`eb6e3dcdfd840274620e5214703518ed22104c8133a098e4d57d9ea9d9d33b2d` bestätigt den ausdrücklich angeordneten geordneten
Abbruch von Bundle 861 ohne Commit. 27.314 Tests bestanden; der Graphfall war
noch offen. Der früheste Versuch lief seit 09:08:52 bis zum Abbruchauftrag um
11:34:44 MEZ. Das ist eine untere Laufzeitgrenze, kein abgeschlossener Messwert.
Der bisherige Implementierungsstand und alle Reparaturen bleiben erhalten.

Der Nutzer beauftragt genau einen Commit und diesmal ausschließlich den
Graphfall als manuellen Test auf dem benannten vorhandenen Testhost, ohne
zusätzliche Testzeitgrenze. Der einmalige Entrypoint führt genau diese native
Testidentität mit einem Remote-Worker aus; keine spekulativen Kopien,
keine anderen Testkörper und kein automatischer Folgelauf. Collection,
Quellbindung, Hostnachweis und dauerhafte Setup-/Call-/Teardown-Historie
bleiben erforderlich. Erst ein vollständig bestandener, unveränderter
Einzellauf erlaubt den ausdrücklich beauftragten OFF-PLAN-Commit.
Fehler werden erhalten und verhindern den Commit.

Der Test enthält weiterhin die vollständige native Referenz mit 160
Requirements, 16 Plänen, 192 Knoten und 176 Relationen. Der öffentliche
ungeteilte Kontextleser prüft diesen großen Bestand samt erhaltenen
Projektbytes. Die dauerhafte Fortsetzung verwendet ein eigenes vollständiges
Projekt mit 13 Requirements und vier Plänen, deren Einträge jeweils alle
13 Requirements binden. Seine 21 Knoten und 56 Relationen erfordern
133 Graphschritte und damit weiterhin mehrere unveränderte native
128-Schritt-Fenster. Keine Fenstergrenze, Parserprüfung, Hashprüfung,
Dateibindung, Sperre oder fsync-Barriere wird ersetzt oder abgeschwächt.
Frisch geöffnete Checkpoints, nichtleere Zwischenfrontier, vollständiges
Endergebnis, Taskidentitäten und unveränderte Projektbytes bleiben geprüft;
der komplette fortgesetzte Kontext muss zusätzlich dem öffentlichen
ungeteilten Ergebnis entsprechen. Andere Tests bleiben bytegleich.

Der Commit setzt den einzigen offenen Eintrag
`OFF-PLAN-TEST-EFFICIENCY-21U` mit seiner Rolle implementation fort und
enthält den gesamten erhaltenen W-/Optimierungsstand. Keine erfolgreiche
Stage wird wiederholt, kein R/C-Endstand vorinstalliert. Die normale
N=3-plus-Pflichtauswahl bleibt im Commitplan erhalten, wird in diesem
ausdrücklich eingeschränkten manuellen Lauf aber nicht ausgeführt und
nicht als bestanden ausgegeben. Ein eigener Messbeleg nennt stattdessen
den ausgewählten Test, den tatsächlichen Host, Quellenhash, Phasenzeiten
und Prozesslaufzeit. Historische Erfolge werden nicht auf diesen Build
übertragen. Dieser Einzellauf belegt weder Vollsuite noch Releasefreigabe.

Die geplante W-Abnahme aus Bundle 861 ist nicht erfolgt. Daher bleiben
**951/999** bis 21.t.C bestätigt; die W-Checkliste bleibt offen für ihr
vollständiges normales Gate. Die W-Implementierung ist enthalten, ihr
Abschluss wird durch den manuellen Testoptimierungscommit nicht fingiert.
Danach folgen weiterhin 21.u.R und 21.u.C mit eigenem Scope, eigenen IDs,
Rollen und Gates. Der neue Beleg ersetzt ausschließlich die geplante
Gate-/Fortschrittsaussage von 861 für diesen manuellen Durchlauf; historische
Dateien bleiben unverändert. Die [maschinenlesbare Zuordnung](bundle-862-small-native-graph.json)
hält die noch offenen Abnahmen und den zu erhaltenden Umfang fest.

Spezifikation, Produktcode gegenüber dem gestoppten Result, Testnummerierung,
Katalogbindungen, Ressourcenaufschiebung und menschliche Endabnahmen bleiben
unverändert. Kein Control-Start oder Budgetreset, keine Dev-Verhaltenstests.
Ein Laufzeitgewinn wird erst aus dem tatsächlich abgeschlossenen neuen Lauf
berichtet; die alte unterbrochene Ausführung ist keine Vergleichsmessung.
