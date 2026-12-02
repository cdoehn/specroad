# Bundle 878 — vollständige Low-Resource-Instrumentierung

Das saubere native Result mit SHA-256
`e66092ca9e4fcd7a42a1e61bd76c3ce8b60d85938918a5c68fa68c1c215ff6ff`
bestätigt 20.i.W/R/C aus Bundle 877 vollständig. Letzter Commit ist
`5fe1f462eeae278c692f3cf1ec805aeac3d607f7`; 972/999 Positionen sind
bestätigt. Kein Korrekturrest, kein neuer Klärungspräfix.

Die vollständige Gruppe 20.j folgt in drei echten Zuständen:

- W schließt die fehlende explizite Profiloption der vollen Validierung und
  nativen Planwriter über die vorhandene Ressourcenpolicy. Bundle-Extraktion
  erhält dieselbe Auswahl. Die bestehende Softbudget-/Messsemantik wird nicht
  als harte Hostgrenze ausgegeben; erfolgreiche Operationen werden nicht als
  bestandene numerische Abnahme umgedeutet. Bootstrap, interner nativer
  Preflight und volle kleine Validierung bekommen getrennte Messintervalle.
- R prüft alle originalen Ausgaben, GNU-time-Werte, Plattformfenster,
  Vorbereitungs-/Build-/Methoden-/Runtimebindung und die geordneten Versuche.
  Ein eigener nativer Funktionsablauf durchläuft Umgebungsdiagnose,
  Validierung, vollständige Query, Rendering, alle zehn Planwrite-Kommandos,
  Planprogress/-coverage/-impact/-context, wirkliche Plan- und Proposal-Work-
  Fortsetzung, vollen Proposal-Check sowie Vollbundle-Erzeugung, Verifikation
  und verlustfreie Extraktion. Nur dessen eigener Kindprozess erhält einen
  logischen Kern und RLIMIT_AS=512 MiB; das Produktbudget bleibt 256 MiB.
  Diese Prozessgrenze ist kein Beleg über die physische RAM-Größe des Hosts.
- C extrahiert ausschließlich die unveränderte numerische und fachliche
  Ergebnisprüfung aus der Messorchestrierung. Sämtliche W/R-Testbytes und
  die Funktions-ASTs bleiben gegenüber R gleich.

Die Funktionsabnahme akzeptiert kein Exit 8 als Abschluss: Die native
Fortsetzung muss Fortschritt zeigen und ein vollständiges Result liefern.
Alle Originale bleiben auch bei ungültigen Messfenstern erhalten. Es gibt
keinen Test-/Produkt-Hardtimeout und keine automatische Messwiederholung.
Instrumentierung bleibt außerhalb des Produkt-Preflights und fügt dem Core
weder Messprozess noch Watcher oder dauerhaft laufenden Dienst hinzu.

Die regelmäßigen Tests nutzen vier Artefakte, eine Relation und zwei kurze
vollständige native Pläne, einen unveränderlichen Build pro Worker/Modul und
private Kopien für Writes. Eine einzelne echte 100000-Dateien-Grenzprüfung
belegt, dass Preflight die Receiptinventur nicht öffnet oder enumeriert.
Die übrigen Beobachtertests benötigen nur drei Historydateien. Referenzdaten
bleiben 1000 Artefakte/5000 Beziehungen/10 MiB plus vollständige Planträger
für den zusätzlichen Funktionspfad; das Standard-Großfixture bleibt erhalten.

RESOURCE-FINAL-809 bleibt unverändert: tatsächliche vollständige Referenz-
und Zielwertabnahme für beide Distributionen und CPython 3.10–3.14 erst am
endgültigen Build unter 20.n. Die neuen Tests prüfen die Instrumentierung
und native Funktionen, nicht eine jetzt behauptete Benchmark-Abnahme.
SR-TC-0597 erhält erstmals ausführbare Instrumentierungsbindungen und bleibt
partial mit seiner unveränderten maschinenlesbaren finalen Messpflicht.
Alle bisherigen Fälle, Testidentitäten, Messbelege und fachlichen Abnahmen
bleiben erhalten; keine menschliche oder Releasefreigabe wird behauptet.

Dev führt ausschließlich statische Prüfung, Syntax, reine Collection und
native Paketvalidierung durch. Jeder Zustand erhält sein eigenes
N=3-plus-Pflichtauswahl-Gate vor dem Apply-Commit. Die Zielmarkierungen
973–975/999 gelten nur nach den jeweiligen erfolgreichen Gates und Commits.
Anschließend bleibt die vollständige technische Kandidatengruppe 20.m
unverändert als nächste Arbeit offen; keine vorweggenommene Release-Abnahme.
