# Bundle 852 — verlustbewusster Planaustausch

30. November 2026. Das native Result
`126e470d6073b866bacaa32a44bcf1b67ec7bd8b922c0f3b268533813d68e8f8`
bestätigt Bundle 851 vollständig: 21.q.W/R/C mit 26839/26865/26881
bestandenen Tests. Endcommit `65acb1cf0a93c64f14b9abe2f9d3f1d80cd83acf`,
sauberer Endstand. Bestätigt sind 942/999 Produktpositionen, kein offener
Korrekturrest. Diese Nachweise gelten ausschließlich für die Vorgängerbuilds.

[PLAN-EXCHANGE-852](../decisions/plan-exchange-852.md) präzisiert zuerst X.10.4:
additive vollständige Markdownträgerprofile in CSV, NDJSON und ReqIF,
konkrete Verluste bei Projektionen und explizite lokale Import-Bytebindungen.
Der optionale Präfix zählt keine Produktposition weiter.

- 21.r.W integriert die drei explizit ausgewählten Mappings, Originalbytes,
  Projektionen und Spans in die vorhandenen Format- und Exportpfade. Import
  erzeugt einen normalen Planprogramm-/ChangePlan-Zielstand und verwendet den
  gemeinsamen Writer, Requests und Receipts. Lokale Auditmetadaten sind vom
  bytegleichen Transport getrennt. Es entsteht keine Schatten-JSON-Sammlung.
- 21.r.R erhält alle W-Oracles und ergänzt vollständige ReqIF-Inhaltsprüfung,
  importierte Identitätsbesitzer, Originalabweichungen, unbekannte Felder,
  Teilprofile, exakte lokale Konflikte, gespeicherte Beobachtungen, explizite
  Forceausführung und additive Migration ohne Umschreibung früherer Quellen.
- 21.r.C trennt die formatgebundene ReqIF-Serialisierung und Inhaltsidentität
  vom Formatdispatch. Keine neue Fachregel; alle W/R-Testbytes bleiben gleich.

Unabhängig verfasste Markdownbytes und kleine vollständige native Modelle
tragen die neuen Abnahmen. Alte NDJSON-v1-, CSV-, ReqIF-, Import-, Writer-,
Migration-, Force- und Planprogrammregressionen bleiben Pflicht. Jede Stage
führt im Apply die fällige N=3-Gruppe plus ungefilterte Pflichtmenge aus und
committet erst nach Erfolg; erst danach wird der nächste Stand installiert.

Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Collection,
Syntax und native Paketvalidierung ersetzen keine Verhaltensabnahme. Die
Zähler 943/944/945 gelten erst nach den jeweiligen erfolgreichen Gates und
Commits. Testnummern werden ausschließlich angehängt; historische Evidenz und
Ressourcenmessungen bleiben unverändert. Finale Messungen bleiben offen.

Dieses Bundle umfasst den vollständigen Austauschvertrag 21.r einschließlich
seiner drei Formate und Importintegration. Keine Phase wird geteilt. Die
anschließende eigenständige Voll-/Teilbundle- und reale Transportgruppe 21.s
bleibt vollständig offen; kein Teiltransport wird vorab als abgenommen gezählt.
Der Richtwert von zwei Gruppen ist keine feste Commitzahl. Gemeinsame End-
integration, menschliche Abnahmen und RESOURCE-FINAL-809 bleiben offen.
