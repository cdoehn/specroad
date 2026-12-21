# SpecRoad 1.2.0 · Implementierungsplan

Eine Releaseprüfung soll zeigen, welche Entscheidungen noch fehlen, wer
sie treffen darf und was ein Prüflauf bereits belegt. Ein neuer Lauf muss
seine eigenen Belege liefern. Die fachliche Aussage einer unveränderten
Beziehung soll dabei überprüfbar bleiben.

```yaml
plan: SR120
art: OFF-PLAN
zielrelease: "1.2.0"
basis_commit: c0218bc08cdce96f3c71fafd84084322c5f8b0ac
basis_baum: 2fc0087d42b3fde8ad65f3266e1effe141219f24
status: planpositionen_bestaetigt
bestaetigte_positionen: 9
geplante_positionen: 9
naechste_position: null
```

## Reihenfolge

| Priorität | Lieferumfang | Voraussetzung |
|---|---|---|
| 1 | [01 · Freigabe erklären](#sr120-01) | Die acht bestehenden Gates, die Scope-Auflösung und die Reviewhistorie |
| 2 | [02 · Laufbelege prüfen](#sr120-02) | Die Entscheidungen aus 01 müssen sich bis zur Quelle zurückverfolgen lassen |
| 3 | [03 · Beziehungen gemeinsam prüfen](#sr120-03) | Die Ansicht trennt maschinelle Nachweise von menschlichen Aufgaben |

Jede Position folgt den [Planregeln](../Plan_Arbeitsregeln.md) und erhält
eine eigene [Entwicklungsprüfung](../Testing.md). Die Betreffzeilen stehen
bei den Positionen. Erst der erfolgreiche Lauf für den exakten Commit
bestätigt die Position. Bei Fehlern den offenen Umfang mit der Korrektur
erneut prüfen. Fehlt bei C ein sinnvoller Umbau, den Plan nachvollziehbar
anpassen. Der [Vergleich und die Releaseabnahme](#abnahme) folgen separat.

## Ausgangslage am 21. Dezember 2026

1.1.1 liest über `--evaluation` und `--evaluation-inputs` eine Auswahl
und Originaldateien mit Rollen. Die Laufkandidaten stammen weiterhin aus
den Evidence-Records des Modells. Die gespeicherte Auswahl hat Vorrang.
Ein externer Descriptor allein bleibt vorläufig. Der reguläre
`evidence import` speichert über einen Change Plan. Eine Vorschau dieses
Imports schafft keine verifizierte Laufbeobachtung. Diese Grenzen gelten
bereits in 1.1.0.

Die [Produktspezifikation](../../specification/SpecRoad_Spezifikation.md)
regelt Verifikation und Freigabe in §10.5, den Umfang in §10.8 und die
Relationsreviews in Anhang J. Die vorhandene Policyversion `1.2.0` nach
§10.5.6.1 bezeichnet bereits die ergänzenden Reviewprofile. Die neue
Programmversion ändert diese Bedeutung nicht. Bestehende Projekte bleiben
im strikten Verfahren. Neue Vertragsversionen, Optionen und Übergänge
werden jeweils mit der ersten nutzbaren Funktion spezifiziert.

<a id="sr120-01"></a>

## 01 · Freigabe erklären

[Entscheidung zur Freigabeansicht](decisions/2026-12-21-SR120-01-obligations.md) nach §10.5.6.2.

- [x] **SR120-01.W** · `feat(readiness): explain release obligations and scope paths`

  Eine ausdrücklich angeforderte Leseansicht von `release readiness`
  liefert eine Kurzfassung und dieselben fachlichen Daten als JSON und API.
  Sie verwendet die bestehenden Gateentscheidungen, die tatsächlichen
  Umfangsgrenzen und die Reviewhistorie derselben Auswertung. Pro Pflicht
  sieht man ID, Gegenstand, Status, Grund, erforderliche Rolle, vorliegende
  Entscheidung mit Urheber und nächste Aktion. Bei Beziehungen kommen
  Relations-ID, Quelle, Typ, Ziel und der Weg vom Release über den
  einschließenden Startpunkt hinzu. Bei technischen Pflichten zählt der
  eindeutige Prüfschlüssel auch dann, wenn noch kein Lauf existiert.

  Artefaktfreigabe, fachliches Review, Risikoentscheidung und technischer
  Beleg bleiben getrennt. Sonstige Sperren einschließlich Issues,
  Implementierung, Planabdeckung und Profilpflichten bleiben sichtbar.
  Risiken zeigen Auswirkung, Gegenmaßnahmen, Prüfungen und Restrisiko
  samt fehlenden Angaben. Ein fehlendes Paket erlaubt eine vorläufige
  Arbeitsliste. Sie erteilt keine Freigabe. Ohne neue Option bleiben
  Bericht, Diagnosen, Exitcode und Nebeneffekte unverändert.

  [Abnahme von 01.W in Lauf 49](../archive/history/2026-12-21-SR120-01.W.md)

- [x] **SR120-01.R** · `fix(readiness): trace indirect blockers and distinguish review outcomes`

  Mehrfachzugehörigkeit, schwache Kanten zu älteren Releases, Zyklen,
  externe Pflichten, unaufgelöste Ziele und Konfigurationsgrenzen abdecken.
  Bei mehreren Wegen einen reproduzierbaren belegten Weg zeigen. Bei
  ungeklärtem Umfang die Lücke nennen. Alle Befunde je ID erhalten, jede
  ID pro Gruppe einmal zählen. Die Summen sind aus den Zeilen ableitbar.
  Fehlend, überholt, ungültig und ausdrücklich abgelehnt mit Originalgrund
  unterscheiden. Ein Review außerhalb des Umfangs bleibt erkennbar.
  Fehlende Eingaben, Konflikt, Profilvorschau und abgelaufene Belege
  gegen die aktive Entscheidung und deren Rückgabecode prüfen.
  Aus den Befundpositionen alle ursprünglichen Gatebefunde wiederfinden,
  auch bei zwei Belegen mit demselben Grund. Beim Scheitern der
  Umfangsauflösung die Diagnose ohne Teilpfad ausgeben. Bei identischer
  Eingabe den kanonischen Bericht nach Entfernen von `explanation`
  bytegleich mit der gewöhnlichen Auswertung vergleichen.

  [Abnahme von 01.R in Lauf 50](../archive/history/2026-12-21-SR120-01.R.md)

- [x] **SR120-01.C** · `refactor(readiness): share obligation indexing across report views`

  Gemeinsame Projektion und Wegsuche von Ausgabeformat und Gateentscheidung
  trennen. Nachschlagen über IDs, Vorgänger je erreichtem Knoten und
  gemeinsame Belegverweise erhalten. Keine Kopie des vollständigen
  Gateberichts je Zeile. Die fachlichen Tests aus W und R weiterführen.

  [Abnahme von 01.C in Lauf 51](../archive/history/2026-12-21-SR120-01.C.md)

<a id="sr120-02"></a>

## 02 · Laufbelege prüfen

[Entscheidung für den externen Laufbelegsatz](decisions/2026-12-21-SR120-02-external-runs.md) nach §10.5.6.3.

- [x] **SR120-02.W** · `feat(verification): verify external run bindings under an explicit release policy`

  Über einen autorisierten, versionierten und an den Freigabestand gebundenen
  Profilwechsel einen separaten Laufbelegsatz zulassen. Einen vollständigen
  Lauf vom vertrauenswürdigen Erzeuger bis zur CLI- und API-Entscheidung
  prüfen. Vorhandene Produktbindung, unabhängige Pflichtmenge, Laufwahl,
  Aktualität, Fehlerpriorität und Aggregation wiederverwenden. Vor einer
  positiven technischen Zuordnung Projekt, Release, Auswahl und Lauf-ID,
  Produktzustand und Originalbytes, Konfiguration, Testvertrag, Kriterium,
  zugehörige Anforderungen, Belegintegrität, Ergebnis, Berechtigung und
  Aktualität prüfen. Erzeuger und Befugnis unabhängig von Selbstauskünften
  im Eingabedokument verifizieren. Unbelegte Fälle blockieren.

  Je Zuordnung Prüfweg, Belegidentität, Bindungen und Ergebnis ausweisen.
  Technische Belege schreiben keine Fachartefakte, Review-Records oder
  Reifegrade. Bestehende gespeicherte Relationen, auch `produces`, behalten
  ihre Pflichten. `generated_internal` verleiht keine Berechtigung. Das
  reguläre Verfahren und die Anforderungen an Baselines bleiben erhalten.

  Für `--external-runs DATEI` das vollständige Original der aktiven
  Befugnis, den Eingabehash und jeden Prüfschlüssel mit der API vergleichen.
  Eine fehlende Hostbestätigung, ein anderer Erzeuger und eine einzelne
  abweichende Dateibytefolge sperren. Im vollständigen Positivfall ohne
  gespeicherte Laufobjekte müssen alle acht Gates bestehen. Im Fall mit
  offenen Fachentscheidungen bestehen nur die belegten technischen Prüfungen.
  Eine unveränderte strikte Wiederholung liefert dieselben Berichtsbytes.
  Das gespeicherte Modell und der Baselinekontext bleiben unverändert.

  [Abnahme von 02.W in Lauf 52](../archive/history/2026-12-21-SR120-02.W.md)

- [x] **SR120-02.R** · `fix(verification): bind repeats and reject conflicting run evidence`

  Zwei unabhängig erzeugte Läufe mit stabilen Fach-IDs und je eigenen
  Originalen prüfen. Beim zweiten Lauf darf kein Beleg des ersten die
  neue Pflicht erfüllen. Negative Beobachtungen, Ersetzungen, Auslassungen,
  doppelte oder fremde IDs, Zeitgrenzen, Widerruf, manipulierte Daten und
  widersprüchliche Auswahlen abdecken. Ein späterer Erfolg darf Fehler
  nicht verdecken. Eine einzelne geänderte Bindung entwertet die davon
  abhängigen Ergebnisse. Das Regelwerk und beide Endkontexte müssen für
  die Übernahme eines Fachreviews nachweislich gleich sein. Unklarheit
  verlangt erneute Prüfung. Keine Ausnahmen für ganze Relations- oder
  Artefakttypen. Wechsel und Rückkehr zum strikten Verfahren erproben.

  Die [Entscheidung zu Wiederholungen](decisions/2026-12-21-SR120-02-repeats.md)
  anhand eines fehlgeschlagenen Vorgängers, eines positiven und eines
  negativen Ersatzlaufs sowie einer nachträglich veränderten Altmenge
  nachvollziehen. Nur wirksam abgelöste externe Beobachtungen unter
  `superseded` ausweisen. Die Vergleichswerte je Relation bei einem
  reinen Laufwechsel, bei geänderter Aussage, bei beiden Endkontexten,
  bei abweichenden Regeln und bei fehlender Bindung prüfen.

  [Abnahme von 02.R in Lauf 53](../archive/history/2026-12-21-SR120-02.R.md)

- [x] **SR120-02.C** · `refactor(verification): isolate run admission from check aggregation`

  Vertrauensprüfung und Zuordnung am Eingang bündeln. Die fachlichen
  Prüfungen für gespeicherte und extern belegte Läufe gemeinsam halten.
  Keine wiederholte Einlesung pro Zuordnung. Inventar, Hashbindungen,
  Fehlermeldungen und Entscheidungen durch die bisherigen Fälle sichern.
  Im gemischten Fall jeden Kontext für Anforderung, Vertrag und Test
  mit der Einzelprüfung der jeweiligen Originalbytes vergleichen.

  [Abnahme von 02.C in Lauf 54](../archive/history/2026-12-21-SR120-02.C.md)

<a id="sr120-03"></a>

## 03 · Beziehungen gemeinsam prüfen

[Entscheidung zur Auswahl und Bestätigung](decisions/2026-12-21-SR120-03-review-sets.md)
nach §11.13.1.

- [x] **SR120-03.W** · `feat(review): confirm an explicitly inspected set of relations`

  Eine zusammengehörige Gruppe mit ihren Aussagen, Quellen, Typen,
  Zielen, aktuellen und historischen Entscheidungen vorab anzeigen.
  Die genaue Auswahl einzelner IDs mit ihren Inhalts- und Kontexthashes,
  Regelwerk und Projektstand an einen nachvollziehbaren Prüfbeleg binden.
  Erst nach ausdrücklicher Auswahl und authentifizierter menschlicher
  Bestätigung über den bestehenden Change Plan atomar schreiben. Unter
  der Projektsperre Bindungen vor Veröffentlichung erneut prüfen.
  Für jede Beziehung einen eigenen Record mit ID, Entscheidung, Akteur,
  Zeitpunkt und Grund erhalten. Die Einzelprüfung nach §11.13 bleibt
  verfügbar. Eine Gruppe erteilt keine pauschale Zustimmung.

  Die Anzeige aus `relation status --review-set` über CLI, strukturierte
  Anfrage und API vergleichen. Zwei bestätigte Beziehungen im selben
  Vorgang bis zu ihren gespeicherten Einzelbelegen und zum Receipt verfolgen.
  Ohne unabhängige Bestätigung oder mit einem abweichenden Akteur, Beleg
  oder Request muss die Autorisierung scheitern.

  [Abnahme von 03.W in Lauf 55](../archive/history/2026-12-21-SR120-03.W.md)

- [x] **SR120-03.R** · `fix(review): guard selection changes, rejections and atomic retries`

  Teilmengen und mehrere Beziehungen derselben Quelle prüfen. Leere,
  doppelte, unbekannte, nicht angezeigte und inzwischen veränderte
  Auswahlen zurückweisen. Ein später hinzugekommenes Ziel darf keine
  Bestätigung aus einer alten Ansicht erhalten. Ablehnungen bleiben wirksam.
  KI-Befunde mit Herkunft getrennt zeigen. Weder KI noch Laufdaten dürfen
  die menschliche Entscheidung ersetzen. Ein konkurrierender Aufruf, ein
  Abbruch oder eine ungültige Zeile darf keinen Teilbestand veröffentlichen.
  Wiederholung mit gültigem Receipt erzeugt keine zweite Entscheidung.
  Offene Risiken, fehlende Nachweise und weiterhin verlangte Einzelreviews
  bleiben nach der Sammelbestätigung sichtbar und sperrend. Annahme und
  Erledigung eines Risikos erfordern den eigenen authentifizierten Weg.

  Die [Entscheidung zu KI-Befunden](decisions/2026-12-21-SR120-03-observations.md)
  an einer abgelehnten Beziehung mit positivem KI-Befund, einer fremden
  Beobachtung und einer technischen Messung prüfen. Nach Entzug der
  Autorisierung und nach einem unterbrochenen ersten Dateiwechsel muss
  die wirksame Freigabe ausbleiben. Bei einem neuen Codeziel die gesamte
  offene Auswahl verwerfen und das bereits gespeicherte Review der
  unabhängigen Beziehung erhalten. Im kleinen Referenzfall beide Läufe
  getrennt prüfen und einen ausgelassenen Nachweis sichtbar machen.

  [Abnahme von 03.R in Lauf 56](../archive/history/2026-12-21-SR120-03.R.md)

- [x] **SR120-03.C** · `refactor(review): reuse individual decision and receipt handling`

  Einzelne und gemeinsam vorbereitete Reviews teilen die Aufbereitung
  der Einzelbelege. Umfangsbindung und transaktionale Veröffentlichung
  bleiben getrennt. Bestehende Regeln für Ablehnung und Historie, IDs,
  Receipts, Wiederanlauf und Fehlerausgabe unverändert prüfen.

  Jeden Einzelbeleg der Gruppe mit der Einzelprüfung am ursprünglichen
  Modell bei gleicher ID, gleichem Akteur und Zeitpunkt vergleichen.
  Die kanonischen Bytes der Operation ohne Gruppenkennzeichen müssen
  denen der Einzeloperation entsprechen. Die gespeicherte Datei muss
  den Einzelbeleg bytegenau enthalten. Bei Wiederholung auch die
  Rücknahmen, Diagnosen und den Zielhash einer Ablehnung erhalten. Ein
  ausgelassener Kommentar zum selben Request muss einen Konflikt auslösen.

  [Abnahme von 03.C in Lauf 57](../archive/history/2026-12-21-SR120-03.C.md)

<a id="abnahme"></a>

## Gemeinsame Abnahme

**Kleine Referenz.** Zwei Anforderungen, ein Abnahmetest, zwei Codeverweise,
ein Risiko und zwei unabhängige Läufe genügen als fachlicher Kern. Nur die
jeweils nötigen nativen Pflichtdaten ergänzen. Unveränderliche Eingaben
einmal aufbauen, mutierende Fälle isolieren. CLI und API jeweils mit
gleichem Modell, Zeitpunkt, Berechtigungen und denselben Originalbytes
vergleichen. Im strikten Modus müssen Befunde, Bindungen, Reihenfolge,
Entscheidung und Exitcodes gegenüber der Ausgangsbasis erhalten bleiben.
Vorschauen und Leseprüfungen dürfen keine Projektdatei verändern.

| Einzeln variierte Eingabe | Erforderliche Beobachtung |
|---|---|
| Neuer gültiger Lauf bei unveränderter Fachaussage | Eigene Lauf-ID und eigene geprüfte Bytes, keine zusätzliche menschliche Prüfung reiner Laufdaten |
| Testaussage oder Zuordnung | Die frühere Bestätigung deckt die geänderte Aussage nicht |
| Produktstand oder Konfiguration | Kein Erfolg mit dem Beleg für den früheren Stand |
| Nachweisbytes oder zugelassener Erzeuger | Keine technische Bestätigung bei Manipulation oder fehlender Befugnis |
| Codeziel oder Reviewkontext | Betroffene Reviews erneut prüfen, unabhängige Entscheidungen erhalten |
| Profil oder Regelwerk | Geänderte Bindung und neue Pflichten ausdrücklich ausweisen |
| Ablehnung, offenes Risiko oder ausgelassene Pflichtprüfung | Jeweils eigene sichtbare Sperre trotz sonst bestandener Prüfungen |
| Zweiter Projektaufruf während der Sammelbestätigung | Sperrkonflikt, keine zweite oder teilweise Veröffentlichung |

**Dokumentation und Verträge.** Im jeweiligen Schritt normative Regeln,
geschlossene Eingabe- und Ergebnisschemata, aktive Katalogbindungen,
englische README, CLI-Hilfe und maschinenlesbare Befehlsbeschreibung
gemeinsam fortschreiben. Optionen, Grenzen, Rechte, Rückkehr zum strikten
Verfahren und Auswirkungen auf bestehende Projekte erklären. Die
[Regeln zur Projektsperre](../README.md) gelten bis zum Ende der Ausgabe.
Verhalten und maschinenlesbare Ergebnisse gemäß TD-001 prüfen.

**Vergleich am größeren Modell.** Mit getrennten Kopien desselben gebundenen
Stands die bisherige und die neue Auswertung vergleichen. Eindeutige
Beziehungs-IDs, ausstehende menschliche Entscheidungen, maschinell belegte
Zuordnungen und verbleibende Sperren mit Gründen getrennt zählen. Keine
Hochrechnung aus Gruppensummen. Laufzeit und Spitzenwert des residenten
Speichers unter gleichen Bedingungen erfassen. Abweichungen bis zur
Bindung erklären. Kein Original ändern oder reale Freigabe erteilen.

[Ergebnisse des Größenvergleichs am 21. Dezember 2026](../archive/history/2026-12-21-SR120-Vergleich.md)

**Veröffentlichung.** Nach bestätigten Positionen, Vergleich und geprüftem
Versionsstand folgen die vollständigen Prüfungen auf `dev` und auf `main`
für denselben Commit. Erst danach Tag, Release-Dateien mit Quellen,
Lizenzhinweisen und Prüfsummen sowie das signierte Ubuntu-Archiv und die
öffentliche Bereitstellung prüfen.
