# Pläne bearbeiten und prüfen

Diese Anleitung beschreibt die vorhandene technische Bedienung. Eine
vollständige Produkt- und menschliche Endabnahme bleibt offen. Der tatsächlich
benutzte Build und seine Selbstbeschreibung sind für einen Review mitzusichern.
`specroad` bezeichnet im Folgenden den Aufruf der Modul- oder PYZ-Distribution.

## Einstieg und Identität

```sh
specroad version --format json
specroad capabilities --format json
specroad command describe plan.create --format json
specroad schema list --format json
```

Ein Plan ist eine native UTF-8-Markdowndatei unter
`spec/implementation-plans/`. Überschriften bzw. eingerückte Listeneinträge,
Checkboxen und `specroad-plan-v1`/`specroad-entry-v1`-Metadaten bilden eine
gemeinsame Quelle. JSON-Projektionen sind Leseergebnisse, keine zweite
bearbeitbare Plandatei. Stabile `SR-IPLAN-*`-/`SR-PENTRY-*`-IDs bleiben bei
Umnummerierung, Umbenennung und Verschieben erhalten. Ein sichtbares Häkchen
ist eine gespeicherte Aussage; es wird nicht aus Git-Commits abgeleitet.

## Plan als HTML öffnen

Mit der stabilen Plan-ID lässt sich ein vollständiger Plan als einzelne
HTML-Datei speichern. Ein Dateiname ohne Verzeichnis legt die Datei im
konfigurierten Generierungsverzeichnis ab (standardmäßig `generated/`).

```sh
specroad render --plan "$PLAN_ID" --output plan.html
```

Die HTML-Datei lässt sich direkt im Browser öffnen und offline weitergeben.
Der Dateiname wählt das Format. Mit `--output-format` kann man es explizit
angeben.

| Dateiendung | Inhalt |
|---|---|
| `.html` | Eigenständige Browseransicht des vollständigen Plans |
| `.md`, `.markdown` | Bytegenaue Kopie der nativen Markdownquelle |
| `.json` | Strukturierte Projektionen in Quellreihenfolge mit Originalhash |
| `.csv` | Eine Zeile pro Planobjekt, mit Parent-ID, Checkbox und vollständigen Originalfeldern in `record_json` |
| `.pdf` | Druckfertige Datei über lokal installiertes LibreOffice Writer |
| `.docx` | Bearbeitbare Office-Kopie über denselben optionalen Adapter |

```sh
specroad render --plan "$PLAN_ID" --output plan.pdf
specroad render --plan "$PLAN_ID" --output plan.md
```

Der Office-Adapter nutzt unter Linux `/usr/bin/libreoffice` mit privatem Profil.
Ist Writer nicht installiert, kann man die HTML-Datei im Browser öffnen und
über **Drucken → Als PDF speichern** ausgeben.
Für einen Export in ein bestehendes Verzeichnis außerhalb des Projekts
`--output-root "$EXPORTVERZEICHNIS"` ergänzen. Ein vorhandenes Ziel wird
abgewiesen. Mit `--format json` liefert die CLI den maschinenlesbaren
Dateibeleg. Ohne `--output` stehen die HTML-Bytes im Ergebnisfeld
`result.rendered.utf8`. Die Markdown-Datei bleibt die bearbeitbare Quelle.

Für ein vorhandenes 0.2-Projekt zuerst den expliziten nativen Migrationsweg
zur Planfähigkeit prüfen; `schema_version` nicht als Ersatz für die Migration
von Hand umschreiben. Neue Pläne nicht durch einen kopierten alten ID-Block
erzeugen. Die Authoringbefehle vergeben neue Identitäten selbst.

## Erstellen, ändern, verschieben und entfernen

Die Eingabedatei für `plan.create` enthält beispielsweise Titel, Anzeige-ID,
Sprache und einen ausdrücklich gewählten Scope:

```json
{"title":"Implementierung","display_id":"P1","language":"de","scope":{"scope_version":"scope-v1","scope_kind":"explicit","selector":{"artifact_ids":[],"resource_ids":[]},"configuration_id":null,"closure_profile":"core-closure-v1","boundary_policy":"closed"}}
```

```sh
specroad plan create --input plan-fields.json --project projekt --actor-type human --actor-id REVIEWER --dry-run --format json
specroad plan entry add PLAN_ID --input entry-fields.json --project projekt --actor-type human --actor-id REVIEWER --dry-run --format json
specroad plan update PLAN_ID --input changed-fields.json --project projekt --actor-type human --actor-id REVIEWER --dry-run --format json
specroad plan entry update ENTRY_ID --input changed-fields.json --project projekt --actor-type human --actor-id REVIEWER --dry-run --format json
```

Ein einfacher Eintrag verwendet `title`, `display_id`, `language`,
`entry_kind: "commit"` und `work_kind: "implementation"`. Jeweils nur die
beabsichtigten Änderungsfelder liefern. `plan.entry.move` bezeichnet das
Ziel mit `--parent`, `--target-plan` und nullbasierter `--position`.
`plan.entry.remove` beziehungsweise `plan.remove` und nötigenfalls `--subtree`
bezeichnen explizit den zu entfernenden Umfang. Die aktuelle vollständige
Optionsliste liefert `command describe` mit dem jeweiligen Command-ID.

