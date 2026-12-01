# Bundle 865 — native Fixtures im vollständigen offenen Einzelcommit korrigieren

1. Dezember 2026. Das beauftragte native Checkpoint-Result
`54052973d50ff57c59a56b0d7aade0625c5109d65a00b98b3537aeaada0baa35`
bindet HEAD `f71b8e605b3882b898114279f8e012a825b59ea7` und den erhaltenen
Arbeitsbaum nach Bundle 864. Die vollständigen nativen Snapshots stimmen
bytegleich mit dem Fehler-Result
`6eaeaf85e89bb09a1562f557bb23eee1c8e7c10148fa2fb99ed979d75ea7a35f`
überein. Das erfolgreiche Erstellen eines Checkpoints ist kein Testnachweis:
Das 864-Gate meldete **54 fehlgeschlagene, 12.799 bestandene Tests** in
2.830,02 Sekunden und erzeugte **keinen Commit**.

Der vollständige offene Commit bleibt `OFF-PLAN-FIXTURE-SPEED-864`, Rolle
`implementation`, mit der ursprünglichen Nachricht
`OFF-PLAN test: kleine native Fixtures bei erhaltener Verhaltensabdeckung`.
Der belegte ursprüngliche Plan hat SHA-256
`79a9cb78ba2ef58ada49206b360cb15fec7318055969eca2e2cd163a0ab60661`.
Alle 15 erhaltenen Änderungspfade werden in den ersten und einzigen
Commit-Scope aufgenommen, zusätzlich die neue Korrekturdokumentation.
Alle Vorherbytes stammen aus dem neuen Checkpoint. Dieser native aktuelle
Ausgangsstand verwendet gemäß 2.4.3.7 `correction_of=null`; er ist kein
umetikettiertes Fehler-Result und verändert keine historischen Belege oder
Control-Zähler. Kennung, Rolle, Optimierungsumfang und Testpflichten bleiben
aus dem belegten offenen Rest erhalten. Bereits erfolgreiche Commits werden
nicht wiederholt. Die ausdrücklich beauftragte Einzelcommit-Grenze bleibt.

## Ursachen und begrenzte Korrektur

- 30 Dialogfälle scheiterten an `artifact_identity_mismatch`: der zusätzliche
  Goal-Token aus 26 Neunen verletzt das vorgeschriebene erste Zeichen 0…7.
  Das unbeteiligte Goal erhält stattdessen den gültigen Token aus 26 Zweien;
  das geänderte Goal mit Token 0 und die zusätzliche Erstellung mit Token 1
  bleiben getrennt. Es wird keine Identitätsprüfung abgeschwächt.
- 22 Plan-Proposal-/Transportfälle nennen `document_primary_missing` direkt.
  Zwei weitere Proposal-Checks melden Modellfehler 3 bei gekürzter Diagnose;
  die statische Prüfung ihres identischen Setups und nativen Prüfpfads ordnet
  sie derselben fehlenden Primärdokument-Voraussetzung zu. Sie bleiben im
  erneuten Gate Pflicht und werden nicht als bereits repariert bestanden gewertet.
- `PlanProposalCase`, Plantransport und Dialog erhalten jeweils das vorhandene
  native `record_value('document')` mit Rolle `primary_specification` zurück.
  Auch der Dialog durchläuft nach der ID-Prüfung diese vollständige native
  Qualifikation. Ein unbeteiligtes CFG-Artefakt ist dort nicht erforderlich;
  Projektkonfiguration, native Register, Originalplan und benötigte Goals
  bleiben erhalten. Jede veränderliche Fixture bleibt falllokal.

Die klare bestehende Spezifikation 9.2, 10.14, SR-REQ-0508 und SR-REQ-0467
fordert gültige Identitäten und genau ein nicht retirertes Primärdokument.
Es besteht keine normative Detaillücke und kein Anlass für einen
Klärungscommit oder eine Änderung der aktiven Katalogbindungen.

Dieser Bericht korrigiert konkret die DOC-Entfernung in den Punkten 6, 7
und 9 des [864-Berichts](bundle-864-small-native-fixtures.md) sowie die
fehlerhafte Goal-ID aus Punkt 9. Der historische Bericht bleibt bytegleich.
Die zehn Optimierungsbereiche bleiben vollständig enthalten: kleine native
Register, kompakte Metadaten und kleinere Work-Fixtures; bei den drei
betroffenen vollständigen Projekten bleibt nun das erforderliche DOC erhalten.
Produktcode, CLI, Formatverträge, Validatoren, Dauerhaftigkeit, Testnummern
und alle Testkörper/Parametervarianten bleiben gegenüber dem Checkpoint
unverändert. Große Graph-, Merge-, Analyzer- und Registerreferenzen sowie
der echte 65.537-Byte-Scannergrenzfall bleiben ebenfalls erhalten.

## Abnahme und offener Rest

Vor diesem einzigen Commit läuft das normale native N=3-plus-Pflichtauswahl-Gate.
Die vollständigen 6.247 Pflichttests aus 204 Dateien des ursprünglichen
864-Plans bleiben erhalten, einschließlich aller 54 fehlgeschlagenen Fälle
und sämtlicher transitiver Aufrufer der geänderten Helfer. Alle 29.715
Testidentitäten werden unverändert gesammelt. Keine Filter-/Skip-Ausnahme,
keine Zeitgrenze und kein Ersatz des Gates durch alte grüne Ergebnisse.

Dev prüft statisch, sammelt rein und validiert das Paket nativ; es führt
keinen Verhaltenstest aus. Eine bestandene Reparatur oder zusätzliche
gemessene Beschleunigung wird vor dem neuen Apply nicht behauptet.
Der Zielzähler 865 im Plan wird erst durch dieses erfolgreiche Gate und
den Commit wirksam. Bestätigt bleiben **952/999**, nächster Produktschritt
**21.u.R**, danach **21.u.C** mit getrennten vollständigen Abnahmen.
Der finale Ressourcenbeleg bleibt offen. Die
[maschinenlesbare Zuordnung](bundle-865-native-fixture-repair.json) hält
Quelle, Fehlerbelege, erhaltenen Rest und ausstehende Abnahme fest.
