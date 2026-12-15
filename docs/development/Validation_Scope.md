# Prüfumfang und Speicherverbrauch der Modellvalidierung

Ein Prüfanbieter meldet über `GateContext.dependency_result(rows)` die Ziele für jede seiner Ausgangs-IDs. Benötigt **jede** dieser IDs das gesamte geladene Modell, verwendet der Anbieter `GateContext.all_model_dependencies()`. Die Deklaration bindet die Ausgangs-IDs und Modell-IDs an den bestehenden Prüf-Hash des Kontexts. Dieser berücksichtigt unter anderem die exakten Eingabedateien, die Auswahl, die Prüferkennung, die Version und die Phase. Die explizite Form eignet sich weiterhin für unterschiedliche Ziele je Ausgangs-ID.

## Erreichbarkeit und fachliche Prüfungen

Der Graph enthält strukturelle Beziehungen, Verweise aus Artefaktfeldern und die gemeldeten zusätzlichen Abhängigkeiten. Alle drei wirken in beiden Richtungen. Der Prüfkern bestimmt die Vereinigungsmenge der von den Start-IDs erreichbaren Zusammenhangskomponenten.

- Bei Vollauswahl stehen alle Prüfkandidaten bereits fest. Eine ausdrücklich erlaubte leere Startauswahl bleibt leer.
- Hat ein Anbieter mindestens eine Ausgangs-ID mit globaler Abhängigkeit, gibt es im geladenen Modell nur noch eine Komponente. Jede nichtleere gültige Startauswahl erreicht sie, auch wenn sie ausschließlich mit einem anderen Artefakt beginnt.
- Für sonstige Teilmengen verbindet der Kern die Komponenten über die tatsächlichen Kanten. Er speichert pro ID höchstens einen Elternverweis und für Komponenten die Größe.
- Der Kern prüft auch nach Festlegung der Auswahl die Rückgaben aller anwendbaren Anbieter und die Endpunkte jeder expliziten Kante. Auf erfolgreicher Ermittlung des Prüfumfangs folgen die bisherigen fachlichen Prüfungen in der bisherigen Reihenfolge. Anbieter für ein leeres Änderungsziel durchlaufen weiterhin ihren eigenen Prüfpfad.

Für eine globale Deklaration beträgt der Speicheraufwand bei **N** Modell-IDs und **S** Ausgangs-IDs **O(N + S)**. Es gibt eine Folge der Ziel-IDs und eine Folge der Ausgangs-IDs. Das kartesische Produkt wird beim produktiven Validieren und Linten nicht materialisiert. Wer die Kompatibilitätseigenschaft `by_artifact` ausdrücklich ausliest, fordert damit die vollständige Tabelle an. Bei individuellen Deklarationen hängt deren eigene Größe weiterhin von der Zahl tatsächlich gemeldeter Ziele ab.

## Indizes innerhalb eines Prüflaufs

Für die Prüfung der Feldverweise liefert die Artefaktphase geordnete Tripel
aus ID, JSON-Zeiger und Zieltyp. Für jedes Relationsfeld liefert sie ID und
Inhaltshash. Die Rückgabe ist an Pfad, Dateihash und Auftrag gebunden. Die
Zielprüfung im Hauptprozess erzeugt bei dieser Gelegenheit auch die Kanten
für die Auswahl. Die Endpunkte von Reviews folgen aus der geprüften Relation.
Bei unbrauchbarer Rückgabe greift die serielle Prüfung für die ganze Phase.

Bei mindestens zwei Aufträgen pro Prozess verteilt jede Phase die schwersten
Eingaben zuerst. Maßgeblich sind die Bytezahl für Artefakte, die Länge der
Reviewhistorie für Relationen und die Bytezahl gewichtet mit der Anzahl der
Subjekte für Nachweise. Jede volle Runde gibt jedem Prozess eine Eingabe.
Innerhalb einer Gruppe bleibt die ursprüngliche Reihenfolge erhalten.

