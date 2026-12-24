# Entwicklungstests auf GitHub

Seit dem 16. Dezember 2026 geht jede Entwicklungsänderung als einzelner
Commit auf `dev` an [Development tests](../../.github/workflows/development.yml).
Dieser Auftrag ersetzt für direkte Entwicklungscommits die frühere Übergabe
nach §2.5.2. Die alten Regeln unten beschreiben den bisherigen Bundleweg.
Am Produkt und am Austauschformat für Anwender ändert sich dadurch nichts.

## Vom Entwurf zum geprüften Commit

1. Den aktuellen Stand von `dev` und das Ergebnis des letzten passenden
   Entwicklungsjobs prüfen. Mehrere zusammengehörige Schritte privat
   vorbereiten. W, R und C sind eigenständige Zustände mit eigenen Tests.
   Vorab nur statisch prüfen und Test-IDs sammeln. Neue IDs am Ende von
   `verification/apply_test_numbers.json` ergänzen. Alte Nummern bleiben fest.
2. Genau einen fachlich vollständigen Commit pushen. Der Commit enthält
   seinen Testplan als Git-Trailer nach einer Leerzeile. Dateinamen und
   Test-IDs dürfen sich als separate Trailer wiederholen. Die Begründung
   erklärt die betroffenen Verträge. Ohne eigenen Grund gilt der Betreff.

   ```text
   ci: verify rotation when carrying a failed selection

   SpecRoad-Test-File: tests/test_apply_commit_plan.py
   SpecRoad-Test-ID: tests/test_apply_thirds.py::test_migration_preserves_all_existing_numbers_and_appends_new_ids
   SpecRoad-Test-Reason: Check the required union and stable registry numbers.
   ```

3. Neue und geänderte `tests/**/test_*.py` kommen vollständig hinzu.
   Für Produktcode, gemeinsame Helfer und entfernte Tests die betroffenen
   noch vorhandenen Regressionen explizit auswählen. Ein leerer Plan,
   ungültige Selektoren und fehlende Test-IDs sperren die Abnahme.
4. Der Push startet auf GitHub automatisch die parallele Auswahl unter
   Ubuntu 24.04 mit CPython 3.14. Sobald der Lauf für die neue SHA läuft,
   endet der Entwicklungsturn. Die Änderungen sind bereits öffentlich.
   Erst ein erfolgreicher Lauf bestätigt sie. Keine zweite Auslösung.
5. Beim nächsten Auftrag Fehler zuerst in einem neuen Commit korrigieren.
   Den offenen Pflichtumfang und die abhängigen privaten Entwürfe mitführen.
   Den nächsten regulären Schritt erst nach Erfolg veröffentlichen.
   Mehrere Commits in einem Push würden Zwischenstände überspringen und
   werden abgewiesen. Keine Historie umschreiben.

## Auswahl, Laufzeiten und Fehler

`tools/development_gate.py` verwendet dieselbe Sammlung, Nummerierung,
Filterung, Vereinigung, parallele Ausführung und unabhängige Nachweisprüfung
wie das bisherige Gate. Die Rotation beginnt nach der letzten erfolgreichen
Gruppe 1 in `d71ccd3a` mit Gruppe 2, danach 0, 1, 2. Die Übernahme in die
Releasehistorie bis `345bd19a` lässt die Testrotation unverändert.

Der erste GitHub-Lauf verwendet den portablen Stand aus
`verification/ci_runtime_estimates.json`. Danach liefert der vorherige Push
den aktuellen Stand. Die langsamsten 20 Prozent der gültig gemessenen Tests
werden abgerundet aus der Rotation herausgenommen. Neue Tests und Tests mit
ungültigem letztem Versuch bleiben wählbar. Jede Pflichtauswahl überstimmt
den Filter. Überschneidungen laufen einmal. Die Übersicht unter **Actions →
Development tests** zeigt Gruppe, Umfang und die geschätzte Testzeit je
Paket. Nach erfolgreicher Abnahme zeigt sie auch die tatsächliche Workerzahl.

### Reviewing verification changes

