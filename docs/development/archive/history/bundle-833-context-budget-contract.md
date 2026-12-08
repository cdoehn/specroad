# Bundle 833 — Budgetvertrag des Planungskontexts

Das native Fehler-Result
`614d90781efb7595532f4bea1fc220371c80c15252ee2bd50436d8bdacf808e7`
bestätigt aus [Bundle 832](bundle-832-proposal-plan-snapshot.md)
**21.j.R** in `3784928fd5dad6b19f16e90d33cb5035cbba5e11`
mit **26.698 bestandenen Tests** und **21.j.C** in
`70ce5a32cd300d0f2a16c6b7a33a2b52bb0fbda2` mit **26.713 bestandenen Tests**.
Bestätigt sind damit **921/999** Produktpositionen. **21.k.W** scheiterte
anschließend mit **einem Fehler bei 26.715 bestandenen Tests**. Sein
vollständiger erhaltener Arbeitsstand ist die Korrekturbasis. Die früheren
Nachweise bleiben unverändert an ihre damaligen Zustände gebunden.

Der Fehler liegt in
`DescriptionRobustnessTests.test_all_current_handlers_explicitly_declare_no_continuation`:
Die unabhängige Erwartungsliste für `budget_policy_version` enthält den neu
registrierten Leser `plan.context` noch nicht und erwartet deshalb `null`
statt `runtime-budget-v2`. Der bestehende Leser verwendet bereits die
gemeinsamen Laufzeitoptionen und die Verbrauchsbilanzierung. Nach X.8.2
beendet er den öffentlichen Aufruf synchron; sein prozesslokal fortsetzbarer
Snapshot ist ausdrücklich kein dauerhafter Code-8-Checkpoint. Budgetregel
und dauerhafte Fortsetzung sind daher zwei getrennte Eigenschaften.

Die Korrektur ergänzt ausschließlich `plan.context` in der unabhängigen
Budgeterwartung. Alle bisherigen Assertions zu Fortsetzung, Exitcodes,
Checkpointalgorithmen, Seiteneffekten und Locks bleiben erhalten. Der Test
prüft jeden Befehl als benannten Unterfall, damit ein weiterer Vertragsfehler
den betroffenen Befehl ausweist und die übrigen Befehle ebenfalls geprüft
werden. Testidentität und Nummer bleiben unverändert. SR-TC-0756 bindet
diesen bestehenden maschinenlesbaren Vertrag zusätzlich an die vollständigen
Kontextfälle. Keine neue Produktregel oder Spezifikationsklärung ist nötig.

Der vollständige offene Rest bleibt **21.k.W, 21.k.R, 21.k.C**, jeweils mit
der ursprünglichen Rolle `implementation`, vollständigem Scope und eigenem
Apply-Gate. `correction_of` bindet genau diesen Rest des Plans
`162a7b9d39960f367c56f53d21aecb1fce1bafa3ebcb8b6def5ce6270e0b272c`.
Die erfolgreiche 21.j-Gruppe und die frühere Klärung werden nicht wiederholt.
Alle drei Zustände enthalten dieselbe Testkorrektur; die ursprünglichen
W/R-Implementierungen, Randfälle und C-Konsolidierung bleiben erhalten.
C behält sämtliche W/R-Testbytes. Es gibt keine Planaufteilung.

Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Syntax,
reine Collection und native Paketprüfung sind Vorbereitung, keine Abnahme.
Die ursprünglichen Pflichtauswahlen, die vollständige geänderte Testdatei
und ihre einschlägigen Regressionen bleiben ungefiltert verpflichtend.
N=3, die append-only Testnummerierung und die Laufzeithistorie bleiben erhalten.

Die Zielzähler **922, 923 und 924** gelten erst nach dem jeweiligen
erfolgreichen Apply-Gate und Commit. Danach folgt die vollständige Gruppe
**21.l** zu gemeinsamen Spec-/Planproposals, beginnend mit **21.l.W**.
Gesamtintegration 21.w/x, finale Ressourcenabnahme nach RESOURCE-FINAL-809
und menschliche Reviews bleiben offen. Dieses Bundle führt keine Messung,
Dienstaktion, Budgetänderung oder Produktfreigabe durch.
