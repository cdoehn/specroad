# Installierbares Wheel und PatchHarbor 2.0.1

Dieser OFF-PLAN-Auftrag ergänzt die Distribution für Linux x86-64. SR-REQ-0209 und SR-REQ-0226 betreffen Laufzeit und Paketierung. SR-REQ-0733 bis SR-REQ-0742 beschreiben den Transport. Die Freigabe der Distribution und die bestehenden menschlichen Abnahmen behalten ihre eigenen Nachweise.

| Stufe | Lieferumfang | Abnahme vor dem Commit |
|---|---|---|
| OFFPLAN-INSTALL-PH201.W | Installierbares Wheel aus demselben Core, vier Manager-/Benutzerkombinationen, geprüfte Core-PYZ 2.0.1 und native Task-/Result-Verträge | Betroffene Transport- und Projektplan-Rundwege, registrierte Testnummern und Lebenszyklusbefehle |
| OFFPLAN-INSTALL-PH201.R | Grenzen der Benutzer- und Administrationsinstallation, Offline-Upgrades, Fremdbenutzerzugriff und Erhalt persönlicher Daten | Negativfälle und Releaseprüfer. Der externe Installationsnachweis weist beide tatsächlichen Wheel-Versionen aus |
| OFFPLAN-INSTALL-PH201.C | Gemeinsame Deklaration der Fähigkeiten und des eingebetteten Handoff-Descriptors, aufgeräumtes Wheel-Building | Dieselbe Pflichtregression für Hinweg, Rückweg und Installation |
| OFFPLAN-CLI-HELP-SPEC | Kapitel 11.1.1, SR-REQ-0181 und die offenen Arbeitsschritte 20.l.W/R/C für die zentrale Befehlsreferenz | Aktuelle Katalogbindung und bestehende CLI-/Bootstrap-Verträge. Die Produktumsetzung und die endgültige menschliche Durchsicht gehören zu 20.l |

Die native Installationsabnahme wird pro Installer und Geltungsbereich mit zwei echten SpecRoad-Wheels in einer isolierten Linux-Umgebung ausgeführt. Sie dokumentiert Versionen, Wheel-Hashes, Benutzeridentität und das Verhalten nach Deinstallation. Ein übersprungener oder nicht ausführbarer Lauf lässt diese Abnahme offen.

Bundle 884 scheiterte vor dem W-Commit. In 142 Tests wies das CLI-Ergebnisschema die beiden Vertragsversionen des ausgelieferten PatchHarbor 2.0.1 zurück. Der Korrekturversuch 885 bindet die Versionswerte der Ergebnisschemas von `bundle verify` und `bundle extract` an dieselbe Distribution. Der Testplan führt alle vier offenen Commitstufen fort.
