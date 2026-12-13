# Laufzeitgewichtete manuelle CI

Der manuelle GitHub-Workflow setzt Spezifikation 2.5.1 um. Jeder Runner plant
mit der bei ihm verfügbaren und durch `worker_limit` begrenzten CPU-Anzahl.
Die Paketjobs führen die Tests mit pytest-xdist und `worksteal` aus.

## Ablauf

Der Benutzer startet `behavior.yml` manuell auf `dev` für die Entwicklung oder
auf `main` für den veröffentlichten Stand. Ohne `commit_sha` wird der Commit
des Workflowstarts geprüft. Eine ausdrücklich angegebene SHA muss vom gewählten
Branch erreichbar sein. Testpakete und Ergebnisberichte sind an diesen Branch
gebunden. Für einen Release-Lauf liest `tools/watch_bundle_ci.py --branch main`
die Nachweise. Der Selektor bindet Testcommit und Workflowcommit und wählt den Runner.

1. Jede Python-Version sammelt ihren vollständigen aktuellen Testbestand,
   liest `verification/ci_runtime_estimates.json` und erzeugt ihren eigenen Plan.
2. Die Matrixprüfung verlangt alle fünf konsistent gebundenen Pläne. Sie
   erzeugt automatisch die benötigten Kombinationen aus Python und Paket.
3. Jeder Paketjob prüft die vollständige Collection erneut, führt ausschließlich
   seine exakten Testidentitäten mit hostabhängigen Worksteal-Workern aus und schreibt
   einen Teilbericht. Kein N=3 und kein Langsamtest-Ausschluss in CI.
4. Je Python-Version werden alle Pakete geprüft und zusammengeführt. Die
   ursprünglichen Belege und der Plan bleiben im vollständigen Artefakt.
   Fehlende, doppelte, anders gebundene oder nicht bestandene Tests sind Fehler.
5. Der bestehende CI-Beobachter akzeptiert vollständige neue Nachweise erst
   nach erneuter Prüfung dieser Zusammenführung. Alte Reports bleiben lesbar.

Paketanzahl und Zuordnung werden für jeden Lauf neu berechnet. Anfangswerte:
180 Minuten Ziel, davon 15 Minuten Vorbereitung/Abschluss, Faktor 1,5 auf
gemessene Einzelzeiten und 300 Sekunden Ersatzwert vor Faktor für unbekannte
oder ungültige aktuelle Werte. Die längsten Tests werden zuerst verteilt.
Zusätzlich wird die anfängliche Aufteilung von xdist 3.8.0 in gleich große
Warteschlangen berücksichtigt. Die eigentliche Ausführung und spätere
Umverteilung erledigt ausschließlich xdist. Gruppen mit gemeinsamen Fixtures
können zusätzliche Vorbereitungszeit verursachen; diese steckt in den
beobachteten Phasen und der Reserve. Es gibt keine Testabhängigkeit auf
eine frühere Ausführung eines anderen Tests.

Sobald ein einzelner Test mit Reserve und Vorbereitung mehr als 180 Minuten
benötigt, erhält er automatisch einen eigenen Job mit dem Zusatz
`(single long test)`. Seine geschätzte Ausführung darf höchstens 300 Minuten,
der gesamte Job einschließlich Vorbereitung höchstens 330 Minuten dauern.
Diese Einzeljobs zählen zu den 51 Paketen je Python-Version. Die gemeinsame
Matrix enthält höchstens 256 Testjobs, von denen bis zu 20 gleichzeitig laufen.
Die unveränderten Testschritt- und Job-Timeouts lassen Zeit zur Artefaktsicherung.

Unter **Actions → Full regression (manual) → Summary** zeigt jeder
Planungsjob die Test- und Paketanzahl, die IDs der Langläuferpakete und die
Zahl der Tests mit Ersatzschätzung. Für die fünf längsten Einzeltests stehen
die gemessene Zeit, die Schätzung mit Reserve und die zugeordnete Paketnummer
nebeneinander. Fehlt ein Messwert, erscheint `unknown`. Überschreitet die
Planung eine Zeit- oder Matrixgrenze, zeigt sie den Grund und die betroffenen
Laufzeitdaten. Erst ein vollständiger Paketplan ermöglicht die Ausführung.

## Vorhandene Laufzeiten verwenden

Jeder normale Dev-/Apply-Test schreibt bereits beim ersten Lauf die nativen
Phasen dauerhaft in die gemeinsame Exchange-Datenbank. Hierfür braucht es
keinen zusätzlichen Messlauf. Der Planer verwendet einen transportablen Export,
weil GitHub auf diese lokale Datenbank nicht zugreifen kann. Ein neuer Export
ist Teil einer bewusst geprüften Repositoryänderung, kein Seiteneffekt von
Testläufen. Bereits gemessene Tests werden zum Export nicht erneut ausgeführt.

Mit einem aktuellen reinen Collection-Bericht und einem neuen Ausgabepfad:

```sh
.venv/bin/python -I -B tools/ci_packages.py export \
  --database ../exchange/specroad-test-runtime-history.sqlite3 \
  --catalog build/current-catalog.json --output build/ci-runtime-estimates.json
```

Die Datenbankformate 1 bis 3 werden lesend unterstützt. Den geprüften Export bei einer Bundle-Erstellung als
`verification/ci_runtime_estimates.json` übernehmen. Das Werkzeug überschreibt
keine vorhandene Datei. Es liest SQLite konsistent und ohne Schreibzugriff.
Ein jüngerer fehlgeschlagener oder unvollständiger Versuch erzeugt einen
unbekannten Wert, niemals einen Rückgriff auf alten Erfolg. Veraltete Exporte
verhindern keine neuen Tests: diese werden vorsichtig geschätzt und können
automatisch zusätzliche Pakete erzeugen. Exportalter und Anzahl unbekannter
Werte sind aus Plan und Export prüfbar.

