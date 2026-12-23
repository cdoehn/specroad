# Finale Messungen vorbereiten

`tools/prepare_final.py` trennt Produktmessungen und instrumentierte
Testprofile. Vorbereitung ist kein Messpass und keine Releasefreigabe.
Für laufende und künftige Apply-Läufe hat der Projektinhaber die fehlende
Analyzer-CPU-/RSS-Messung freigegeben. Technische Messnachweise bleiben an
den tatsächlich gemessenen Build gebunden. Die folgenden Befehle dienen
einem gesondert beauftragten Messlauf. [Ressourcenprüfung](Analyzer_Resources.md)

Der [Abschlussbericht zu 20.n.C](archive/history/bundle-908-plan-completion.md) hält die Messwerte für den damaligen Kandidaten, die abgebrochenen Messungen und die Entscheidung zum Planabschluss fest. Die folgenden Verfahren dienen der Prüfung eines konkret benannten Builds.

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


## Vollständige Standardfälle (20.i)

`performance-prepare` ergänzt die 21.y-Referenzdaten um einen geschlossenen,
bytegebundenen Fallplan. Alle fünf Presets sind erforderlich: `standard-small`,
`standard-large`, `plans-many`, `plans-deep`, `plans-overlap`. Je Preset und
unterstützter CPython-Minor-Version beide Distributionen auf dem isolierten
Referenzmessplatz ausführen; `standard` bleibt das geforderte Zielprofil,
nativer Cache-off bleibt fest. Die aktuelle Profilfähigkeit wird unten ausgewiesen.
Diese Befehle sind ausschließlich explizite spätere Bedienaktionen nach
RESOURCE-FINAL-809, kein neuer automatischer Apply- oder CI-Auftrag.

```sh
python3 -I -B tools/prepare_final.py performance-prepare --fixture standard-large --output /messplatz/standard-gross
python3 -I -B tools/prepare_final.py performance-run --directory /messplatz/standard-gross --expected-plan-sha256 SHA256_DER_PERFORMANCE_JSON --python /runtimes/python3.14 --distribution pyz --output /messplatz/gross-pyz-314
```

Jeder gültig ausführbare Profilfall benötigt getrennt Warm-up und fünf kalte
Prozesse. Ein ungültiger erster Versuch wird vollständig erhalten und beendet
diesen Fall ohne Retry; er erfüllt die Sechsversuchsanforderung nicht.
Ausgaben bleiben vollständig, Größe und SHA-256 werden gebunden. Die
Originalvorbereitung ist unveränderlich. Für jeden Planwrite wird vor dem
Messfenster eine separate bytegleiche Kopie erstellt; der vertrauenswürdige
Messadapter erlaubt nur Writes in dieser eigenen synthetischen Kopie. Diese
lokale Testautorität ist keine menschliche Produktfreigabe. Der Write-Messwert
enthält Interpreter, Distribution, echten CLI-/Writerpfad und den expliziten
Hostadapter; Kopierkosten und nachgelagerte Inventur sind separat außerhalb.
Read-Fälle benutzen die normale gebaute CLI. Aufwärmung, Fehler und
unvollständige Ausgaben werden nicht weggeworfen oder automatisch wiederholt.

`performance-results.json` bindet Plattform, Methode, Interpreter, Fixture,
Vorbereitung, vollständige Originaldateien und alle einzelnen Fallbefunde.
Die normalen Referenzfälle prüfen ihre bestehenden numerischen Ziele; neue
Plan- und Force-Fälle erhalten eigene Werte ohne erfundene Zielgrenzen.
Auch ein erfolgreiches Ergebnis behält `final_acceptance=pending` und
`release_accepted=false`: vollständige finale Matrix und Originalprüfung
gehören zur finalen Abnahme in 20.n.

Die R/C-Stände prüfen die gespeicherten Originale zusätzlich ohne neue Prozesse:

```sh
python3 -I -B tools/prepare_final.py performance-verify --directory /messplatz/standard-gross --results /messplatz/gross-pyz-314 --expected-results-sha256 SHA256_DER_PERFORMANCE_RESULTS_JSON
```

Die externe SHA-Bindung schützt das erwartete Original. Der Prüfer liest alle
Dateien erneut, vergleicht GNU-time-CPU/RSS, vollständige Ergebnisdaten und
beobachtete Swap-/Governor-/Throttling-/Lastfenster. Der Plattformbeleg enthält
den Governor; Änderungen zwischen Einzelläufen sowie unbekannte oder
entladende Batteriebedingungen machen Messfenster ungültig. Er berechnet Median,
Einzelausreißer und RSS-Grenzen unabhängig neu. `invalid` oder unvollständige
Befunde sind kein Messpass; ein erfolgreicher CLI-Aufruf allein genügt nicht.


## Native Profilfähigkeit und Low-Resource-Vorbereitung (20.j)

`validate`, native Planwriter und `bundle extract` akzeptieren jetzt die
vorhandenen Ressourcenprofil-/Budgetoptionen. Der vollständige native Pfad
bleibt erhalten. `--metrics` weist das gewählte Profil und dessen gemessenen
Aufruf aus; diese Softziele sind keine harte Hostquotierung und kein Messpass.
Der vollständige Standardadapter kann seine bislang unprofilierte Validierung
und Planwrites nun ausdrücklich profilieren. Alte Beobachtungen aus 877
bleiben historische unprofilierte Belege, keine umgedeuteten Erfolge.