Dry-run verändert das Projekt nicht. Vor einem tatsächlichen Write den
vollständigen Zielplan und Impact prüfen, einen stabilen Requestbezeichner
verwenden und die tatsächliche native Hostautorisierung bereitstellen.
`--actor-type human` und `--actor-id` sind Auditangaben, keine erteilte
Berechtigung. Ein nicht autorisierter Aufruf bleibt verweigert; keine
Erfolgsbehauptung aus einer Vorschau ableiten. Für einen vorgeschlagenen
Änderungsstand gibt es `--as-proposal` und `--proposal-input`; danach bleiben
Inhaltsreview und echte Autorisierung Pflicht. Ein Name im JSON ersetzt sie
nicht. Bei verlorenem Ergebnis denselben gebundenen Request prüfen, keine
neue Identität als vermeintlichen Retry anlegen.

## Fortschritt und Voraussetzungen

```sh
specroad plan progress PLAN_ID --project projekt --format json
specroad plan entry check ENTRY_ID --project projekt --actor-type human --actor-id REVIEWER --dry-run --format json
specroad plan entry uncheck ENTRY_ID --project projekt --actor-type human --actor-id REVIEWER --dry-run --format json
```

Gespeicherte Elternhäkchen und aus erforderlichen Blättern abgeleiteter
Fortschritt bleiben unterscheidbar. Optionale Teilbäume werden separat
gezählt; leere Stages bedeuten keine fertige Arbeit. Voraussetzungen binden
ausdrückliche Plan-/Eintrags-IDs. Zwischenliegende Nummern sind keine
impliziten Voraussetzungen. Fehlende Ziele und Zyklen konkret korrigieren;
auch unter Force sind sie keine gültigen Voraussetzungen.

## Coverage, Kontext und Impact

```sh
specroad plan coverage PLAN_ID --project projekt --format json
specroad plan impact PLAN_ID --project projekt --format json
specroad plan context --input context-request.json --project projekt --format json
```

Coverage benötigt ausdrücklich ausgewählte Requirements. Mehrere Teilbeiträge
werden nicht automatisch als vollständige Umsetzung addiert; vollständige
und alternative Wege sowie Aktualität bleiben getrennt. Bei leerem Nenner
ist die Quote `null`. Ein Kontextauftrag bezeichnet Requirements mit
`{"format_version":"plan-context-request-v1","requirement_ids":["REQ_ID"]}`.
Originale Träger und vollständige Closure bleiben erhalten, auch wenn die
Anzeige paginiert ist.

Nach einer Requirementänderung Impact einschließlich bereits abgehakter
Einträge und indirekter Tasks prüfen. Alte Kontextbindungen werden nicht
stillschweigend erneuert, Checkboxen nicht automatisch zurückgesetzt.
`plan.rebind` braucht explizite `binding_ids` und einen begründeten `reason`
in seiner Eingabedatei; eine neue Bindung ist keine neue fachliche Freigabe.

## Merge und Konflikte

`command describe merge.plan`, `merge.conflicts`, `merge.resolve` und
`merge.apply` liefern die vollständigen Eingangsverträge. Die drei Quellen
Base/Ours/Theirs und ihre Herkunft explizit binden. Zuerst den nativen
Dreiwegeplan herstellen, alle Konflikte anzeigen, dann jeden gewählten
Konflikt mit `--conflict` und `--take` oder `--value` auflösen. Das Ergebnis
bindet `--expected-plan-sha256`, Inputs, Actor und Auflösungszeitpunkt.
Vor Apply den vollständig aufgelösten Zielstand erneut prüfen.

Checkboxen werden nicht per logischem OR zusammengeführt. Wiederöffnen,
Delete/Edit, konkurrierende Listenreihenfolgen, Textänderung plus Move und
gleiche neue IDs behalten ihre jeweiligen M01–M12-Regeln. Ein Konfliktbericht
verändert keine Quelle. Ein explizites Force-Ziel bleibt als erzwungene
Wirkung kenntlich und erzeugt keinen bestandenen Reviewnachweis.

## Allgemeines Force und Ausgaben

Für denselben Auftrag zuerst normale Diagnosen lesen. Bei absichtlich
erzwungener Ausführung die von `command describe` angebotenen Forceoptionen,
den konkreten Zielstand und eine nachvollziehbare Begründung verwenden.
Negative Befunde, ungültiger Bestand und Schreibwirkung bleiben sichtbar.
Fehlender Speicherplatz, ein echter I/O-Fehler oder unbekannte Zielbytes
werden durch Force nicht zu einer ausgeführten Operation.

`--format pretty` und `--format json` zeigen dieselben Fachdaten. JSON enthält
das vollständige Envelope, Exitstatus, Diagnosen, Force- und Impactfelder;
Exportbytes und stderr bleiben eigene Kanäle. Für große Ergebnisse die
ausgegebene Ergebnisreferenz mit vollem Hash und Größe lesen, nicht nur den
angezeigten Ausschnitt. Bei Code 8 den echten Work-Fortsetzungsauftrag aus
dem Ergebnis benutzen; ein einzelner Resume-Aufruf muss nicht schon fertig
sein. Stets vollständigen Rest und Fortschritt erhalten, keine blinde
Retryschleife. Betrieb und Abbruchfälle beschreibt [Operating_Guide](Operating_Guide.md).