Rollen, Struktur, Ansichten und Blockprüfung nutzen für ein vollständiges
Projekt denselben lokalen Lesestand. Die Inhaltsprüfung eines Plans bindet
alle Projektionen an denselben Dateihash. Die Anhangsauflösung nutzt einen
Pfadindex. Jede SRX-Regel erhält je passendem Artefakt einen eigenen
Auswertungskontext. Bei Nachweisen bleiben alle Vergleiche je Subjekt und
Vertrag erhalten, auch wenn sie die beiden Hashes des Nachweises teilen.
Die Gegenproben in `tests/test_validation_work.py` verwenden kleine Modelle.

Bei der Paketauswahl genügt eine Dateizuordnung des geladenen Modells. Die
Reihenfolge der beobachteten Pfade und die erneute Prüfung aller Quellen
bleiben erhalten. Die Projektqualifikation liest den geordneten Bestand einmal
für die Auswahl der Fachprüfungen. Markdown-Projektionen gehören zum Modell,
aber nur physische JSON-Dokumente zur Zuordnung der Nachweisquellen. Migrierte
Originale behalten ihre eigene Prüfung. Externe Beobachtungen und Freigaben
werden bei jedem Aufruf neu erhoben.

Der Prüfkern ordnet die Artefakte vor der Ermittlung des Prüfumfangs allen
zutreffenden Prüfungen zu. Auch Prüfungen ohne registrierten Anbieter bekommen
eine Zuordnung, damit fehlende Dienste sichtbar bleiben. Die Abhängigkeiten
beziehen sich auf den gesamten Bestand. Erst für die Ausführung wird die
geordnete Zuordnung auf die erreichten IDs eingeschränkt. Bei der formalen
Anforderungsprüfung entscheidet die ID-Menge nur über die Zugehörigkeit.

Ein gemeinsamer Index bildet IDs auf die Originalbytes ab. Jeder Aufruf von
`GateContext.artifact` liefert eine unabhängige Kopie. Relationstyp, Ziel,
Identität und Schlüssel stammen aus der Feldprüfung derselben Relation.
`Relation.data` liefert weiterhin frische Werte einschließlich aller Erweiterungen.
Die Vergleichstests in `tests/test_validation_indexes.py` verwenden die
bisherigen Suchschleifen auf kleinen Modellen und vergleichen auch die
vollständige JSON-Ausgabe und den Exitcode.

## Wiederverwendung bei der Nachweisprüfung

Bei der Nachweisprüfung können mehrere Nachweise dieselbe Anforderung, denselben Test oder denselben Verifikationsvertrag betreffen. Innerhalb eines geladenen Modellstands berechnet SpecRoad den `VerificationContext` beim ersten Zugriff auf das jeweilige Prüfobjekt. Jeder Nachweis durchläuft mit seinen eigenen Originalbytes, seiner Konfigurationsbindung und jedem passenden aufgezeichneten Vertrag die Aktualitätsprüfung. Ein weiterer Aufruf berechnet die Kontexte aus den dann geladenen Originalbytes.

Für die Prüfung der Laufidentität erfasst SpecRoad pro Lauf-ID das Paar aus `subject_id` und `subject_state_sha256`. Bei unterschiedlichen Paaren markiert der Index den Widerspruch. Die Prüfung meldet ihn in der bisherigen Reihenfolge beim ersten betroffenen nativen Nachweis. Die Einträge qualifizierter historischer Nachweise zählen beim Abgleich mit. Datensätze ohne Laufkontext tragen keine Lauf-ID bei. Verhindert ein fehlerhafter Datensatz den Indexaufbau, übernimmt der bisherige Vergleich die Prüfung in Originalreihenfolge.

### Lokale Verarbeitung mit `validate --jobs N`

Wiederholte Prüfungen desselben Vertrags haben bisher je Nachweis und Prüfobjekt dieselben Vertragsbytes eingelesen und dieselben Hashes berechnet. Die Aufbereitung verwendet nun den unveränderlichen Vertrag mit vollständigen Originalbytes und Pfad als Schlüssel. Der Cache gehört zum jeweiligen Prüflauf im Prozess. Die Auswahl der passenden Verträge behält die Reihenfolge der Modellquellen. Prüfobjekt, aufgezeichneter Kontext, Slot, Test, Ergebnis und Konfigurationsbindung stammen weiterhin aus dem konkreten Nachweis. Die öffentliche Einzelprüfung validiert ihre Eingaben bei jedem Aufruf.

