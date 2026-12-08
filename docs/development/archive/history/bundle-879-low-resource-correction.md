# Bundle 879 — vollständiger Korrekturrest 20.j.R/C

Das native Fehler-Result mit SHA-256
`d388933f6b1a90dc529d28ef7d9a939ed5663fdab0ebd4e4d35296e20c8ef1eb`
bestätigt 20.j.W aus Bundle 878: Commit
`9893ba4c87742333bef43883eeca4cd95b4f8270`, 10012 erfolgreiche Tests,
2558 Pflichttests, bestätigter Fortschritt 973/999. R scheiterte mit sechs
Fehlern bei 9927 erfolgreichen Tests; C wurde nicht begonnen. Die angekündigte
R-Zielmarkierung im erhaltenen Arbeitsbaum ist kein abgeschlossener Commit.
Dieser Beleg ersetzt ausschließlich die noch unbestätigten R/C-Zielaussagen
aus Bundle 878. Der erfolgreiche W-Commit wird nicht wiederholt.

Der gesamte offene Rest 20.j.R und 20.j.C behält seine IDs, Reihenfolge,
Rollen `implementation`, exakten Commitnachrichten und vollständigen Umfang.
`correction_of` bindet den ursprünglichen offenen Rest. Keine neue normative
Detailentscheidung und kein Klärungspräfix.

Vier Fehler betreffen den Preflight-Beobachter: Seine Wrapperidentität für
`os.open` fehlte in den nativen Capability-Sets. Beim kalten Import bewertete
Core dadurch sichere Descriptorzugriffe als nicht verfügbar (`bootstrap_unknown`).
Der Beobachter übernimmt jetzt ausschließlich tatsächlich vorhandene native
Capabilities für die transparent weiterleitenden Wrapper und stellt Funktionen
sowie Sets bei Erfolg und Ausnahme wieder her. Kein Vorwärmen der Coreimporte,
keine Freigabe auf Plattformen ohne sichere Zugriffe, kein abgeschwächter Guard.

Die beiden vollständigen Funktionsfälle brachen mit einem Modellfehler ab;
die bisherige Bytes-Tupel-Diagnose kürzte die eigentliche Operation ab. Die
statische Prüfung zeigt zwei zusammenhängende Fehler im Proposal-Work-Pfad:
Er bindet einen JSON-only-Snapshot gegen eine Basis einschließlich Markdown-
Plänen und lehnt anschließend den bereits spezifizierten zusätzlichen
`plan_consistency`-Bericht ab. Start und Rekonstruktion erhalten dieselben
vollständigen nativen Planquellen wie der direkte Proposal-Check. Die geschlossene
Ergebnisprüfung behält alle bisherigen Pflichtchecks und akzeptiert zusätzlich
nur den bestehenden, schema-geprüften Plankonsistenzbericht. Die echte erneute
Berechnung bei Abschluss bleibt verbindlich. Vollständige Kindfehler werden
als dekodierter Text protokolliert statt als gekürztes Bytes-Tupel.

Kleine neue native Regressionen prüfen Descriptorweitergabe, fehlende
Capabilities und Rückbau bei Fehlern sowie originale Markdownbytes, wirkliche
portable Workfortsetzung nach Entfernung der Quelle und denselben vollständigen
Bericht wie beim direkten Check (Spec-, Plan- und gemischte Änderung). Veränderte
Planquellen, fehlende Checks und erfundene semantische Freigaben bleiben Fehler.
Der bestehende komplette Funktionslauf in Modul und PYZ, alle zehn Planwriter,
wirkliche Plan-/Proposal-Fortsetzung und der volle Bundle-Rundweg bleiben erhalten.
Ebenso der echte 100000-Receipt-Grenzfall; übrige Fälle bleiben klein. Kein Skip,
verkürzter Oracle, Timeout, zusätzlicher Worker oder simulierter Integrationserfolg.

C übernimmt sämtliche Reparaturen und Testbytes von R und extrahiert weiterhin
nur die unveränderten Ergebnisprüfer aus der Messsteuerung. Jede Stage erhält
ihr eigenes N=3-plus-Pflichtauswahl-Gate; alle ursprünglichen Pflichtfälle,
sechs Fehlfälle und betroffenen Proposal-/Work-/Planregressionen bleiben Pflicht.
Dev führt nur Syntax, statische Prüfung, reine Collection und native
Paketvalidierung aus. Verhaltenserfolg wird erst durch Apply nachgewiesen.

Zielstände nach eigenen erfolgreichen Gates und Commits: R 974/999, C 975/999;
anschließend bleibt 20.m.W die nächste geplante Arbeit. RESOURCE-FINAL-809,
alle originalen Referenzdimensionen und die finalen CPU-/RSS-Nachweise unter
20.n bleiben offen und unverändert. Keine menschliche oder Releasefreigabe.
