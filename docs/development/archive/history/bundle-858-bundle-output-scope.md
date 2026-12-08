# Bundle 858 — expliziter Scope im Bundle-Ausgabetest

1. Dezember 2026. Das nativ geprüfte Result
`4d2078c9fa0925cff8d7967695ecfeaad7e97e87d7ef1f1a46fc7743b06c40a8`
belegt den erfolgreichen Commit **21.t.W** aus Bundle 857 mit 27.197
bestandenen Tests. Bestätigter Commit:
`359fc37060fd3aad7bb71927edfffa3ade1aa672`, entsprechend **949/999**.
Das anschließende R-Gate meldete einen Fehler und 27.282 bestandene Tests.
21.t.R wurde nicht committed; sein vollständiger erhaltener Arbeitsstand
bleibt die technische Grundlage. Frühere Erfolge gelten nicht als Nachweis
für die neue Reparatur.

Der fehlgeschlagene Fall
`test_real_payload_publication_never_shares_stdout_with_json_result[bundle]`
rief bundle.create ohne --scope auf. Der native Handler verlangt Scope und
Ausgabeziel ausdrücklich und gab deshalb vor der Veröffentlichung korrekt
Exitcode 2 mit CORE_USAGE zurück. Der bestehende öffentliche Vertrag und
die bisherigen positiven sowie negativen Bundle-Tests bestätigen dies.
Die Exportvariante hatte ihre erforderliche Scopeoption bereits angegeben.

Die Reparatur ergänzt ausschließlich --scope project im Bundle-Aufruf des
Tests. Es gibt keinen neuen impliziten Default und keine Produktänderung
gegenüber dem bereits vorbereiteten R/C-Verhalten. Der Test veröffentlicht
weiterhin eine echte ZIP, prüft deren vollständigen SHA-256 und native
Modellverifikation, liest separat das JSON-Envelope 2.1.0 und verlangt
unveränderte normative Projektdateien. Alle Assertions, Parameterfälle,
Testidentitäten und Testnummern bleiben erhalten; keine Attrappen, Skips,
Xfails, Ausnahmeunterdrückung oder Ersetzung durch einen Negativtest.
Die testlokale Wrapperkorrektur aus Bundle 857 bleibt unverändert erhalten.

Der vollständige offene Rest lautet **21.t.R, 21.t.C**. IDs, Rollen
implementation, exakte Commitnachrichten und sämtliche ursprünglichen
Produktänderungen bleiben bestehen. Die Eingabekorrektur gilt in beiden
Zuständen. C behält seine eigenständige Strukturkonsolidierung bei
bytegleichen R-Testdateien. Erfolgreiches W sowie frühere Produkt- und
Klärungscommits werden nicht wiederholt. correction_of bindet exakt die
beiden offenen IDs des ursprünglichen Plans
`fe19f1d5bb504720a7bc823ba1a668f7392e8f1509bddff25574b4f60f8a1b56`.

Jede Stage erhält vor ihrem Commit ein eigenes Apply-Gate aus fälliger
gefilterter N=3-Gruppe und vollständiger ungefilterter Pflichtauswahl.
Alle früheren Pflicht-IDs bleiben erhalten; die gesamte geänderte Testdatei
und die nativen Bundle-/Export- und Usage-Regressionen sind ausdrücklich
Pflicht. Die Zielzähler 950 und 951 gelten erst nach ihrem jeweiligen
erfolgreichen Commit. Der gesamte R-Scope einschließlich Fehlerpfaden,
SARIF, großen Ergebnissen, quiet und Force/Impact bleibt unverändert.

Die priorisierte nächste Gruppe **21.u.W/R/C** bleibt vollständig offen:
Planparser, Kontext, Graph, Coverage, Merge und Analyzer gemeinsam mit
adaptiver Work-/Checkpointsteuerung, großen nativen Fixtures sowie den
zugeordneten alten Restabnahmen. Dazu gehören die Gleichheit fortgesetzter
und ungeteilter Ergebnisse, Quellenwechsel, partielle Parsebereiche,
Spooling, Relokation und schreibfreie readonly-/dry-run-Pfade. Dieses
Reparaturbundle schließt den vollständigen alten Rest ohne Planaufteilung;
es zieht keinen Teil dieser eigenständigen Integrationsgruppe vor.

Keine normative Detaillücke ist für diese Korrektur offen. Spezifikation,
aktive Katalogbindungen und Budgetvertrag bleiben unverändert. Dev führt
ausschließlich statische Prüfung, reine Collection und native
Paketvalidierung aus, keine Testkörper, Fixtures oder Test-Unterprozesse.
Das ist keine Verhaltensabnahme. Historische Belege und RESOURCE-FINAL-809
bleiben erhalten; neue Ressourcenmessungen sowie abschließende Integrations-
und menschliche Abnahmen bleiben offen. Kein eigener Apply, Dienststart,
Git-Commit/Fetch/Push oder Budgetreset gehört zu dieser Übergabe.
