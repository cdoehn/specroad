# Bundle 841 — vollständiger Plan-Merge-Rest nach dem W-Abschluss

29. November 2026. Das native Result
`e11c37ab6dd7e8f24987330b9d6b1c075077b9c5d53cb65b58e4038d72c89c89`
bestätigt **21.n.W** aus [Bundle 840](bundle-840-plan-merge-validation-sources.md)
mit **26.692 bestandenen Tests** und Commit
`0583b11356a29a4f2faa1c11a4a2ac2c5b1e1eda`. Bestätigt sind damit **931/999**
Produktpositionen. Das anschließende Gate **21.n.R** endete mit **drei Fehlern
und 26.754 bestandenen Tests** ohne weiteren Commit. Die Ergebnisse gelten
für die damaligen Stände, nicht als Abnahme der folgenden Korrektur.

Zwei parametrische Work-Fälle erreichten ihre Fortsetzungsprüfung nicht:
Die Quellkopie hat keine aufgezeichnete Buildidentität, die native Work-Erzeugung
weist sie deshalb mit `recorded_runtime_build_required` zurück. Der Test bindet
nun ausdrücklich die vorhandene, als synthetisch bezeichnete Fixture
`support.merge_matrix.recorded`, wie die übrigen Work-Verhaltenstests.
Sie ersetzt nur die Build-Testvoraussetzung. Work-Checkpoints, native
Mergevorbereitung, Originalquellenprüfung und direkter/fortgesetzter
Ergebnisvergleich bleiben echt; die Produktprüfung wird nicht abgeschwächt.

Der dritte Fall erwartete ausschließlich zwei spätere planspezifische
Diagnosen. Die vollständige native Zielprüfung erreicht zuvor
`project_validation_report` → `export_scope` → `ScopeSeedInputs` →
`RelationReferences`: Die abgeleitete `requires_entry`-Kante zeigt auf den
gelöschten Eintrag und scheitert korrekt mit `missing_relation_target`.
Der Test verlangt jetzt genau diese strukturierte Diagnose einschließlich
Stage, physischem Planpfad und Relationspointer. Zusätzlich belegt er den
fehlenden Ziel-Eintrag, den unveränderten äußeren Verweis, die verweigerte
Zieldateiausgabe, offene Ziel-/Publikationsgates und unveränderte Quelldateien.
Ein beliebiger Fehler genügt nicht; kein Verweis wird still entfernt.

Fortgesetzt werden ausschließlich die offenen IDs **21.n.R, 21.n.C**, beide
mit ursprünglicher Rolle `implementation`, Commitnachricht, vollständigem
Umfang und eigener Abnahme. `correction_of` bindet den alten Plan
`d32216097d2f9a38bffec2609699f1f1ea6e9b3bb9a0a00497d22aecc4de03aa`
und genau diesen Rest. PLAN-MERGE-838, 21.m.W/R/C und 21.n.W bleiben erhalten.
Alle übrigen Testdateien und sämtliche Testidentitäten bleiben unverändert.
C erhält dieselben korrigierten R-Testbytes und seine ursprüngliche
Konsolidierung der Auflösungsbatchprüfung, ohne zusätzliche Produktregeln.

Jede Stage behält ihr eigenes N=3-plus-Pflichtauswahl-Gate vor dem Commit;
die gesamte frühere Pflichtmenge und alle drei Fehlerfälle bleiben Pflicht.
Die **31.102** schon vergebenen Testnummern bleiben bytegleich. Dev führt
keine Testkörper, Fixtures oder Test-Unterprozesse aus. Reine Collection,
Syntax und native Paketvalidierung sind keine Verhaltensabnahme.

Die Zielstände **932/933** gelten erst nach den jeweiligen erfolgreichen
Apply-Gates und Commits. Danach folgt vollständig **21.o.W**. Bei der
Vorausschau ist dessen Planquellen-Kontextbindung noch festzulegen: X.10
verlangt einen originalen Datei-Bytehash, während T.3.1 für das bestehende
Kontextfeld den JCS-Hash des Wertes fordert und T.3.2 nur explizit gelieferte
Kontextwerte zulässt. Eine kompatible native Ressourcenform samt Herkunfts-
und Kollisionsregeln wird hier nicht still eingeführt; eine neue Klärung
darf nicht an den offenen Korrekturrest angehängt werden. 21.o bleibt offen,
ungeteilt und wird nicht durch einen Teilcommit ersetzt.

Gesamtintegration 21.v/w/x, RESOURCE-FINAL-809 und menschliche Endabnahmen
bleiben offen. Keine Ressourcenmessung, Budgeterneuerung oder Produktfreigabe
wird behauptet. Historische Belege und Spezifikation bleiben bytegleich.
