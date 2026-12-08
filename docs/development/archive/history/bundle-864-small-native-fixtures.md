# Bundle 864 — kleinere native Fixtures, ein OFF-PLAN-Commit

1. Dezember 2026. Das native Result
`e200add34a0a5e78bb23e3415a30129391ebd924cb7b3e5622d25c05754f64c1`
bestätigt Bundle 863 mit sauberem Commit
`f71b8e605b3882b898114279f8e012a825b59ea7` und erfolgreichem normalem
21.u.W-Gate: 27.308 Tests bestanden, davon 26.635 in der Pflichtauswahl.
Damit sind **952/999** Produktpositionen bestätigt; **21.u.R** folgt als
nächste Produktposition, danach **21.u.C**. Historische Offen-Aussagen aus
861–863 beschreiben ihre damaligen Quellen.

Der ausdrückliche Auftrag fasst die zehn vorgeschlagenen Fixture-Optimierungen
in genau einer Stage `OFF-PLAN-FIXTURE-SPEED-864`, Rolle implementation,
zusammen. Die Commitnachricht lautet
`OFF-PLAN test: kleine native Fixtures bei erhaltener Verhaltensabdeckung`.
Die Stage verändert Testdaten und ihre Übergabe, keinen Produktcode und keine
fachliche Spezifikation. Sie zählt keine weitere Produktposition ab.

| Nr. | Änderung | Erhaltene Aussage |
| --- | --- | --- |
| 1 | Work-/Graphprojekte verwenden das vorhandene native Vier-Einträge-Sprachregister. | Echte Register-, Policy-, Hash- und Quellprüfung; vollständiges Register in den bestehenden Register- und Integrationsreferenzen. |
| 2 | Vier Work-Vergleiche verwenden sechs Anforderungen und zwei Pläne statt 24 und sechs. | progress, coverage, impact und context; implementierte und offene Einträge; schrittweise Fortsetzung, vollständiger Ergebnisvergleich, Quell- und Replay-Unveränderlichkeit. |
| 3 | Normale Work-/Graph-Planmetadaten sind kompakt formatiert. | Native Markdown-/JSON-Parser und unveränderte Metadaten; eigener mehrzeiliger Scannerfall und unveränderte Parserreferenzen. |
| 4 | Work-/Graphbasis enthält nur das benötigte Goal, keine unbeteiligten DOC-/CFG-Artefakte. | Unbeteiligtes natives Goal und unveränderte Fremddatei; alle fachlichen Anforderungen und Planverknüpfungen. |
| 5 | Plantransport verwendet das kleine native Register. | Alle vier Kombinationen aus Modul/PYZ und Root/Unterprojekt sowie echte separate Prozesse, Paketbindung und Hostreview. |
| 6 | Plantransport entfernt unbeteiligte DOC-/CFG-Artefakte aus seiner Basis. | Goal, Originalplan, neue Anforderung, wiederholte Planänderung, Originalbytes und atomare Publikation. |
| 7 | PlanProposalCase startet nur mit Goal und Plan. | spec/plan/mixed, Auswirkungen, Löschung, Freigaben, Quellenwechsel und unveränderte negative Fälle. |
| 8 | Der Proposal-Dialog verwendet das kleine native Register. | Beide vollständigen echten Freigaberunden, Widerruf der alten Freigabewirkung, native Belege und endgültige Publikation. |
| 9 | Der Dialog enthält ein geändertes und ein unbeteiligtes Goal statt DOC/Goal/CFG. | Gezielte Änderung plus unveränderte fachliche Quelle; zusätzliche Erstellung mit kollisionsfreier eigener ID. |
| 10 | Python-Matrix-Origin und separate positive Validierung verwenden kleine Register. | Alle zehn Minor-/Routenvarianten; DOC/CFG bleiben im Transport für echte unavailable-Diagnosen und Rendering erhalten. |

Die große direkte Graphreferenz behält 160 Anforderungen, 16 Planträger,
192 Knoten und 176 Beziehungen. Der dauerhafte Graphfall behält 13 Anforderungen,
vier Planträger, 21 Knoten und 56 Beziehungen: 133 Arbeitsschritte überschreiten
weiterhin die echte 128-Schritte-Grenze. Der mehrzeilige Scannerfall behält die
unvollständige native Projektion und verwendet nun ausdrücklich einen
65.537-Byte-Träger; er prüft in capture und validate die beiden Originalbereiche
65.536 + 1 Byte. Die langen Merge- und Analyzerreferenzen bleiben unverändert.
Auch Tests für das vollständige Register, Sprach-Tags und native Markdownquellen
gehören ausdrücklich zur Pflichtauswahl. Andere Helferaufrufer behalten ihre
bisherigen Standardfixtures; veränderliche Projektzustände bleiben getrennt.

Alle Test-IDs und Parametervarianten bleiben erhalten. Bestehende Assertions
bleiben bis auf die drei an die kleinere Work-Fixture gebundenen Anzahlen
erhalten; der Scannerfall gewinnt die expliziten Blockgrenzen und Quellerhaltung.
Keine Skips, schwächeren Fehlererwartungen, Zeitgrenzen, Ersatzvalidatoren oder
ausgelassenen Dauerhaftigkeitsprüfungen. Keine Verteilung eines Testkörpers auf
zusätzliche Worker. Die bisherigen großen Register werden nicht aus dem Produkt
oder den entsprechenden Referenzfällen entfernt.

Vor dem einzigen Commit läuft das normale native N=3-plus-Pflichtauswahl-Gate.
Die Pflichtauswahl umfasst die vollständigen geänderten Testdateien, die
statisch ermittelten transitiven Helferaufrufer und die genannten erhaltenen
Integrationsreferenzen. Collection, Syntax- und Bundle-Prüfung in Dev sind keine
Verhaltensabnahme; die Laufzeiten entstehen erst im frischen Apply-Lauf. Es wird
noch keine gemessene Beschleunigung oder bestandene Stage behauptet. Historische
Laufzeiten, stabile Testnummern, Kataloge und Endabnahmen bleiben erhalten.

Die [maschinenlesbare Zuordnung](bundle-864-small-native-fixtures.json) hält
Quelle, Scope und offene Abnahme fest. Der Produktplan bleibt bei **952/999**,
R/C bleiben getrennt offen. Ressourcenbenchmarks bleiben bis zur unveränderten
finalen Abnahme aufgeschoben. Keine neue Detailklärung und kein Control-Start.
