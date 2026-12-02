# Finale Messungen vorbereiten

`tools/prepare_final.py` trennt Produktmessungen und instrumentierte
Testprofile. Vorbereitung ist kein Messpass und keine Releasefreigabe.
RESOURCE-FINAL-809 bleibt verbindlich: echte Referenzmessungen erst am
tatsächlichen finalen Build. Die folgenden Befehle sind explizite spätere
Bedienaktionen; weder Apply-Gate noch Vorbereitung starten sie selbständig.

## Native Referenzdaten

```sh
python3 -I -B tools/prepare_final.py measure-prepare --fixture standard-small --output /messplatz/klein
python3 -I -B tools/prepare_final.py measure-prepare --fixture standard-large --output /messplatz/gross
```

Ein neuer Zielordner enthält einen aus dem aktuellen Source gebauten Core
als Modul und PYZ, das native Projekt und eine vollständige Hashinventur.
Die bestehenden Größen bleiben exakt: 1.000/10.000 Artefakte,
5.000/50.000 explizite azyklische Beziehungen und 10/100 MiB normativer
Artefaktbytes. Profil- und Registerdateien werden zusätzlich vollständig
ausgeliefert und gehasht, aber nicht als normative Nutzdaten aufgefüllt.
Die synthetischen Requirements sind Entwürfe, keine genehmigten Anforderungen.

`plans-many`, `plans-deep` und `plans-overlap` erzeugen zusätzlich native
Markdownpläne mit expliziten Requirement-Scopes, überlappenden aktuellen
Teilbindungen, planübergreifenden Voraussetzungen und Hierarchien bis Tiefe
1.100. Die Maße stehen in `fixture.json`. Diese Zusatzfälle ersetzen keine
der alten Referenzgrößen. Für Verhaltenstests werden dieselben Generatoren
mit wenigen vollständigen Artefakten aufgerufen; keine Referenzmessung läuft
als Nebenwirkung des normalen Testgates.

```sh
python3 -I -B tools/prepare_final.py measure-run --workspace /messplatz/klein --python /runtimes/python3.14 --distribution pyz --profile standard --output /messplatz/lauf-1
```

Ein Warm-up und fünf serielle kalte Prozesse liefern volle stdout-/stderr-
Dateien, GNU-time-Rohdaten, CPU User+System, Wallzeit, RSS in Bytes und
Ausgabegrößen/-Hashes. Kein Timeout, automatischer Retry oder ausgelassener
Fehlerlauf. Jede Python-Minor-Version 3.10–3.14 und beide Distributionen
benötigen eigene Originalbelege. Der kleine Fall hat außerdem `constrained`.
Vor und nach jedem Aufruf werden sämtliche vorbereiteten Bytes geprüft.
Persistente Caches sind im neuen Projekt leer und werden durch die nativen
Lesewege standardmäßig nicht verwendet; die aktuelle CLI bietet noch keinen
`--cache`-Schalter. Ein Beleg dieser Vorbereitung ist daher ausdrücklich kein
Nachweis der vollständigen CLI-/Ressourcenabnahme nach 14.1/14.6.

Lastisolation, Plattformbeleg, Benchmark-/Testprofiltrennung und die volle
finale Matrix bleiben Teil von 20.i/20.j/20.n. Fehlende Messungen und
ungültige Messfenster bleiben offen, auch bei erfolgreichen Verhaltenstests.

## Zehn zurückgestellte Testoptimierungen vergleichen

Den tatsächlich gespeicherten ursprünglichen Profilinglauf benutzen; keine
aktuelle Top-10-Auswahl als vermeintlich gleiche historische Menge einsetzen.
Vorhandene Datenbanken bleiben unverändert. Kein Austausch zwischen den
Laufzeithistorien der Entwicklungslinien.

```sh
python3 -I -B tools/prepare_final.py profile-plan --before-database /original/profiles.sqlite3 --before-run ORIGINAL --output /messplatz/vergleich
```

`selection.json` enthält exakt die alten Testidentitäten. `report.json`
enthält die originalen Quell-, Auswahl- und Rohdatenbindungen sowie den
später explizit auszuführenden Profilingbefehl. Workerzahl, Host, Runtime,
Instrumentierung und Setup/Call/Teardown müssen vergleichbar bleiben.
Die neue Messung schreibt in eine neue private Profilingdatenbank. Nach ihr:

```sh
python3 -I -B tools/prepare_final.py profile-compare --before-database /original/profiles.sqlite3 --before-run ORIGINAL --after-database /neu/profiles.sqlite3 --after-run NEU --output /messplatz/auswertung
```

Alle originalen komprimierten Rohbytes werden über den bestehenden nativen
SQLite-Export vollständig geprüft. Unvollständige Läufe, fehlende Phasen,
abweichende Auswahlen oder Umgebungen ergeben keinen Geschwindigkeitswert.
Die Ausgabe enthält pro Test alle drei Zeiten und Differenzen. Ein Nullwert
im Vorher-Nenner liefert keinen Prozentwert. Instrumentierte Zeiten sind
ausdrücklich keine uninstrumentierten Produktbenchmarks und kein Beweis
einer allgemeinen Beschleunigung der Gesamtsuite.
