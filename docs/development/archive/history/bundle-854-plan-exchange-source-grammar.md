# Bundle 854 — native Quellengrammatik in den Austauschtests

30. November 2026. Das nativ geprüfte Result
`77107f74a60d5e50bb3ffad269ae7399611c5b7c2a59729409f2672451ef0ba4`
belegt **21.r.W** in `d270816954cd1c1e63121a0ed2aab44bb8950604`
nach **26.901 bestandenen Tests**. Damit sind **943/999** Produktpositionen
bestätigt. Im anschließenden R-Gate bestanden 26.954 Tests, sechs scheiterten;
21.r.R wurde nicht committed und 21.r.C noch nicht ausgeführt. Der vollständige
erhaltene R-Arbeitsstand ist die technische Basis dieses Korrekturbundles.
Die offene Folge **21.r.R/C** behält IDs, Rollen `implementation`, exakte
Commitnachrichten, Umfang und jeweils eigenes Apply-Gate. W und die bereits
erfolgreiche Klärung PLAN-EXCHANGE-852 werden nicht wiederholt. Die Zielzähler
944/945 gelten erst nach dem jeweiligen erfolgreichen Gate und Commit.

## Diagnose und bestehender Vertrag

Alle sechs Fehler entstanden bereits beim nativen Parsen der Testeingaben,
bevor die beabsichtigten Austausch-/Konfliktoracles erreicht wurden. Drei
Formatvarianten wandelten die komplette Planquelle nach CRLF und scheiterten
an `plan_lf_required`. Drei Konfliktstrategien ersetzten den Metadaten-Fence
durch Tilden; damit fehlte die aktivierte Planüberschrift (`plan_heading_required`).

SR-REQ-0744/0745 binden die alleinige native Quelle und ihre Grammatik an X.2/X.3:
UTF-8/LF, Metadaten mit mindestens drei Backticks. Nach Kapitel 2 und 2.1 hat
dieser explizite Quellen-/Grammatikvertrag Vorrang vor dem erläuternden Satz
„Original-CRLF“ in X.10.4. Jener Satz ist keine Aufhebung der Quellengrammatik.
X.10.4 verlangt seinerseits die erneute Ableitung mit dem nativen Parser und
weist ungültige Quellen ab. Die gesonderte CSV-Rahmung verwendet CRLF; daraus
folgt keine Zulassung von CRLF innerhalb der nativen Markdownquelle. Es besteht
deshalb keine fehlende fachliche Detailentscheidung: Der vorhandene Vorrang
wird angewendet, nicht durch eine neue Formatregel ersetzt. Spezifikation,
aktive Normhashes, Parser und Produktquellen bleiben unverändert. Ein zweiter
Klärungspräfix wird nicht in die offene Implementierungsfolge eingefügt.

Eine Ausweitung des Parsers auf CRLF/Tilden wäre keine Testdatenkorrektur und
würde die bestehende Grammatik verändern. Ein bloßes Entfernen der betroffenen
Fälle würde ihre Abdeckung verlieren. Gewählt sind gültige native Eingaben
für die bisherigen positiven Aussagen und ausdrückliche negative Prüfungen
der ungültigen Varianten. Es werden weder Skip noch Xfail eingeführt.

## Vollständige Korrektur und Abnahme

Die drei bestehenden Roundtrip-/No-op-Fälle behalten ihre Testidentitäten,
Unicode, Kommentare, Codebeispiele, alle ursprünglichen Byte-/Zielhash-/No-op-
Assertions und ihre drei Formate. Sie verwenden die unveränderte gültige
LF-Quelle, prüfen zusätzlich die Abweisung ihrer CRLF-Variante und prüfen bei
CSV die separate CRLF-Rahmung. Die drei bestehenden Konfliktfälle verwenden
einen gültigen Vier-Backtick-Fence statt eines Tilden-Fences. Zusätzlich zum
bisherigen identischen Projektionsinhalt verlangen sie verschiedene vollständige
Quellbytes/-hashes und gleiche Projektionshashes. Alle Strategien error/skip/update
müssen den veralteten lokalen Bytebezug weiter als Konflikt ohne Operationen
zurückweisen. Keine neue Konfliktauflösung und kein Überspringen des Fehlers.

Sechs zusätzliche Gegenproben senden je Format einen Record mit CRLF oder
Tilden-Metadaten. Auch mit neu berechnetem Quellhash und behaupteten gültigen
Projektionen muss der Austauschleser genau den nativen Grammatikfehler melden.
Der Import weist dieselben Bytes ab; der gelieferte Modellbestand bleibt
bytegleich. Es wird kein ungültiger Testträger als erfolgreicher Parse ausgegeben.
Alle 53 zuvor angekündigten Austauschfälle und alle bisherigen Pflicht-IDs
bleiben erhalten; R/C haben nun 59 eigene Austauschfälle. Testnummern bleiben
stabil, die sechs neuen IDs werden ausschließlich hinten angehängt.

R behält sämtliche angekündigten robusten Fachprüfungen. C übernimmt dieselben
reparierten Testbytes und die ursprüngliche reine ReqIF-Konsolidierung, ohne
neues Fachverhalten. Alle Produktbytes stimmen mit den jeweils angekündigten
R/C-Ständen aus Bundle 853 überein. Historische Belege, frühere Katalogbindungen
und Messoriginale werden nicht umgeschrieben. Jede geänderte Testdatei, alle
sechs zuvor fehlgeschlagenen Fälle, die neuen Gegenproben und die vollständige
bisherige Pflichtauswahl gehören ungefiltert in beide eigenen Apply-Gates.

Die priorisierte Folge bleibt unverändert: danach 21.s.W/R/C mit vollständigen
Projektbundles und realem PatchHarbor-Rundweg in beiden Runtimeprofilen,
anschließend die weiteren Planpositionen. Dieses Bundle liefert den vollständigen
offenen Korrekturrest; es teilt keinen Planschritt und hängt keinen vorgezogenen
Teilstand oder Klärungscommit an. Die Richtgröße von zwei Gruppen ist keine
feste Commitzahl. Gemeinsame Endintegration, finale Ressourcenmessungen nach
RESOURCE-FINAL-809 und menschliche Abnahmen bleiben offen.

Dev hat keine Verhaltenstests, Fixtures oder Test-Unterprozesse ausgeführt.
Reine Collection, statische Prüfung und native Paketvalidierung sind keine
Verhaltensabnahme. Kein Dienststart, eigener Apply, Git-Commit/Fetch/Push oder
Budgetreset gehört zu dieser Vorbereitung.