```sh
python3 -I -B tools/prepare_final.py low-resource-prepare --output /messplatz/constrained
python3 -I -B tools/prepare_final.py low-resource-run --directory /messplatz/constrained --expected-plan-sha256 SHA256_DER_LOW_RESOURCE_JSON --python /runtimes/python3.14 --distribution pyz --output /messplatz/constrained-pyz-314
```

Dies sind spätere explizite Messplatzaktionen gemäß RESOURCE-FINAL-809. Kein
Gate startet dadurch jetzt den vollständigen Referenzlauf. Beide portablen
Distributionen und alle unterstützten Python-Minors brauchen eigene Originale.
Vorbereitung bindet den aktuellen Build, sämtliche nativen Fixturebytes,
Messmethode und Historyfälle mit genau 0 und 100000 Einträgen. Das große
Referenzfixture wird nicht in gewöhnliche Beobachtertests hineinkopiert.

Version/Help/Capabilities werden als echte kalte Prozesse gemessen; Help
besitzt keinen Text-/Layoutoracle. Interner Preflight wird separat nach dem
nativen Version-Bootstrap instrumentiert, ohne einen Fachhandler zu starten.
Sein internes CPU-/Wallintervall und zusätzlicher Prozesspeak-RSS stehen neben
GNU-time-Werten des gesamten Beobachterprozesses. Nur Projektkonfiguration
und aktuelle begrenzte Betriebsmetadaten dürfen geöffnet/enumeriert werden;
Receiptgeschichte, Modelldaten, Anhänge, Code und Archive sind keine Inputs.

Numerische Fälle verwenden Warm-up plus fünf Läufe: Median, doppelte
Einzellauf-Zeitgrenze und RSS jedes Versuchs einschließlich Warm-up bleiben
getrennte Prüfungen. Kein Wegwerfen oder Retry eines fehlgeschlagenen Laufs.
Jeder Bericht bleibt `final_acceptance=pending`, `release_accepted=false`.

Der zusätzliche Funktionsfall läuft einmal je Distribution/Runtime mit dem
vollen 1000-Artefakte-Fixture und nativen Planträgern. Nur das eigene Kind
bekommt per `sched_setaffinity` einen logischen Kern und per `RLIMIT_AS` ein
Prozess-Adressraumlimit von 512 MiB; das ist eine konservative Prozessgrenze,
keine Aussage über die gesamte physische Host-RAM-Größe. Vor und nach exec
werden die tatsächlich wirksamen Grenzen erfasst. Kein CPU-/Walltimeout und
keine Änderung von cgroups, Hostpool, Governor, Diensten oder fremden Tests.
SpecRoad erhält ausdrücklich `constrained` mit 256 MiB Speicherbudget.

Die vollständigen nativen Fachresultate, wirkliche Plan-/Proposal-Fortsetzung,
alle zehn Planwrite-Kommandos und der vollständige Bundle-Rundweg sind Pflicht.
Ein Zwischenresultat oder Softbudget-Abbruch ist kein Erfolg. Schreibfälle
benutzen ausschließlich eine zuvor bytegleich vorbereitete synthetische
Projektkopie mit expliziter Testautorität; sie erteilt keine Produktfreigabe.

```sh
python3 -I -B tools/prepare_final.py low-resource-verify --directory /messplatz/constrained --results /messplatz/constrained-pyz-314 --expected-results-sha256 SHA256_DER_LOW_RESOURCE_RESULTS_JSON
```

Dieser unabhängige Prüfer liest die Originale, vergleicht die Prozessgrenzen,
vollständigen Ergebnisse und Rohmesswerte erneut und berechnet die Ziele neu.
Er verlangt identische erlaubte Preflightzugriffe bei beiden Historygrößen.
Ein ungültiges Lastfenster, fehlende Bindung oder unvollständiges Result bleibt
ungültig; auch ein gültiger Bericht ersetzt nicht die finale vollständige
Matrix und deren Abnahme unter 20.n.

Der Preflight-Beobachter erhält bei der Instrumentierung die real vorhandenen
nativen Descriptor-Capabilities und stellt sie auch im Fehlerfall wieder her.
Der kalte Coreimport bleibt im Messintervall. Der native Proposal-Work-Anteil
bindet originale Markdownpläne genauso wie der direkte Check und prüft dessen
vollständigen Plankonsistenzbericht ohne semantische oder menschliche Freigabe.
Die Fehlerkorrektur ist keine bestandene Messung oder vorweggenommene Abnahme.

Der vollständige Constrained-Funktionslauf erreicht Dokumente über den nativen
Projektleser einschließlich ursprünglicher Markdownpläne. Er muss alle
Funktionen und echte Work-Fortsetzungen abschließen; ein früher Modellfehler
ist kein Messpass. Korrekturen am Leser und an der Testfortsetzung ersetzen
weder dieses eigene Apply-Gate noch die offenen finalen Ressourcenbelege.
