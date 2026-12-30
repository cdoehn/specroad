# Proposal-Rückgabe im Host

Für die Bedienung siehe [Rücktransport und Bundles](../../README.md#family-exchange).

`specroad.transport.return_receive.ReturnReceiver` erhält `package`,
`expected_sha256`, `reference`, `reference_sha256`, `repository`, `workspace`,
`patchharbor_pyz`, `patchharbor_pyz_sha256`, `authorize_transport`, `authority`
und optional `timeout`. Alle Pfade sind absolut; `workspace` ist ein frischer
externer Pfad. Der registrierte Host liefert die Funktion `authorize_transport`
und eine native `PublicationAuthority`; Paketdaten dürfen sie nicht erzeugen.
Die ursprüngliche Referenz ist der geprüfte PatchHarbor-State aus dem
unveränderten Hinpaket. Für SpecRoad 1.2.2 müssen Erzeuger und Empfänger die
in [Anhang W](../specification/SpecRoad_Specification.md) gebundene Runtime
2.0.6 verwenden. Die Funktion erhält den Paket-SHA, Repository, ursprüngliche Referenz, Projekt-ID
und Proposalbindung und muss exakt True liefern. Der Writer prüft seine eigene
Authority anschließend unter der nativen Projektsperre erneut.

`receive()` führt synchron genau einen zugelassenen nativen Apply aus.
`proposal_received` bedeutet ausschließlich einen nachgewiesenen lokalen Draft.
`draft_completion`, `patchharbor` und `receiver_failure` zeigen die tatsächlichen
getrennten Teilzustände. Ein fehlgeschlagenes PH-Result ist kein sicherer Retry.
Der Adapter übernimmt den Gesamterfolg aus dem nativen RunReport. Neben
`result_status` für die Veröffentlichung meldet er `attempt_persistence` für
die Speicherung des automatischen Versuchs. Beim expliziten Hostaufruf ohne
automatische Auswahl lautet der reguläre Wert `not_attempted`. Bei einer
reinen Wiederholungsbeobachtung bleibt er `null`.
Für fachliche Änderungen folgen unabhängiges Validate, Check, menschliches
Review und der normale transaktionale Proposal-Apply. Der Adapter benötigt einen
Linux-Host mit Python und Bash; die Sandbox benötigt diese Hostwerkzeuge nicht.

Ein nachweislich empfangenes Paket kann mit `prior_result` und
`prior_result_sha256` schreibfrei erneut beobachtet werden. Nur ein echtes
erfolgreiches Execute-Result ohne Dry-Run ist zulässig. Der Dateiname
`reference/result.zip` im Hinpaket bezeichnet weiterhin den Ausgangsstand
und berechtigt nicht zur Wiederholung. Das Originalresult,
der aktuelle native Zustand, die erhaltenen Paket-/Draftbytes und der native
SpecRoad-Abschluss müssen übereinstimmen. Es gibt dann keinen zweiten Apply.
Bei fehlenden oder veränderten Belegen bleibt die Übernahme gesperrt.

Der Transportbeleg enthält die nach dem Schreiben erneut nativ gelesene
historische Abschlussbeobachtung. Die unmittelbare Schreibantwort darf
`current_target_verified=true` und `replayed=false` melden; das spätere reine
Lesen meldet entsprechend `false` und `true`. Diese Beobachtungen sind keine
bytegleichen Antworten. Der gespeicherte historische Beleg wird beim Replay
weiter vollständig und kanonisch verglichen, einschließlich dieser Flags.