Die CI speichert je Paket `runtime-history.sqlite3`, auch mit unvollständigen
Versuchen, und die vorhandenen JSON-Berichte als Artefakt. Die Historie wird
während der Tests phasenweise gespeichert; nach dem Testschritt entsteht per
SQLite-Backup eine konsistente Kopie. Bei komplettem Runnerverlust kann kein
Upload garantiert werden. Artefakte bleiben 14 Tage verfügbar. Sie verändern
die lokale Datenbank und den versionierten Export nicht automatisch.
Vergleiche zur Kalibrierung müssen Python-Version, Workerzahl, Plattform und
Testidentität berücksichtigen; lokale und GitHub-Zeiten sind nicht identisch.

## Validierung und Betrieb

Paketplan und jeder Teilbericht binden Test-/Workflow-SHA, Python-Version,
Run-ID, Attempt, Quell-, Spezifikations- und Kataloghash. Der Planhash bindet
Regeln, Messbasis und exakte Zuordnung. Ein Hash authentifiziert keinen fremden
Ersteller; dies sind lokale Entwicklungsnachweise aus dem vertrauten Workflow.
Ein fehlgeschlagenes Paket wird nicht automatisch wiederholt. Für eine neue
Ausführung ist ein vollständiger manueller Workflow-Lauf nötig: einzelne Jobs
eines neuen Attempts dürfen keine alten Paketpläne oder Erfolge übernehmen.

Der vollständige Matrixerfolg ist keine Produkt-Releasefreigabe. Weder
Paketplanung noch Apply startet GitHub-CI, Control oder einen Dienst.

## Lokale Entwicklungsabnahme zu Bundle 525

Drei getrennte Entwicklungsstände: W mit 541, R mit 563 und C mit 677
bestandenen gezielten Tests unter CPython 3.14.4 und vier Workern. 45 neue
Tests prüfen Paketwachstum, Verteilungsgrenzen, Fehlerfälle, echte Ausführung
dreier Pakete, vollständige Zusammenführung und dauerhafte Phasendaten.
Der vollständige Katalog umfasst 22.617 Tests; eine Vollsuite wurde hierfür
nicht gestartet. Die zusätzlichen Requirements-Dateien binden ausschließlich
den neuen Spezifikationshash, ihre Anforderungen bleiben unverändert.

Der mitgelieferte Export enthält 22.572 bereits gemessene Testidentitäten.
Die 45 neuen Workflowtests werden bis zum nächsten Export konservativ geschätzt.
Damit ergeben sich aktuell fünf Pakete je Python-Version mit etwa
175,9 Minuten geschätzter Dauer einschließlich Reserven. Das ist kein gemessener
GitHub-Lauf. Die tatsächliche Matrix und deren Laufzeiten müssen noch durch
einen ausdrücklich gestarteten manuellen CI-Lauf bestätigt werden.

## Workflow-Kontexte prüfen — Korrektur 526

`runner.temp` ist in `jobs.<job>.env` nicht verfügbar. Die Jobs `plan`,
`packages` und `behavior` initialisieren ihre temporären Pfade deshalb im
ersten Bash-Schritt aus `RUNNER_TEMP` und geben sie über `GITHUB_ENV` an
nachfolgende Schritte weiter. Artefakt- und Pfadnamen behalten Run, Attempt,
Python-Version und gegebenenfalls Paketnummer. Der Startschritt benötigt
weder Checkout noch Python-Installation.

Vor der Übergabe einer Workflow-Änderung zusätzlich einen GitHub-spezifischen
Validator ausführen, zum Beispiel mit actionlint 1.7.12:

```sh
actionlint -shellcheck= -pyflakes= .github/workflows/behavior.yml
```

Dieser Aufruf prüft YAML, Workflow-Struktur und Ausdruckskontexte. Die beiden
zusätzlichen Shell-/Python-Linter sind dabei deaktiviert; er startet keine
Jobs. Ein gewöhnlicher YAML-Parser und grüne Python-Tests ersetzen diese
Prüfung nicht. Der ursprüngliche Stand erzeugt sechs Kontextfehler, die
Korrektur keinen. Die tatsächlichen drei Initialisierungsskripte wurden
zusätzlich in 40 parallelen Fällen mit wechselnder Version, Attempt und
Paketnummer sowie einem Temp-Pfad mit Leerzeichen und Dollarzeichen geprüft.

## Hostabhängige Worker ab HOST-WORKERS-537

Die manuelle Eingabe `worker_limit` begrenzt jeden Job (Standard 10). Jeder
Planer und Testjob ermittelt seine eigenen verfügbaren logischen CPUs samt
Affinität/CPU-Quoten. Die Jobzahl an Workern wird nicht vom Laptop oder
Planer übernommen. Plan/Teilbeleg v2 binden die jeweilige Kapazität. Bei
abweichender Kapazität enthält der Jobbeleg eine neue Paketschätzung; der
Testumfang bleibt unverändert. Drei Stunden sind ein Schätzziel. Nice +10
und Worksteal gelten auch in CI. Einzelheiten und CLI-Beispiele stehen in
[Testing.md](Testing.md#worker-und-cpu-priorität--host-workers-537).
