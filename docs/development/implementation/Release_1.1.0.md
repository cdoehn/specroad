# SpecRoad 1.1.0 · Implementierungsplan

**Stand 19. Dezember 2026.** Kleine fachliche Änderungen sollen kleine Diffs
erzeugen. Jede erneute Prüfung soll ihren Auslöser nennen. Eine beschleunigte
Vollprüfung muss zum selben Ergebnis kommen wie die vollständige Neuberechnung.

```yaml
plan: SR110
art: OFF-PLAN
zielrelease: "1.1.0"
basis_commit: d71ccd3af57af877ac57d696c7f905307a4e2487
basis_baum: 2962daef64576fa6bd31fabc9e6d3a8a87912e10
status: in_arbeit
umsetzung_ab: a7a97e783ef8fdc6fbd99d542e0057c0992ae502
bestaetigte_positionen: 24
geplante_positionen: 24
naechste_position: null
```

Die technische Bestandsaufnahme bezieht sich ausschließlich auf diesen Commit
auf dem Branch `dev` in Apply1. Dieser Stand trägt intern noch `0.2.2`.
GitHub `dev` enthält diesen Commit und die Übernahme bis 1.0.0 (`345bd19a`).
Ab 16. Dezember erfolgt die Umsetzung auf dem jeweils aktuellen GitHub-Stand.
Die Zielversion des Programms legt keine Versionsnummer für Projekt-, Plan-,
Nachweis- oder Ergebnisformate fest. Die abgeschlossenen 999 Positionen des
früheren Plans bleiben abgeschlossen.

