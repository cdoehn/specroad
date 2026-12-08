# Bundle 839 — vollständige native Planquellen im Merge

28. November 2026. Das native Fehler-Result
`19c115b9722729dfc45c892cfb785dd9299bfdd0cc49c1adff7768623332d500`
bestätigt den Klärungscommit **PLAN-MERGE-838** mit **7.878 bestandenen Tests**
und Commit `28117b803bf10ff34669ffd210a1e73e9e3ca7b6`.
Anschließend scheiterte **21.m.W**: **16 Fehler, 26.640 bestandene Tests**.
Der native Fortschrittsrecord enthält keinen weiteren Commit; bestätigt bleiben
**927/999** Produktpositionen. Die erfolgreichen Tests gelten nur für die
damals geprüften Zustände, nicht für diese Reparatur.

Alle 16 Fehler entstehen vor der fachlichen Mergeprüfung durch
`plan_markdown_reader_required`: Die vollständige lokale Quellaufnahme benutzte
den ausschließlich für JSON vorgesehenen Inventarleser. Der bestehende native
Planleser wird nun ausdrücklich für Mergequellen gewählt; seine Projektionen
werden mit dem Planschema geprüft. Der bisherige JSON-Standard des gemeinsamen
Bundleadapters bleibt erhalten. Auch die gepinnte Git-Quellaufnahme bindet die
konfigurierten Markdownträger vollständig, einschließlich Originalbytes,
Pfad-/Schema-/Sicherheitsprüfung und späterer Nachbeobachtung. Es gibt keine
JSON-Schattenkopie, keinen stillen Dateiausschluss und keine Schreibfreigabe.

Die 16 ursprünglichen Fehlerfälle bleiben bytegleich. 15 zusätzliche
Quellregressionen prüfen lokale und gepinnte Gitquellen in allen drei Rollen,
vollständige Bytes und gemeinsame native Modellwurzel, Edit/Remove/Add bei
lokaler Nachbeobachtung sowie ungültige Träger, fehlende Migration und Symlinks.
Kleine vollständige Originalprojekte durchlaufen die echten Parser und
Validatoren; die bestehenden vollständigen Quellarten-, Sprachregister-,
Archiv- und Writerregressionen bleiben verpflichtend.

Der vollständige Rest aus [Bundle 838](bundle-838-plan-merge.md) wird in
derselben Reihenfolge und mit allen ursprünglichen Rollen `implementation`
fortgesetzt: **21.m.W/R/C**, danach **21.n.W/R/C**. Die Reparatur wird in alle
abhängigen Zielzustände übernommen. Keine Wiederholung des Klärungscommits,
keine neue Detailentscheidung, keine Scopeverkürzung und kein angehängter
weiterer Planschritt. R behält alle Randfälle; C behält jeweils identische
W/R-Testbytes und seine echte Strukturänderung.

Jede Stage erhält ihr eigenes Apply-Gate vor dem Commit: gefilterte fällige
N=3-Gruppe plus vollständige ungefilterte Pflichtauswahl, einschließlich aller
ursprünglich gebundenen Pflicht-IDs, der Fehlerfälle und der betroffenen
Helferregressionen. Die 31.052 bereits im Fehlerstand vergebenen Testnummern
bleiben unverändert; neue Identitäten werden danach je Zielstand angehängt.
Die noch nicht installierten späteren Stages erhalten entsprechend neue
Folgebindungen. Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus.
Collection, statische Analyse und native Paketprüfung sind keine Verhaltensabnahme.

Zielstände **928/929/930** und **931/932/933** gelten erst nach den sechs
einzelnen erfolgreichen Gates und Commits. Danach folgt **21.o.W**. Die
Gesamtintegration 21.v/w/x, RESOURCE-FINAL-809 und die menschlichen Endabnahmen
bleiben offen. Es wird weder ein neuer Messwert noch eine Produktfreigabe oder
ein Budgetreset behauptet.
