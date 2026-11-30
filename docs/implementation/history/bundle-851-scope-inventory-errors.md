# Bundle 851 — Fehlervertrag der Scope-Inventur

30. November 2026. Das native Result
`2562dd71d329e3f1673a092fdeabd4690d9e0b2207303471a33a6de0e9c9f834`
bestätigt **PLAN-BASELINES-850** in Commit
`b9bef0f90ce3314886c45f203a44ed2dae38a9a9` nach **7.963 bestandenen Tests**.
Das anschließende Gate **21.q.W** endete mit **zwei fehlgeschlagenen und
26.847 bestandenen Tests**. Kein Produktcommit der Gruppe 21.q entstand;
bestätigt bleiben **939/999** Positionen. Der vollständige erhaltene
W-Arbeitsstand und alle offenen Stages **21.q.W/R/C** bilden die Korrekturbasis.
Der erfolgreiche Klärungscommit wird nicht wiederholt.

Beide Fehler betreffen den unveränderten maschinenlesbaren Fehlervertrag:
`test_stale_or_reduced_scope_provider_inventory_is_rejected[changed-record]`
und `test_scope_inventory_must_match_exact_model_bytes_and_resource_inventory[source]`.
Ein jeweils in sich gültiger JSON-Quelldatensatz aus einem anderen Modellstand
wurde weiterhin abgewiesen, aber als `verification_scope_source_binding_mismatch`
statt `verification_scope_inventory_mismatch` klassifiziert. Die Planintegration
hatte den früher getrennten Vergleich von Eigenbindung und Modellinventur in
einen einzigen Vergleich mit dem aktuellen Modell zusammengezogen.

Für normale JSON-Quelldatensätze wird daher zuerst die Konsistenz mit den eigenen
Originalbytes nativ rekonstruiert und geprüft. Ein inkonsistenter Datensatz bleibt
ein Source-Binding-Fehler; ein konsistenter fremder Datensatz ist wieder ein
Inventory-Mismatch. Anschließend gelten sämtliche bisherigen Typ-, Eindeutigkeits-,
Modell-, Ressourcen- und Abhängigkeitsbindungen unverändert. Planprojektionen
behalten ihre native Modellrekonstruktion, abgeleiteten Relationen und gesonderte
Markdown-Originalhashprüfung; sie werden nicht als JSON-Dateien interpretiert.
Die Korrektur wird in alle drei noch offenen Zustände übernommen.

Die alten Test-IDs, Varianten und Assertions sowie alle ursprünglichen W/R-Tests
bleiben bytegleich. Beide fehlgeschlagenen Fälle werden ausdrücklich in jeder
Pflichtauswahl gebunden; alle bisher angekündigten Pflichtfälle und betroffenen
Konsumenten bleiben erhalten. Der vorhandene R-Fall mit unveränderter Projektion,
aber geändertem Markdownträger verlangt weiterhin die Source-Binding-Abweisung.
Es wird kein Fehler als Erfolg umgedeutet und keine Prüfung entfernt.

W enthält weiterhin die vollständigen nativen Baseline-, Scope-, Varianten-,
Release-/Milestone-/Roadmap-Pfade und die ausdrückliche zusätzliche Planabdeckung.
R erhält die gesamte angekündigte Randfall- und Sicherheitsvervollständigung;
C erhält die strukturelle Konsolidierung bei unveränderten W/R-Testbytes.
IDs, Rollen `implementation`, Commitnachrichten, Reihenfolge und eigene
N=3-plus-Pflichtauswahl-Gates bleiben erhalten. Die Zielstände **940/941/942**
gelten erst nach dem jeweiligen erfolgreichen Gate und Commit. Ein rotes Gate
beendet die Folge unter Erhalt des bisherigen Commitpräfixes.

**Vorausschauender Rest:** 21.r.W/R/C bleibt vollständig als nächste Gruppe
priorisiert. X.10 fordert explizite versionierte Austauschprofile, trennt
semantische Projektion von Markdown-Byteerhaltung und erlaubt einen verlustfreien
Roundtrip nur mit vollständigem Träger und Rohtextspannen. Die bisherigen
NDJSON-Hüllen erlauben nur `artifact`/`change_plan`; CSV-Profile und ReqIF-Mappings
binden die bisherigen Objektprojektionen. Eine konkrete neue Trägerhülle,
Profilversion und zugehörige Import-/Verlustabbildung ist dadurch nicht schon
festgelegt. Diese Normentscheidung gehört vor die vollständige 21.r-Umsetzung;
sie wird nicht verdeckt in den bereits offenen 850-Rest oder dessen Anhang
aufgenommen. Keine vorgezogene Teilimplementierung und keine neue Klärung in 851.

Spezifikation 0.2.115, sämtliche aktiven Normbindungen und historische Belege
bleiben erhalten. Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse
aus. Reine Collection, Syntax- und Paketprüfungen sind keine Verhaltensabnahme.
RESOURCE-FINAL-809, finale Ressourcenmessungen, Endintegration und erforderliche
menschliche Abnahmen bleiben offen; keine neue Messung oder Betriebsfreigabe.
