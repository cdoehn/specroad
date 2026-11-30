# Bundle 856 — getrennte Quellenprüfungen im Teilbundle-Test

30. November 2026. Das nativ geprüfte Result
`55711bf4dcfc19447a23924d14602232732acc9a0d7b2d2b049ba1b764ddf444`
belegt den erfolgreichen Klärungscommit PLAN-BUNDLE-CONTEXT-855 nach 7.929
bestandenen Tests und 21.s.W nach 26.988 bestandenen Tests. Der bestätigte
Endcommit ist `f073540b4ddafd6b992b90bd4e35b9559ec4db28`, entsprechend
946/999 Produktpositionen. 21.s.R scheiterte mit einem Fehler und 27.032
bestandenen Tests. R wurde nicht committed; der vollständige erhaltene
R-Arbeitsstand bildet die Basis der Korrektur. Die Teil-Erfolge ersetzen
keine Abnahme der korrigierten oder nachfolgenden Zustände.

Der einzelne Fehler liegt in
`test_partial_reader_binds_exact_carrier_bytes_and_never_invents_full_validation`:
Beim Weglassen der Planquellen erwartet der Test ModelError. Der bestehende
native Teilbundle-Abgleich weist fehlende Projektionen jedoch bereits mit
BundleError, `partial_sources_mismatch`, SRV002 und Exitcode 3 zurück.
Das Produkt nimmt die unvollständige Eingabe nicht an. Auch der anschließend
vorgesehene zusätzliche LF ist kein reiner Bytewechsel: Er gehört zum
Eintragsbeschreibungstext und verändert damit die fachliche Projektion.

Die Korrektur erhält den Test, seine Identität, seine positiven Prüfungen und
beide bisherigen negativen Eingaben. Fehlende Quellen und geänderter Inhalt
müssen den exakten bestehenden Bundlefehler melden. Eine zusätzliche Variation
ändert ausschließlich JSON-Leerraum im nativen Metadatenblock. Sie weist
verschiedene Originalbytes und Dateihashes bei identischen Projektionen nach;
erst dieser Fall prüft gezielt ModelError `partial_plan_sources_mismatch`.
Die vollständige extrahierte Dateiinventur muss nach allen Prüfungen bytegleich
bleiben. Es gibt keinen Skip, Xfail, breiten Exception-Ersatz oder Erfolgsersatz.

Die bestehenden Verträge aus X.10.5 und E.3.2 verlangen weiterhin vollständige
Mitgliedschaft, originale Trägerbytes und getrennte Prüfkontexte. Eine Änderung
der Produktfehler oder eine Gleichsetzung fachlich gleicher Projektionen mit
gleichen Quellbytes würde diese unabhängigen Grenzen verdecken. Daher werden
ausschließlich die Testoracles präzisiert. Produktquellen, Spezifikation,
aktive Normhashes und menschliche Freigaberegeln bleiben bytegleich zum jeweils
ursprünglich angekündigten Zustand. Es gibt keine neue normative Detaillücke
und keinen weiteren Klärungscommit; der bereits erfolgreiche Präfix bleibt.

Der vollständige offene Rest aus Bundle 855 wird fortgeführt:
21.s.R, 21.s.C, 21.t.W, 21.t.R, 21.t.C. Alle fünf IDs, Rollen implementation,
exakten Commitnachrichten, Umfänge und bisherigen Pflicht-IDs bleiben erhalten.
Die Reparatur gilt in allen fünf Zuständen. C behält jeweils seine eigene
ursprüngliche Strukturänderung und dieselben W/R-Testbytes. Erfolgreiche
Klärung und W werden nicht wiederholt. correction_of bindet genau diesen Rest.

Jede Stage besitzt ihr eigenes Gate aus fälliger gefilterter N=3-Gruppe und
ungefilterter vollständiger Pflichtauswahl. Die geänderte Testdatei und der
belegte Fehler gehören ausdrücklich dazu. Erst nach erfolgreichem Gate
entsteht der jeweilige Commit; die Zielzähler 947 bis 951 gelten erst dann.
Testnummern bleiben unverändert. Die zwei begonnenen vollständigen Gruppen
21.s und 21.t werden abgeschlossen, ohne Aufteilung oder vorgezogenen Teilstand.
Danach bleibt 21.u.W der priorisierte nächste Schritt. Historische Evidenz
und Ressourcenbelege bleiben erhalten; RESOURCE-FINAL-809 und gemeinsame
Endintegration sowie menschliche Endabnahmen bleiben offen.

Dev führt nur statische Prüfung, reine Collection und native Paketvalidierung
durch, keine Testkörper, Fixtures, Test-Unterprozesse oder Messungen. Die
Vorbereitung ist kein Verhaltenserfolg. Kein eigener Apply, Dienststart,
Git-Commit/Fetch/Push oder Budgetreset gehört zu dieser Übergabe.
