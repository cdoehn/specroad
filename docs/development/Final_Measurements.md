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
python3 -I -B tools/prepare_final.py measure-run --workspace /messplatz/klein --expected-preparation-sha256 VOLLSTAENDIGER_SHA256 --python /runtimes/python3.14 --distribution pyz --profile standard --output /messplatz/lauf-1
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

## Gültige Messfenster und ursprüngliche Hostbindung

Vor dem expliziten Start den vollständigen SHA-256 von `preparation.json`
übergeben. Matrix, Messskripte, Core und vollständige Fixturebytes werden
erneut geprüft. `benchmark-platform.json` erfasst CPU-Modell, Stepping,
Microcode, physische/logische Kerne, RAM, Kernel, Distribution, Dateisystem,
Mountoptionen, Blockgerät, exakte CPython-Version/-Build und Interpreterhash.
Nicht ohne besondere Rechte beobachtbarer RAM-Takt bleibt ausdrücklich
unbekannt; ein unbekannter verpflichtender Plattformwert erlaubt keinen Pass.

Der unabhängige Beobachter protokolliert Governor, Swap, Throttlingzähler
und fremde CPU-Aktivität während des Prozesses. Samples können kürzere
Aktivität zwischen Abtastungen nicht ausschließen; sie sind keine Reservierung
des Hosts. Der Betreiber muss den Messplatz vorher nach dem vorhandenen
Reservierungsverfahren aus dem Testpool nehmen, laufende fremde Aufgaben
beenden lassen und hinterher den ursprünglichen Betrieb wiederherstellen.
Das Werkzeug verändert weder Hostpool noch Governor, Swap oder Dienste.
Unklare Bedingungen und Änderungen werden als ungültiges Fenster erhalten;
keine automatische Wiederholung zur Auswahl günstigerer Messwerte.

Raw-Dateien, Plattform, Vorbereitung, Messmethode und Ausgabeinventar sind
miteinander gebunden. Die Beobachter-CPU wird separat ausgewiesen. `observed`
bezeichnet nur vollständige beobachtete Messfenster: kein Pass für Zielwerte,
keine vollständige Runtime-/Distributionsmatrix und keine Finalfreigabe.
GNU-time-RSS wird nach der bestehenden Linux-Semantik mit 1024 in Bytes
umgerechnet. Der Wallwert umfasst den tatsächlichen Prozessaufruf samt
GNU-time-Wrapper; die Monitor-Abschlusszeit wird nicht hinzuaddiert.
Zusätzliche Analyzer-Prozessbäume behalten ihre eigene T.10-Messmethode.

Künftige explizite Profilingläufe speichern Host-, Kernel-, Interpreter- und
Tracerbindung und prüfen sie zum Abschluss erneut. Historische Profile ohne
diesen Originalbeleg bleiben für Ursachenanalyse und identische Testauswahl
nutzbar, werden aber nicht nachträglich mit dem heutigen Host versehen:
`missing_original_host_runtime_binding` verhindert den Prozentvergleich.
Eine neue autorisierte Vergleichsbasis braucht echte Originalbeobachtungen,
keine geschätzte oder aus Erinnerung nachgetragene Herkunft.
