# Native Planarbeit unter weichen Ressourcenbudgets

Die vier lesenden Planbefehle plan.context, plan.progress, plan.coverage und
plan.impact behalten ihre vollständige fachliche Auswahl. In einer gebundenen
Distribution kann der native Adapter bei einem weichen Arbeitsziel externes
Work anlegen und Code 8 mit dem geprüften Fortsetzungsauftrag liefern.
--work-dir bestimmt einen expliziten externen Ort; er darf kein Projekt sein.
work.resume setzt denselben Auftrag fort, work.export/work.restore transportieren
nur vollständig versiegelte Originaleingänge. Ein Workpaket ist kein Projekt,
keine Reviewentscheidung und keine Schreibberechtigung.

| Phase | Fortschritt und Abschluss |
| --- | --- |
| Inventar | Vollständige aktuelle native Modellpfade und notwendige Legacy-Originale; keine Stichprobe. Enumeration/Preflight bleibt der bestehende native Eingangskern. |
| Capture | Maximal 65.536 Originalbytes pro Block, genaue Pfad-/Inode-/Dateibindung, Inhaltshash; mindestens ein sicherer Block trotz kleinen Schrittfensters. |
| Prüfung | Jeder benötigte Block wird vor Versiegelung gegen die Quelle geprüft; danach vollständige Inventar- und Bindungsprüfung. Ein Quellenwechsel wird nicht als neue gleichartige Eingabe ausgegeben. |
| Scan | 128 neue physische Zeilen pro Fenster außerhalb eines reservierten Metadatenobjekts; ein vollständiges JSON-Metadatenobjekt bleibt hier atomar. Kommentar-, Code- und Beschreibungszustand bleiben erhalten. Geschlossene Records und Originalbytes bleiben im nativen Journal. |
| Projektion | Erst ein vollständiger Träger darf die vorhandene native PlanProjectionInventory-Prüfung durchlaufen. Kein leeres oder lokales Teilergebnis ersetzt diese Abnahme. |
| Kontextgraph | 128 Knoten-/Kantenschritte je Fenster mit Frontier, aktuellem Knoten, Kantenindex und besuchten IDs. Komplette Träger bleiben Transportkontext; Anzeige-Paging verkürzt keine fachliche Closure. |
| Abschluss | Deklarierte globale Träger-, Graph-, Coverage-/Progress-/Impact-Prüfung und vollständige Ergebnisbildung. Der Kontextabschluss prüft gespeicherte Closure gegen die eigenen vollständigen Eingänge. |
| Lieferung | Vollständige große Ergebnisse über den vorhandenen gehashten externen ResultReference-Vertrag; Projekt und Journal bleiben eigene Schutzgrenzen. |

Die native JSON-Objektprüfung, vollständige Trägerprojektion, Graphinventur
und globale Beobachtung sind Abschlusskerne mit vom tatsächlichen Eingang
abhängigem Mindestbedarf. Ein weiches Ziel ist keine harte Gesamtkapazität.
Diese Integration behauptet keine konstante Speichergrenze für vollständige
Graphen oder Originale. Unbekannte Hostkapazität und ausstehende echte
Ressourcenabnahmen bleiben unbekannt beziehungsweise offen. Die native
Verbrauchsausgabe misst den jeweiligen Aufruf; im Workdatenformat weiterhin
unrecorded gespeicherte Verbrauchswerte sind kein kumulierter Messnachweis.

Nach Versiegelung verwenden Auswertung und Relokation die eigenen Originale.
Die Ergebniszusammenfassung input_snapshot benennt alle Bytes und deren Hash
und erklärt live_project_revalidated=false. Sie ist keine Aussage, dass der
aktuelle Projektstand unverändert sei. Vor Versiegelung benötigte verschwundene
oder geänderte Quellen lassen sich nicht allein aus ihren Hashes rekonstruieren.
Wiederholte Lieferung eines abgeschlossenen Work führt keine neue Facharbeit aus.

Merge und Analyzer behalten ihre bestehenden vollständigen Workadapter und
Requestbindungen; dieselben nativen Plan-/Graphkerne liefern Kontrollpunkte.
Keine neue Workerart, implizite Analyzerinstallation, abgeschnittene Texte,
Normativwrites oder automatische Fortsetzung werden eingeführt. Echte
Originalbytes und normale Gates bleiben für alle Befehlsfamilien maßgeblich.

Dateibindungen bewahren Geräte-/Inodeidentität, Größe sowie mtime/ctime in
Nanosekunden exakt als Dezimaltext im Steuerdokument. Die native Signatur
wird weiter vollständig verglichen; JSON-Zahlenrundung und abgeschnittene
Zeitauflösung ersetzen keine Originalbindung. Ressourcen- und Fachwerte
behalten ihre bestehenden Typen und Prüfungen.
