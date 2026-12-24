# SpecRoad entwickeln

## Start here

Use the [1.2.1 implementation plan](implementation/Release_1.2.1.md) for this release,
the [current test workflow](Testing.md) for delivery, and the [agent guide](../../AGENTS.md)
for task entry points. Search the [path map](archive/Path_Map.md) for old filenames.
Use English for new file and directory names. Preserve external identifiers and
the wording of historical evidence.

### On-demand navigation

Run from the root of a complete checkout. Omit the option for the full JSON
index. Keep generated output outside tracked source directories.

```sh
python3 -IB tools/index_repository.py --command 'release readiness'
python3 -IB tools/index_repository.py --option opt-external-runs
python3 -IB tools/index_repository.py --option=--jobs
python3 -IB tools/index_repository.py --requirement SR-REQ-0281
python3 -IB tools/index_repository.py --case SR-TC-0281
python3 -IB tools/index_repository.py --topic graph
```

Line numbers are one-based and ranges are inclusive. Generate a fresh index
when the working tree changes. `inputs_sha256` binds the inputs read for that
lookup. An option needs only the manual. A command also reads the help text.
Requirement lookups validate the specification against the complete catalog.
Test topics use the module inventory and direct imports in the test
sources. A file can appear under several topics. `no_direct_import` includes
indirect integration tests. Use the complete [test policy](Testing.md) to
determine mandatory coverage. [Fixture definitions](../../verification/fixtures.json)
name providers and examples for the registered inputs.

### Inspect a test case

Use `--requirement` for the specification line and manifest location.
Use `--case` for the effective JSON manifest alone, with named tests in
their original order, the specification hash, the oracle and open items.
Both lookups check the complete catalog and its specification binding.
Neither runs tests or grants acceptance. A missing case or invalid input
stops the lookup before it emits a manifest.

The [active catalog](../../verification/catalog.json) uses version 2.
Each entry in `test_numbers` is a zero-based position in the `test_ids`
array of the [test register](../../verification/apply_test_numbers.json).
For example, `[2, 0]` selects the third test and then the first. Preserve
that order. The [reader](../../tools/verification_support/catalog.py)
also accepts version 1 catalogs with named tests.

### Change a test mapping

1. Follow the [development workflow](Testing.md) to collect the real test
   IDs. Append new IDs at the end of the register. Keep retired positions.
2. Check `test_registry.length` in the catalog. Only positions below this
   limit are available. An append alone leaves the binding intact. When a
   case needs a new position, review the register diff first, then calculate
   the extended binding with the command below and replace `test_registry`
   in `verification/catalog.json` with the result.
3. Change `test_numbers` in the affected manifests. The specification digest
   belongs in the catalog. Keep it current when the specification changes.
4. Check the expanded case with `--case` and run the complete collection
   check. The register includes retired IDs, so it cannot establish that a
   test still exists. Changes to the inputs require fresh evidence.

This command prints the binding for the entire current register without
writing files. See [section 15.7.1](../specification/SpecRoad_Specification.md)
for the storage and evidence contracts.

```sh
python3 -IB - <<'BINDING'
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path("tools").resolve()))
from verification_support.catalog import registry_binding
from verification_support.common import read_object

register, _ = read_object(Path("verification/apply_test_numbers.json"))
print(json.dumps(registry_binding(register, len(register["test_ids"])), indent=2))
BINDING
```

### Offline package inputs

The [release builder](../../tools/prepare_github_release.py) and packaging
tests share the [pinned language inputs](../../tools/distribution_assets/language_wheels/).
The [wheel reconstruction code](../../tools/language_packaging/wheelhouse.py)
verifies sources, chunks and final wheels for CPython 3.10 through 3.14.
Keep [third-party notices](../../THIRD_PARTY.md) and
[matching sources](../../tools/distribution_assets/gnu-runtime/SOURCES.md)
with the release. Use the shared inputs in place for offline package checks.
Keep them out of synthetic projects that only need Python tools.

### Frozen measurements