Mit dem Standardwert 1 bleibt die Prüfung im aufrufenden Prozess. Bei mehreren lokalen Prozessen prüft der Hauptprozess zuerst alle Vertrags- und Testquellen sowie den gemeinsamen Index der Laufidentitäten. Nur ein vollständiger, widerspruchsfreier Index erlaubt eine Aufteilung der sortierten Nachweis-IDs. Jeder Prozess erhält über eine Pipe die Originalbytes seiner Nachweise und ihrer Prüfobjekte. Er verwendet dieselbe native Auswertung und bestätigt nach Abschluss den SHA-256 des Auftrags sowie die tatsächlich geprüften Nachweis-IDs in Reihenfolge. Die Zwischenberichte werden bei der Validierung einzeln verarbeitet. Aufrufer, die alle Bewertungen benötigen, erhalten weiterhin die vollständige geordnete Folge.

Bei Ausfall oder abweichender Bestätigung verwirft der Hauptprozess alle Teilergebnisse und prüft den geladenen Stand in der ursprünglichen Reihenfolge. Das erhält auch bei mehreren Fehlern die erste Diagnose. Migrierte Historie und widersprüchliche Laufdaten werden von Anfang an gemeinsam geprüft. Die abschließende Aktualitätsprüfung der Quellen bleibt im Hauptprozess. Beispiele und Auswahlgrenzen stehen in der [Befehlsreferenz](../../README.md#cmd-validate).

## Lokale Artefaktprüfung

Vor der Nachweisphase kann `validate --jobs N` mehrere native JSON-Artefakte pro Prozess prüfen. Die Grenze ist das Minimum aus N, verfügbaren CPUs und der abgerundeten Anzahl der Artefakte geteilt durch 256. Unter zwei Prozessen entfällt der Start. Diese Grenze gilt ausschließlich für die Artefaktphase. Die bereits geladene Projektkopie liefert die Originalbytes für die lokalen Prüfungen. Die Prozesse öffnen keine Projektdateien.

Die Artefaktphase kombiniert SHA-256, JSON-Decodierung, Profilfelder, Schema und Typen, lokale Relationsfelder, Sprachrichtlinie und Markdown für `prose` und `admonition`. Der Hauptprozess prüft die Antwortbindung an Auftrag und Rückgabe sowie Anzahl, Reihenfolge, Pfade, IDs, Quellenhashes und anwendbare Prüfungen. Die vorhandenen Relationsdatensätze des Modells werden zusammen mit den Projektionen der Markdown-Pläne in der bisherigen Reihenfolge verarbeitet. Die projektweite Auflösung der Kanten, Sprachmischung, Tabellen und Referenzen bleibt zentral.

Nur der laufende Aufruf mit denselben Quellbytes, Profil, Konfiguration und Register kann bestätigte Arbeit wiederverwenden. Bei Feld- und Sprachbefunden wertet die zuständige Stufe die betroffenen Artefakte erneut aus. So bleiben Auswahl, Schweregrad und Diagnoseposition erhalten. Ein unvollständiger Durchlauf verwirft sämtliche Bestätigungen dieser Phase. Die Tests in `tests/test_validation_jobs.py` vergleichen vollständige Berichte und Exitcodes mit dem seriellen Pfad und prüfen manipulierte Teilantworten. Sie senken die Mengenschwelle nur für die kleinen Testmodelle.

## Modellwerte, Manifest und Relationsreviews

Nach der Eingabeauswahl richtet der CLI-Adapter für die Prüfung eines vollständigen nativen Projekts einen auf diesen Aufruf begrenzten Bestand ein. Leere Änderungsauswahlen, Teilpakete und migrierte Originale behalten ihren eigenen Pfad. `_inventory.py` liefert bei gleichem Pfad und identischen Quelldaten unabhängige Kopien. Die Rückkehr aus dem Kontext stellt auch bei Ausnahmen den vorherigen Bestand wieder her. Die Lesebindung eines Manifesteintrags kommt jeweils aus dem gerade geprüften Modell. Bei frei übergebenen Artefaktwerten berechnet `TargetModel.manifest` die Einträge vollständig neu. Dadurch bleibt die unabhängige Gegenprüfung des Projektumfangs erhalten.

Die Dokumentprozesse bilden in einem Durchgang den Hash der Quelldatei, den kanonischen Hash des vollständigen Artefakts für den Manifesteintrag und bei Endpunkten den Kontexthash gemäß Anhang J.2. Mehrere Relationen mit demselben Ziel verwenden denselben Kontexthash. Bei serieller Ausführung entstehen die benötigten Einträge und Kontexte bei der ersten Verwendung.

`_review_jobs.py` verteilt noch ausstehende native Relationen mit mindestens 1.024 Relationen pro Prozess auf höchstens N verfügbare CPUs. Bei weniger als zwei möglichen Prozessen läuft die Berechnung seriell. Jeder Auftrag enthält die Relation, die beiden Kontexthashes und die geordneten Hashtripel ihrer Historie. Der Hauptprozess prüft Auftragsbindung, Reihenfolge, Relations-IDs, Hashformat und jeden zurückgegebenen Vergleich. Erst nach vollständiger Bestätigung aller Gruppen übernimmt er die Relationshashes nach Anhang J.1. Bei Ausfall greift die ursprüngliche serielle Auswertung für die gesamte Beobachtung. Die spätere Prüfung liest die Historie erneut. Entscheidungen, Zeitstempel, Force-Herkunft und Diagnosepositionen bleiben in der zentralen Auswertung.

`tests/test_validation_reuse.py` vergleicht den CLI-Bericht einschließlich Exitcode mit dem Pfad ohne Wiederverwendung. Kleine Modelle prüfen die drei Hashbereiche, wechselnde Lesebindungen, geänderte Inhalte bei gleicher Revision, konkurrierende Reviews und unvollständige Teilantworten.

## Projektsprachen, Plandateien, SRX und formale Anforderungen

Die Artefaktprozesse bestimmen für aktive Anforderungen die normalisierte Sprache und den Vergleichsschlüssel. Der Hauptprozess gleicht die Angaben je unterschiedlicher Deklaration mit der Richtlinie und dem Register ab. Die gemeinsame Containerauswertung entscheidet über `SRV180`. Historische Anforderungen behalten ihre Einzelprüfung.

Ab zwei Plandateien und insgesamt 128 KiB vergleicht der Leser eine parallele Auswertung der Originalbytes mit der ersten Momentaufnahme. Der Vergleich umfasst alle Projektionen und ihre Bytepositionen. Die gekapselten Kopien gelten nur im laufenden Aufruf. Bei einer Abweichung bleibt der reguläre Leser für alle Dateien aktiv.

Für SRX sind je Prozess mindestens eine Regel und rechnerisch 256 Kombinationen aus Regeln und Subjekten erforderlich. Jeder Prozess erhält den vollständigen Graphen. Daher gelten zusätzlich höchstens vier Prozesse und 128 MiB für die Summe der übergebenen Quellbytes über alle Kopien. Dies ist keine Obergrenze für den gesamten Arbeitsspeicher. Jeder Aufruf einer Regel hat eigene Auswertungsgrenzen.

Die formale Prüfung verwendet den aufgelösten Index der Modellprüfung nur bei identischem JSON-Umfang. Kommen Markdown-Projektionen hinzu, prüft sie den ursprünglichen JSON-Graphen einmal gesondert. Die frühe Reviewprüfung vor dem Modellgate stellt ihre Schema- und Graphvoraussetzungen selbst sicher. Ein Fehler führt zurück zur jeweiligen Einzelprüfung. Die gemeinsame kanonische Quellenliste geht unverändert in jeden individuellen SHA-256 ein. Pro Anforderung werden die Mindestregeln mit der zutreffenden Reife ausgewertet, ohne den Zustand anderer Anforderungen zu verändern.

Ab 32 Kandidaten je Prozess können die lokalen formalen Prüfungen getrennt laufen. Verknüpfungen, Reviewdienste und Verifikationsbindungen bleiben im Hauptprozess. Die neuen Prozesse liefern an den Auftrag gebundene Bestätigungen. Befunde werden in der bisherigen Reihenfolge nachvollzogen. Ein ausgefallener Prozess oder eine unvollständige Antwort verwirft alle Bestätigungen der Phase. `tests/test_validation_phases.py` senkt die Schwellen nur für kleine Vergleichsfälle.

## Profil, Dokumenttabellen und eingebaute Schemata

Die Auswahl der Lintprüfungen und die Feldprüfung lesen innerhalb eines Validierungslaufs dieselbe private Kopie des effektiven Profils. Jedes Artefakt durchläuft die für es geltenden Regeln. Der öffentliche Profilzugriff liefert weiterhin getrennte Daten.

Dokumentverweise und Tabellen teilen im vollständigen Modell eine Momentaufnahme, einen ID-Index und die Modellwurzel für den jeweiligen Geltungsbereich. Jede Tabelle wertet ihre eigenen Spalten, Zeilen und Abfragen aus. Die Daten für berechnete Planfortschrittsspalten werden erst bei deren Auswertung aufbereitet. Bei Teilmodellen prüft jede Auflösung die aktuelle Mitgliedschaft erneut.

Für eingebaute Modellschemata bindet der Validator jeweils die native Schemafunktion, die Variantenargumente und die geprüfte Definition. Jede Instanz durchläuft denselben Feldvalidator wie beim Aufruf mit einem frei übergebenen Schema. Änderungen an einer öffentlichen Schemakopie sind auf den Aufrufer beschränkt.

## Vergleich und Messung

Die Teilmengen-, Anbieter- und CLI-Tests in `tests/test_validation_dependency_scope.py` vergleichen die vollständigen JSON-Ausgaben, Bindungen und Exitcodes. Die dichte Referenz mit expliziter JSON-Kopie, beidseitigen Nachbarmengen und Breitensuche liegt in `tests/support/reference_dependency_scope.py`. Der produktive Einstiegspunkt verwendet den kompakten Algorithmus.

Der folgende optionale Linux-Mikrobenchmark benötigt die Entwicklungsumgebung. Jeder Aufruf startet einen eigenen Prozess. `--full` setzt alle Start-IDs, der Standard setzt eine ID. Die ausgegebene Zeit umfasst Deklaration, Prüfung und Erreichbarkeit. Das Einlesen der identischen Modellwerte erfolgt vor der Zeitmessung. `peak_rss_kib` erfasst den ganzen Prozess einschließlich dieser Vorbereitung. `--trace` misst zusätzlich ausschließlich die während des untersuchten Abschnitts gleichzeitig belegten Python-Allokationen und sollte für Zeitvergleiche getrennt laufen.

```bash
export PYTHONPATH=src:tests
for n in 512 1024 2048; do
  .venv/bin/python -B -m support.benchmark_dependency_scope --method dense --size "$n"
  .venv/bin/python -B -m support.benchmark_dependency_scope --method compact --size "$n"
  .venv/bin/python -B -m support.benchmark_dependency_scope --method compact --size "$n" --trace
done
```

Messbeispiel mit dem hier erzeugten synthetischen Modell, CPython 3.14 unter Linux, eine Start-ID und 15/16 der Modell-IDs als Ausgangs-IDs. Der SHA-256 der erreichten ID-Menge stimmte pro Größe überein.

| Modell-IDs | Dicht, Spitzen-RSS | Kompakt, Spitzen-RSS | Dicht, Zeit | Kompakt, Zeit | Kompakt, Python-Allokationsspitze |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 512 | 109,3 MiB | 40,1 MiB | 1,96 s | 0,25 ms | 38.920 Byte |
| 1.024 | 328,4 MiB | 40,6 MiB | 6,26 s | 0,24 ms | 75.784 Byte |
| 2.048 | 1.203,4 MiB | 48,5 MiB | 21,11 s | 0,53 ms | 149.512 Byte |

Der Messbereich umfasst nur die Ermittlung des Prüfumfangs. Die Laufzeit einer vollständigen Projektprüfung beinhaltet zusätzlich Laden, Semantikprüfungen und Berichtsausgabe.