[Prioritäten](#prioritaeten) · [README und CLI-Hilfe](#bedienung) ·
[Ausführung und Release](#release) · [Vorher-Nachher-Vergleich](#vergleich)

<a id="prioritaeten"></a>

## Priorität und Zuschnitt

Die acht Schritte sind für 1.1.0 vorgesehen. Die Priorität gibt an, was
zuerst geliefert wird. Jede Zeile bildet eine nutzbare Funktion mit drei
getrennten Commits. Die vier Pakete ordnen die private Vorbereitung.
Jeden Commit einzeln auf `dev` pushen. Die automatische Entwicklungsauswahl
prüft den exakten Commit. Sobald sie läuft, endet der Turn.

| Priorität | Paket | Schritt | Nutzen und Abhängigkeit |
|---|---|---|---|
| 1 | A | [01 · Herkunft](#sr110-01) | Unveränderte Einträge behalten ihre Bytes. Grundlage für 02. |
| 1 | A | [02 · Reviews](#sr110-02) | Jede Zuordnung erhält eine begründete Entscheidung. Nutzt 01. |
| 2 | B | [03 · Quellwurzel](#sr110-03) | Dieselben Quellen für Lesen, Schreiben und Prüfen. Voraussetzung für 04 und 05. |
| 2 | B | [04 · Vollprüfung](#sr110-04) | Geprüfte Teilergebnisse wiederverwenden. Nutzt 01–03 und liefert Messpunkte für 06. |
| 3 | C | [05 · Arbeitskontext](#sr110-05) | Ein Aufruf je Planeintrag. Nutzt 02 und 03, auch ohne Cache. |
| 3 | C | [06 · Fortschritt](#sr110-06) | Lange Prüfungen beobachtbar machen. Verwendet die Messpunkte aus 04. |
| 4 | D | [07 · Freigabeprofile](#sr110-07) | Technik, Reviews, Bestätigungen und Ausnahmen getrennt entscheiden. Nutzt 02 und 04. |
| 1 | D | [08 · Speicher bei der Freigabe](#sr110-08) | Nachtrag vom 18. Dezember. Vollständigen Bericht auch mit langer Nachweishistorie liefern. Voraussetzung für 1.1.0. |

**Commitstrategie.** A bis D umfassen je sechs Commits. Jede W-Position
liefert den vollständigen nutzbaren Weg vom Eingabevertrag über den Dienst bis
zu CLI, Hilfe, README und Verhaltenstests. R bündelt die Randfälle, Fehlerpfade
und Integrationsgrenzen desselben Schritts. C vereinfacht die Struktur unter
unverändertem Verhalten und schließt die Vergleichsprüfung ab. Keine separaten
Commits je Schalter, Ausgabeart, Plattform oder Dokument. Fehlt bei C ein
sinnvoller Umbau, den Zuschnitt offen neu bewerten. Kein Leercommit.

Aufrufe für noch offene Funktionen sind Entwürfe. Namen und Parameter werden vor der
jeweiligen Umsetzung am registrierten Befehlskatalog geprüft. Die einschlägigen
Abschnitte der [Produktspezifikation](../../specification/SpecRoad_Spezifikation.md)
und die zugehörigen aktiven Anforderungs-, Verifikations-, Szenario- und
Regressionsbindungen sind im jeweiligen Schritt fortzuschreiben. Eine nötige
neue Freigabe bleibt eine offene Entscheidung. Die Planung erteilt sie nicht.

## A · Änderungen eingrenzen und Reviews erhalten

<a id="sr110-01"></a>

### 01 · Herkunft je Abschnitt und stabiler Reimport

**Befund.** `model/metadata_fields.py` beschreibt die Felder von `provenance`.
`qualification/specialists.py` kann die Originalbytes eines gebundenen
`source`-Artefakts prüfen. Der Metadatensatz allein löst keinen Anker auf.
`import plan` und `import apply` behandeln Austauschformate. Externe Importe
können heute jedem Eintrag denselben Dateihash mitgeben. Jede Änderung dieser
Angabe ändert dann den Artefaktinhalt und unter Umständen auch Planbindungen.
SpecRoad verlangt diese Vervielfachung des Dateihashs nicht.

**Abnahme 01.W.** Die [Entwicklungstests auf GitHub](https://github.com/cdoehn/specroad/actions/runs/49779533744)
für `ef0ac9b8e31dcf9479def34ef8f3d4cdece441f8` sind bestanden.

**Abnahme 01.R.** Die [Entwicklungstests auf GitHub](https://github.com/cdoehn/specroad/actions/runs/49787340492)
für `d8332915bf1ed645d79fe92a8410882126b6cb12` sind bestanden.
Der Lauf umfasst 9.159 ausgewählte Tests, darunter 1.227 Pflichtfälle.

**Technische Abnahme 01.C.** Die [Entwicklungstests auf GitHub](https://github.com/cdoehn/specroad/actions/runs/49809936864)
für `29793b2684db11de7203aff26cfd27d3ec15037c` sind bestanden.
Der Lauf umfasst 8.633 ausgewählte Tests, darunter 535 Pflichtfälle in der
Gesamtauswahl. Die gesonderte Vergleichsmessung auf einer Kopie bleibt offen.

**Umsetzung ab 01.W.** 01.R trennt den einmaligen Abgleich des alten
Dateihashs von regulären Importen. Der Eintrag bleibt neben seinem neuen
Abschnittsnachweis erhalten, damit ein alter Prüfer weiterhin das bisherige
Verfahren anwenden kann. Die technischen Abnahmen erfolgen je Commit.
Die Abschnittszuordnung ist optional. Der [Bedienablauf](../../../README.md#source-sections)
verwendet feste Eintragskennungen, explizite Eltern und Abhängigkeiten sowie
eindeutige Zeilenpräfixe. Das vermeidet einen formatspezifischen Parser.
Der Prüfer kann Vorkommen und Bytes kontrollieren. Die Auswahl der relevanten
Bedingungen bleibt Aufgabe des Importers. Frühere Formate bleiben lesbar.

```sh
specroad change batch --input changes.json --source-map sections.json \
  --actor-type human --actor-id editor --dry-run --format json
```

Externe Importadapter können denselben Dienst verwenden. Das importierende Projekt
liefert die Zuordnung seiner Einträge zu stabilen Ankern.
SpecRoad liest und prüft die gebundenen Originale selbst.

- [x] **SR110-01.W** · Quelle einmal inventarisieren, Dateidigest einmal am
  Quellstand speichern. Je Eintrag Quell-ID, eindeutigen Anker, relevante
  Inhaltsbytes, übergeordnete Bedingungen, explizite Abhängigkeiten und
  Importverfahren samt Version deterministisch binden. Einen stabilen Anker
  anhand der Quell-ID und der Eintragskennung auflösen. Fundzeilen aktuell
  ableiten und aus der fachlichen Identität heraushalten. Die Originalbindung
  eines unveränderten Eintrags bleibt historisch auflösbar. Unveränderte
  Einträge vor der Operationsbildung aussortieren. Ihre Zeitstempel und IDs
  bleiben erhalten. Ein vollständiger Wiederholungsimport
  ohne Änderungen endet erfolgreich ohne normativen Write. Änderungen über
  Change Plan, Proposal und native Transaktion anwenden. Vorschau benennt
  fachliche Änderung, Herkunftsänderung, unverändert oder Klärungsbedarf je ID.
- [x] **SR110-01.R** · Leerzeilen davor, Verschiebung unter derselben Bedingung,
  zwei gleiche Texte mit verschiedenen Ankern, neue übergeordnete Bedingung,
  Inhaltswechsel unter gleichem Anker, geändertes Importverfahren, fehlende
  und doppelte Anker unterscheiden. Bei Mehrdeutigkeit die betroffenen IDs
  ausweisen und eine automatische Zuordnung verhindern. Vor Publikation die
  Eingabe erneut binden. Alte Nachweise mit ihrem ursprünglichen Verfahren
  prüfen. Einmalige Umstellung ausdrücklich planen, separat bilanzieren und
  gegen Abbruch und Wiederholung absichern. Keine automatische Umschreibung.
- [x] **SR110-01.C** · Quellauflösung, Vergleich und Operationsbildung trennen.
  Auf einer Kopie zuerst die Migration messen, dann denselben Stand zweimal
  importieren. Beim zweiten Import bleiben sämtliche verwalteten Dateien
  bytegleich. Die kleine Änderung anschließend ausgehend vom migrierten
  Vorherstand nachspielen. Pro Art geänderte Inhalte, reine Herkunft,
  ungeklärte Zuordnungen und vermiedene Writes zählen. Den kleinsten nötigen
  Adapterwechsel mit Vorher-/Nachherbeispiel dokumentieren. Auch den
  Markdown-Plan prüfen. Gleich gebliebene Anforderungsbindungen müssen
  bytegleich bleiben, fachlich betroffene Bindungen bleiben bis zur
  ausdrücklichen Neubindung als veraltet erkennbar.

**Adapterwechsel für 01.C.** Früher ersetzte der Adapter pro Ziel die
gesamte `/provenance` mit dem Dateihash und der aktuellen Fundzeile.
Jetzt stellt er für jede stabile ID nur noch seine fachlichen Feldänderungen
zusammen. Aus `[{"op":"replace","path":"/provenance","value":[…]}]`
wird bei gleichen Nutzfeldern `[]`. Die [Zuordnung](../../../README.md#source-sections)
transportiert die unveränderliche Eintragskennung und die benannten Regionen.
Über `outcome.source_map.entries` lassen sich die vier Klassen mit dem
Artefakttyp des Zielinventars auswerten. Die Dateioperation wird separat
gezählt. Eine Migrationsvorschau enthält zusätzlich die eigene Bilanz.

Die getrennte Referenzmessung bleibt erforderlich. Für jeden Lauf die
ursprünglichen SHA-256 der verwalteten Dateien, Planbytes, Versionsangabe
des Adapters und die vollständige Eintragsbilanz festhalten. Nur tatsächlich
durchgeführte Vergleiche als Nachweis eintragen.

**Anschlüsse.** Spezifikation §12.3, K.2 und X.8, `authoring/compact_batch.py`,
`exchange/planning.py`, `graph/plan_bindings.py`. Regressionen aus
`test_metadata.py`, `test_import_planning.py`, `test_linked_authoring.py` und
`test_change_metadata.py`.

<a id="sr110-02"></a>

### 02 · Wiederverwendung je Beziehung erklären und belegen

**Befund.** `relation status` bewertet Relationsreviews nach Anhang J.
`verification/_subject_binding.py` bewertet Prüfgegenstände nach Anhang L.
Beide berücksichtigen Herkunft. L nimmt deren Erfassungszeit aus, J behält
sie bei. `verification/_run_candidates.py` prüft zusätzlich den ausgewählten
Prüfstand. Ein KI-Fachnachweis aus einem Prüflauf und ein formaler
`relation_review` haben verschiedene Bedeutungen. Ein geänderter gemeinsamer
Prüfstand kann die gesamte alte Laufauswahl ausschließen.

**Entwurf.** `specroad relation status --explain --format json` erweitert den
bestehenden Leser. Die bisherige Ausgabe bleibt verfügbar. Die neue Auswertung
trennt Relationsstatus, Gültigkeit des Nachweises und nötige nächste Handlung.
Sie liefert je Relation IDs, Originalbeleg, früheren Prüfer und Zeitpunkt,
Grundcode, geänderten Wert oder fehlende Voraussetzung, Abhängigkeitspfad und
eine aus den Zeilen berechnete Bilanz. Die Menschenansicht fasst dieselben
Entscheidungen zusammen.

**Umsetzung 02.W.** Ein nachträglich berechneter Ausschnitt beweist keine
frühere Verwendung. Daher bindet §10.5.2.1 das Prüfmaterial bereits vor dem
Lauf als fachliche Eingabe des bestehenden Manifests. Nur darin lässt sich
der Umfang je Schlüssel vergleichen. Andere Eingabedateien müssen bytegleich
bleiben. Die [Bedienanleitung](../../../README.md#relation-check-inputs)
zeigt die getrennte Aufbewahrung von Originalen und aktuellem Stand.
Die Leseauskunft ersetzt weder die Laufwahl noch die formale Freigabe.
02.R prüft die Grenzen am kleinen Netz. 02.C behandelt die weiteren Leser
und den getrennten Vergleichsfall.

**Abnahme 02.W.** Auf `76de48adad915c5ebaddd1f637d8c6ccc0946ba8` folgte
die Korrektur `8b2cc8bfb84527ff60df7f4dce8281b8645f2ac8`.
Der [Entwicklungslauf](https://github.com/cdoehn/specroad/actions/runs/49824011121)
bestätigte 9.118 Tests einschließlich der 1.470 Pflichttests.

**Umsetzung 02.R.** Drei Prüfaufträge trennen direkte und indirekte
Auswirkungen von der unbeteiligten Prüfung. Der Vergleich benutzt den
vollständigen gemessenen Eingang auch bei gefilterter Anzeige. Die Bilanz
weist die formale Entscheidung, Fachbelege, technische Beobachtungen
und die Wiederverwendbarkeit getrennt aus. Die Gegenprobe am externen
Vergleichsbestand bleibt für 02.C offen.

**Abnahme 02.R.** Der [Entwicklungslauf](https://github.com/cdoehn/specroad/actions/runs/49831231208)
auf `245f6459cb1e0e86ddc0a639cdb7b3ec93a4a1d7` bestätigte 9.541 Tests
einschließlich der 1.943 Pflichttests. Die 210 einzeln ausführbaren
CLI-Beispiele gingen in die Verteilung auf 20 Pakete ein.

**Umsetzung 02.C.** Status und Laufwahl nutzen denselben Index für
Ausgangsobjekt und Vertrag. Die Detailauskunft behält auch ausgeschlossene
Nachweise und alle zutreffenden Gründe. Die Kontextprüfung aus Anhang L
gilt ebenso für Validierung, Coverage und Readiness. Die Erklärung einer
Gleichwertigkeit ändert weder die Laufwahl noch die Freigabe.

**Technische Abnahme 02.C.** Auf `61c69d4b80eb6de65fd3e70dceb704033940e0ef`
folgte die Korrektur des Suchpfads beim ersten Katalogimport.
Der [Entwicklungslauf](https://github.com/cdoehn/specroad/actions/runs/49846569495)
auf `c0da19226c83af6e08542eee29f2b39451a3883f` bestätigte alle 10.964
ausgewählten Tests einschließlich 3.790 Pflichtfällen.

**Vergleich mit globaler Bindung.** Der statische Vergleich beider
Git-Bäume erfasst alle 429 Zuordnungen einmal. Bei 13 änderte sich der
Anforderungstext oder das Testorakel unmittelbar. Für die übrigen 416
ist die Wiederverwendung des ursprünglichen Belegs nicht nachgewiesen.
747 von 765 Manifestdateien änderten sich. Beide Stände binden die
gesamte Quelle und enthalten keinen gemessenen Index je Prüfung. Die
gesonderte Gegenprobe mit feiner gebundenen Eingaben bleibt offen.
Sie darf keine nachträgliche Freigabe alter Nachweise erzeugen.

- [x] **SR110-02.W** · Den ursprünglichen Prüfumfang rekonstruieren. Beide
  Endpunkte, Kanteninhalt, Test und Oracle, Vertrag, Voraussetzungen, Regeln,
  Konfiguration, gebundene externe Eingaben und Laufwahl vergleichen.
  Ein neuer versionierter, je Prüfung gebundener Gleichwertigkeitsnachweis
  darf die Wiederverwendung nur im belegten Umfang ermöglichen. Die alte
  Laufbindung bleibt unverändert. Bestehende globale Belege ohne ausreichend
  feinen Nachweis erfordern eine erneute Prüfung. Keine neue Signatur, kein
  künstlicher neuer Lauf und keine pauschale Ausnahme vom Standvergleich.
- [x] **SR110-02.R** · Kleines Netz mit direkter, indirekter und unbeteiligter
  Beziehung. Anforderung bei gleichem Titel und gleicher ID, Oracle,
  Kante, Voraussetzung, Freigaberegel und reine Positionsangabe einzeln
  verändern. Fehlende, widersprüchliche, veraltete und nur teilweise
  abgedeckte Belege konservativ behandeln. Unabhängige Statuswerte für
  Fachreview, formale Bestätigung und technische Testausführung bewahren.
  Abweichende Builds, ungültige Konfigurationen und abgelehnte Entscheidungen
  bleiben sichtbar. Kein automatisches `plan rebind`.
- [x] **SR110-02.C** · Gemeinsame fachliche Entscheidung in Status, Coverage,
  Validierung und Readiness nutzen, deren unterschiedliche Freigaberegeln
  erhalten. Im Vergleichsfall jede Beziehung genau einmal bilanzieren.
  Direkte Treffer einzeln prüfen, für alle weiteren Neubewertungen den
  Auslöser bis zum betroffenen Beleg zeigen. Alte globale Bindungen und den
  zweiten Durchgang mit feineren Bindungen getrennt ausweisen.

**Anschlüsse.** §10.5, §12.21, J, L, `cli/acceptance_readers.py`,
`graph/review_status.py`, `verification/currentness_input.py`,
`verification/run_selection.py`. Regressionen aus `test_relation_review_status.py`,
`test_verification_context.py` und `test_verification_run_selection.py`.

## B · Verlässliche Quellen und schnelle Vollprüfung

<a id="sr110-03"></a>

### 03 · Modell und Quellcode aus getrennten Wurzeln lesen

**Befund.** `ProjectCodeSource` und `code_reader` unterstützen lokale und
Git-Quellen. Der Host kann einen Dienst übergeben. Erfassung und Einzelprüfung
greifen teilweise direkt auf die Projektgrenze zu. Nur den Einstieg von
`validate` umzubauen ließe deshalb widersprüchliche Ergebnisse zu.

**Entwurf.** `specroad validate --project specroad --code-root . --strict --jobs 6 --format json`.
Beide Optionen relativ zum tatsächlichen Aufrufverzeichnis auflösen.
Modellpfade gehören zur Projektwurzel, Codepfade zur Quellwurzel. Ein absoluter
Pfad darf als explizites Wurzelargument dienen. In Modell, Proposal und
portablen Hashes bleiben Referenzen relativ. Ohne Option gelten die bisherigen
Regeln einschließlich vorhandener Dienstbindungen.

**Umsetzung 03.W.** Die Wahl nach H.1.1 erfolgt einmal vor dem Handler.
Die gemeinsame Lesefunktion erhält die Quellgrenze auch bei gespeicherten
Aktualisierungen. Ein zweiter Eingangsabgleich schützt die Publikation
nach der Autorisierungsentscheidung. Die Trennung von Modell und Checkout
vermeidet absolute Pfade in portablen Daten und bewahrt die unabhängige
Bindung der Originale aus 01. Die [Bedienanleitung](../../../README.md#code-root)
zeigt beide Aufrufverzeichnisse. Die Tests stellen einer gleichnamigen
Modelldatei andere Quellbytes gegenüber, prüfen Git-Bindung, Inspektion,
Validierung, Proposal und gespeicherten Plan.

**Abnahme 03.W.** Der [Entwicklungslauf](https://github.com/cdoehn/specroad/actions/runs/49853279125)
für `2d7cc3607bded060f0cdf335d9ed74b0bb94d50d` hat alle 20 Pakete mit
insgesamt 12.454 ausgewählten Tests bestanden. Der externe Vergleich für
03.C bleibt offen.

**Umsetzung 03.R.** Der abschließende Abgleich des Checkouts erfasst
auch die Identität des Modellverzeichnisses. Für `code-ref check` bleiben
die gelesene Konfiguration und die Referenz bis zur Rückgabe gebunden.
Die Tests ändern Eingaben zwischen Lesen und Rückgabe sowie während der
Schreibfreigabe. Gleicher Inhalt bei getauschtem Verzeichnis und gleiche
Dateilänge bei anderen Bytes decken verschiedene Konflikte ab. Ein gemeinsamer
Batch prüft den Originalbeleg im Modell und einen gleichnamigen Codepfad im
Checkout. Die Prüfungen folgen H.1.1 und H.4.

**Abnahme 03.R.** Nach der [Korrektur des Testaufbaus](../archive/history/2026-12-16-SR110-03.R.md)
bestätigte der [Entwicklungslauf](https://github.com/cdoehn/specroad/actions/runs/49867232370)
für `8396d8aae9bbd8f9007261e771491be97b318a0b` alle 12.524 ausgewählten
Tests einschließlich der 5.810 Pflichtfälle.

**Umsetzung 03.C.** Bei der Neuauswahl von Zeilen verwendet `refresh`
denselben Leser wie bei der Beobachtung. Die zweite Lektüre und der
Hashvergleich bleiben bestehen. Die Dienstadapter wählen den Leser über
dieselbe Funktion. Die [Umstellung auf die CLI](../../../README.md#code-root-migration)
beschreibt den Abgleich von Pfad, Digest, Status und Diagnosen.
Kleine getrennte Modellkopien dienen zum Vergleich mit der lokalen
Dateiansicht und der strikten Validierung über den bisherigen Hostdienst.
Das Ergebnis auf den großen Vergleichskopien ist gemäß
[Abschlussprotokoll](#vergleich) am endgültigen Kandidaten nachzuweisen.

**Abnahme 03.C.** `b3dfe1bf84b4719cea0af51208afebd70ce09336` bestand
[Entwicklungslauf 14](https://github.com/cdoehn/specroad/actions/runs/49880005913)
mit 12.591 ausgewählten Tests einschließlich 5.848 Pflichttests.
[Vergleich und Korrektur](../archive/history/2026-12-16-SR110-03.C.md)

- [x] **SR110-03.W** · Eine vertrauenswürdige Quellgrenze pro Aufruf für
  `validate`, `code-ref capture|check|refresh` und alle weiteren Code lesenden
  Pfade durchreichen. Dazu gehören die beteiligten Prüfungen von Inspektion,
  Vorschlägen, Zielstand, gespeicherten Änderungen und Freigabe. Die Wahl der
  Quelle erfolgt durch den Aufrufer. Ein Modell darf weder einen Hostdienst
  überschreiben noch still einen anderen Checkout wählen. Git-Commit und
  Blobbindung, erwartete Revision und bestätigter Digest gelten weiter.
- [x] **SR110-03.R** · Zwei Checkouts mit gleichen Pfaden und anderen Bytes,
  fremdes Arbeitsverzeichnis, fehlende Datei, Digestwechsel und eindeutige
  Verschiebung prüfen. Traversal, Symlink-Ausbruch, Wurzeltausch und Wechsel
  zwischen Beobachtung und Schreiben abweisen. Beide Wurzeln vor Abschluss
  auf Aktualität prüfen. Bei Konflikt mit fest gebundenem Dienst sicher
  abbrechen. Lesevorgänge verändern keine Quellen. Schreibzugriff bleibt
  auf die autorisierten Modelländerungen beschränkt.
- [x] **SR110-03.C** · Doppelte Leserwahl aus den Adaptern entfernen.
  Auf einer getrennten Modellkopie Datei, Digest, Status und Diagnose mit
  den bisherigen Helfern vergleichen. Zusätzlich vollständige strikte Prüfung
  mit externer Quellwurzel und Regression ohne Option. Den Umstieg vom
  Hilfsskript auf den nativen Befehl dokumentieren.

**Anschlüsse.** Anhang H.4 und N, `cli/invocation_context.py`,
`authoring/code_qualification.py`, `authoring/code_links.py`,
`authoring/code_observation.py`, `authoring/code_inputs.py` und
`qualification/specialists.py`. Regressionen aus `test_code_reference_sources.py`,
`test_code_reference_state.py`, `test_linked_authoring_right.py` und
`test_project_inspection.py`.

<a id="sr110-04"></a>

### 04 · Vollständig prüfen und bewiesene Teilergebnisse wiederverwenden

**Ausgangslage.** Der vorhandene Prüfkern teilt Indizes, Quellen, Freigabeeingaben
und Nachweiskontexte innerhalb eines Laufs. Er verteilt lokale Arbeit über
`--jobs`. Die kompakte globale Abhängigkeit bestimmt die erreichbare Menge.
Sie beweist nicht, dass eine einzelne Berechnung bei geänderten Eingaben
unabhängig ist. Anhang O.3 kennt `--cache off|read`. Der registrierte
`validate`-Befehl bietet diese Auswahl bisher nicht an.

**Umsetzung 04.W.** Die vollständige Validierung darf nachgewiesene Treffer nutzen.
`--cache off` bleibt der vollständige Weg ohne persistente Wiederverwendung,
`--cache read` liest nur. `--cache read-write --cache-dir DIR` erzeugt eine
ausdrückliche externe Ausgabe nach §11 und O.3 mit
[separatem Prüfwert](decisions/2026-12-16-SR110-04-cache.md). Ohne explizit gewähltes externes Cacheverzeichnis bleibt der
heutige rein aufruflokale Betrieb erhalten. Keine Cachedateien im Projekt
oder Quellbaum. Bei unbrauchbarem Cache wird die fachliche Prüfung
vollständig neu berechnet. Die Betriebsdiagnose zeigt
Treffer, Neuberechnungen und Rückfallgründe getrennt vom Fachbericht.

**Abnahme 04.W.** Nach der [Korrektur des Anforderungsschemas](../archive/history/2026-12-16-SR110-04.W.md)
bestand die vollständige Entwicklungsauswahl auf `8bcab057`.

**Abnahme 04.R.** Nach der [Korrektur der Ersatz-ID](../archive/history/2026-12-16-SR110-04.R.md)
bestanden auf `83b13ecb` alle 12.230 ausgewählten Tests. Für 04.C folgt
der Vergleich der Prüfumfänge mit dem bisherigen Leser. Die Zeit- und
Speichermessungen an A und B bleiben dem endgültigen Kandidaten vorbehalten.

**Abnahme 04.C.** Im [Entwicklungslauf 19](https://github.com/cdoehn/specroad/actions/runs/49910790233)
für `e903037a41d9f24dc65e414f55b264a119da8a39` bestanden alle 12.352
ausgewählten Tests in 20 Paketen, darunter 5.740 Pflichtfälle und alle vier
Vergleiche aus `test_validation_cache_parity.py`. Die große A/B-Messung am
Releasekandidaten steht noch aus.

- [x] **SR110-04.W** · Den vollständigen Rechenweg als unabhängige
  Vergleichsreferenz in der Testunterstützung sichern. Die reguläre CLI
  verwendet einen Prüfkern mit optionaler Wiederverwendung. Zuerst bei
  lokalen Artefaktprüfungen, Kontextprojektionen und Nachweisprüfungen die
  teuren reinen Berechnungen pro unveränderlicher Einheit isolieren.
  Originalbytes und Mitgliedschaft frisch lesen. Alle Anbieter, ihr Umfang,
  die Vollständigkeitsprüfung und die endgültige Entscheidung bleiben aktiv.
  Schon hier Phasenbeginn/-ende, tatsächlich erledigte Einheiten, bekannte
  Gesamtmenge, aktive Jobs, Treffer und Rückfälle für 06 erfassen.
- [x] **SR110-04.R** · Abhängigkeiten je Regel vollständig erfassen und
  invalidieren. Betroffen sind beide Kantenrichtungen, neu hinzugekommene
  und entfernte Ziele, globale Mengen, externe Quellen, Profil, effektive
  Konfiguration, Dienstidentität, Tool-, Regel-, Schema- und Formatversion.
  Unbekannte Abhängigkeiten erzwingen die Neuberechnung der betroffenen
  Phase, bei unklarer Grenze des ganzen Laufs. Externe Autorität, Sperren
  und aktuelle Quellen stets neu prüfen. Cacheinhalte dürfen keine Freigabe
  erteilen. Nur vollständig validierte, vertrauenswürdig gebundene Einträge
  verwenden. Ein selbst mitgelieferter Hash allein genügt nicht. Größen und
  Lesebudgets nach O beachten. Einträge atomar veröffentlichen. Leser sehen
  nur vollständige Stände. Bei unzureichendem Vertrauen neu rechnen.
- [x] **SR110-04.C** · Speicherzugriff, Gültigkeitsentscheidung und fachliche
  Berechnung trennen. Die vier Messreihen und Ergebnisvergleiche unten
  durchführen. Die bestehende Referenz der Erreichbarkeitsprüfung bleibt
  erhalten. Kein Rückgriff auf `--changed-only --against` zur Beschleunigung
  einer Vollprüfung.

**Vergleich als Abnahmekriterium.** Gleiche Eingaben, Build, Ausführungskontext
und Jobs für Referenz und Kandidat. Erfolg und Fehler mit fehlendem, kaltem,
warmem, defektem, manipuliertem, veraltetem und zu großem Cache vergleichen.
Auch Löschung, Umbenennung, neue Rückkante, gleiches `mtime` und gleiche Größe
bei anderen Bytes, globale Regeländerung, anderer Checkout, unterbrochener
Schreibvorgang und konkurrierende Leser gehören dazu. Voll-, ID-, Teil-,
Änderungs- und zulässige Leerauswahl separat gegen ihren bisherigen Umfang
prüfen. Exitcode und vollständiger fachlicher JSON-Bericht müssen bei identischem
Kontext bytegleich sein, einschließlich Reihenfolge, Fundstellen, geprüfter
IDs, Vollständigkeit, Hashes, Freigabe und Nachweisgültigkeit. SARIF fachlich
gleich prüfen. Jede fachliche Differenz sperrt die Übernahme.

**Messplan.** Später je sechs Jobs auf demselben freien Rechner unter
vergleichbarer Last, getrennte Prozesse, mindestens drei gepaarte Wiederholungen.
Vollständige Neuberechnung von A, leerer Cache auf A, warmer Cache auf A und
Übergang A → B mit dem Cache von A. Für B zusätzlich die vollständige
Neuberechnung als eigene Kontrolle. Pro Wiederholung den definierten
Ausgangscache wiederherstellen. Rohzeiten, Median, Spannweite, RAM-Spitze des
gesamten Prozessbaums, Cachegröße, neu berechnete und übernommene Einheiten je
Phase samt Rückfallgrund festhalten. Zeitgewinn für A und B jeweils gegen die
eigene Kontrolle ausweisen. Auch fehlenden Gewinn und Mehrkosten dokumentieren.

**Anschlüsse.** §12.7, §14.7, O.3, SR-REQ-0588–0591 und 0596,
`bundles/partial_validation.py`, `qualification/project.py`, `validation/core.py`,
`validation/dependency_scope.py`, `qualification/_evidence_jobs.py`.
Regressionen aus `test_validation_dependency_scope.py`, `test_validation_reuse.py`,
`test_validation_jobs.py` und `test_evidence_jobs.py`.

## C · Arbeit vorbereiten und den Prüflauf beobachten

<a id="sr110-05"></a>

### 05 · Arbeitskontext für einen Planeintrag

**Befund.** `plan context --input FILE` liefert nach X.8.2 einen gebundenen
Kontext für Anforderungen, Release oder Konfiguration. Die bestehende Auswahl
löst noch keine einzelne Schrittnummer auf. `plan progress`
einschließlich `--summary`, `plan coverage`, `plan impact`, `trace`, `impact`
und `query` liefern Teilinformationen.

**Auswahl und Abnahme.** `specroad plan context --project specroad --step 15.C --code-root . --format json`.
Genau eine Auswahl über `--input` oder `--step`. Stabile Eintrags-ID oder
eindeutige Kurznummer zulassen, bei Mehrdeutigkeit mit `--plan PLAN_ID`
qualifizieren. Der neue Modus erhält einen eigenen Ergebnisvertrag.
Der bisherige Eingabemodus einschließlich Paging, Work und `result_ref`
bleibt kompatibel. Nach [Entscheidung zur Schrittauswahl](decisions/2026-12-16-SR110-05-step.md)
und X.8.3 müssen ID und eindeutige Nummer denselben gebundenen Kontext
liefern. Alle Vorgängerkanten bleiben auch bei gemeinsamen Zielen erhalten.
Ohne gebundenen Checkout bleibt die Aktualität unbekannt. Die strukturierte
Anfrage muss dieselben Optionskombinationen ablehnen wie die CLI.

**Abnahme 05.W.** [Entwicklungslauf 20](https://github.com/cdoehn/specroad/actions/runs/49919693672)
bestätigte `c1bb8439f00f5992e82e9a63c6496858a142cc1c` mit 12.534
ausgewählten Tests in 20 Paketen, darunter 5.831 Pflichtfälle. Alle vier
neuen Tests in `test_plan_step_context.py` bestanden.

**Umsetzung 05.R.** Bei Beiträgen über Plangrenzen bleibt auch der
Originaltext des Plans mit dem Claim erhalten. Weitere Schritte dieses
Trägers gehören dadurch nicht zur Auswahl. Die Quellprüfung an der
Ausgabegrenze gilt auch für eine vom Host gebundene Arbeitskopie.
Kleine native Projekte prüfen folgende Grenzen nach X.8.3 und H.1.1.
Mehrdeutige Nummern, defekte Verweise und Zyklen dürfen keinen vollständigen
Kontext ergeben. Änderungen während der Abfrage verhindern die Übergabe.
Eine leere Vorschau muss die Rückgabe des vollständigen Kontexts über
`result_ref` zulassen. Der [Bedienablauf](../../../README.md#cmd-plan-context)
zeigt beide Ausgabepfade.

**Abnahme 05.R.** [Entwicklungslauf 21](https://github.com/cdoehn/specroad/actions/runs/49926825804)
bestätigte `ad83b988d155acd06cb708afefebfc7d57619772`. Alle 10.757 ausgewählten
Tests in 20 Paketen bestanden, darunter 3.532 Pflichtfälle und alle 13
neuen Fälle.

**Umsetzung 05.C.** Die Schrittauswahl bleibt in `_plan_step_selection`.
`_plan_step_graph` ermittelt Arbeit, Pfade und Reviewhistorie. Die
Zusammenstellung in `plan_step_context` gruppiert die sortierten Knoten
beim ersten Durchlauf. Die Vergleichstests prüfen denselben Stand über
`plan progress`, `plan impact`, `trace`, `artifact show`, `relation status`
und `code-ref check`. Zwei Aufgaben führen unabhängig zur selben Anforderung.
Eine Auswirkung auf einen Schritt und eine veraltete eigene Bindung sind
getrennte Befunde.

**Vergleich am Schritt 15.C.** Die statische Inventur der beiden
Vergleichskopien ergibt folgende Sollmengen. Der Startknoten zählt zur
Gesamtmenge. Weitere Knoten zählen je einmal in der kürzesten Entfernung.
Die Rückgabe muss zusätzlich die weiteren zulässigen Kanten bewahren.

| Stand | Direkt | Indirekt | Gesamt | Leere Gruppe |
|---|---:|---:|---:|---|
| A | 11 | 29.884 | 29.896 | `task` |
| B | 11 | 30.313 | 30.325 | `task` |

Sieben Anforderungsbindungen, zwei Referenzen, eine Voraussetzung und der
Besitzer bilden die direkten Treffer. Der Zuwachs umfasst 429 Nachweise.
Die großen Eingangsdaten bleiben außerhalb der Testsuite. Der Abgleich
aller IDs und Statuswerte mit den tatsächlichen Befehlen auf beiden
Kopien bleibt für den [endgültigen Kandidaten](#vergleich) offen. Je Weg
Aufrufe und Laufzeiten protokollieren sowie stdout und referenzierte
Ergebnisbytes getrennt und in Summe zählen. Vor dem Vergleich Größe und
SHA-256 jeder Referenz prüfen.

**Technische Abnahme 05.C.** Nach der [Korrektur der Zuordnungen](../archive/history/2026-12-17-SR110-05.C.md)
bestätigte [Entwicklungslauf 23](https://github.com/cdoehn/specroad/actions/runs/49938211843)
den Commit `76e48def8f3a74cc5fab6a8e68d767aa1fd8eff1` mit 9.928 Tests.

- [x] **SR110-05.W** · Einen geprüften Stand einmal laden und die bestehenden
  Dienste direkt verwenden. Planeintrag, Voraussetzungen, Blocker, betroffene
  Anforderungen im Wortlaut, Entscheidungen, Abnahmekriterien, Codeverweise
  samt Aktualität, offene Reviews, vorhandene Nachweise und Risiken liefern.
  Modellbindung, Plan- und Eintrags-ID, lesbare Nummern, Zuordnungsgrund
  und alle zutreffenden Pfade erhalten. Gleiche Artefakte nur einmal ausgeben.
- [x] **SR110-05.R** · Startbereite, blockierte und erledigte Schritte,
  mehrdeutige Nummern über zwei Pläne, fehlende Ziele, Zyklen, ungültige
  Codeverweise und während der Abfrage geänderte Dateien prüfen. Fehlende
  Verknüpfungen, unbekannte Aktualität und begrenzte Vorschau unterscheiden.
  Keine Erledigung aus Git, keine Freigabe aus einem Häkchen ableiten.
  Große Ergebnisse vollständig extern mit gebundener Referenz ausgeben.
- [x] **SR110-05.C** · Auswahl, Graphabfrage und Zusammenstellung trennen.
  Auf der Vergleichskopie alle IDs und Statuswerte mit den Einzelabfragen
  abgleichen. Direkte und indirekte Treffer sowie Lücken am benannten Schritt
  festhalten. Aufrufe, Dauer und Gesamtbytes einschließlich referenzierter
  Ergebnisdateien für beide Wege messen.

**Anschlüsse.** X.8, X.11 und SR-REQ-0756, `cli/plan_context.py`,
`query/plan_context.py`, `graph/plan_progress.py`, `query/trace.py` und
`query/impact.py`. Regressionen aus `test_plan_context.py`,
`test_plan_progress_summary.py`, `test_plan_impact.py` und `test_query_trace.py`.

<a id="sr110-06"></a>

### 06 · Fortschritt langer Validierungen

**Befund.** Laufzeitmessung, interne Kontrollpunkte und Workeraufteilung sind
vorhanden. Für eine laufende Vollprüfung fehlt ein kontinuierlich lesbarer
Fortschrittsstand. `work status` beschreibt einen anderen Vorgang.

**Bedienung.** `validate --progress auto|off|always` und optional
`--status-file FILE`. Automatisch nur am interaktiven Fehlerkanal anzeigen.
`--quiet` unterdrückt die laufende Anzeige. Die explizit gewählte Statusdatei
funktioniert auch ohne Terminal. stdout bleibt dem bisherigen Bericht vorbehalten.

**Umsetzung 06.W.** Die [Entscheidung zur Zählweise](decisions/2026-12-17-SR110-06-progress.md)
und O.2.1 definieren die Abnahme. Eine kleine native Prüfung muss bei
gleichem Eingang dieselben JSON- und SARIF-Ergebnisse liefern. Die
externe Datei muss auch bei `--quiet` einen prüfbaren Endzustand liefern.
Vorhandene Dateien bleiben unverändert. Unbekannte Mengen und ein
unveränderter Zähler dürfen keinen geschätzten Fortschritt erzeugen.

**Abnahme 06.W.** Nach der [Importkorrektur](../archive/history/2026-12-17-SR110-06.W.md)
bestanden in [Entwicklungslauf 25](https://github.com/cdoehn/specroad/actions/runs/49947861014)
alle 12.380 ausgewählten Tests für `c2a4ba2f7bbb6f8a2860800c6233867f2e1315c3`.

**Umsetzung 06.R.** Nur bestätigte Zuwächse tragen zur Schätzung bei.
Ein abgebrochener Versuch verliert auch seinen vorläufigen Zeitstempel.
Zwei Nachweise reichen für die Gegenprobe von verworfener Parallelprüfung,
serieller Wiederholung und späteren Cachetreffern. Ein geöffneter Deskriptor
hält die zuletzt publizierte Datei bis zum nächsten Austausch eindeutig.
Die Prüfungen umfassen laufende Leser, verlorene Ausgabekanäle, Abbruch,
negative Befunde und Force.

**Abnahme 06.R.** [Entwicklungslauf 26](https://github.com/cdoehn/specroad/actions/runs/49955471369)
bestätigte `86f9386e24da713a3ed506a8424959cf0f878973` mit 12.457
bestandenen Tests in 20 Paketen. Alle 17 neuen Fälle gehörten zu den
5.881 Pflichtfällen.

**Umsetzung 06.C.** Eine Phase verarbeitet die bestätigten Mengen und
berechnet ihren Status. Eine gemeinsame Frist steuert alle laufenden
Meldungen eines Aufrufs. Sie geht vom letzten veröffentlichten Stand
aus, auch nach einer langen Pause. Der Abschluss hat keine Wartefrist.
Die steuerbare Uhr prüft die Sekundengrenze, überlappende Phasen,
rückläufige Kalenderzeit und das sofortige Ende. Die Pflichtauswahl
umfasst zusätzlich alle bisherigen Fortschrittsfälle, die Auftrags-,
Cache- und Ausgabeprüfungen sowie den Vergleich am kleinen nativen Projekt.
**Abnahme 06.C.** [Entwicklungslauf 27](https://github.com/cdoehn/specroad/actions/runs/49960718858)
bestätigte `da47574bca6e6073eb59b082842870862b33c97d` mit 12.390
bestandenen Tests in 20 Paketen. Alle 28 Fortschrittsfälle einschließlich
der fünf neuen Fälle waren Teil der 5.886 Pflichtfälle.

**Vergleich am Releasekandidaten.** Auf denselben getrennten Kopien wie
in [04](#sr110-04) je drei gepaarte Durchläufe mit sechs Jobs und
`--cache off` durchführen. Die Reihenfolge von ausgeschalteter Anzeige,
`--progress always` und `--progress off --status-file FILE` wechseln.
Denselben vollständigen JSON-Bericht und Exitcode verlangen. Laufzeiten,
Median und Spannweite sowie die Anzahl der veröffentlichten Meldungen
auf stderr bzw. der vollständig installierten Statusdokumente festhalten.
Start und Ende getrennt zählen. Zwischen periodischen Ständen muss
mindestens eine monotone Sekunde liegen. Diesen Vergleich erst am
endgültigen Stand durchführen und getrennt vom CI-Ergebnis belegen.

- [x] **SR110-06.W** · Ein Empfänger im Hauptprozess sammelt die Ereignisse aus
  04 und meldet Phase, bestätigte Arbeit, bekannte Gesamtmenge oder unbekannt,
  tatsächlich aktive Jobs, verstrichene Zeit, Lebenszeichen und letzten echten
  Fortschritt. Prozent nur bei belastbarem Nenner, Restzeit als Schätzung
  bei tragfähiger Datenbasis. Versionierte JSON-Datei an explizitem externem
  Ziel atomar erneuern. Laufkennung, Stand und Endzustand ausweisen.
- [x] **SR110-06.R** · Lange Phase ohne Zuwachs, wechselnde Jobs, unbekannte
  Menge, Cachetreffer, verworfene Workerresultate und Rückfall prüfen.
  Keine Doppelzählung. Ausgabefehler, Unterbrechung und reguläres Ende
  trennen. Nach hartem Abbruch bleibt allenfalls ein erkennbar veraltetes
  Lebenszeichen. Nur ein tatsächlich abgeschlossener Lauf kann Erfolg melden.
  Symlinks, fremde Zielbelegung und gleichzeitige Leser berücksichtigen.
  JSON und SARIF bleiben mit und ohne Anzeige maschinell lesbar und fachlich
  identisch. Keine Uhrzeit gelangt in Fachhashes.
- [x] **SR110-06.C** · Taktung und Zustandsabbildung zentralisieren.
  Als Ziel höchstens eine periodische Veröffentlichung je Sekunde plus Start
  und Ende, unabhängig von der Artefaktzahl. Mit steuerbarer Uhr statt
  Wartezeiten prüfen. Einen Terminalaufruf und eine Skriptauswertung
  dokumentieren. Mit sechs Jobs bei gleichem Cachezustand Laufzeit, Ergebnis
  und Zahl der Schreibvorgänge für aus, Anzeige und Statusdatei vergleichen.

**Anschlüsse.** §11, Anhänge N und O, `runtime/control_points.py`,
`runtime/_local_jobs.py`, `validation/_phase_jobs.py`, `cli/application.py`
und `cli/_runtime_metrics.py`. Regressionen aus `test_runtime_consumption.py`,
`test_validation_phases.py`, `test_validation_jobs.py` und
`test_read_only_validation.py`.

## D · Freigaben nachvollziehbar entscheiden

<a id="sr110-07"></a>

### 07 · Freigabeprofile mit eigener Vorschau

**Befund.** Profilkomposition, `config show`, `coverage`, `release readiness`,
Blockerprüfungen und Waiver existieren. Die versionierte Readiness-Policy
legt geschlossene Pflichtprüfungen fest. Eine geänderte Diagnoseschwere
ersetzt diese Prüfungen nicht. Die Berechtigung zur Freigabe eines eigenen
KI-Proposals ist keine menschliche Bestätigung.

**Bedienung.** Beispielprofile als prüfbare Daten mit eigenen Versionen.
`specroad release readiness RELEASE_ID --preview-profile PROFIL --format json`
vergleicht aktive und hypothetische Regeln schreibfrei. Aktivierung nur über
eine ausdrücklich autorisierte, versionierte Änderung der Projektvorgaben.
Die wirksame Konfiguration und die Auswirkungen der Änderung müssen vorab
sichtbar sein.

| Beispiel | Entscheidung im vorgeschlagenen Profil | Bleibt sichtbar |
|---|---|---|
| Einzelentwicklung | Technische Pflichtnachweise und ausdrücklich festgelegte Eigenfreigabe | Fehlende unabhängige Bestätigungen |
| KI-gestützt | Zulässige KI-Fachreviews für ausdrücklich zugewiesene Aufgaben | Menschlich zu bestätigende Pflichten und offene Fälle |
| Formal reguliert | Authentifizierte, gültige menschliche Bestätigungen für die festgelegten Pflichten | Jede unerfüllte Pflicht, jede nicht zulässige Ausnahme |

**Umsetzung 07.W.** Die [Detailentscheidung](decisions/2026-12-17-SR110-07-profiles.md)
ergänzt §10.5.6 um die Policy `1.2.0`. Die Vorschau vergleicht `solo`,
`ai-assisted` oder `regulated` mit dem wirksamen Stand. Der Host prüft
Originale für die Zusatzpflicht und deren Autorisierung. Kein Profil kann
ein natives Gate ersetzen. Pflichtfälle prüfen den unveränderten
Bestandsbericht, den CLI-Vertrag, gebundene Reviewrollen, den fehlenden
Host, die begrenzte Ausnahme und die gemeinsame Gateauswertung. Dazu
kommen betroffene Readiness-, Profil-, Work-, Baseline-, Verifikations-
und CLI-Regressionen.

**Abnahme 07.W.** [Entwicklungslauf 28](https://github.com/cdoehn/specroad/actions/runs/49966760708)
bestätigte `ee56de1405661e2a4c452a467cfcde120b9f9625` mit 13.469
bestandenen Tests in 20 Paketen. Alle zehn neuen Fälle gehörten zu den
6.964 Pflichtfällen.

**Umsetzung 07.R.** Fehlende Nachweisaktualität sperrt auch die technische
Teilaussage. Das native Approval-Gate behält seinen Befund. Die Prüfung
bindet die Prüferregistrierung vor den nativen Gates und gleicht die Regeln
nach der Authentifizierung erneut ab. Bei einer Ausnahme verlangt auch das
Ergebnisschema Profil, Regel und Frist. Die Pflichtfälle vergleichen dieselben
Belege unter allen drei Profilen. Sie prüfen außerdem Widerruf vor der
Baselinezulassung, Regelwechsel bei Work und laufender Auswertung, fremde
Builds, strengere Vorgaben und die Grenzen von Ausnahmen. Hinzu kommen
Regressionen für CLI, Produktidentität, Installation und Auslieferung.

**Abnahme 07.R.** [Entwicklungslauf 29](https://github.com/cdoehn/specroad/actions/runs/49972009630)
bestätigte `ee151d39ecc42681880d6b1a46a44996be3a3c97` mit 14.474
bestandenen Tests in 20 Paketen. Alle 16 neuen Fälle gehörten zu den
8.303 Pflichtfällen.

**Umsetzung 07.C.** Vorschau und wirksame Entscheidung leiteten bisher
technische Befunde, Beleg-IDs und Gründe getrennt aus denselben Gates ab.
Beide verwenden jetzt gemeinsam den nach der Authentifizierung geprüften
Regelkatalog und die einmal aufbereiteten acht Gates. Nur die aktive
Entscheidung ergänzt das Approval-Gate. Die drei neuen Pflichtfälle prüfen
identische Profile, die vollständigen Gründe bei gleichem Bestand und eine
erlaubende Vorschau bei gesperrtem aktivem Profil. Dazu kommen die
Regressionen aus 07.R einschließlich der Bedienverträge.
Der [historische Abgleich](../archive/history/2026-12-17-SR110-07.C.md)
belegt 116 technische Abnahmen, 293 offene Bestätigungen und die einmalige
Entscheidung getrennt. [Entwicklungslauf 30](https://github.com/cdoehn/specroad/actions/runs/49976680674)
bestätigt 07.C für `763bc456d499795398f03a2cf5ccc8c3b01e98b1`.

- [x] **SR110-07.W** · Technisches Ergebnis, KI-Review, authentifizierte
  menschliche Bestätigung, autorisierte Ausnahme und wirksame Entscheidung
  getrennt ausweisen. Effektives Profil, Regelstand, Herkunft, Geltungsbereich,
  Beleg-IDs und alle erlaubenden und sperrenden Gründe liefern. Bestehende
  Projekte behalten ihr Verhalten. Neue Freigabewirkung nur unter ausdrücklich
  gewählter und dafür spezifizierter Policy. Vorschau ohne Aktivierung.
- [x] **SR110-07.R** · Dieselben Nachweise unter allen drei Profilen prüfen.
  Fehlende Berechtigung, Profilwechsel, nachträgliche Verschärfung, fremder
  Build, fehlende Techniknachweise, ungültige oder abgelaufene Ausnahme und
  andere Releaseversion abdecken. Jede Ausnahme braucht belegte Autorität,
  begrenzten Gegenstand, Regel, Zielversion und Begründung. Sie ändert keine
  historischen Bestätigungen. Unzulässige Ausnahmen bleiben wirkungslos.
  Keine KI-Bewertung zählt als menschliche Unterschrift. Änderung der Regeln
  invalidiert betroffene Entscheidungen und Cacheeinträge.
- [x] **SR110-07.C** · Gemeinsame Regelauswertung in Vorschau und wirksamer
  Entscheidung verwenden. Für den Referenzfall je Profil die vollständigen
  Gründe mit einem identischen Bestand ausweisen. Technische Abnahmen,
  offen gebliebene Bestätigungen und tatsächliche Ausnahmeentscheidung
  getrennt belegen. Ohne Originalbeleg bleibt eine historische Freigabe
  unbelegt. Die Produktprüfung löst keine Veröffentlichung aus.

**Anschlüsse.** §10.5.6 und §10.10, `profiles/composition.py`,
`planning/_readiness_policy.py`, `planning/_readiness_gates.py`,
`planning/release_blockers.py`, `cli/verification_reads.py`.
Regressionen aus `test_profile_composition.py`, `test_release_readiness.py`,
`test_verification_waivers.py` und `test_release_baseline.py`.

<a id="sr110-08"></a>

### 08 · Vollständige Freigabeberichte bei langer Nachweishistorie

**Nachtrag vom 18. Dezember.** Die Vorauswahl in `58a50554` begrenzt bereits
die beiden Endpunkte. Danach vervielfachen sich historische Ausschlüsse in
jeder Pflichtprüfung und beim Aufbau verschachtelter Berichte. §10.5.2 gilt
auch für gesperrte Freigaben. Der Referenzpfad gehört ausschließlich in die
Tests. Gleiche Modellbytes, Evaluation, Zeit, Dienste und IDs verwenden.

**Formatentscheidung vom 18. Dezember.** Für 1.1.0 wird ausschließlich der
Freigabebericht auf `release-readiness-v2` umgestellt. Die Erlaubnis zur
Formatänderung betrifft die gemeinsame Darstellung und ihre Folgehashes.
Die Prüftiefe, der vollständige Verlauf und die eigenständigen übrigen
Befehle bleiben erhalten. Die Speichergrenzen gelten auf dem gesamten Weg
von der Auswahl über Zwischenberichte bis zur Ausgabe.

**Abnahme 08.W.** [Entwicklungslauf 35](https://github.com/cdoehn/specroad/actions/runs/50300462030)
bestätigte am 18. Dezember 2026 den korrigierten Stand
`1c1f7a961bc55f1a4dd6c6a59e08d1f8c17f74bd`. In 20 Paketen bestanden
11.212 Tests, darunter 4.066 Pflichtfälle und alle acht Fälle zur
Inventarprüfung und Vorauswahl. Der Speichervergleich für den vollständigen
Freigabepfad bleibt offen.

**Abnahme 08.R.** [Entwicklungslauf 36](https://github.com/cdoehn/specroad/actions/runs/50303412559)
bestätigte am 18. Dezember 2026 den Stand
`24de8b2c89ad36a3cdccc8ba069ce8d90a3e58da`. Alle 11.517 Tests in 20 Paketen
bestanden, darunter 4.305 Pflichtfälle und die sechs neuen Vergleiche
zum kompakten Freigabebericht. Die Speichergrenze wird am endgültigen
Build separat geprüft.

**Abnahme 08.C.** [Entwicklungslauf 37](https://github.com/cdoehn/specroad/actions/runs/50307543756)
für `4bac6b6171075d8f4b32815c87f9975bfe76c0ef` war erfolgreich.
Der [vollständige dev-Lauf](https://github.com/cdoehn/specroad/actions/runs/50313888000)
gehört ebenfalls nur zu diesem Stand. Die Freigabe des endgültigen Builds
einschließlich des Nachtrags bleibt offen.

- [x] **SR110-08.W** · Nach vollständiger Inventar- und Laufprüfung nur
  passende Produkte, Zustände und Slots im Auswahlindex halten. Erwartete
  und beobachtete Läufe, ungebundene Einträge, fehlerhafte Altdaten,
  Nullwerte, Dubletten und Konflikte prüfen. Die bisherige Auswahl mit
  vollständigen Ergebnisbytes und Exitcodes vergleichen.
- [x] **SR110-08.R** · Historische und ungebundene Ausschlüsse einmal
  in `exclusion_groups` ablegen. Jede Prüfung bindet ihre Gruppen über
  `exclusion_group_ids` und behält individuelle Ausschlüsse. Gemischte
  Inventarreihenfolge, Mehrfachgründe, fehlende Bindungen, Konfigurationswechsel,
  Ersetzungen, veraltete Kontexte, Mutationsschutz und unvollständige
  Bewertungen bis zur Aggregation und Coverage abgleichen. Nur v2 ausgeben.
  Schema, Spezifikation, Hilfe, README und Beispiele für Leser umstellen.
- [x] **SR110-08.C** · Die kanonischen Bytes in begrenzten Blöcken
  verarbeiten und für Prüfsummen wiederverwenden. Zwischenberichte ohne
  unnötige Kopien oder erneutes Parsen bis zur CLI weiterreichen. Die API
  liefert weiter unabhängige Werte. Sortier-, Unicode-, Zahlen-, Schreib-
  und Platzfehler sowie Aufräumen und atomare Ausgabe absichern.

**Anschlüsse.** `verification/run_selection.py`, `_run_candidates.py`,
`_run_dispositions.py`, `run_assessment.py`, `run_replacements.py`,
`aggregation.py`, `read_input.py`, `coverage.py`,
`planning/_readiness_gates.py`, `planning/readiness.py`,
`model/_jcs_encoder.py` und `cli/verification_reads.py`.
`test_run_inventory.py` ergänzt die bestehenden Auswahl-, Ablösungs-,
Aggregations-, Coverage-, Profil- und Readiness-Regressionen.

**Freigabegrenze.** Kleine vollständige Fälle bei gleichen Eingaben
auswerten. Aus den Gruppen je Prüfung exakt die früheren Ausschlusszeilen
rekonstruieren und kanonisch vergleichen. Jede Stufe mit den tatsächlichen
kompakten Bytes und SHA-256 unabhängig prüfen. Alle acht Entscheidungen,
Reihenfolgen, Diagnosen und Exitcodes müssen übereinstimmen. Bei 08.C
bleiben die vollständigen v2-Bytes und ihre Bindungen unverändert.

Am endgültigen Build getrennt von der CI mit mindestens 29.914 historischen
und 148 aktuellen Nachweisen die Zahl der Zuordnungen bis 652 steigern.
Die negative Kontrolle muss über den echten CLI-Aufrufer mit den gebundenen
Codewurzeln unter 21 GiB RAM und 256 MiB Swap einen vollständigen unabhängig
geprüften Sperrbericht mit Exitcode 3 liefern. Eingaben, Build, Dauer,
RSS je Phase, temporären Plattenbedarf, Ausgabemenge und Hashwerte
festhalten. Erzeugung und nachfolgendes Einlesen getrennt messen.
Keine Produktfreigabe aus künstlichen Belegen ableiten.

### Nachtrag außerhalb der Planpositionen · Große Änderungsvorschauen

**Auftrag vom 18. Dezember 2026.** In einem Commit für 1.1.0 die
Wiederholungen bei `change batch` einschließlich Abschnittsmigration abbauen.
Die 24 bestätigten Planpositionen bleiben erhalten.

- Den Index und den Hash für direkte Auswirkungen je Modellseite teilen.
- Gleiche, unveränderliche Zielberechnungen innerhalb einer Prüfung teilen.
  Jede Stufe prüft ihre Bindung, die Historie und die externen Originale.
  Bei zusätzlichen dynamischen Freigaben die vollständige Prüfung wiederholen.
- Ohne historische Entscheidung die Kante weiterhin prüfen und den Aufbau
  ungenutzter Reviewkontexte vermeiden.
- Den Graphen innerhalb einer Dokumentprüfung für identische vollständige
  Quellen verwenden. Abfragen und Ergebnisbindungen bleiben eigenständig.
- Mit `--jobs N` die vorhandenen lokalen Prüfphasen nutzen. Standard 1,
  vollständiger serieller Rückfall und keine parallele Veröffentlichung.

**Abnahme des Nachtrags.** Bei gleicher Uhrzeit, denselben IDs und
Eingaben vollständige maschinenlesbare Vorschau und Exitcode mit der
ungeteilten Prüfung vergleichen. Fehlende Ziele, historische Entscheidungen,
Quellwechsel zwischen Stufen, geänderte Abfragequellen, Workerfehler und
Wiederholung mit anderer Jobzahl einschließen. Die Abnahme des neuen Stands
benötigt einen eigenen Entwicklungs- und Vollprüflauf. Für die Bedienung
gelten CLI-Hilfe und [Batchreferenz](../../../README.md#cmd-change-batch).

### Nachtrag außerhalb der Planpositionen · Atomarer Modelltausch

**Auftrag vom 19. Dezember 2026.** Ein gemeinsamer Commit für 1.1.0 nach
den 24 bestätigten Positionen. Betrieb und weitere Entwicklung folgen
[Spezifikation 1.2 und C.2.3](../../specification/SpecRoad_Spezifikation.md).
Bei großen Änderungen im Modellbaum entfällt die wiederholte Vollkontrolle
je Datei. Der vollständige Zielbestand wird in einer privaten Kopie geprüft
und unter der ursprünglichen Sperre in einem Schritt ausgetauscht.
Ungeeignete Projekte behalten den bisherigen Schreibweg.

**Abnahme.** Kleine echte Projekte auf beiden Wegen mit identischen Eingaben,
Uhrzeiten und IDs vergleichen. Vollständiges CLI-Ergebnis, Exitcode, Originale,
Prüfbericht, Receipts, Wiederholung, Dateimodi und unveränderte Inhalte prüfen.
Zusatzdateien, fehlende Unterstützung, Eingriffsversuche, Schreibfehler und
Prozessabbrüche an den neuen Grenzen einschließen. Anzahl der Vollkontrollen
unabhängig von der Änderungszahl nachweisen. Auf frischer Kopie des großen
Vergleichsfalls Zeit, RSS, Abschluss und unveränderten Reimport neu belegen.
Entwicklungs- und vollständige CI an den neuen Kandidaten binden.

<a id="bedienung"></a>

## Durchgängige Abnahme für Bedienung und Dokumentation

**Entscheidung in 01.W, einschließlich des Nachtrags 08.** §11.1.1 verlangt eine
eigenständig nutzbare Hilfe und die vollständige englische
[README](../../../README.md). So können Anwender ohne Installation
die Arbeitsabläufe und im Terminal die konkrete Syntax nachschlagen.
Der registrierte CLI-Vertrag ist die gemeinsame technische Quelle. Die Hilfe
muss allein am Terminal ausreichen. Die README führt vom Einstieg bis zur
vollständigen Anwendung mit konkreten Arbeitsabläufen und Fehlerbehebung.

| Schritt | In README, Hilfe und Maschinenvertrag nachvollziehbar |
|---|---|
| 01 | Quelldaten, Anker und Zuordnung, Erstimport, Migrationsvorschau, Wiederholung, Konflikt und Korrektur |
| 02 | Relationsstatus, Beleggültigkeit, Grundcodes und Pfade, Beispiel mit direkter und indirekter Änderung |
| 03 | Pfadregeln aus zwei Arbeitsverzeichnissen, Git- und Arbeitsdatei, Capture → Check → Refresh → Validate |
| 04 | Voll- und Teilauswahl, aktuelle Jobs, Cachemodi, Speicherort, Grenzen, Datenschutz, Verlust und Neuberechnung |
| 05 | Eintrag über ID und Nummer, Qualifizierung, fehlender Kontext und vollständiger Abruf großer Antworten |
| 06 | Terminal und Skript, stdout/stderr, Statusfelder, Abbruch, veraltete Anzeige und Restzeit |
| 07 | Drei vollständige Beispiele, Vorschau, Berechtigung, Aktivierung, Rückkehr und versionsgebundene Ausnahme |
| 08 | Freigabebericht v2, Gruppenauflösung in Inventarreihenfolge, Hashbindungen, Sperren und Ausgabefehler |

**Vollständigkeit vor dem Release.** In jedem Schritt die betroffenen Teile
sofort aktualisieren. In 07.R den gesamten Katalog einschließlich unveränderter
Pfade durchgehen und verbleibende Lücken schließen. In 07.C die gemeinsame
Inventur abschließen und den Abgleich festhalten.

**Statische Inventur 07.R.** Die registrierten Namen und die Änderungen
der Deklarationen seit dem letzten vollständigen Hilfekatalog ergeben
105 Befehls-IDs einschließlich Hilfe, 30 reine Gruppen und vier Aliasse.
`proposal review` ist zusätzlich selbst aufrufbarer Elternbefehl.
Die README verlinkt alle 256 verschiedenen Optionen bei ihren Befehlen,
einschließlich der typabhängigen Felder. Für die Codeverweise und
`change batch` wurden Aufruf, Eingaben, Schreibwirkung und Ergebnisvertrag
vervollständigt, für `plan context` und `proposal change add-batch` die Syntax.
Der Versionsstand 1.1.0 und der Upgradeweg von 1.0.0 betreffen das
Programm. Die Abnahme der Pakete und die Inventur am endgültigen
Kandidaten bleiben offen.

**Inventur 07.C.** Die englische README enthält für alle 105 Befehls-IDs
Aufruf, Beispiel, Ergebnisvertrag und Optionsverweise. Einschließlich
`path` der Hilfe ergeben sich 83 Positionsargumente und 1.855 Zuordnungen
der 256 Optionen. Die 30 Gruppen, der aufrufbare Elternbefehl und die
vier Aliasse haben eigene Sprungziele. Für elf Befehle gibt es zusammen
zwölf zusätzliche Varianten, darunter die Eintragsauswahl und die
Validierung mit Dateiausgabe. Ihre Ergebnisschemata stehen bei den
Befehlen. Die redaktionelle Prüfung der Hilfe und der Referenz ergänzt
die 299 bestandenen Fälle aus `test_help_paths`, `test_agent_contracts`,
`test_agent_contracts_right`, `test_schema_catalog` und
`test_schema_catalog_robustness` in Lauf 29. Darin enthalten sind für
jede ID ein ausführbares Anfragebeispiel und eine Prüfung des realen
Ergebnisvertrags. Dieser Abgleich gilt für den unveränderten CLI-Katalog.
Die Prüfung der ausgelieferten Varianten am endgültigen Kandidaten bleibt offen.

1. Alle öffentlichen Gruppen, Unterbefehle, Aliasse, Positionsargumente und
   Optionen gegen `capabilities`, `command describe`, `schema list/show` und
   die tatsächliche Registrierung abgleichen. Pflichtfelder, Typen,
   Wertebereiche, Defaults, Wiederholbarkeit, Ausschlüsse, Voraussetzungen,
   Formate, Exitcodes, Rechte und Dateiwirkungen je Befehl erklären.
2. Hilfe ab `specroad --help` auf jeder Ebene mit `-h`, `--help`,
   farbiger Ausgabe, Klartext und `--format json` konsistent halten.
   Kopierbare Beispiele samt benötigter Eingaben, auch bei fehlendem Projekt.
   `cli/help_*.py`, `cli/request_schema.py` und `cli/result_schemas.py`
   gemeinsam pflegen. Bestehende Aufrufe und geschlossene v1-Schemata erhalten.
3. Englische README mit verlinktem Inhaltsverzeichnis, Installation und
   Upgrade, Schnellstart, Tutorial, KI-Ablauf, allen Befehlsfamilien,
   Options- und Eingabefeldreferenz, großen Ausgaben, Diagnose und Migration
   vollständig halten. Generische Beispiele für Menschen und Agenten nutzen.
   Kein zweites Bedienhandbuch unter `docs/`. Plan bei Übernahme im
   Entwicklungswegweiser verlinken.
4. Über alle Vertriebsformen dieselben öffentlichen Verträge anbieten.
   Menschenansicht und Referenz redaktionell prüfen. Automatisierte Tests
   prüfen Funktionen, maschinenlesbare Verträge und Seiteneffekte gemäß
   TD-001. Keine Layout-, Hilfetext- oder README-Snapshots als Produkttests.

<a id="release"></a>

## Ausführung und Releasegrenze

**Ergänzung für 1.1.0 vom 19. Dezember 2026 · exklusive Projektnutzung.**
Der Einzelprozessvertrag aus 1.2 wird in einem zusätzlichen OFF-PLAN-Commit
durchgesetzt. Den bisherigen Writer-Mutex für die gesamte Laufzeit je
physischer Projektkopie verwenden. Alle Projektzugriffe einschließlich
Lesen, Dry-run, mehreren Roots und Fortsetzungen mit Livezugriff einbeziehen.
Writer-Berechtigungen und Abbruchsperren separat prüfen.

Zur Abnahme gehören konkurrierende Prozesse und unabhängige Aufrufe im
selben Prozess, die letzte Ausgabe, Abbruch, fehlende Systeminformationen,
schreibgeschützte Projekte, interne Worker, andere Kopien und die Ausnahmen
für Status und projektfreie Befehle. `test_invocation_lock.py` und
`test_query_read_integration.py` zusammen mit den betroffenen CLI-, Bootstrap-,
Work-, Merge-, Force- und Writer-Regressionen auf GitHub prüfen. Bei der
abschließenden Inventur gegenüber 07.C auch den fünften Alias `--version`,
den Konfliktfall und `summary.project_use` in Referenz und Hilfe abgleichen.

- **Entwicklung** auf dem jeweils bestätigten GitHub-Stand von `dev`.
  Vor jedem Schritt die Differenz zur Planbasis abgleichen. Bestehende
  Funktionalität mit Beleg übernehmen und Änderungen auf verbleibende
  Lücken begrenzen. Die Referenzmessungen bleiben separat offen.
- **Je Position** Ausgangsbefund, Delta, begründete Pflichtauswahl,
  beobachtetes Ergebnis, Commit und GitHub-Lauf oder offenen Rest festhalten.
  Die genannten Testdateien sind Einstiegspunkte. Neue und geänderte Testdateien
  vollständig und betroffene Regressionen je Zustand auswählen. Kleine native
  Projekte und unveränderliche Vorlagen nutzen. Die großen Vergleichsdaten
  bleiben außerhalb von Produkt und regulären Fixtures.
- **Je Commit** gelten die [Phasenregeln](../Plan_Arbeitsregeln.md) und
  [Testregeln](../Testing.md). Mehrere Folgestände getrennt vorbereiten.
  Die fällige gefilterte N=3-Gruppe und die vollständige Pflichtauswahl
  laufen auf GitHub je Commit einmal als Vereinigungsmenge. Nach einem
  Fehler zuerst den offenen Schritt per Folgecommit korrigieren und die
  abhängigen Entwürfe aktualisieren. Erst nach grünem Lauf weitergehen.
  Die Vergleichsläufe erfolgen später auf separaten Kopien
  und freien Rechnern. Die abschließenden Belege müssen zum endgültigen
  Kandidaten passen.
- **Ziel 1.1.0** · Versionsmetadaten und Beispiele in 07.R umstellen. Dabei
  Versionsangaben in der README, in der CLI und in den Paketnamen sowie
  das Upgrade von 1.0.0 auf 1.1.0 prüfen.
  Frühere Release- und CI-Änderungen vor der Übergabe an den Releasezweig
  abgleichen und erhalten. Releasekandidat, manuelle Vollregression auf
  CPython 3.10–3.14 und Paketabnahme auf dieselben Quellbytes beziehen.
  Wheel, PYZ, Offline- und Chatbot-Paket, Sprachpakete, Lizenzen und Quellen,
  Ubuntu-Pakete und signierten Upgradepfad berücksichtigen. Keine Übernahme
  früherer Testergebnisse für einen neuen Build. Manuelle Vollregression, Tag `v1.1.0`,
  Veröffentlichung und Branchwechsel sind eigene Betreiberentscheidungen.

<a id="vergleich"></a>

### Abschlussprotokoll für denselben Vergleichsfall

| Kriterium | Ausgangsstand bzw. Referenz | Kandidat 1.1.0 | Freigabekriterium |
|---|---|---|---|
| Git-Diff je Artefaktart | getrennt nach Ursache | offen | Migration separat, keine vermeidbaren Neuschreibungen |
| Unveränderter Reimport | identischer Eingabestand | offen | null geänderte verwaltete Dateien |
| Reviews | alle Zuordnungen einzeln | offen | vollständige Bilanz, keine unbegründete Übernahme |
| Vollprüfung | Neuberechnung je Stand | offen | identischer Fachbericht und Exitcode |
| Laufzeit und RAM | Messplan 04 | offen | Median, Streuung, Speicher und Zeitgewinn belegt |
| Cache | kalt, warm und nach Änderung | offen | Größe, Treffer, Neuberechnung und Rückfälle erklärt |
| Kontext | Einzelabfragen | offen | gleiche Fakten, Aufrufe, Dauer und Bytes berichtet |
| Fortschritt | Anzeige aus | offen | gleiches Ergebnis und begrenzte Schreibrate |
| Profile | identischer Nachweisbestand | offen | jede Entscheidung belegt, offene Pflichten erhalten |
| Freigabe mit langer Historie | vollständige kleine Referenzen und große Negativkontrolle | offen | [08](#sr110-08) einschließlich Speichergrenze, Berichten und Exitcodes bestanden |
| Bedienung | kompletter registrierter Katalog | offen | alle Pfade, Argumente und Optionen in beiden Referenzen |
