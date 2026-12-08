# Technische Abnahmepakete vorbereiten

```sh
python3 -I -B tools/prepare_final.py review-prepare --output /abnahme/eingaenge
python3 -I -B tools/prepare_final.py review-verify --directory /abnahme/eingaenge --expected-sha256 VOLLSTAENDIGER_SHA256
```

Den vollständigen SHA-256 von `review-package.json` unabhängig festhalten.
Das Paket enthält den aktuellen Core, normative Spezifikation, Plan,
die README mit der Bedienreferenz, vollständige passive CLI-Verträge, vorhandene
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
