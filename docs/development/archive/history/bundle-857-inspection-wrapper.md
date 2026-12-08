# Bundle 857 — native Optionen im Inspektionstest weiterreichen

30. November 2026. Das nativ geprüfte Result
`03267c980cf3462ec00106314ee12e47b9446b326a11a4f6f2b0297c92c0f9c5`
belegt die erfolgreichen Commits 21.s.R und 21.s.C aus Bundle 856 mit
27.112 beziehungsweise 27.018 bestandenen Tests. Bestätigter Endcommit:
`4014997b79749d0c50ffa47cce22a6fe548ba38d`, entsprechend **948/999**.
21.t.W scheiterte anschließend mit einem Fehler und 27.190 bestandenen
Tests. W wurde nicht committed; sein vollständiger erhaltener Arbeitsstand
ist die technische Basis. Frühere Erfolge gelten nicht für die Reparatur.

Der Fehler in
`test_host_cannot_remove_a_required_explicit_gate_during_source_loading`
entsteht beim Aufruf des testlokalen InspectionSnapshot-Wrappers. Er nimmt
nur die beiden Positionsargumente an. Die Projektinspektion muss seit 21.t.W
auch native Planquellen laden und übergibt dafür include_plan_sources=True.
Der Wrapper scheitert mit TypeError, bevor die beabsichtigte Gate-Mutation
und die tatsächliche native Inspektion stattfinden können.

Die Reparatur reicht sämtliche Keywordoptionen unverändert an den echten
InspectionSnapshot weiter. Die Gate-Liste wird weiterhin während des Ladens
geleert. Die bisherigen Assertions verlangen unverändert vollständige
Inspektion, genau den ursprünglichen negativen Befund und dessen rationale.
Es gibt keinen Ersatzparser, Fake-Erfolg, Skip, Xfail oder schwächeren Oracle.
Der native Konstruktor bleibt für Inhalt und Zulässigkeit der Optionen
zuständig. Das bereits vorbereitete Lesen echter Planmitglieder bleibt aktiv.
Weitere Testwrapper und die abhängigen R/C-Pfade wurden statisch geprüft.

Der untersuchte SARIF-Fall benötigt keine Änderung: Bei complete=false gibt
der bestehende Serializer bewusst das normale Envelope zurück. Nur ein
abgeschlossener Diagnosebericht trägt es in runs[0].properties.specroad.
Die beiden vorhandenen, getrennten Tests erhalten diese unterschiedlichen
Verträge und alle negativen Force-/Impactdaten unverändert.

Der vollständige offene Rest lautet **21.t.W, 21.t.R, 21.t.C**. Alle IDs,
Rollen implementation, exakten Commitnachrichten und ursprünglichen
Produktänderungen bleiben erhalten. Die Wrapperkorrektur gilt in allen drei
Zuständen. C behält die angekündigte Strukturkonsolidierung bei bytegleichen
R-Testdateien. Erfolgreiche 21.s-Commits und der Klärungspräfix werden nicht
wiederholt. correction_of bindet exakt den offenen Rest des Plans
`131c51dd0fea619b8b2c9b2306d97721a1c8a4fd9790a8e99487aad177635e80`.

Die gesamte 21.t-Gruppe einschließlich der übernommenen alten CLI-/Inspektions-
Abnahmen wird fortgeführt, ohne Teilung oder neuen Klärungscommit. Die
Spezifikation, alle aktiven Katalogbindungen, ursprünglichen Testidentitäten,
Testnummern und Pflicht-IDs bleiben erhalten. Jede Stage erhält vor ihrem
Commit ein eigenes Gate aus fälliger gefilterter N=3-Gruppe und vollständiger
ungefilterter Pflichtauswahl; die geänderte Testdatei ist ausdrücklich Pflicht.
Zielzähler 949, 950 und 951 gelten erst nach ihrem jeweiligen erfolgreichen
Commit. Nach der vollständigen Reparaturgruppe folgt unverändert 21.u.W:
Planparser, Kontext, Graph, Coverage, Merge und Analyzer gemeinsam unter
adaptiver Work-/Checkpointsteuerung, einschließlich großer nativer Fixtures
und sämtlicher Alt-Abnahmen. Diese eigenständige Integrationsgruppe wird
nicht als vorgezogener Teilstand in die Reparatur eingefügt und bleibt offen.

Dev führt ausschließlich statische Prüfung, reine Collection und native
Paketvalidierung aus. Keine Testkörper, Fixtures, Test-Unterprozesse oder
Ressourcenmessungen; keine behauptete Verhaltensabnahme. Historische Belege,
RESOURCE-FINAL-809 und die offenen finalen Ressourcen-/Integrations- und
menschlichen Abnahmen bleiben erhalten. Kein eigener Apply, Dienststart,
Git-Commit/Fetch/Push oder Budgetreset gehört zu dieser Übergabe.
