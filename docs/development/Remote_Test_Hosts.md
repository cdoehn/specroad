# Apply-Tests auf mehreren Hosts

Ausdrücklicher Nutzerauftrag REMOTE-TEST-HOSTS vom 8. November 2026,
[normativer Vertrag 2.5.5](../specification/SpecRoad_Spezifikation.md#255-verteilte-apply-tests--remote-test-hosts).
Diese Werkzeuge gehören zur Entwicklung. Sie starten weder CI noch Control
und verändern keine laufenden Apply-Bundles. Ohne lokale Hostkonfiguration
arbeitet der bestehende lokale Runner weiter.

## Lokale Konfiguration

Die Datei `~/.config/specroad/test-hosts.json` bleibt außerhalb des Repositorys.
Alternativ `SPECROAD_TEST_HOSTS` oder `run_apply_tests.py --hosts DATEI`;
`--local` schaltet für einen Lauf auf den bisherigen lokalen Runner zurück.
Die folgenden Werte sind ausschließlich erfundene Beispiele:

```json
{
  "format_version": 1,
  "hosts": [
    {"name": "laptop", "ssh": null, "directory": "/home/tester/test-host", "workers": 6, "speed": 1.0},
    {"name": "server", "ssh": "hetzner-tests", "directory": "/home/tester/test-host", "workers": 8, "speed": 2.0, "persist": 1800}
  ]
}
```

`ssh` bezeichnet einen vorhandenen Alias aus der OpenSSH-Konfiguration.
`workers` begrenzt die Hostbelegung; ohne Angabe gilt der gemeinsame Standard 12.
Explizite vorhandene Hostgrenzen werden nicht verändert. CPU-Kapazität und
die laufweite `--worker-limit`-Grenze begrenzen jeden Host zusätzlich.
`speed` schätzt die relative Leistung
eines einzelnen Workers: 2 bedeutet ungefähr doppelt so schnell wie 1.
Der Wert ist eine erste Schätzung, kein Benchmark. Aktuelle Messungen pro
Host/Test/Umgebung gehen vor; Beobachtungen während des Laufs passen nur die
Verteilungsschätzung an. Der normative Laufzeitfilter benutzt weiter seine
unveränderten Rohmesswerte. Das Laufprofil enthält nur Prognosewerte für
die ausgewählten Tests und beteiligten Hosts. Alle passenden Werte bleiben
erhalten; die vollständige Messhistorie und die Auswahl bleiben unverändert. Beide Apply-Linien sollen denselben Hostnamen und
dieselbe Slotgrenze für denselben Remote-Benutzer verwenden.


Die interne Laufdatei behält ihre Grenze von 16000000 Byte. Für größere
In-Memory-Profile spart zunächst `selected-key-alias-v1` gleiche Testschlüssel.
Reicht dies nicht, gruppiert `selected-key-alias-and-forecasts-v1` die Prognosen
verlustfrei je ausgewählter Test-ID und vorhandenem Workerhost. Der gemeinsame
Leser rekonstruiert alle bisherigen Werte und prüft den vollständigen Vertrag;
die expandierte JSON-Darstellung ist zusätzlich auf 32000000 Byte begrenzt.
Historische Profile und deren expandierender Decoder bleiben unverändert lesbar.
Reicht die expandierte Darstellung nicht aus, verwendet die native
Poolvorbereitung `selected-key-alias-and-factored-forecasts-v1`: dieselben
Prognosegruppen bleiben beim Lesen gruppiert; eine Mapping-Sicht liefert
exakt die bisherigen Einzelwerte ohne ein vervielfachtes Schlüsseldictionary.
Die tatsächlich behaltene vollständige JSON-Darstellung nach Auflösung der
Auswahlaliase bleibt auf 32000000 Byte begrenzt, die Datei auf 16000000 Byte.
Beide Grenzen zählen alle Felder, Escapes und Trennzeichen. Fremde IDs/Hosts,
Doppelschlüssel, ungültige Zahlen und zusätzliche Felder werden abgelehnt.
Der bisherige expandierende Codec behält seine eigene unveränderte Grenze.
Der allgemeine Writer verlangt für die neue Fallback-Darstellung die Option
`factor_forecasts=True`; der Pool setzt sie, Altaufrufe bleiben kompatibel.
Übergröße entfernt weder Tests noch Messwerte und erhöht keine Hostgrenze;
nicht passende Darstellungen bleiben ein konkreter Eingabefehler.

Überschreitet auch das gruppierte Profil die Dateigrenze, nutzt der Writer
`selected-key-alias-and-runtime-rows-v1`. Unter jeder Test-ID mit Hostprognosen
steht ein Paar aus allgemeiner Laufzeit und Hostwerten. Ein fehlender allgemeiner
Wert wird als `null` geschrieben. Die Zahl Null ist eine vorhandene Messung.
Allgemeine Laufzeiten ohne Hostwerte behalten eigene Einträge in `baseline`.
Der Leser verwirft doppelte Zuordnungen und prüft nach dem Zusammenführen
dieselben Test- und Hostbindungen sowie die Grenze von 32000000 Byte.

## Einrichtung und Kontrolle

Alle Befehle mit dem Python der tatsächlichen Apply-Umgebung aufrufen:

```sh
.venv/bin/python tools/test-hosts list
.venv/bin/python tools/test-hosts connect server
.venv/bin/python tools/test-hosts prepare server
.venv/bin/python tools/test-hosts --json check
.venv/bin/python tools/test-hosts status
.venv/bin/python tools/test-hosts disconnect server
```

`prepare` ist die ausdrücklich auszulösende Installationsaktion. Sie installiert
auf Ubuntu/Debian fehlende Betriebssystempakete über den nativen sudo-Dialog,
überträgt die lokale uv-Binärdatei und erstellt eine getrennte, durch den
Umgebungshash adressierte Python-Umgebung. `--uv PFAD` wählt die Binärdatei.
CPython einschließlich Microversion, ABI, Architektur und Python-Paketversionen
sowie SQLite-, OpenSSL- und zlib-Laufzeit müssen zur ausführenden Apply-Umgebung passen. Eine nicht verfügbare exakte
Version wird als Fehler gemeldet; kein stiller Wechsel auf System-Python.
Die System-Python-Installation wird nicht ersetzt. Pakete werden ausschließlich
als Wheels installiert. Ein erneuter Aufruf bringt dieselbe eigene Umgebung
auf denselben Paketstand und prüft sie erneut.

`check` installiert nichts und führt keine Tests aus. Ein fehlender SSH-Zugang,
eine andere Umgebung oder fehlende Werkzeuge verhindern die Verwendung im
Pool. Der erste Profilumfang unterstützt CPython/Linux mit gleicher Architektur.
Die Einrichtung braucht Netzwerkzugriff und gegebenenfalls sudo; der spätere
Testlauf benötigt weder sudo noch Installationen oder interaktive Passwörter.
`prepare --non-interactive` erlaubt ausschließlich bereits verfügbare sudo-Rechte;
zusammen mit `--json` entsteht eine maschinenlesbare Antwort ohne Dialogausgaben.

OpenSSH übernimmt Passphrase, Agent und gegebenenfalls Askpass. SpecRoad hält
einen privaten Multiplex-Socket mit konfigurierbarer **Leerlaufzeit** `persist`
(Standard 1800 Sekunden). Aktive Verbindungen laufen weiter. Ein Prozessabbruch,
Hostneustart oder eine abgelaufene Sitzung kann erneut Anmeldung verlangen.
Für tagelangen unbeaufsichtigten Betrieb muss die Administration einen dafür
geeigneten SSH-Zugang einrichten, etwa einen eingeschränkten separaten Testbenutzer
mit eigenem Schlüssel. SpecRoad legt keine privaten Schlüssel, Passwortdateien
oder Zugangsdaten an; bestehende Agent-/SSH-Einstellungen bleiben zuständig.

## Ausführung und Belege

Vor dem Teststart werden alle gewählten Hosts geprüft. Der Runner kopiert die
aktuellen Dateien der jeweiligen W/R/C-Stage in ein eigenes Runverzeichnis und
prüft vollständige Dateiliste, Bytes und Modi. Auch noch uncommittierte Dateien
dieses Zustands zählen. Die erlaubten Eingaben sind `src`, `tests`, `tools`,
`verification`, `docs`, `.github` sowie ausdrücklich benannte Rootdateien.
`.git`, lokale Arbeitsnotizen, Umgebungen, Buildausgaben und Zugangsdaten werden
nicht übertragen. Zusätzliche Testeingaben müssen zuerst in den Vertrag und
die Snapshot-Auswahl aufgenommen werden. Der Quellstand wird vor und nach dem
Lauf geprüft. Remote-Arbeitskopien bleiben zur Diagnose erhalten; sie sind keine
Git-Branches und kein neuer Apply-Result-Ersatz.

Jeder Remote-Lauf erhält daneben ein privates `tmp/` mit Modus 0700 im
konfigurierten Host-Arbeitsbereich. Der SSH-Proxy setzt `TMPDIR`, `TMP`, `TEMP`
und `PYTEST_DEBUG_TEMPROOT` vor dem Start seiner Worker. Dadurch verwenden
auch Supervisor-Kinder, spätere Live-Worker und pytest-Fixtures diesen
laufbezogenen Bereich statt des möglicherweise kleinen oder quotierten
System-`/tmp`. Der konfigurierte Host-Arbeitsbereich sollte auf einer
Platte mit ausreichend freiem Speicher liegen. Die bestehenden lokalen
Apply-Tempvorgaben bleiben erhalten; Hostmontierungen und Quoten ändern
sich nicht. Kleine Supervisor-Steuersockets behalten ihren bestehenden
kurzen privaten Pfad. Verbliebene Tempdaten gehören zum Diagnoseverzeichnis
des Remote-Laufs und werden nicht in den Quellsnapshot aufgenommen.

pytest-xdist bleibt für Worker, Collection und Testprotokoll zuständig. Ein
gezielter Scheduler verteilt längste bekannte Tests zuerst nach geschätzter
Fertigstellungszeit je Host, untersucht unbekannte Tests früh auf schnellen
Slots und behält kurze Tests zum Auffüllen. Kleine Warteschlangen berücksichtigen
pytest-`nextitem`. Ein langsamer Host darf ungenutzt bleiben. Laufende Tests werden
nach dem gewöhnlichen Verteilungsalgorithmus nicht verschoben. Neue live
gesteuerte Pools nutzen zusätzlich die [ausdrücklich beauftragten Kopien am
Laufende](Test_Control.md#freie-worker-am-laufende-parallele-kopien), sobald
keine ungestarteten Tests mehr warten. Für diese Kopien zählen weder
Hostgeschwindigkeit noch Restzeitschätzung. Ein ausgefallener Worker erzeugt
weiterhin einen fehlerhaften Gate-Ausgang. Es gibt keine Laufzeitzusage.

Ein fehlender kurzfristig optimaler Folgetest beendet einen langsameren Worker
nicht automatisch. Für einen bekannten kurzen Folgetest berücksichtigt der
Scheduler zusätzlich die geschätzte Restlaufzeit des gesamten Pools: laufende
und bereits zugeteilte Arbeit sowie den noch nicht verteilten Vorrat. Die
Restarbeit wird einmal mit den bevorzugten Messungen eines schnellen Hosts
normalisiert und bei Zuteilungen vermindert; die aktuelle Hostleistung bleibt
in der Kapazitätsschätzung enthalten. Das ist ausschließlich eine Prognose,
keine Änderung der gemessenen Historie oder der ausgewählten Testmenge.

Ein kurzer Folgetest darf einen langsameren Worker weiter beschäftigen, wenn
seine vorhergesagte Fertigstellung in dieses Zeitfenster passt. Tatsächliche
hostbezogene Messungen gehen dabei vor: Ein auf dem Hauptrechner kurzer Test
kann auf einem anderen Host zu lang sein. Unbekannte Tests werden nicht zum
erzwungenen Auffüllen schwacher Hosts verwendet. Wenn kein geeigneter Folgetest
übrig bleibt, erlaubt das Endsignal dem Worker, seinen letzten Test regulär
auszuführen; abgeschaltete Worker erhalten keine weitere Arbeit. Ein schnellster
Worker bleibt zur Fortschrittssicherung verfügbar. Damit bleiben sowohl die
pytest-`nextitem`-Anforderung als auch der Schutz vor einem langen Nachlauf erhalten.

Worker halten Betriebssystemsperren für ihre gesamte Lebensdauer. Derselbe
Benutzer teilt `~/.local/state/specroad/test-host-slots` beziehungsweise den
entsprechenden `XDG_STATE_HOME`-Pfad über beide Apply-Linien. Belegte Slots werden
nicht überschrieben. Eine Änderung der Hostgrenze braucht freie Slots. Diese
Grenze umfasst konfigurierte Pool-Worker dieses Benutzers; fremde Programme und
andere Benutzer werden dadurch nicht begrenzt. CPU-Affinität/cgroup-Quoten sowie
`--worker-limit` begrenzen zusätzlich. Nice mindestens +10 und I/O-Klasse 2 mit
Priorität 7 werden vererbt; verschachtelte Testläufe bleiben auf einen Worker
begrenzt. CPU-/I/O-Priorität ist keine feste Ressourcenreservierung.

Die SQLite-Datenbank bleibt ausschließlich beim Koordinator der jeweiligen
Apply-Linie. Vor einem Testkörper bestätigt der Koordinator den dauerhaft
gespeicherten Start; jede native Phase wird ebenfalls vor ihrer Bestätigung
gespeichert. Fehlende Bestätigungen, Verbindungsabbrüche, Quellenwechsel oder
unvollständige Phasen erlauben keinen Commit. Bereits vorhandene Datensätze
werden weder gelöscht noch nachträglich einem Host zugeschrieben.

Der Pool öffnet seinen gemeinsamen Laufzeitschreiber vor der ersten Worker-
Anfrage. Ein eigener Thread hält die vollständig geprüfte SQLite-Verbindung;
alle Kanäle warten auf ihre jeweilige abgeschlossene FULL-Transaktion. Dadurch
konkurrieren Workerstarts nicht um wiederholte vollständige Datenbankprüfungen.
Die Prüfung wird nicht übersprungen; ein Initialisierungsfehler verhindert den
Start. Ein einzelnes Kanalende beendet nicht die Verbindung anderer Worker.
Sessionabschluss und Unconfigure geben den Schreiber kontrolliert frei.

Der Scheduler verwendet innerhalb genau einer Zuteilungsentscheidung bereits
ermittelte Workerwartezeiten, Hostgeschwindigkeiten und Testprognosen wieder.
Eine neue Reservierung verwirft sofort die betroffene Workerwartezeit. Beim
nächsten Controllerereignis werden alle Werte neu bestimmt; Laufzeitlernen,
Pause, neue Worker und zurückgegebene Folgetests treffen keinen alten Cache.
Die Prognose bleibt eine Schätzung, keine Ausführungsfreigabe. Auswahl,
höchstens zwei Reservierungen je Worker, lange Tests zuerst, Exploration
unbekannter Tests und Vorrang aller ungestarteten Originale bleiben erhalten.
Die [Statuspublikation](Test_Control.md) begrenzt nur externe Snapshots;
Messphasen und Datenbanktransaktionen werden unverändert bestätigt.

`test-monitor` zeigt für neue Pool-Messungen Host, Worker und alle drei Phasen;
die Suche umfasst auch den Hostnamen. `--once --json` enthält `host` und
`environment_sha256`. Historische Datensätze ohne Hostbeleg bleiben `null`/`—`.
Apply-Bericht v5 und Auswahlbindung v6 ergänzen die vollständigen Hostbelege.
Die bestehende N=3-Rotation, aktuelle Fünftelfilterung und ungefilterte
Pflichtauswahl bleiben gleich; jede W/R/C-Stage erhält ihr eigenes Gate.

Implementierungsgrundlagen: [xdist-Remote/Proxies](https://pytest-xdist.readthedocs.io/en/stable/remote.html),
[xdist-Protokoll](https://pytest-xdist.readthedocs.io/en/stable/how-it-works.html),
[uv CLI](https://docs.astral.sh/uv/reference/cli/),
[OpenSSH ControlPersist](https://man.openbsd.org/ssh_config#ControlPersist).
Das Remoteprotokoll ist zunächst ausdrücklich an xdist 3.8.0 und execnet 2.1.2
gebunden. Versionswechsel brauchen erneute native Integrationsabnahme.

Die Hostkonto-Identität kombiniert die gehashte Maschinenkennung mit der
Benutzer-ID. Gleiche Rechnernamen sind dadurch kein Identitätsbeweis; doppelte
Aliase desselben Hostkontos werden abgewiesen. Große Manifeste werden gestreamt.

## Lokale Läufe ohne Hostpool

<a id="lokale-laufe-ohne-hostpool"></a>

Seit LOCAL-TEST-HISTORY erfassen auch gewöhnliche lokale Test-Runner automatisch
Host und Umgebung, ohne `test-hosts.json` zu lesen oder einen Pool zu öffnen.
Als Hostkennung dient der beobachtete Betriebssystem-Rechnername. Der
Umgebungsfingerabdruck verwendet dieselben Interpreter-, Bibliotheks- und
Paketmerkmale wie der Pool. Pro Runnerprozess wird er einmal ermittelt; jede
neue Startzeile wird zusammen mit ihren Hostmetadaten dauerhaft gespeichert.
Setup-, Call- und Teardown-Zeiten bleiben am jeweiligen Versuch erhalten.
Fehlende Identität, Speicherfehler oder widersprüchliche Hostdaten verhindern
einen erfolgreichen Laufnachweis. Reine Collection erfasst keine Hostidentität
und legt weiterhin keine Laufzeitdatenbank an.

Die bereits vorhandene Tabelle `attempt_hosts` wird verwendet. Es werden weder
alte Datensätze nachbeschriftet noch Hostnamen automatisch umgedeutet. Poolläufe
behalten ihre ausdrücklich konfigurierten Hostkennungen. Soll derselbe lokale
Rechner in beiden Betriebsarten unter derselben Kennung verglichen werden,
muss sein Poolname dem Rechnernamen entsprechen; eine bloße Namensgleichheit
ist kein Beleg für physisch identische Rechner. Vorhandene historische Namen
bleiben unverändert. `test-monitor` zeigt auch diese neuen lokalen Zuordnungen
in seiner bestehenden Hostspalte und in `host`/`environment_sha256` der JSON-Ausgabe.

Für laufende Sollzahlen, Drain und Pause siehe [test-control](Test_Control.md).
Die geprüften Hostmaxima und Umgebungen bleiben die Grenze des aktuellen Gates.
