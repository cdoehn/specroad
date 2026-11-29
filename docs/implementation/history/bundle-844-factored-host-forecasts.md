# Bundle 844 — vollständiger C-Rest und begrenzte Hostprognosen

29. November 2026. Das native Result
`6b2eaea5bee4598aaafca26cc32774055157c8ea880e5081da87b810561b6e29`
belegt aus [Bundle 843](bundle-843-plan-language-work-oracle.md) den erfolgreichen
Commit **21.o.R**, `c991b9a523fb69e8aa59eaab5fbc471263e7cb4e`, mit
**26.774 bestandenen Tests**. Damit sind **935/999** Produktpositionen bestätigt.
Klärung, W und R bleiben erhalten und werden nicht wiederholt. C wurde
vollständig ausgebracht; seine Collection war gültig mit 29.268 Identitäten.
Das folgende Vorbereitungsgate meldete `apply_partition_rejected` mit Code 4.
Es gab keinen C-Verhaltenstestlauf und keinen C-Commit. Keine neue Messung
oder Abnahme wird aus der Collection oder dem grünen R-Gate abgeleitet.

## Belegte Ursache und konservative Korrektur

Das Originalresult enthält keinen inneren Exceptiontext. Seine erhaltene
Collection, Pflichtauswahl und Laufzeitaufnahme sowie die lesend ausgewerteten
maßgeblichen Hostmessungen ergeben aber ein zwingendes Größenproblem:
26.814 ausgewählte Tests, 133.563 passende Hostprognosen und 26.814 Baselines.
Bereits diese drei Dictionaries ohne Host-/Umgebungsmetadaten benötigen
**32.058.674 Byte** als bisherige expandierte JSON-Darstellung. Das überschreitet
die bestehende Grenze von **32.000.000 Byte**. Der vorherige R-Lauf hat weitere
aktuelle Hostwerte ergänzt; keine dieser passenden Messungen darf entfallen.
Der vollständige lokale C-Quellsnapshot ist byte-/modusgleich erhalten.
Lesende Umgebungsprüfungen bestätigten die verfügbaren Hosts. Das sind
Diagnosebelege, keine Tests und keine Behauptung eines nicht protokollierten
Exceptiontexts. Lokale Daten und Hostkennungen sind keine Payload.

Die Dateigrenze von **16.000.000 Byte** wird nicht erhöht. Der historische
expandierende Decoder und seine **32.000.000-Byte-Grenze** bleiben unverändert,
einschließlich der bisherigen Übergrößenregression. Der Pool darf für sonst
nicht darstellbare, vollständig gebundene Prognosen die interne Kodierung
`selected-key-alias-and-factored-forecasts-v1` verwenden. Sie behält dieselben
Gruppen wie die bestehende verlustfreie Kodierung, liest sie aber ohne die
Vervielfachung der langen Identität je Host. Eine schreibgeschützte Mapping-
Schnittstelle liefert weiterhin exakt den Wert zu `test_id + "\n" + host`.
Iteration und Vergleich erzeugen keinen vollständigen expandierten Ersatz.

Die tatsächlich behaltene Gesamtdarstellung einschließlich expandierter
Auswahlaliase, Worker, Baselines, Quellen- und Umgebungsbindungen wird vor
Aufbau der Mapping-Sicht wiederum auf **32.000.000 Byte** begrenzt. Die
JSON-Zählung berücksichtigt Escapes und Trennzeichen fortlaufend. Keine
rekursive Kompression, externen Referenzen, verworfenen Hostwerte oder
unbegrenzte Expansion. Fremde Identitäten/Hosts, leere oder ungültige Gruppen,
Doppelschlüssel, ungültige Zahlen und zusätzliche Felder bleiben Fehler.
Vor Schreiben wird auch die Dateigrenze geprüft; fehlgeschlagene Vorbereitung
überschreibt kein vorhandenes Profil. Der allgemeine Writer bleibt ohne
ausdrückliche Faktorisierungsoption beim bisherigen Vertrag; der native Pool
nutzt die Option, und bereits faktorisierte Profile bleiben erneut speicherbar.

Alternativen waren eine Grenzanhebung, das Entfernen passender Prognosen oder
ein kleineres Gate. Sie würden Sicherheitsgrenzen, Messgrundlage oder Abnahmen
verändern. Die gewählte reine Repräsentationsänderung erhält dagegen sämtliche
Werte und Auswahl-/Schedulingverträge nach 2.5.5. Die Erklärung aus
[Bundle 758](bundle-758-host-forecast-storage.md) bleibt für dessen historischen
expandierenden Codec richtig. Es entsteht keine normative Detaillücke, keine
neue Klärungsstage, keine Betreiberaktion und kein Budgetreset.

## Vollständige Fortsetzung und Abnahmen

Fortgesetzt wird genau **21.o.C**, mit ursprünglicher Rolle `implementation`,
Commitnachricht und vollständiger Struktur-/Regressionsabnahme. `correction_of`
bindet den alten öffentlichen Plan
`e28c9d316ea39c0e463290ef8c40e3c14837b330885b4b7220a2265c39acc9e5`
und den vollständigen offenen Rest `[21.o.C]`. Alle Vorherbytes stammen aus
dem tatsächlichen Fehlerstand. Die ursprünglichen C-Produktbytes und alle
Sprach-W/R-Tests einschließlich der Korrektur 843 bleiben bytegleich.
Der gesamte alte Pflichtumfang bleibt erhalten; hinzu kommen Hostprofil-,
Pool-/Proxy-, Auswahl-, Laufzeit- und Live-/MOVE-/SPECULATE-Regressionen.
32 neue Testidentitäten werden hinten angehängt; keine alte Nummer ändert sich.

Die neuen Abnahmen umfassen einen vollständigen nativen Fünfhost-Profilaufbau
oberhalb der bisherigen expandierten Größe, sämtliche passenden Prognosen,
separate/Unicode-IDs, Null- und Grenzwerte, exakte Dateigröße und behaltene
Größenlimits, Fehler ohne Überschreiben, Quell-/Hostbindung nach Änderung,
kompatible Altformate sowie einen echten isolierten execnet-Proxy mit den
unveränderten nativen Worker- und Gatebelegen. Alle neuen/geänderten Tests
und betroffenen Aufrufer sind ungefilterte Pflicht im eigenen C-Gate.
Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus.
Collection, Syntax und native Paketvalidierung sind keine Verhaltensabnahme.

Der Zielstand **936/999** gilt erst nach erfolgreichem C-Gate und Commit.
Danach bleibt **21.p.W** mit seiner vollständigen Gruppe der nächste Schritt;
21.p/q werden nicht geteilt oder teilweise vorgezogen. Diese technische
Gatekorrektur schließt zuerst den gesamten offenen Rest. Gesamtintegration,
Sprachkorpus 19.t, finale Ressourcenmessungen nach RESOURCE-FINAL-809 und
menschliche Endabnahmen bleiben offen. Spezifikation und historische Belege
bleiben unverändert; das Bundle startet keine Dienste oder CI.
