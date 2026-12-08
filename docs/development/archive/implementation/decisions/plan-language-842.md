# PLAN-LANGUAGE-842 — Originalbindung für Plan-Sprachfelder

29. November 2026. Delegierte Detailentscheidung gemäß SPECROAD-DECISION-1,
2.4.3.1 und dem gebundenen Vertrag 4 mit positivem Restbudget.

Das native saubere Result
`81dd849e0d6ad8eb630970f1024144108139fcbcb9204918e1ad0c78c974099a`
bestätigt 21.n.R/C und 933/999. Der nächste vollständige Schritt 21.o fordert
bereits Textdefaults und Planoriginalbindungen. T.3.1 bindet jedoch geschlossene
Kontextwerte über JCS; T.3.2 kennt bislang ausschließlich übergebenen Kontext.
Eine konkrete native Bytebindung und gemischte Defaults sind noch nicht
serialisiert. Gespeicherte Work-v2-Aufträge enthalten bereits feste Pointerlisten.

Ein bloßer Projektionshash übersähe Originaländerungen. Der Bytehash anstelle
des äußeren JCS-Hashes bräche T.3.1. Vollständiges Markdown im Kontext würde
unselektierte Texte exportieren. Vom Aufrufer behauptete Bytewerte sind keine
aktuelle native Beobachtung. Gewählt wird deshalb ein minimaler passiver
Metadatenwert innerhalb des bestehenden Kontextformats mit getrennten Hashes;
X.10.1 definiert ihn normativ. Ein kollidierender Aufruferwert wird abgewiesen.

Die typabhängigen Defaults gelten nur bei ausgelassener Pointerwahl; explizite
Listen behalten ihre genaue Bedeutung. Die additive Work-v3-Version speichert
diese Entscheidung ohne alte v1/v2-Aufträge umzudeuten. Sie benutzt denselben
Worker, dieselben Ergebnisbindungen und die vorhandenen Budget-/Workgrenzen.
Diese begrenzte additive Form ist konservativ und durch eine spätere explizite
Vertragsrevision weiterentwickelbar, ohne historische Originale umzuschreiben.

21.o bleibt eine vollständige W/R/C-Gruppe. Ihre Abnahme umfasst echte native
Quellen, gemischte Sprachen, eigenständige Felder, Notizpointer, Unicode/RTL,
kurze Titel, unavailable und same-revision-stale, frühe/späte Fortsetzung sowie
Profile/Glossar/SRX. Adaptertests benutzen die bestehende echte Library;
Coretests simulieren keine Sprachqualitätsfreigabe. Die echte Korpusabnahme
19.t, menschliche Reviews und der finale Ressourcenbeleg bleiben offen.
21.p und alle weiteren Planpositionen bleiben unverändert in der priorisierten
Folge. Jeder neue Zustand erhält sein eigenes tatsächliches Apply-Gate.
