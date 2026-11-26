# Bundle 822 — Plan-Endpunkte in Relationsreviews

Maßgebliche Quelle ist das native Fehler-Result
`5c2fb097d760b30f6d07232da6e621dfcfcde29b974e61995be64c8600c60583`.
Bundle 821 hat **21.f.W mit 26.389 bestandenen Tests** erfolgreich als
`da5c45b40a22eade4d1cbadc0d758540399bfb11` committed. Dieser Commit bleibt
erhalten. Das folgende R-Gate endete mit **26.431 bestandenen Tests und einem
Fehler**, ohne Skip/XFail, Timeout oder Abbruch. Bestätigt sind 907/999
Positionen; der uncommittete R-Snapshot ist der vollständige Vorherstand.

## Diagnose und Reparatur

Der native Fall
`test_recorded_contains_review_uses_native_publication_and_turns_suspect_after_edit`
scheiterte bereits beim Erstellen des Reviewrecords mit `schema_any_of` an
`/record/source_id`. Graph und Reviewkontext enthalten den Plan korrekt;
die lokale Recordprüfung ließ für die beiden gebundenen Endpunkt-IDs jedoch
nur die ursprünglichen 28 Artefakttypen zu. Deshalb wurde die gültige IPLAN-ID
vor der Veröffentlichung abgewiesen.

Nur `source_id` und `target_id` des Relationsreviews erhalten zusätzlich
die beiden bereits spezifizierten Planidentitäten. Deren Grammatik stammt
aus dem vorhandenen Planschema: ausschließlich random128-v1, keine erfundene
Legacy-Planidentität. Die übrigen Recordfelder und Recordtypen bleiben
unverändert. Die historischen 0.2-Migrationsverträge verwenden ausdrücklich
weiterhin die geschlossene alte Schemavariantenbildung. Bestehende Original-
Evidence, Baselines, Reviews und deren Hashdomänen werden nicht umgeschrieben.

Ein globales Aufweiten aller generischen Recordreferenzen wäre unnötig;
das Umgehen der Schema- oder nativen Veröffentlichungsprüfung wäre falsch.
Spezifikation X.2/X.5 und der vollständige 21.f-Umfang verlangen bereits
die gemeinsame Graph-/Reviewintegration. Eine neue Detailklärung ist nicht
erforderlich. Die vorherigen Markdown-Lese- und Testparameterkorrekturen
bleiben erhalten.

Der vorhandene native Regressionstest behält sämtliche bisherigen Assertions:
echte Veröffentlichung, aktuelle Auswahl, anschließende fachliche Änderung,
Suspect-Status und unveränderte Revieworiginalbytes. Zusätzlich prüft er den
passiven Recordleser und öffentlichen Schemakatalog, beide Endpunktpositionen,
beide Plantypen und alte reguläre IDs. Unbekannte, fehlerhafte und unzulässige
Legacy-Plan-IDs müssen abgewiesen werden. Die geschlossene historische
Schemavariante bleibt für Plan-IDs ablehnend. Keine Test-ID oder Nummer ändert
sich; die ganze Testdatei und die betroffenen Schema-/Migrationsverbraucher
gehören zur Pflichtauswahl.

## Vollständige Fortsetzung

`correction_of` bindet genau den noch offenen Präfix aus Bundle 821:
**21.f.R → 21.f.C → 21.g.W → 21.g.R → 21.g.C**. Die fünf ursprünglichen
implementation-Rollen, IDs, Commitnachrichten und vollständigen Umfänge bleiben
erhalten. Die Reparatur wird in allen abhängigen Zielständen fortgeführt;
C übernimmt jeweils die R-Tests bytegleich. Keine neue Stage wird angehängt.
Jede Stage wird erst vor ihrem eigenen Apply-Gate ausgebracht und nur nach
dessen Erfolg committed. Die Rotation ist 2, 0, 1, 2, 0; Zielzähler 908 bis
912 gelten erst nach dem jeweiligen Gate und Commit. Danach folgt 21.h.W.
Finale Ressourcen- und menschliche Abnahmen bleiben offen.

Dev führt ausschließlich statische Prüfung, reine Collection und native
Paketvalidierung aus. Die erneute Verhaltensabnahme erfolgt ausschließlich
in Apply und wird durch die Vorbereitung nicht als bestanden behauptet.