Use the [analyzer inventory](Analyzer_Resources.md#versionierter-referenznachweis)
to trace a historical build and the [timing snapshot](Test_Runtime_Measurements.md#eingefrorene-laufzeiten)
to identify imported observations. The [shared reader](../../tools/verification_support/frozen_inputs.py)
checks the file type, size and identity before returning bytes. It rejects
symbolic links, files with multiple hard links and incomplete or concatenated
XZ streams. The two formats have separate size limits and digest rules.

Keep [scheduling estimates](../../verification/ci_runtime_estimates.json)
and the [append-only test register](../../verification/apply_test_numbers.json)
as readable JSON. See the [development workflow](Testing.md) for how current
observations and mandatory tests affect selection.

## Earlier measurement work

Die geordneten Abnahmen für den manuellen Auftrag zu Testoptimierungen und
Profiling stehen unter [Testoptimierungen und Profiling](Test_Optimization_Profiling.md).

Diese portablen Projektregeln ergänzen den bestätigten Implementierungsplan.
Explizite Nutzerentscheidungen und die für den Arbeitsort geltenden AGENTS.md
bleiben maßgeblich. Lokale Konfigurationen, Zugangsdaten und Sitzungskennungen
gehören nicht in das Repository oder in Produkt-Payloads.

## Ein unabhängiger Aufruf je Projektkopie

Für bestehende und künftige Befehle gilt [Spezifikation 1.2](../specification/SpecRoad_Specification.md).
Aufrufe auf derselben Arbeitskopie auch beim Lesen nacheinander ausführen.
Interne Worker sind Teil des einen Aufrufs. Für parallele Entwicklung,
Messungen und Tests getrennte Arbeitskopien verwenden. Konkurrierende
Änderungen können verloren gehen. Bestehende Schutzprüfungen und
Fehlerinjektionen bleiben erhalten.

Jeden neuen CLI-Pfad vor dem ersten Lesen eines aktiven Projekts an die
Aufrufsperre anbinden, auch bei zusätzlichen Quellen und bei der Wiederaufnahme
mit Projektzugriff. Pro physischem Root genügt eine Reservierung. Interne
Phasen dürfen sie weder herabstufen noch lösen. Nur `lock status` beobachtet
die Belegung ohne eigene Reservierung. Hilfen und projektfreie Befehle
brauchen keine. Writer-, Bootstrap- und Work-Schutz bleiben eigenständig.

## Übergabe auf dev

Seit dem 16. Dezember 2026 gilt der [direkte GitHub-Ablauf](Testing.md).
Mehrere Änderungen privat vorbereiten, pro Übergabe einen Commit auf `dev`
pushen und den Start von **Development tests** prüfen. Bei einem Fehler
folgen Korrekturcommit und Anpassung der abhängigen Entwürfe. Der frühere
Apply-/Control-Ablauf bleibt für die Einordnung alter Nachweise dokumentiert.
Die vollständige Regression bleibt manuell.

## Wegweiser

- [Implementierungsplan für SpecRoad 1.2.0](implementation/Release_1.2.0.md) für Freigaben, Laufbelege und Fachreviews
- [Implementierungsplan für SpecRoad 1.1.0](implementation/Release_1.1.0.md) mit Prioritäten und Abnahmen
- [Bedienung von SpecRoad](../../README.md) für Menschen und KI-Agenten
- [Prüfumfang und Speicherverbrauch der Modellvalidierung](Validation_Scope.md)
- [Normative Produktspezifikation](../specification/SpecRoad_Specification.md)
- [Releaseplan 0.2.2](implementation/Release_0.2.2.md)
- [GitHub-Folgearbeiten nach 0.2.0](implementation/GitHub_922.md)
- [Folgeplan für CLI-Codeverweise und Batch-Änderungen](implementation/CLI-915_Code_References_and_Batches.md)
- [Abgeschlossener Implementierungsplan, 999 von 999 Positionen](archive/implementation/SpecRoad_Implementation_Plan.md)
- [Abschluss von 20.n.C und Entscheidung zu den Messungen](archive/history/bundle-908-plan-completion.md)
- [Historische Ausführungsnachweise](archive/history/README.md)

## Lokale Entwicklungsumgebung

Voraussetzungen auf dem Laptop: Git, ein vorhandenes Python ab 3.10 und
[uv](https://docs.astral.sh/uv/getting-started/installation/). Git und uv
sind externe Werkzeuge und keine Python-Pakete in der Dev-Abhängigkeitsgruppe.
Der Aufbau benötigt Netzwerkzugriff, soweit Downloads nicht bereits im Cache
liegen. Im Repository reicht anschließend:

```bash
python3 tools/setup_dev.py
```

Der Befehl installiert die in `.python-versions` aufgeführten Interpreter
3.10, 3.11, 3.12, 3.13 und 3.14 über uv. Die Datei beginnt mit 3.14,
damit uv auch ohne ausdrückliche Versionsangabe 3.14 auswählt. Die zusätzlichen Versionen liegen im
uv-Benutzerverzeichnis, nicht gemeinsam in `.venv`. Anschließend erzeugt er
eine `.venv` mit Python **3.14** oder verwendet eine bereits passende Umgebung.
Er installiert SpecRoad editierbar und die Gruppe `dev` aus `pyproject.toml`
(pytest und pytest-xdist), mit `--link-mode copy`. Wiederholte Aufrufe sind
möglich; eine unpassende oder defekte vorhandene `.venv` wird mit einer
Fehlermeldung erhalten und muss bewusst separat geklärt werden.

uv wird über `PATH` gesucht; auf dem Laptop wird außerdem `~/.local/bin/uv`
gefunden. Der Aufbau verändert weder Shell-Startdateien noch den systemweiten
`python3`-Standard. Er setzt kein `--default`, startet keine Tests und legt
keine lokale Testmatrix an. Für normale lokale Entwicklung und Tests bleibt
die Projektumgebung auf Python 3.14. Die vollständige Versionsmatrix wird
über den manuellen GitHub-CI-Workflow geprüft.

Dev-Chats können bei Bedarf einzelne andere Interpreter direkt verwenden,
ohne die Projektumgebung umzubauen. Falls `uv` nicht auf `PATH` liegt,
verwende dafür `~/.local/bin/uv`:

```bash
uv python list --only-installed
uv python find --managed-python --no-project 3.11
```

Der zweite Befehl gibt den ausführbaren Interpreterpfad aus. Beispielsweise
lässt sich ein bewusst gewähltes Skript ohne Projekt-Synchronisierung so
ausführen:

```bash
python311="$(uv python find --managed-python --no-project 3.11)"
"$python311" mein_skript.py
```

Die zusätzlichen Interpreter erhalten dadurch keine eigene Kopie der
Dev-Pakete. Diese liegen in der regulären `.venv` für Python 3.14.
Die Einrichtung startet keine Tests und ändert keine Dienste.

## Vor einem Entwicklungsauftrag

1. Den aktuellen `dev`-Commit, seinen Entwicklungslauf und die offene
   Pflichtauswahl prüfen. Auch ein fehlgeschlagener Commit ist veröffentlicht.
2. Der [archivierte Plan](archive/implementation/SpecRoad_Implementation_Plan.md)
   endet mit `20.n.C`. Für neue Planarbeit den dazu bestätigten Plan und
   seine nächste Position lesen. Für Wartungsaufträge den betroffenen
   Meilenstein, seine Ergänzungen und die relevanten Anforderungen prüfen.
3. Umfang, Abhängigkeiten und Abnahmen erhalten. Für zusätzliche fachliche
   Detailklärungen gelten SPECROAD-DECISION-1 und der Entscheidungsvertrag.

## Umsetzung und Nachweis

Die [gemeinsamen Planregeln](Plan_Workflow.md) beschreiben die Phasen,
[Testing](Testing.md) die Pflichtauswahl und den GitHub-Nachweis je Commit.
Dev entwickelt Verhaltenstests und führt ausschließlich statische Prüfungen
und Collection durch. Jeder W/R/C-Zustand braucht einen eigenen grünen Lauf.
Reine Dokumentations- und Infrastrukturänderungen außerhalb des Plans bleiben
eigenständige OFF-PLAN-Commits ohne Anrechnung auf den Produktplan.
Die vollständige Regression und die Freigabe bleiben getrennt.

## Verhaltenstests effizient gestalten

Für neue und überarbeitete Tests gelten die [gemeinsamen Regeln für effiziente
Testdaten und Vorbereitung](Testing.md#effiziente-testdaten-und-vorbereitung).
Das kleinste vollständige native Projekt verwenden, das die jeweilige Aussage
trägt. Große Ressourcen gezielt durch vollständige Integrationsreferenzen
abdecken; veränderliche Projektzustände bleiben pro Fall getrennt. Die Regeln
ändern weder fachliche Abnahmen noch die Apply-Auswahl oder Teststartbefugnis.
Der [Testbereich](../../tests/AGENTS.md) verweist auf dieselbe maßgebliche Regelstelle.

## Dokumentation fortschreiben

- **Fortschritt:** Der YAML-Block im Planeinstieg ist die einzige zentrale
  Fortschrittsstelle. Die Checkliste der betroffenen Detailposition wird im
  selben Commit konsistent gepflegt. Erfolgreiche und noch offene Teile einer
  unterbrochenen Folge bleiben getrennt. Geplante Zielwerte eines Bundles sind
  vor erfolgreichem Entwicklungslauf keine bestätigten aktuellen Ergebnisse.
- **Fachlicher Plan:** Umfang, Voraussetzungen und Abnahmen direkt beim Schritt
  ändern. Wiederkehrende allgemeine Regeln an ihrer gemeinsamen Stelle pflegen
  und verlinken; keine Kopien in jedem W/R/C-Abschnitt.
- **Entscheidungen:** Eine notwendige Detailentscheidung erhält einen kurzen
  Beleg mit Lücke, Alternativen, Wahl, Begründung, Befugnis und betroffenen
  Spezifikations-/Planstellen. Normative Spezifikation und aktive Bindungen
  werden weiterhin gemeinsam fortgeschrieben. Ein Beleg ersetzt keine Freigabe.
- **Ausführung:** Ein kurzer eigener Nachweis nennt Quelle, Bundle-/Commit-IDs,
  tatsächlich beobachteten Ausgang und offenen Rest. Umfangreiche Logs bleiben
  in den ursprünglichen Result-Artefakten; sie werden nicht in den aktiven Plan
  kopiert. Vom betroffenen Schritt und vom Nachweisverzeichnis aus verlinken.
- **Erhaltung:** Historische Belege nicht als heutige Regeln oder Erfolge
  umdeuten. Änderungen an der Ablage müssen alle Inhalte, Kennungen, Abnahmen
  und benötigten Verweise erhalten. Keine Löschung allein wegen Dokumentgröße.

Die konkreten Ablageregeln stehen in [Planpflege](implementation/AGENTS.md).

Die [Laufzeitbereinigung der Merge-Tests](archive/technical-notes/Test_Runtime_20261106.md)
dokumentiert die getrennt vorbereitete Testoptimierung und ihre erhaltene Abdeckung.
Die [anschließende Laufzeitbereinigung](archive/technical-notes/Test_Runtime_20261107.md)
beschreibt lokale Journalwert-Wiederverwendung, Release-Testdaten und die
Reihenfolge der unveränderten Apply-Testauswahl.
Die [Fixture-Bereinigung](archive/technical-notes/Test_Fixture_Efficiency_20261107.md)
erweitert kleine native Testdaten auf passende Merge-/Release-Fälle und trennt
die Vorbereitung reiner Eingabeprüfungen von Prüfungen lebender Quellen.

## Bisheriger Control-Betrieb und manuelle Vorbereitung

Das [Test-Profiling](Test_Profiling.md) bereitet ausdrücklich
beauftragte Diagnoseläufe für alle Tests, die langsamsten Tests oder freie
Testauswahlen vor. cProfile, strace und Ressourcenmessungen erhalten eine eigene
SQLite-Datenbank; `status` und `export` starten keine Tests.

Der versionierte [Test-Monitor](Test_Monitor.md) verbindet
mehrere Apply-Ziele, laufbezogene Testphasen und ihre getrennten Laufzeithistorien
in einer lesenden TUI: `python3 tools/test-monitor --all`. Für Skripte:
`python3 tools/test-monitor --all --once --json`. Die Anzeige startet keine Dienste.

Die versionierten [Statushelfer](Status_Helpers.md) zeigen
Apply-Fortschritt, Belegung und gemessene Testlaufzeiten:
`python3 tools/apply_status.py --all` beziehungsweise
`python3 tools/test_time.py -n 10`. Sie wählen standardmäßig die zur aufgerufenen
Kopie gehörende Apply-Linie. Pfadoptionen überschreiben nur die lesenden Quellen.
Eine Freimeldung ist eine Momentaufnahme, keine Reservierung oder Freigabe für
ein ungebundenes Bundle. Die Skripte starten keine Tests oder Dienste.

Control steuert die automatische Folge gebundener Einzelaufträge. Dev betreibt
keine eigene Apply-, Status-, Warte- oder Fortsetzungsschleife. Die alten
Chat-Kurzbefehle S und N bleiben aufgehoben; Testrotation N=3 bleibt bestehen.
Manuelle Entwicklungsarbeit setzt pausiertes/gestopptes Control ohne aktiven
Automatikauftrag voraus. Ein bereits laufendes Apply wird dadurch nicht beendet.

Ist ausdrücklich private Vorbereitung während eines laufenden Apply beauftragt,
bleibt das Ergebnis als solche gekennzeichnet außerhalb von Exchange. Ein
erwarteter Zielstand ist keine bestätigte Result-Bindung. Vor späterer Übergabe
müssen das neue maßgebliche Result, seine vollständigen Vorherbytes und der offene
Rest geprüft, der Commitplan neu gebunden und die fertige PatchHarbor-ZIP nativ
validiert werden. Ein vorbereiteter Arbeitsstand startet weder Dienst noch Apply.

## Lokale Arbeitsabstimmung zwischen Entwicklungs-Chats

Vor der ersten Änderung `CURRENT_WORK.txt` im Root der eigenen Dev-Kopie
prüfen und für die eigene Arbeit anlegen beziehungsweise aktualisieren.
Aufgabe, Entwicklungslinie/Branch, Zeitpunkt, Status und voraussichtlich
betroffene Dateien oder eng abgegrenzte Bereiche nennen. Bei einer zweiten
Entwicklungslinie auch deren vorhandene Notiz lesen, soweit sie zugänglich ist;
Überschneidungen vor der Änderung abstimmen. Eine fremde aktive Notiz nicht
überschreiben. Fehlende oder veraltete Notizen gelten nicht als Freigabe.
Die Notiz ist eine Orientierung und ersetzt weder tatsächliche Diff-/Status-
prüfung noch Sperren, Result-Bindung oder getrennte Apply-Zuständigkeiten.

Die eigene Notiz bei Scopewechsel sowie unmittelbar vor Übergabe, Pause oder
Abschluss aktualisieren; danach offene Arbeit und den aktuellen Status
ausdrücklich benennen. Keine Zugangsdaten oder Session-IDs aufnehmen.
`/CURRENT_WORK.txt` bleibt über `.gitignore` ausgeschlossen und darf weder
in Git noch in Produkt-/Patch-Payloads kopiert werden. Die lokale Datei ist
kein zu commitender Entwicklungsnachweis.


### Aufgabenhistorie mit Zeitstempeln

Zusätzlich `CURRENT_WORK_HISTORY.txt` im Root der eigenen Dev-Kopie führen.
Bei Beginn, Scopewechsel, Übergabe, Pause und Abschluss jeweils einen neuen
Eintrag mit aktuellem ISO-8601-Zeitstempel einschließlich Zeitzone, Anlass und
der vollständigen Aufgabenübersicht aus `CURRENT_WORK.txt` anhängen. Vor dem
Ersetzen einer bisher nicht protokollierten Übersicht auch deren gelesenen
Stand als Übernahme festhalten; der Zeitstempel bezeichnet die Protokollierung,
nicht einen erfundenen früheren Arbeitsbeginn. Erledigte und offene Arbeiten
sowie tatsächlich geprüfte Ergebnisse klar unterscheiden. Bestehende Einträge
nicht überschreiben oder löschen; Fehler durch einen neuen Eintrag korrigieren.
Kein automatisches Nachtragen unbelegter früherer Tätigkeiten.

Beide Dateien bleiben lokale Abstimmungsdaten: `/CURRENT_WORK.txt` und
`/CURRENT_WORK_HISTORY.txt` über `.gitignore` ausschließen, niemals als Payload
oder Entwicklungsnachweis committen. Keine Zugangsdaten, Konfigurationen oder
Session-IDs aufnehmen. Die Historie ersetzt keine Sperre, Git-Historie oder
Apply-Abnahme und bezieht sich ausschließlich auf die eigene Entwicklungslinie.

## Abgewiesene oder überholte Patch-Übergaben

Eine Ablehnung der Übergabe nach Exchange beendet den fachlichen Auftrag nicht.
Ablehnungsgrund, bisherige ZIP, Quell-Result und offene Commitfolge erhalten und
prüfen. Bei belegter bloßer Belegung des richtigen Apply bleibt die vorhandene
ZIP bestehen; Control/Watcher übernehmen das Warten. Kein zweiter Patch für
dasselbe Result und keine eigene Warteschleife im Dev-Chat.

Weicht der maßgebliche native Apply-Zustand inzwischen ab, zunächst dessen neues
vollständiges Result prüfen. Die vorbereiteten Änderungen inhaltlich mit dessen
Snapshot abgleichen und auf dieser Basis erneut vorbereiten: sämtliche Vorherbytes,
alle vier Bindungswerte, exakter Quell-Result-SHA und Korrekturbezug aktualisieren.
Fremde Änderungen erhalten, erfolgreiche Commits nicht wiederholen, alle offenen
IDs/Rollen und Pflichtabnahmen fortführen. Nur Bindungsfelder auszutauschen reicht
nicht. Ein belegter offener Klärungspräfix bleibt bytegleich; keine neue Entscheidung
oder Budgetänderung durch diesen Wiederanlauf. Bei Konflikten ohne fachliche
Befugnis oder unklarem aktuellen Result konkret blockieren.

Anschließend genau eine neue ZIP für dieses neue Result nativ validieren und
atomar nach Exchange übergeben. Bereits veröffentlichte ZIPs und Belege nicht
überschreiben oder löschen. Nach der Übergabe endet der Dev-Turn. Control erteilt
bei erneutem belegtem Zustandswechsel einen neuen gebundenen Einzelauftrag;
kein blindes Wiederholen derselben abgewiesenen Datei. Vorbereitungen während
eines laufenden Apply bleiben ausdrücklich vorläufig außerhalb von Exchange.
Ein noch nicht veröffentlichtes Bundle kann um einen neuen Nutzerauftrag ergänzt
werden; ein veröffentlichtes Bundle benötigt eine neue belegte Folgeübergabe.

## Remote-Testhosts entwickeln

Der ausdrücklich beauftragte Pool gilt ausschließlich für normale Apply-Gates.
[Hostvertrag und Bedienung](Remote_Test_Hosts.md) sind maßgeblich.
Konfiguration, Schlüssel, SSH-Sockets, Messdatenbanken und Host-Arbeitsverzeichnisse
bleiben lokal. Keine Einrichtung oder Dienstaktion als Nebenwirkung eines Bundles.
Testabdeckung und Prioritäten nach den [Testregeln](Testing.md)
erhalten; echte W/R/C-Zustände bleiben getrennt.

## Früherer Bundlebetrieb und expliziter Wiederanlauf

Nutzerauftrag START-CURRENT-685 vom 14. November 2026: Den aktuell priorisierten
Plan einschließlich seiner verlinkten OFF-PLAN-Folge vor jeder Änderung lesen.
Nach Möglichkeit etwa zwei vollständige zusammenhängende W/R/C-Gruppen
vorbereiten. Das ist ein Arbeitsrichtwert; explizite Liefergrenzen wie das erste
einzelne START.W haben Vorrang. Keine künstliche Klärung, neue Scopeerweiterung
oder vorab installierter Endzustand. Jede Stage hat ihr eigenes Apply-Testgate.

Bei Fehlern zuerst den gesamten belegten offenen Rest reparieren und abhängige
Folgezustände anpassen. Erfolgreiche Commits bleiben erhalten. Danach dürfen
bereits geplante neue implementation-Stages angehängt werden. In Format v2
bindet correction_of nur den alten Rest als exakten Präfix; neue IDs müssen
eindeutig sein und dürfen keine abgeschlossenen IDs wiederverwenden. Kein
neuer Klärungspräfix im Anhang; offene Klärungsziele bleiben bytegleich.
Vor Übergabe die neue Gesamtfolge und sämtliche Vorherbytes nativ prüfen.

Der neue Bedienweg `control start --from-current` beginnt auf ausdrücklichen
Betreiberauftrag einen frischen Zyklus vom aktuellen HEAD plus Arbeitsbaum
mit konfigurierten neuen Budgets. Er braucht keine alte Control-Kettenprüfung.
Dev führt diesen Befehl nicht eigenmächtig aus. Der laufende Auftrag behält
seine Grenzen; CI, Watcher, Verhaltenstests und Git-Commits werden nicht in Dev
gestartet. Native Tests und Git bleiben Nachweise, lokale Runtime-Dateien
gehören weder in Git noch in Produkt-Payloads. Aktive CURRENT_WORK-Notizen und
deren lokale Zeitstempel-Historie werden weiterhin zur Dev-Abstimmung gepflegt.

## Weitere Entwicklungseingänge

[Installationsabnahme](Installation_Acceptance.md) · [Technisches Reviewpaket](reviews/Technical_Acceptance.md) · [Reviewbeiträge](reviews/Contributing.md) · [Control-Werkzeuge](control/README.md) · [Entwicklungsarchiv](archive/README.md)
