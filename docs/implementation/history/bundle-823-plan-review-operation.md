# Bundle 823 — spezialisierte Reviewoperation mit Plan-Endpunkten

Maßgebliche Quelle ist das native Fehler-Result
`6d952ca53ed19d4cae1c7d63959037426e05e0c28bd0067fc6e9f1081a052e48`
vom 26. November 2026. Das R-Gate von Bundle 822 endete mit **26.457
bestandenen Tests und einem Fehler**, ohne Skip/XFail, Timeout oder Abbruch.
Die Schemakorrektur von 822 passiert nun die Recordbildung; anschließend
scheitert derselbe native Veröffentlichungstest an einer weiteren Sperre.
Ein erfolgreicher R-Commit liegt weiterhin nicht vor. **21.f.W** aus 821
bleibt mit 26.389 bestandenen Tests und Commit
`da5c45b40a22eade4d1cbadc0d758540399bfb11` erhalten: **907/999** bestätigt.

## Diagnose und begrenzte Korrektur

`test_recorded_contains_review_uses_native_publication_and_turns_suspect_after_edit`
erreicht die geprüfte Reviewoperation, deren Registry aber die gültige IPLAN-
Quelle mit `plan_native_command_required` an `/source` zurückweist. Die
pauschale Sperre für generische Planänderungen erfasst fälschlich auch
`relation_review_record`: Diese spezialisierte Operation liest die beiden
Endpunkte und legt einen neuen, unveränderlichen Reviewrecord an.

Nur diese Operation wird von jener Plan-Endpunktsperre ausgenommen.
Generisches Erstellen, Ändern, Löschen, Relationenschreiben, Zustandswechsel
und Attachmentänderungen an Plan/Eintrag bleiben gesperrt. Die vollständige
Operationsschema-/ID-/Payloadprüfung und der native Reviewfold bleiben
verbindlich: menschlicher Reviewer, explizite Revisions-/Hashwache, exakte
Relation und Endpunkte, aktuelle Kontextbindung, neue Identität und richtige
Zeitfolge. Gekoppelte Approvalrücknahmen bleiben auf Requirements begrenzt.
Die Ausnahme erteilt weder Artefaktapproval noch Schreibbefugnis; der native
Writer prüft weiterhin Sperre, aktuelle Dateibytes, Zielmodell und Authority.

Die statisch geprüfte Folgekette umfasst Recordbildung, Operationsregistry,
Reviewfold und Saved-Plan-Fold, Zielmaterialisierung mit originalen Markdown-
Trägern, Modellgates, Writer und Statusleser. Für die folgende native
Planänderung qualifiziert der vorhandene vollständige Projektvalidator auch
historische Reviews: Er erhält ein durch geänderten Kontext verdächtiges
Review als `suspect`, ohne es als aktuelle Freigabe auszugeben oder dessen
Originalbytes umzuschreiben. Dafür ist keine weitere Codeänderung nötig.

Der bestehende Test behält Veröffentlichung, Statuswechsel und alle bisherigen
Schema-/Originalbyte-Oracles. Hinzu kommen der nur lesende native Fold,
unveränderte Plan-Endpunkte, die Abweisung fehlender/veralteter Guards,
verfälschter Ziel-/Kontextbindung, nichtmenschlicher Reviewer und unzulässiger
Plan-Approvalrücknahmen. Beide Plantypen werden gegen sämtliche generischen
Mutationsfamilien abgegrenzt. Keine Test-ID oder Nummer wird geändert.
Die früheren Lese-, Richtungs- und Schemakorrekturen bleiben vollständig erhalten.

X.5/X.8/X.10 und der bestätigte 21.f-Umfang verlangen diese Reviewintegration
bereits. Eine neue normative Detailentscheidung oder Aufteilung ist unnötig.
Ein allgemeines Öffnen der Planmutatoren oder Umgehen des Writers wäre falsch.

## Vollständiger offener Rest und Abnahme

`correction_of` bindet genau den offenen Präfix aus Bundle 822:
**21.f.R → 21.f.C → 21.g.W → 21.g.R → 21.g.C**. Ursprüngliche IDs,
implementation-Rollen, Commitnachrichten, vollständige Umfänge und Pflicht-
auswahlen bleiben erhalten. Alle abhängigen Zielstände tragen die Korrektur;
C übernimmt jeweils die R-Tests bytegleich. Kein erfolgreicher Commit wird
wiederholt, kein neuer Schritt angehängt. Jede Stage wird erst vor ihrem
eigenen N=3-plus-Pflichtauswahl-Gate ausgebracht und erst nach Erfolg committed.
Rotation: **2, 0, 1, 2, 0**; Zielzähler **908 bis 912** gelten erst danach.
Nächster Planschritt nach vollständigem Erfolg bleibt **21.h.W**.

Dev führt nur statische Prüfung, reine Collection und native Paketvalidierung
aus. Die Verhaltensabnahme dieser Korrektur ist ausschließlich Apply vorbehalten
und bei Übergabe offen. Finale Ressourcenmessungen und menschliche Abnahmen
bleiben ebenfalls offen; historische Belege werden nicht übertragen.
