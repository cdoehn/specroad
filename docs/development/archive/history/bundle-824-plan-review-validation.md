# Bundle 824 — vollständige native Projektprüfung im Reviewtest

Maßgebliche Quelle ist das native Fehler-Result
`e172c1dbc34a51fa15c0b249b3a733fa97cd395d60855a2cf6b24a70f105eaab`
vom 26. November 2026. Das R-Gate von Bundle 823 endete mit **26.422
bestandenen Tests und einem Fehler**, ohne Skip/XFail, Timeout oder Abbruch.
Die vorherigen Schema- und Operationskorrekturen werden passiert. Der
Veröffentlichungstest scheitert anschließend an
`complete_target_validation_required`; kein weiterer Commit ist bestätigt.
**21.f.W** aus 821 bleibt mit 26.389 bestandenen Tests und Commit
`da5c45b40a22eade4d1cbadc0d758540399bfb11` erhalten: **907/999** bestätigt.

## Ursache und Korrektur

`test_recorded_contains_review_uses_native_publication_and_turns_suspect_after_edit`
verwendet ein vollständiges Projekt mit Dokument und Konfiguration. Sein
direkter Aufruf von `record_relation_review` liefert keine zusätzlichen
Projektgates. Dieser typisierte Kern ergänzt nur die reviewgebundenen
Lifecycle-/Currentness-Prüfungen; die Produktionsgates ergänzen Sprache und
Profillint. Die ebenfalls anwendbaren Gates `document_model` und
`configuration` besitzen dadurch keinen Provider. Der vollständige Zielcheck
weist diesen unvollständigen Prüfstand zu Recht ab, bevor publiziert wird.

Der Test behält genau diesen Aufruf als Negativfall: exakter Fehlergrund und
vollständig unverändertes Dateiinventar einschließlich Lockbereinigung.
Für die beauftragte erfolgreiche Veröffentlichung nutzt er anschließend den
vorhandenen öffentlichen `author_generic`-Adapter mit `relation.review`.
Dieser entdeckt die tatsächlichen Projektquellen und stellt die nativen
vollständigen Projektprüfungen bereit. Review-ID und Pfad werden aus den
tatsächlich gemeldeten `created_artifacts` übernommen und der gespeicherte
Record mit der wirklichen Auditoperation verglichen. Kein Erfolgsobjekt,
Gateprovider, Writer oder Kontext wird ersetzt oder simuliert.

Die statische Prüfung verfolgt den Spezialbefehlscompiler, den planfähigen
Reviewfold, die originalgetreue Markdown-Materialisierung, alle nativen
Projektgates und den gesperrten Writer. Sie umfasst auch die anschließende
native Planänderung und die bestehende Auswahl historischer Reviews. Die
bisherigen Assertions zu Commitabschluss, unveränderten Endpunkten,
`current` → `suspect`, immutablem Reviewrecord, exakten Guards,
generisch gesperrten Planmutationen und historischen Schemata bleiben erhalten.
Alle Test-IDs und Nummern bleiben gleich. Sämtliche Produktdateien bleiben
gegenüber dem jeweiligen Zielstand aus 823 bytegleich, einschließlich aller
früheren Korrekturen. R und C behalten dieselben Testbytes.

X.5/X.8/X.10, der öffentliche Authoringvertrag X.11 und der bestätigte
21.f-Umfang verlangen diese Integration bereits. Die Alternative, den
Zielvalidator abzuschwächen oder im Test pauschal erfolgreiche Gates
einzusetzen, wäre mit diesem Vertrag unvereinbar. Eine neue Spezifikations-
entscheidung oder Planaufteilung ist nicht nötig.

## Vollständiger offener Rest und Abnahme

`correction_of` bindet genau den offenen Präfix aus Bundle 823:
**21.f.R → 21.f.C → 21.g.W → 21.g.R → 21.g.C**. Ursprüngliche IDs,
implementation-Rollen, Commitnachrichten, vollständige Umfänge und alle
früheren Pflichtauswahlen bleiben erhalten. Die Korrektur wird durch alle
abhängigen Zielstände fortgeführt; erfolgreiche Commits werden nicht
wiederholt. Kein neuer Schritt und keine Klärung werden angehängt.
Jede Stage wird erst vor ihrem eigenen N=3-plus-Pflichtauswahl-Gate
ausgebracht und erst nach Erfolg committed. Rotation: **2, 0, 1, 2, 0**;
Zielzähler **908 bis 912** gelten erst danach. Nächster Planschritt nach
vollständigem Erfolg bleibt **21.h.W**.

Dev führt nur statische Prüfung, reine Collection und native Paketvalidierung
aus. Die Verhaltensabnahme dieser Korrektur bleibt Apply vorbehalten und bei
Übergabe offen. Finale Ressourcenmessungen und menschliche Abnahmen bleiben
ebenfalls offen; historische Belege werden nicht übertragen.
