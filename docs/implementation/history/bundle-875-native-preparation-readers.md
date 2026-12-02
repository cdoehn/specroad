# Bundle 875 – native Leser der Abschlussvorbereitung korrigieren

Quelle ist das native Fehler-Result mit SHA-256
`5dc3dfd426d3b6aa7b8150c3d7a5d37ee253cd9c6fe23f740bcfc2baa5b3190b`.
Bundle 874 scheiterte vor dem Commit **21.y.W**: 8331 Tests bestanden,
drei Tests fehlgeschlagen; kein neuer Commit. Bestätigt bleiben **963/999**
Produktpositionen nach 21.x.C. Der erhaltene Arbeitsstand ist vollständig
als Korrekturbasis gebunden; keine Rücksetzung und keine Wiederholung
erfolgreicher Commits.

Die drei Fehler in `test_final_measurement_preparation.py` betreffen die
native Fixture-Erzeugung, die vollständige Messvorbereitung und die
hierarchischen Planquellen. Alle enden mit `record_type_not_supported`,
weil der Generator Requirements an `RecordArtifact` übergibt. Dieser Leser
ist ausdrücklich für andere Datensatztypen zuständig. Requirements werden
nun durch `RequirementArtifact` einschließlich des bestehenden Domain-Schemas
geprüft; das Dokument behält den nativen Record-Leser. Die erzeugten Bytes,
Typgrenzen und obligatorischen Prüfungen werden nicht abgeschwächt.

Die vorhandene kleine Acht-Artefakt-Prüfung liest zusätzlich jedes erzeugte
Requirement unabhängig durch den nativen Reader zurück und vergleicht seine
vollständigen Bytes und Werte. Die unveränderten Größen-, Kanten-, Hierarchie-,
Überlappungs-, Coverage- und Vorbereitungsoracles bleiben Pflicht. Die echten
1k-/10k-Referenzgrößen sowie viele und tiefe Pläne bleiben unverändert; normale
Verhaltenstests erzeugen weiterhin nur ihre kleinen vollständigen Fälle.

Die statische Prüfung der abhängigen, bisher nicht ausgeführten 21.z-Stände
zeigt außerdem falsche Pfade im Review-Test: `parse_plan` verlangt den
kanonischen projektbezogenen Trägerpfad. Die Projektdateien verwenden jetzt
ihren relativen nativen Pfad, die unveränderten B/O/T-Kopien denselben
ursprünglichen Trägerpfad. Alle Titel-, Checkbox-, Identitäts-, Quellen- und
Reviewprüfungen bleiben erhalten. Dies ist eine Korrektur des Testeingangs,
keine Änderung oder Umgehung des produktiven Identitätsvertrags.

Die vollständige offene Folge bleibt **21.y.W/R/C, 21.z.W/R/C**, mit ihren
ursprünglichen IDs, Rollen und Commitnachrichten. Alle sechs Stages enthalten
die jeweils nötige Korrektur und behalten getrennte N=3-plus-Pflichtgates vor
ihrem Commit. C enthält weiterhin ausschließlich die ursprünglichen
Strukturkonsolidierungen auf Basis des korrigierten W/R-Verhaltens. Kein
Endstand wird vor dem ersten Gate installiert. `correction_of` bindet genau
den belegten vollständigen Rest aus 874; kein Klärungspräfix wird angefügt.

In Dev erfolgen nur statische Prüfung, reine Collections und native
Paketvalidierung; keine Testkörper, Fixtures, Test-Unterprozesse oder neuen
Ressourcenmessungen. Die folgenden Stufenzähler sind Ziele und gelten erst
nach dem jeweiligen erfolgreichen Apply-Commit. Nach vollständigem Erfolg
sind **969/999** erreicht; nächste Gruppe bleibt **20.i**. Menschliche
Originalreviews und RESOURCE-FINAL-809 bleiben offen. Vorbereitung ist weder
Ressourcenabnahme noch Release- oder Benutzungsfreigabe.
