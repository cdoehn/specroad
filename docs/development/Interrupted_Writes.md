# Unterbrochene Writes und separater Git-Wiederanlauf

Aktueller Vertrag nach RECOVERY-REMOVAL-006, Spezifikation 10.7 sowie Anhang
C/N/P; umgesetzt in 18.s–18.x. Die frühere Produkt-Recovery und ausführbare
Restore-Work-Aufträge sind entfernt. Historische Implementierungsnotizen,
Audits und Originaldaten bleiben Nachweise ihres damaligen Zustands.

## Unterbrochener Root

Vor Modellnutzung prüft der normale Aufruf aktuelle Lock-/Schreibmarker.
Ein aktiver Writer blockiert konkurrierende Fachoperationen; beschädigte oder
unklare Schutzdaten bleiben gesperrt. Das gilt auch für Read-only-, Plan- und
Dry-run-Aufrufe. Begrenzte schreibfreie Betriebsdiagnose ist keine Freigabe.
Weder passende Zielbytes noch fehlende PID-Sicht beweisen einen Abschluss.

Nur der tatsächlich noch laufende normale Writer darf nach vollständiger
Rückprüfung aller Ziele und dauerhaft gespeicherten Originalreceipts seinen
eigenen Marker entfernen. Nach Abbruch gibt es kein automatisches Verwerfen,
Zurückrollen, Fertigstellen, Rekonstruieren fehlender Belege oder Entsperren.
Auch `recover_project_lock` übernimmt keinen Owner: der Kompatibilitätseingang
prüft den Lockvertrag und verweigert das Entfernen. Aktuelle Konfigurationen
weisen das entfernte Feld `transaction_policy.auto_recover` ausdrücklich ab.

Zum Wiederanlauf aus einem vollständigen Checkout siehe [Betriebsanleitung](../../README.md#exchange-recovery).

## Erhaltene Vorbereitung und Bibliotheksschnittstellen

Normale Migration-/Merge-Vorbereitung, Checkpoints, Workpaketexport/-restore
und abgeschlossene Ergebnislieferung bleiben erhalten. `work restore` liest
ein Workpaket; es repariert kein beschädigtes Projekt. Alte ausführbare
Restore-Kennungen werden vor Zielallokation abgewiesen. Aktuelle Hostprovider
verwenden `QualificationServices`, etwa dessen `proposal_inputs`-Provider,
und eine frisch erteilte fachliche `PublicationAuthority`.

Native lesende Original-, Journal- und Abschlusscodecs bleiben erhalten, soweit
aktuelle Bundle-/Legacy-/Qualifikationspfade sie benötigen. Ihre historische
Formatidentität ist keine aktive Reparaturfunktion. Die eigenständige
SpecRoad-Control-Recovery wird durch den Produktrückbau nicht verändert.

## Nachweise

Die Pflichtauswahl der 18.w-/18.x-Stages bindet normale Writer-/Work-/Transport-
Regressionen, echte Unterbrechungen und lokale Git-Checkouts in isolierten
Apply-Testverzeichnissen. Neue Fälle liegen in `test_recovery_removal*.py`,
`test_git_restart*.py` und `test_retired_formats.py`. Modul-/PYZ-Verträge werden
als Verhalten geprüft. Dev führt nur statische Prüfung und reine Collection
aus. Jede Stage benötigt ihr eigenes erfolgreiches Apply-Gate; weitergehende
Plattform-/Vollsuite-/Releasebelege bleiben in M20 offen.
