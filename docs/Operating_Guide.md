# SpecRoad betreiben und die Endabnahme vorbereiten

Die konkrete Planbedienung steht in der [Plananleitung](Plan_User_Guide.md).

## Distribution, Projekt und Diagnose

Für die installierte Version führt `specroad --help` zu den Befehlsgruppen. Bei einem Schreibbefehl zeigt beispielsweise `specroad plan entry move --help` schon vor dem Öffnen eines Projekts die Pflichtangaben.

Den tatsächlichen Core als Modulverzeichnis oder `specroad.pyz` mit einem
unterstützten CPython 3.10–3.14 aufrufen. Der Core braucht keine Analyzer-
Bibliothek. Externe Sprachdetektoren benötigen ihr separat geprüftes,
passendes Offlinepaket; fehlende Runtime bleibt unavailable. Quellen,
Versionen, Build- und Artefakthashes für jede Übergabe festhalten.

Ein neues Projekt entsteht mit `init`. Bestehende Daten nicht durch eine
erneute Initialisierung überschreiben. Vor fachlichen Schritten `environment
check` und die aktuelle Selbstbeschreibung verwenden. Unbekannte Quoten
oder fehlende Hostfähigkeiten sind unbekannt, keine positive Zusage.
`validate --format json` liefert die tatsächlichen Diagnosen. Mit `--strict`
nach dem dokumentierten Vertrag prüfen; ein Häkchen im Entwicklungsplan
ersetzt keine erfolgreiche aktuelle Produktvalidierung.

## Writes, Sicherungen und Unterbrechungen

Vor Writes vollständige Originale bzw. ein natives Projektbundle sichern.
Partielle Bundles haben eine deklarierte Grenze und ersetzen keine
Vollsicherung. Hash, Closure und schreibbaren Umfang prüfen, bevor eine
Kopie weiterverwendet wird. Die tatsächliche Hostautorisierung bleibt auch
bei einem gültigen Change Plan oder Actorlabel erforderlich.

Ausgaben und native Receipts getrennt sichern. Ein wiederholter Request
bindet seinen ursprünglichen Auftrag; geänderte Nutzdaten gehören nicht
unter dieselbe Kennung. Verlorenes stdout beweist keinen abgebrochenen Write.
Einen bestätigten Abschluss anhand des unveränderten Receipts prüfen.
Ein unterbrochener echter Write sperrt den betroffenen Root. Keine Marker
löschen, keine automatische Reparatur und keine geratenen Teilwrites.
Den beschädigten Bestand für die Diagnose erhalten und einen separaten
vollständigen gültigen Checkout nach dem bestehenden Git-Wiederanlaufvertrag
aufbauen. Erst diesen prüfen und für neue Facharbeit verwenden.

## Große Aufträge und Work

Die Profile `standard` und `constrained` steuern weiche Arbeitsziele, keine
Erlaubnis zum Weglassen von Daten. Externe Work-Verzeichnisse dürfen keine
Projektroots sein. `work.status`, `work.resume`, `work.export` und
`work.restore` gemäß ihrer Selbstbeschreibung verwenden. Bei fortgesetzter
Arbeit gelten die versiegelten Originale; das Ergebnis behauptet keine
erneute Aktualität des inzwischen veränderten Liveprojekts. Ein Workpaket
ist weder Projektbundle noch Freigabe. Unverzichtbare verschwundene Eingänge
können nicht allein aus ihren Hashes wiederhergestellt werden.

Den gesamten Fortschritt und die vollständige nächste Aktion aufbewahren.
Weiche Budgetüberschreitung ist kein Testfehler und kein Anlass für einen
Timeout; fehlende echte Voraussetzungen oder ein OS-Abbruch bleiben echte
Fehler. Bei Ergebnisreferenzen alle Originalbytes und ihre Hashes prüfen.

## Technische Revieweingänge erzeugen

```sh
python3 -I -B tools/prepare_final.py review-prepare --output /abnahme/eingaenge
python3 -I -B tools/prepare_final.py review-verify --directory /abnahme/eingaenge --expected-sha256 VOLLSTAENDIGER_SHA256
```

Den vollständigen SHA-256 von `review-package.json` unabhängig festhalten.
Das Paket enthält den aktuellen Core, normative Spezifikation, Plan,
Bedienungsanleitungen, vollständige passive CLI-Verträge, vorhandene
Reviewmodule, ein kleines natives Projekt mit zwei überlappenden Plänen,
drei vollständige Mergequellen und das neue Modul `technical-acceptance`. Alle Prüfgegenstände
und Kriterien sind bytegenau gebunden. `review-verify` prüft zusätzlich die
Aktualität gegen das aufrufende Repository. Spätere Änderungen benötigen
eine neue Vorbereitung, keine Umbindung historischer Aussagen.

Das Paket unverändert aufbewahren. `reviews/index.html` läuft offline; im
Dateiauswahldialog das gewünschte Modul öffnen. Ein Reviewer bestätigt nur
selbst geprüfte, fachlich verstandene Punkte und nennt konkrete Belege.
Die neuen Punkte verlangen eine Notiz und die im bestehenden Formular
erforderliche Kompetenz- und Veröffentlichungserklärung. Ergebnisse zunächst
außerhalb des versiegelten Pakets exportieren. Übernahme in die vorhandene
Reviewverwaltung ist eine eigene ausdrückliche Beitragsentscheidung.
Das Werkzeug erzeugt weder Personennamen noch Unterschriften, Reviews oder
Zustimmung. Bereits vorhandene Personenbelege bleiben unverändert im
Originalrepository; ein Verweis kopiert sie nicht in neue Produktpayloads.

## Offene gemeinsame Endabnahme

Nach `21.z.C` folgt technisch `20.i`, anschließend `20.j` und `20.m`.
Originalgebundene CPU-/Wall-/RSS-Messungen und die gesamte Runtime-/
Distributionsmatrix bleiben erforderlich. Die [Messvorbereitung](development/Final_Measurements.md)
startet keine Referenzmessung automatisch und gibt keinen Zwischenbuild frei.

Der menschliche Abschlussblock folgt nach `20.m.C`: Korpusprovenienz und
Nutzungsbefugnis, sprachkundige Einzelreviews, danach die davon abhängige
echte Adapterabnahme und vollständige fachliche Integrationen. Praktische
Bedienungsdurchsicht und ausdrückliche Benutzungsfreigabe kommen zuletzt.
Alle vorhandenen Reviewmodule und offenen bzw. stale Punkte erhalten.
Reviewcoverage allein schließt weder technische Gates noch die finale
Entscheidung des zuständigen Nutzers. Nach Änderungen nur tatsächlich noch
aktuelle Originalbelege verwenden; synthetische Testakteure und alte
Benchmarks sind keine neue Freigabe.

Die Vorbereitung bindet den ursprünglichen Reviewbestand nur durch seine
Originalhashes und aggregierte aktuelle Coverage. Namen, E-Mail-Adressen und
persönliche Belegdateien werden nicht in dieses neue Paket kopiert. Offene und
stale Originalpunkte bleiben getrennt sichtbar; Coverage ist keine Freigabe.
Die Prüfung verlangt alle ursprünglichen Module, alle Itembindungen, die
vollständigen Artefakte und unverändert offene neue Aufgaben. Ein veränderter
Katalog, Kernstand, Bedienvertrag oder Personenbeleg benötigt eine neue
Vorbereitung. Keine menschliche Entscheidung wird automatisch umgeschrieben.
