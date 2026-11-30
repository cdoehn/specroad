# Bundle 853 — vollständige Hosteingaben für den Planaustausch

30. November 2026. Das native Result
`c97920a8fdadeed7b91214155ac56ba143d0ffd9c86f42fb26406d14b462f6fb`
bestätigt den Klärungscommit **PLAN-EXCHANGE-852** in
`4719f2bbb0d6dc80428af7904804e7f6dcad11e4` nach **7.895 bestandenen Tests**.
Das Gate **21.r.W** scheiterte mit **sieben fehlgeschlagenen und 26.856
bestandenen Tests**. Kein Produktcommit der Gruppe 21.r entstand; bestätigt
bleiben **942/999**. Das vollständige erhaltene W-Arbeitsverzeichnis ist die
neue technische Basis; **21.r.W/R/C** bleiben mit ihren ursprünglichen IDs,
Rollen `implementation`, Commitnachrichten und eigenen Apply-Gates offen.
Der erfolgreiche Klärungscommit und die normative Spezifikation 0.2.116 werden
erhalten und nicht wiederholt. Die Zielzähler 943/944/945 gelten erst nach dem
jeweiligen erfolgreichen Gate und Commit dieses Korrekturbundles.

Drei Fehler betreffen die ReqIF-Varianten von Träger-Roundtrip, Export und
Import. Der Testhelfer übergab 256 als Budget für die **Summe aller expandierten
XML-Namen**. Dieses explizite Testbudget reicht nicht für den vollständigen
ReqIF-Träger einschließlich Namensräumen. Der Helfer erhält ein endliches
Budget von 128.000; die übrigen Grenzen, der native XML-Leser, DTD-Sperren und
projekt-/profilgebundene Obergrenzen bleiben unverändert. Das ist keine neue
Produktvorgabe und keine Umgehung einer aktiven XML-Sicherheitsgrenze.

Vier weitere Fehler betreffen NDJSON-/CSV-Neuerstellung, Update und den echten
Writer. Die Testaufrufe übergaben keine vertrauenswürdigen Host-Gates. Der
native Zielprüfer verlangt für `plan_edit` ausdrücklich `extension:plan-authoring`
und für Mappingressourcen `extension:target-resources`; zusätzliche Fachgates
bleiben abhängig vom vollständigen Zielmodell erforderlich. Die bisherige
Abweisung war daher korrekt. Die Eingaben werden vervollständigt, statt den
Zielprüfer oder `plan_valid` abzuschwächen. Reine positive Modellfälle verwenden
einen kleinen vollständigen nativen Projektbestand mit primärem Dokument und
Sprachregister. Ihre Host-Callbacks prüfen die exakten Zielartefakte und
Dokumentbytes und führen den bestehenden vollständigen Projektvalidator aus.
Echte Schreib-, Force-, Migration- und Aktualitätsfälle binden die vorhandenen
nativen Veröffentlichungsgates samt aktueller Historienprüfung. Passive
Vorkandidaten werden dabei ausdrücklich nicht als validiert oder freigegeben
behandelt. Keine erfolgreichen Ersatzcallbacks und kein alternativer Writer.

Die Anpassung umfasst alle abhängigen W/R/C-Zustände. Die bisherigen sieben
Fehlerfälle, alle ursprünglichen 48 Austauschfälle und sämtliche bisherigen
Pflichtauswahlen bleiben erhalten. Alle alten Test-IDs, Parametervarianten und
Abnahmeprädikate bleiben erhalten; zusätzliche Fehlermeldungen geben den
vollständigen Importbericht aus. Fünf neue Gegenproben prüfen jeweils fehlende
Plan-/Ressourcengates, fehlende beziehungsweise fehlgeschlagene aktuelle
Hostprüfungen vor dem Writer und ungültig gewordene gespeicherte Beobachtungen.
Die Schreib-Gegenproben verlangen unveränderte Projektdateien. W behält seine 12 eigenen
Austauschfälle, R/C haben 53. Die fünf neuen Gegenproben beginnen in R, nach
allen bereits angekündigten W/R-Nummern; Nummern werden nicht wiederverwendet.

Die vollständige Umsetzung von drei Formaten, Träger-/Projektionsbindung,
Originalkonflikten, lokaler Revisionsmetadaten, Verlusten, Migration und Force
bleibt in 21.r erhalten. R enthält die gesamte angekündigte Robustheit;
C konsolidiert weiterhin nur die ReqIF-Interna und erhält alle W/R-Testbytes.
Die ursprünglichen Produktquellen bleiben bytegleich zu den angekündigten
Zwischenständen. Es gibt keine neue Spezifikationsentscheidung, keine Teilung
und keine Wiederholung erfolgreicher Commits.

**Vorausschauender Rest:** Als nächste vollständige Gruppe bleibt 21.s.W/R/C
priorisiert: Voll-/Teilprojektbundles, native PH-APIs in beiden Runtimeprofilen,
Relokation und lokale Fachanwendung einschließlich gemischter Proposals. Diese
Gruppe benötigt die vollständige eigenständige Transportabnahme und wird hier
nicht als vorgezogener Teilstand angehängt. Der erste Auftrag dieses Bundles
ist die vollständige Reparatur und sichere Wiederaufnahme des offenen 21.r-
Rests; die Richtgröße von zwei Gruppen ist keine feste Commitzahl.

Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Reine
Collection, statische Prüfung und native Paketvalidierung sind keine
Verhaltensabnahme. Historische Belege und aktive Normbindungen bleiben
unverändert. Ressourcenmessungen nach RESOURCE-FINAL-809, gemeinsame
Endintegration und menschliche Abnahmen bleiben offen. Kein Budgetreset,
keine Dienstaktion und kein eigener Apply-Lauf gehören zur Vorbereitung.