The development workflow compares the two Git trees. A manifest enters the
collapsed list only when both specification digests match their actual
sources and replacing the single literal digest accounts for the complete
byte change. Any change in names, modes, case data, formatting or binding
remains visible for review. This exception applies only to legacy cases.
Review changes to numbered cases, the catalog index, the number register
and the fixture registry in full. To see the test names and the effective
specification digest, [expand the case](README.md#inspect-a-test-case)
in each checkout. The summary links the complete diff.
Classification has no role in the test selection.

### Verteilung der Entwicklungstests

Der Planungsjob sammelt einmal den gesamten Katalog. Er friert die Auswahl
und die letzten Laufzeiten für diesen Push ein. Standardmäßig plant er
20 parallele Pakete wie bei der manuellen CI, höchstens eines pro Test.
Mit der GitHub-Actions-Repositoryvariablen `SPECROAD_DEV_RUNNERS` lässt sich
die Paketanzahl an die verfügbare Kapazität anpassen (1 bis 256). GitHub
entscheidet, wie viele Jobs gleichzeitig starten. Die übrigen warten auf
freie Runner. Ein einzelner Test bleibt ungeteilt.

Bei den CLI-Schemata prüfen zwei Katalogtests weiterhin alle registrierten
Befehle und ihre Verträge. Die Ausführung der Beispiele und die Prüfung
der tatsächlichen Ergebnisse haben je Befehl eine eigene Test-ID in
`test_schema_catalog_robustness.py` und `test_schema_catalog.py`.
Bei Änderungen am gemeinsamen Vertrag beide Dateien vollständig wählen.
So lassen sich die echten Befehlsaufrufe mit getrennten Arbeitsverzeichnissen
auf die Worker verteilen. Die früheren Gesamtzeiten gehören weiterhin zu
den bisherigen IDs und sind keine Einzelmessungen der neuen Fälle.

Der längste verbleibende Test kommt jeweils zum Worker mit der geringsten
geplanten Last. Bei Gleichstand werden freie Runner zuerst belegt. Für
unbekannte Laufzeiten dient der längste gemessene Test derselben Datei als
Schätzwert. Bei neuen Dateien gilt der obere Median der Dateimaxima,
ohne jede Messung ein Richtwert von fünf Minuten. Schätzwerte bleiben
außerhalb der Messhistorie und des Rotationsfilters. Innerhalb jedes
Pakets verteilt der Planer die erwartete Last auf die Startwarteschlangen
von pytest-xdist. Jeder Runner nutzt seine verfügbaren CPUs bis zum
Workerlimit und führt sein Paket mit `worksteal` aus.

Jeder Job rekonstruiert die Zuordnung mit denselben Quellbytes, Test-IDs,
Laufzeiten, Pflichtfällen, Commit- und Laufkennungen. Nur die tatsächlich
gestarteten Versuche des eigenen Pakets liefern Messungen. Ein fehlerhafter
Versuch verdrängt seinen Vorgänger mit unbekannter Laufzeit. Bei fehlenden
oder ungültigen Zeitdaten gilt das betroffene Paket als ungemessen.
Andere Pakete laufen bei einem Testfehler zu Ende. Der Abschlussjob prüft
alle Belege und die vollständige, überschneidungsfreie Vereinigung erneut.
Fremde, fehlende oder doppelte Tests verhindern die Abnahme. Für einen
erneuten Versuch den gesamten Workflow wiederholen, damit alle Artefakte
zum selben Versuch gehören.

### Nachweise und Fehlerbehandlung

- `dev-plan-<Run>-<Attempt>` und `dev-part-<Run>-<Attempt>-<Paket>` dienen
  dem Austausch zwischen den Jobs. Aufbewahrung ein Tag.

- `dev-state-<Run>-<Attempt>` trägt die letzten Laufzeiten, die
  Rotationsposition und die Pflichtauswahl des Versuchs. Die Laufdaten
  stammen ausschließlich vom Entwicklungsworkflow auf `dev`. Nur ein
  grüner, verifizierter Lauf schaltet weiter. Bei Fehler bleibt die Gruppe
  gleich. Die geänderten Testdateien werden seit dem letzten bestätigten
  Stand ermittelt. Aufbewahrung 90 Tage.
- `dev-evidence-<SHA>-<Attempt>` enthält den konkreten Testplan,
  Auswahl, Paketzuordnung, Beobachtungen und die SQLite-Phasenhistorie je Paket
  sowie bei Erfolg den geprüften Bericht. Auch bei Fehlschlägen werden die
  vorhandenen Daten gesichert. Aufbewahrung 14 Tage.
- Bei fehlendem oder widersprüchlichem Vorgängerbeleg stoppt der Lauf.
  Zuerst den betroffenen Lauf und seine Artefakte untersuchen. Nach einem
  Infrastrukturfehler vor der Übergabe des Zustands den betroffenen Lauf
  wiederherstellen. Keine Gruppe raten und keinen Test als bestanden werten.
- Dieser Teilnachweis ist getrennt von der
  [manuellen Vollregression](CI_Packages.md) für CPython 3.10–3.14.
  Nur die Entwicklungsauswahl startet automatisch auf `dev`. Weder
  der Releaseablauf noch die vollständige Matrix werden dabei ausgelöst.

## Effiziente Testdaten und Vorbereitung

Nutzerauftrag vom 7. November 2026: Diese Regeln gelten für neue Tests und die
Überarbeitung vorhandener Tests. Fachliche Abnahmen, TD-001, stabile IDs,
die Ausführung auf GitHub und die vollständige Pflichtauswahl bleiben maßgeblich.

1. **Kleinste vollständige native Daten.** Nur die Artefakte, Registereinträge
   und Ressourcen aufbauen, die der geprüfte Fall benötigt. Kleine Daten laufen
   durch echte Parser, Validatoren und den beauftragten Schreib-/Lesepfad.
   Größen-, Vollständigkeits-, Sprachregister-, Archiv- und Integrationsfälle
   behalten ihre jeweils erforderlichen vollständigen Daten. Vor einer
   Verkleinerung konkret benennen, welche vollständigen Referenzfälle bestehen
   bleiben; keine Validatoren oder erforderlichen Services durch Erfolg ersetzen.
2. **Gezielte Vorbereitung.** Eingabesyntax, Hash-/Optionsfehler und andere
   Prüfungen vor Quellenzugriff brauchen keine wiederholte vollständige
   Publikation oder Zielprüfung als Fixture. Basisplan, aktuelle Quellen und
   vorbereitete Zielergebnisse getrennt bereitstellen; jeder Test fordert nur
   seine tatsächlich erforderliche Stufe an. Gültige Ausgangsdaten weiterhin
   mit den nativen Erzeugern gewinnen und die erwartete Fehlerklasse erhalten.
3. **Unveränderliche Vorlagen, getrennte Zustände.** Einmal pro Modul/Worker
   erzeugte Bytefolgen dürfen reine Eingabevarianten versorgen. Veränderliche
   Dictionaries daraus je Test frisch dekodieren. Schreib-, Quellenwechsel-,
   Autoritäts-, Lock- und Recoverytests bekommen eigene Projekte und aktuelle
   Bindungen. Keine veränderlichen Verzeichnisse, Testakteure, Dateideskriptoren,
   Freigaben oder Ergebnisse einer Live-Prüfung zwischen Fällen teilen.
4. **Abdeckung sichtbar erhalten.** Vorhandene Test-IDs, Parametervarianten,
   Fehlerfälle, Assertions und relevante Integration erhalten. Echte
   Prozessabbrüche, Neustarts, Dateieffekte und Aktualitätsprüfungen bleiben,
   wenn sie Teil der Aussage sind. Dauerhafte Speicherung und Testgates nicht
   zur Beschleunigung abschwächen. Reine Fixture-Refactorings benötigen keine
   künstlichen Produkttests, die nur ihre interne Struktur spiegeln.
5. **Nach vorhandenen Messungen priorisieren.** Quelle, Zeitpunkt, Workerzahl,
   Testauswahl und Setup/Call/Teardown berücksichtigen. Neben einzelnen
   Ausreißern auch die summierte Zeit einer Testfamilie ansehen; Vorbereitung
   innerhalb des Testkörpers erscheint unter Call. Summierte Workerzeit ist
   keine Wartezeit. Unterschiedliche Auswahlen sind kein direkter Benchmark.
   Neue Geschwindigkeitsbehauptungen erst aus tatsächlichen Messungen des jeweiligen Gates
   ableiten; historische Werte weder löschen noch durch Schätzwerte ersetzen.

Änderungen an gemeinsam genutzten Helfern erhalten eine begründete Pflichtauswahl
der betroffenen Aufrufer einschließlich ihrer unveränderten Integrationsreferenzen.
Produktseitige Caches sind eine gesondert zu begründende Änderung: Der Nutzen
muss belegt sein, Schlüssel müssen die tatsächlichen unveränderlichen Eingaben
binden, und alle erforderlichen aktuellen Datei-/Autoritätsprüfungen bleiben.
Diese Regeln erlauben keine zusätzlichen Dev-Testläufe, CI-Starts oder Dienste.

## Historical delivery procedures

The following sections preserve the earlier Apply, Control and bundle workflows.
For direct development today, use the [GitHub procedure](#vom-entwurf-zum-geprüften-commit)
and the [fixture policy](#effiziente-testdaten-und-vorbereitung) above.

## Bisheriger Bundleweg unter APPLY-ONLY-535

Verbindliche Nutzeranweisung vom 1. November 2026; Spezifikation 2.5.2.
Dev schreibt Code und Tests und bereitet echte aufeinanderfolgende
Commitzustände vor. Es führt keine Tests aus. Statische Prüfung, Syntax,
reine Collection und native Paketvalidierung sind erlaubt, aber kein
Verhaltenstest-Erfolg. Die nachfolgenden historischen Abschnitte erklären
ältere Werkzeuge und Nachweise und erteilen keine Dev-Testfreigabe.

## Getrennte Entwicklungslinien und Laufzeithistorien

Nutzerauftrag vom 8. November 2026: Jede unabhängige Entwicklungslinie besitzt
ihren eigenen Exchange und ihre eigene dauerhafte Laufzeitdatenbank. Die
Lesewerkzeuge der jeweiligen Dev-Linie und ihr Apply verwenden denselben
Speicher; andere Linien übernehmen keine neuen Versuche aus diesem Speicher.
Bestehende Historien und Seeds werden weder gelöscht noch als neue Messung
umgedeutet. Die nummerierte Rotation und die Pflichtauswahl bleiben erhalten.

Die Policy `database: "patchharbor-exchange"` löst das Ziel aus der lokalen
`.patchharbor/config.json` des ausführenden Repositorys auf. Im dort explizit
konfigurierten Exchange heißt die Datei `specroad-test-runtime-history.sqlite3`.
Ein fehlendes, fehlerhaftes oder unsicheres Ziel einer registrierten Apply-Kopie
ist ein Fehler; es gibt keinen Rückgriff auf den Exchange einer anderen Linie.
Schreiber, Auswahlfilter und Export von CI-Laufzeiten verwenden dieselbe
Pfadauflösung. Ein Wechsel während eines Laufs darf kein erfolgreiches Gate
begründen. Absolute lokale Konfigurationen gehören nicht in Patch-Payloads.

Eigenständige unregistrierte Test-/CI-Kopien ohne lokale Exchange-Konfiguration
verwenden ihren eigenen `build/test-runtime-history.sqlite3`-Speicher. Damit
benötigt die manuell gestartete CI keine Host-Registrierung. Die vorhandenen
Policies für einen festen historischen Exchange oder den build-Speicher bleiben
lesbar und behalten ihre ursprünglichen Pfade. Eine neue Policy verändert keine
bereits laufende Ausführung und ist erst nach gebundenem Apply wirksam.

## Testplan für jeden Commit

Jeder Zustand erhält eine eigene eindeutige Commit-ID und einen Plan:

```json
{
  "format_version": 1,
  "commit_id": "15.n.R",
  "test_ids": [],
  "test_files": ["tests/test_transport_outbound.py"],
  "reason": "Geänderte Exportverträge und ihre Fehlerfälle vollständig prüfen"
}
```

`test_ids` bezeichnet exakte native Testidentitäten aus der Collection;
alte unittest-Identitäten bleiben erhalten. `test_files` wählt vollständige
Testdateien einschließlich aller gesammelten Varianten. Unbekannte IDs,
fehlende Dateien und leere Pflichtauswahlen werden abgelehnt. Neue oder
geänderte Testdateien müssen vollständig enthalten sein; der Stage-Builder
ergänzt sie automatisch. Für Änderungen an Helfern und Produktcode ergänzt
Dev eine begründete Auswahl aller notwendigen betroffenen Prüfungen.

Bei expliziten Dateilöschungen gilt zusätzlich der [gebundene Löschvertrag](Apply_Commit_Deletions.md). Entfernte Testdateien werden durch begründete noch vorhandene Pflichtregressionen abgedeckt; ihre historischen Testnummern bleiben erhalten.

Die tatsächliche Testanzahl wird im Apply aus der vollständigen Collection
ermittelt. Kein im Dev geschätzter Zähler ersetzt den exakten Mengennachweis.

## Apply-Gate

```sh
.venv/bin/python -I -B tools/run_apply_tests.py \
  --test-plan "$specroad_commit_test_plan" \
  --commit-id "$specroad_commit_id" \
  --outdir "$specroad_fresh_gate_directory"
```

`verification/apply_commit_policy.json` verlangt bei neuen Ständen einen
Testplan. Alte Fixtures/Results ohne diese Policy behalten ihren alten
Vertrag; bereits veröffentlichte Bundles werden nicht umgeschrieben.

Die Menge lautet: **gefilterte fällige N=3-Gruppe vereinigt mit Pflichtauswahl**.
Nummern und Rotationsanker in `verification/apply_test_numbers.json` bleiben
append-only. Nur echte erfolgreiche Commits schalten die First-Parent-
Rotation weiter. Der globale aktuelle Laufzeitfilter entfernt die langsamsten
`floor(gültig gemessene aktuelle Tests / 5)` aus der Rotationsgruppe;
unbekannte/ungültige Messungen bleiben zugelassen. Pflichtauswahl überstimmt
Filter und Gruppe. Überlappungen laufen einmal pro Commit. Jeder andere
Commitzustand erhält sein eigenes Gate. Kein zusätzlicher Schlusslauf.

Alle ausgewählten Tests laufen mit hostabhängigen xdist-Workern und `--dist worksteal` gemäß dem folgenden Abschnitt.
Die vorhandene automatische SQLite-Messung speichert Setup/Call/Teardown
sofort dauerhaft, auch für zusätzlich aufgenommene langsame Pflichttests.
Historie, Seeds und bestehende Messwerte werden nicht gelöscht. Der neueste
Versuch bleibt maßgeblich; ein ungültiger neuer Versuch fällt nicht auf alte
Erfolge zurück. Eine neue Messung ändert nicht die bereits gebundene Auswahl.

`selection.json` Format 4, Auswahlbindung v5 mit Host-Ressourcen und
`stable_modulo_partition_with_latest_runtime_filter_and_required_tests`
weisen den genauen Quellstand, HEAD, Commit-ID, Pflichtplan, Snapshot,
Testnummern, Vereinigungsmenge, zusätzlich aufgenommene und wieder zugelassene
langsame Tests nach. `full_suite_passed` bleibt `null`.
`tools/verify_apply_commit.py` prüft diesen Nachweis unabhängig erneut,
ohne Tests auszuführen. Fehler, Skips, fehlende Tests, veränderte Daten oder
fehlende Messphasen erlauben keinen Commit.

## Worker und CPU-Priorität — HOST-WORKERS-537

Jeder Rechner und jeder CI-Job nutzt seine eigenen verfügbaren logischen CPUs:
`Worker = min(CPU-Kapazität, --worker-limit)`, Standardgrenze **12**
gemäß ausdrücklichem Nutzerauftrag vom 13. November 2026.
CPU-Affinität und Linux-cgroup-Quoten werden berücksichtigt. Ein CPU-Anteil
unter eins ergibt einen xdist-Worker. Es gibt keinen zusätzlichen seriellen
Durchlauf. Eine vorhandene `--workers`-Angabe ist eine weitere Obergrenze;
`auto` bedeutet automatische Ermittlung. `PYTEST_XDIST_AUTO_NUM_WORKERS`
überschreibt diese Projektpolicy nicht. Die Grenze zählt Worker pro Lauf,
nicht alle Prozesse des Rechners. Test-Unterläufe erben einen Worker als
Grenze gegen rekursive Vervielfachung; produktive Unterprozesse erben Nice.

Der Controller und seine Worker laufen unter POSIX mindestens mit Nice **+10**.
Ein höherer Nice-Wert bedeutet niedrigere CPU-Priorität. Ein bereits vorhandenes
Nice +15 bleibt daher +15. Fehlende Prioritätsunterstützung verhindert den
Teststart. Nice begrenzt weder RAM noch Festplattenlast und garantiert keine
vollständige Auslastung, etwa wenn zuletzt nur ein langer Test übrig ist.

`--worker-limit` steht bei `run_apply_tests.py`, `run_selected_tests.py`,
`run_tests.py`, `run_ci_tests.py`, `measure_test_runtimes.py` und den
`ci_packages.py plan/run`-Unterbefehlen zur Verfügung. Positive Ganzzahl,
keine Null als Sonderwert. Beispiele (Ausführung nur nach geltender Freigabe):

```sh
# Sechs Worker höchstens; auf einem Vier-CPU-Host tatsächlich vier:
.venv/bin/python -I -B tools/run_apply_tests.py --worker-limit 6 \
  --test-plan "$specroad_commit_test_plan" --commit-id "$specroad_commit_id" \
  --outdir "$specroad_fresh_gate_directory"
# Mehr als zehn erlauben; niemals mehr als die verfügbare CPU-Kapazität:
.venv/bin/python -I -B tools/run_tests.py --worker-limit 24
```

Der Bundle-Entrypoint nutzt ohne Zusatzkonfiguration die Standardgrenze 12.
Die manuelle CI behält ihre separat explizit übergebene Grenze 10 im Eingabefeld `worker_limit`.
Der Planer schätzt mit seinen Ressourcen; jeder Testjob ermittelt seine eigene
Zahl und weist eine entsprechend angepasste Paketschätzung aus. Jobs dürfen
mehr oder weniger CPUs als der Planer haben. Der Aggregator prüft ihre
einzelnen Nachweise. Frühere Vier-Worker-Nachweise bleiben historisch.
Die nachfolgenden älteren Vier-Worker-Anleitungen werden dadurch ersetzt.

## Bundles und Korrekturen

Siehe [Apply-Commitpläne](Apply_Commit_Plans.md). Ein gemeinsamer Entrypoint
stellt jeden Zustand erst nach dem vorherigen erfolgreichen Commit her.
Bei Fehlern endet das Bundle. Erfolgreiche Commits, Index und aktuelle
Dateien bleiben erhalten. Der vollständige Rest steht maschinenlesbar im
PatchHarbor-Ausführungslog und damit im Result. Kein Modell ist beim
Ausführen, Messen oder Committen beteiligt. Das Korrekturbundle bindet das
neue Fehler-Result und führt die offenen Commit-IDs fort.

## Manuelle Tests und CI

Nur ein gesonderter ausdrücklicher Nutzerauftrag erlaubt einen manuellen
Testlauf in Dev, etwa eine volle Suite oder eine Nachholmessung. Die
vorhandenen Starter bleiben dafür verfügbar. `run_selected_tests.py` ist
kein normaler Entwicklungsschritt mehr. Manuelle Auswahlen sind ungefiltert
und messen ebenfalls. Collection allein startet keine Testkörper.

Die vollständige GitHub-Regression startet ausschließlich manuell über
`workflow_dispatch`. Alle Tests laufen über die bestehende zeitgewichtete Paketmatrix
auf CPython 3.10–3.14. Die Entwicklungsauswahl startet keine Vollsuite
zur Messung. Die Anleitungen in [CI_Packages.md](CI_Packages.md) gelten weiter.

## Historische Infrastruktur und Nachweise

Die folgenden älteren Beschreibungen dokumentieren frühere Teststrategien.
Bei Aussagen zu Dev-/Apply-Umfang gilt ausschließlich die obige Regel.

# SpecRoad: parallele Testentwicklung

## Einrichtung und Aufrufe

Die Gruppe `dev` in `pyproject.toml` fixiert pytest 9.0.2 und pytest-xdist 3.8.0.
Das sind bewusst gewählte Versionen, keine Behauptung der jeweils neuesten Version.
Der Core und seine portablen Distributionen enthalten diese Abhängigkeiten nicht.
Ein vollständiges transitive Lockfile wird damit noch nicht behauptet.

```sh
uv venv --python python3 --no-python-downloads .venv
uv pip install --python .venv/bin/python --link-mode copy --group dev
.venv/bin/python -m pytest -n 4 tests/test_core.py
```

Eine vorhandene `.venv` nicht löschen oder blind neu erstellen; nur die Installation der
Entwicklungsgruppe wiederholen. `--link-mode copy` vermeidet Hardlink-Installation unter
PRoot. Der Runner nutzt niemals `-S`; isolierte Tests des abhängigkeitfreien Core weiterhin
schon. Die Testausführung selbst installiert nichts und braucht kein Netzwerk. Nur die
vorherige Abhängigkeitsinstallation benötigt verfügbare Pakete oder einen gefüllten Cache.

Lokal gilt seit dem 21. September 2026 der Standard von vier Workern.
Sowohl in der Codex-Entwicklung als auch im PatchHarbor-Apply laufen alle
Zwischenstände ausschließlich parallel, einschließlich des letzten Zustands.
Nur explizites `auto` lässt xdist die Workerzahl bestimmen. Explizite Zahlen und
`PYTEST_XDIST_AUTO_NUM_WORKERS` erlauben die Anpassung an vorhandene CPU-/Speicherressourcen.
Es gibt keinen stillen seriellen Fallback, keine automatische Wiederholung abgestürzter
Worker und keinen eigenen SpecRoad-Scheduler. Ein schnellerer Lauf ist nicht garantiert;
Prozessstart und parallele Unterprozesse verursachen ebenfalls Aufwand.

## Katalog und Nachweise

Der vollständige Runner erhebt die tatsächlich gesammelte Testmenge und bindet sie an
alle 730 Manifeste, Spezifikationsbytes, Quellstand, Laufzeit und Ausführungskonfiguration.
Alte unittest-Kennungen bleiben erhalten. Native pytest-Funktionen verwenden ihre nodeid.
Die Manifeste wechseln zu `specroad-dev-pytest-v1`; historische unittest-Nachweise werden
nicht umgeschrieben und sind durch die geänderte Manifestbindung nicht mehr aktuell.

Ein Auftrag schreibt optional mit `--evidence build/<eindeutiger-name>.json` genau einen
gebundenen Bericht. Nur der Controller veröffentlicht; Worker schreiben keine gemeinsame
Datei. Bestehende Ziele werden nicht überschrieben. Tests auf Teilmengen, leere oder
abweichende Worker-Sammlungen, fehlende Tests, Collection-Fehler, Setup-/Teardown-Fehler,
Untertestfehler und Worker-Abbrüche ergeben keinen bestandenen vollständigen Nachweis.
Auch Skip/XFail/Unexpected Success sind im vollständigen Gate kein Erfolg.
`--observations` liefert zusätzlich die maschinenlesbare Sammlung und Worker-Zuordnung.

Ein grüner Entwicklungsbericht ist keine Releasefreigabe. Der Status der Requirements
wird durch die Testmigration nicht künstlich erhöht.

## Audit des Ausgangsstands

Basis: Result `specroad_Result_083543_0915_2e6e8b.zip`, sauberer HEAD
`1a187870ffd987225057d506f828e438951e8bd9`, 292 vorhandene Tests.
Die Prüfung fand pro Test private temporäre Projekt-/Buildverzeichnisse, kontrollierte
Core-Unterprozesse und kontextgebundene Mocks statt gemeinsamer fester Arbeitsdateien.
Die unittest-Syntax bleibt nutzbar. Threads werden für die Suite nicht eingeführt.

Ein konkreter Isolationsfehler wurde behoben: Der dynamisch geladene Build-Helfer ließ
`sys.path`-Einträge im Testprozess zurück. Sein Import stellt nun den vorherigen Zustand
wieder her. Eine automatische, pro Test laufende Wächter-Fixture erkennt und restauriert
liegengebliebene Änderungen an Arbeitsverzeichnis, Umgebung, Suchpfad und globalem Zufall.
Sie macht eine unerlaubte Änderung sichtbar, statt sie still zu entschuldigen. Eine
verschwundene aktuelle Arbeitsdirectory wird ebenfalls sicher verlassen.

Die vorhandenen PRoot-sicheren Kopier- und Symlinkregressionen bleiben erhalten.
Tests dürfen ausschließlich eigene Verzeichnisse aufräumen. Neue Tests dürfen keine
festen gemeinsam verwendeten Dateinamen, Ports oder sonstigen externen Ressourcen
beanspruchen. Session-/Modul-Fixtures wären pro Worker zu beurteilen und wären keine
prozessübergreifenden Singletons.

## Verifikationsgrenzen

Der Patch prüft Zwischenstände einzeln. Die Entwicklungsumgebung liefert nur
gezielte parallele Ergebnisse; das spätere Apply-Protokoll belegt die dortige
vollständige parallele Suite vor jedem Commit.
Maßgeblich sind diese Protokolle
und die zugehörigen aktuellen Berichte; diese Anleitung ist kein Ausführungsnachweis.
Ein lokaler CPython-Lauf ist kein Nachweis für Pixel/PRoot
oder die ganze CI-Matrix. Keine pauschale Behauptung über alle zukünftigen Tests.

Automatisiert werden ausschließlich Verhalten und maschinenlesbare Datenverträge geprüft.
Keine Tests auf Konsolentexte, Farben, Layout oder Dokumentation; Doctests und fremde
Plugin-Autoloads sind deaktiviert. Die farbige Produktdarstellung bleibt unverändert.
Es werden keine künstlichen Test- oder Suite-Timeouts eingeführt.

## Primärquellen

- https://docs.pytest.org/en/stable/how-to/unittest.html
- https://pytest-xdist.readthedocs.io/en/stable/distribution.html
- https://pytest-xdist.readthedocs.io/en/stable/how-it-works.html
- https://docs.astral.sh/uv/pip/packages/

## CI-Referenz und Abbruchregressionen

`tools/compare_test_runs.py` vergleicht bereits entstandene Berichte. Es verteilt selbst
keine Tests. Die Berichte müssen unabhängige Run-IDs, identische Eingangsbindungen,
identische Testmengen und Identitäten sowie ausschließlich bestandene Ergebnisse haben.
Unterschiedliche Worker-Zuordnung ist erlaubt; fehlende oder doppelte Tests sind es nicht.

Der Workflow `.github/workflows/behavior.yml` ruft in GitHub Actions
`tools/run_ci_tests.py --outdir <frisches-Verzeichnis>` auf. Er führt je Python-
Version ausschließlich die vollständige Suite parallel aus. Der lokale Apply
führt ebenfalls genau einen vollständigen parallelen Lauf je Zwischenstand aus.
Der jeweilige Lauf muss vor dem Commit erfolgreich sein.

Die Python-Matrix 3.10–3.14 läuft im ausschließlich manuell gestarteten Workflow.
Erst der exakt gebundene tatsächliche Workflowlauf kann den CI-Erfolg bestätigen. Ein lokaler paralleler Testlauf genügt
nicht als Nachweis der plattformübergreifenden Abnahme.

Historisch verglich die Migrations-Abnahme seriell/2/4/auto mit verschiedenen
Hash-Seeds. Diese historischen Vergleiche sind keine aktuelle Ausführungsregel.

Regressionsfälle starten absichtlich eigene pytest-Prozesse mit lokalen Mini-Fixtures:
ein absichtlicher Worker-Absturz, unterschiedliche Worker-Sammlungen, Collection-Fehler,
Setup-/Teardown-Fehler, Skip/XFail/Unexpected Success sowie fehlgeschlagene/übersprungene
unittest-Untertests. Die Prüfung wertet ausschließlich strukturierte Ergebnisse und
Exitcodes aus. Diese kleinen Framework-Regressionsfälle benötigen ebenfalls xdist.
Fehlende Abhängigkeiten führen zu Fehlern, niemals zu Skips.

## Historische OFF-PLAN-Commitfolge der pytest-Migration

| Kennung | Zweck |
|---|---|
| TEST-PARALLEL.a.W | Entwicklungsabhängigkeiten und serielle pytest-Sammlung |
| TEST-PARALLEL.a.R | Prozessisolation einschließlich tatsächlichem Build-Import-Leak |
| TEST-PARALLEL.a.C | Gemeinsamer isolierter Builder-Import |
| TEST-PARALLEL.b.W | pytest-Runner und controllergebundene Evidence |
| TEST-PARALLEL.b.R | Strenge Fehler-/Vollständigkeitsprüfung mit realen pytest-Prozessen |
| TEST-PARALLEL.b.C | Reine Ergebnisbuchhaltung von Framework-Hooks trennen |
| TEST-PARALLEL.c.W | Paralleler Standard, serieller CI-Referenzlauf, TD-002 |
| TEST-PARALLEL.c.R | Parallel-/Abbruchregressionen und fachlicher Laufvergleich |
| TEST-PARALLEL.c.C | Gemeinsame Prozessstart-Policy und konsolidierte Anleitung |

Alle 292 ursprünglichen Verhaltenstests bleiben vorhanden. Hinzu kommen 55 Tests zur
Isolation, Framework-Integration und Nachweisprüfung, insgesamt 347 gesammelte Tests.
Untertests werden ihren übergeordneten Testfällen zugeordnet und nicht als zusätzliche
Plan- oder Requirement-Abdeckung hochgezählt. Keine neuen Produkt-Planpositionen.


## Historische Testauswahl

Die frühere fachbezogene Apply-Auswahl und die am 15. Oktober 2026 eingeführte
Gerade/Ungerade-Rotation sind historische Verfahren. Ab Bundle 295 gilt die
oben beschriebene Drittelrotation.
`run_selected_tests.py` bleibt das Hilfsmittel für gezielte Entwicklungstests.

## Isolierte Framework-Testprojekte — Korrekturbundle 538

Die Workerpolicy gehört zur aktuellen pytest-Projektwurzel (`config.rootpath`).
Ein aus SpecRoad importierter Backend-Code überträgt die Produktionspolicy
nicht auf ein separates temporäres Testprojekt ohne diese Policydatei.
Solche kleinen Framework-Fixtures können gezielt historische serielle oder
parallele Modi und Fehlerfälle prüfen. Ein Fixture mit eigener Policydatei
wendet diese dagegen an, einschließlich Workergrenze, Nice und Messnachweis.
Der normale SpecRoad-Apply-/CI-Lauf behält seine aktivierte Hostpolicy;
seine vollständigen Gates prüfen weiterhin die gebundenen Ressourcen.
Ein einzelner xdist-Worker ist für einen Ein-CPU-Host zulässig und führt
keinen zusätzlichen seriellen Lauf aus. Null und ungültige Workerwerte
bleiben unzulässig.

## Optionale SSH-Testhosts

Für normale Apply-Läufe gilt der [Hostpool-Vertrag](Remote_Test_Hosts.md).
Neue Host-/Scheduler-Tests verwenden kleine synthetische Projekte, injizierbare
Transporte und mindestens einen echten execnet-Proxy-/Workerpfad. Sie benötigen
keine externen Credentials und richten keine echten Hosts ein. Neue Hostfälle
müssen verlorene/veränderte Messungen, unveränderte Auswahl und fehlgeschlagenen
Worker nachweisen. Geschwindigkeitsannahmen dürfen keine Zeitbelege ersetzen.
CI behält seine vorhandene Ausführung; Entwickler führen keine Testkörper aus.

Lokale Testläufe speichern ebenfalls Host und exakten Umgebungsfingerabdruck.
[Hostzuordnung, erhaltene Historie und Fehlergrenzen](Remote_Test_Hosts.md#lokale-laufe-ohne-hostpool).
