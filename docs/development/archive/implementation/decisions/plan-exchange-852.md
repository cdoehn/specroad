# PLAN-EXCHANGE-852 — vollständige versionierte Trägerprofile

30. November 2026; delegiert gemäß SPECROAD-DECISION-1 und Vertrag 4.
Result `126e470d6073b866bacaa32a44bcf1b67ec7bd8b922c0f3b268533813d68e8f8`
bestätigt 21.q.C, 942/999. 21.r bleibt vor der Umsetzung vollständig offen.
SR-REQ-0775, SR-VER-0058, X.2/X.10 sowie D/Q sind maßgeblich.

Geprüft wurden die geschlossenen NDJSON-v1-, CSV-v1- und ReqIF-Verträge,
der native Markdownparser, Planprogramme, Importkonflikte und gemeinsame
Writer. X.10 verlangt verlustfreie Trägerprofile, legt aber weder Hüllen noch
den Übergang zu lokalen Revisionsmetadaten fest. Reine Projektionen verlieren
Formatbytes; versteckte Erweiterungen bestehender v1-Hüllen brechen deren
Kompatibilität. ZIP-Nebenformate würden eine weitere Austauscharchitektur
schaffen. Gewählt sind explizite additive Mappings mit einer vollständigen,
reparierbar versionierten Trägerhülle in allen drei bestehenden Formaten.

X.10.4 ist normativ. Native Parser prüfen alle Behauptungen aus Originalbytes,
der bestehende Import-/ChangePlan-/Writerpfad bleibt die Veröffentlichungsgrenze.
Explizite lokale Bytebindung verhindert stille Konfliktauflösung. Lokale
Auditmetadaten und Reifegrade werden nicht durch fremde Freigaben ersetzt.
Keine externen Fakten, Freigaben, neuen Produktanforderungen oder Scopeänderungen
werden angenommen. Die Ergänzung ist ohne Umschreibung von Bestandsdaten
zurücknehmbar; alte Hüllen, Mappings, Legacyoriginale und Evidence bleiben gültig.

21.r.W/R/C bleibt ungeteilt. Positive Abnahmen: drei angebotene Profile,
exakte Originalbytes/Projektionen/Spans, gebundener nativer Markdownimport und
getrennte Eingang-/Zielmetadaten. Negative Abnahmen: Verlustmanifest/strict loss,
Teilprofil, unbekannte Felder, geänderte Originale, doppelte IDs, lokale Konflikte,
fehlende Autorität, historische Identitäten und unveränderte Legacydaten.
C erhält alle W/R-Oracles. Jede Stage braucht ihr eigenes Apply-Gate;
Dev bereitet nur vor. Nachfolgende 21.s und finale Abnahmen bleiben offen.
