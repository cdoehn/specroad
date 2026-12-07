# SpecRoad

SpecRoad ist eine lokale, Git-native Workbench für Spezifikationen,
Anforderungen und deren Nachweise. Die Implementierung läuft nach dem
[Implementierungsplan](docs/implementation/SpecRoad_Implementierungsplan.md);
die [Produktspezifikation](docs/specification/SpecRoad_Spezifikation.md)
beschreibt das verbindliche Sollverhalten.

Die [Projektregeln für Entwicklung und Nachweise](DEVELOPMENT.md) beschreiben
den Arbeitsablauf und die Pflege des aufgeteilten Plans. Der Planeinstieg führt
zu den einzelnen Meilensteinen, gemeinsamen Regeln und erhaltenen Nachweisen.

## Lizenz und Weitergabe

SpecRoad-eigener Quellcode, Dokumentation, Tests, Beispiele und Buildwerkzeuge stehen unter der [MIT-Lizenz](LICENSE). Für die 225 Texte des Sprachkorpus liegt die [eigene MIT-Freigabe](reviews/licenses/language-corpus-MIT.txt) vor.

Bei Fremdmaterial gelten die in der [Komponentenübersicht](THIRD_PARTY.md) aufgeführten Originalbedingungen. Bei GitHub Releases steht für alle fünf Sprachpakete ein gemeinsamer Anhang [specroad-gnu-runtime-sources-v1.zip](https://github.com/cdoehn/specroad/releases/latest/download/specroad-gnu-runtime-sources-v1.zip) bereit, sobald ein entsprechendes Release veröffentlicht ist. Bei älteren Releases und Vorabversionen gehört zum Paket der gleichnamige Anhang **seines** Releases. Die [Quellzuordnung](tools/distribution_assets/gnu-runtime/SOURCES.md) nennt die exakten Originaldateien.

## Befehlshilfe

Die [Offline-Hilfe](docs/help/SpecRoad-Hilfe.html) zeigt alle öffentlichen Befehle und Unterbefehle in Pretty, No-Color und JSON. Die HTML-Datei lässt sich auch auf dem Smartphone öffnen. Im Terminal führt `specroad --help` zu denselben Befehlen.

## Offene menschliche Reviews

Für den T.10-Sprachkorpus zeigt die [Reviewübersicht](reviews/README.md) die
persönlichen Einzelprüfungen, die als KI-Prüfung gekennzeichneten Belege und
die gesonderte MIT-Freigabe des Projektinhabers. Persönliche Beiträge können
weiterhin mit dem [Offline-Formular](reviews/index.html) erstellt werden.
Herkunft, Verfahren und Belegformate stehen im [Leitfaden](reviews/GUIDE.md).

Der Projektinhaber hat den geprüften Bedienstand freigegeben. Den zugehörigen Build und seine Rückmeldung dokumentiert der [persönliche Bediennachweis](docs/implementation/history/bundle-900-bedienabnahme.md). Die noch ausstehenden technischen Abschlussnachweise stehen in [20.n](docs/implementation/milestones/M20.md#step-20-n).

## Lokale Entwicklungsumgebung

Voraussetzungen auf dem Laptop: Git, ein vorhandenes Python ab 3.10 und
[uv](https://docs.astral.sh/uv/getting-started/installation/). Git und uv
sind externe Werkzeuge und keine Python-Pakete in der Dev-Abhängigkeitsgruppe.
Der Aufbau benötigt Netzwerkzugriff, soweit Downloads nicht bereits im Cache
liegen. Im Repository reicht anschließend:

```bash
python3 tools/setup_dev.py
```

Der Befehl installiert die in `.python-versions` aufgeführten Interpreter
3.10, 3.11, 3.12, 3.13 und 3.14 über uv. Die Datei beginnt mit 3.14,
damit uv auch ohne ausdrückliche Versionsangabe 3.14 auswählt. Die zusätzlichen Versionen liegen im
uv-Benutzerverzeichnis, nicht gemeinsam in `.venv`. Anschließend erzeugt er
eine `.venv` mit Python **3.14** oder verwendet eine bereits passende Umgebung.
Er installiert SpecRoad editierbar und die Gruppe `dev` aus `pyproject.toml`
(pytest und pytest-xdist), mit `--link-mode copy`. Wiederholte Aufrufe sind
möglich; eine unpassende oder defekte vorhandene `.venv` wird mit einer
Fehlermeldung erhalten und muss bewusst separat geklärt werden.

uv wird über `PATH` gesucht; auf dem Laptop wird außerdem `~/.local/bin/uv`
gefunden. Der Aufbau verändert weder Shell-Startdateien noch den systemweiten
`python3`-Standard. Er setzt kein `--default`, startet keine Tests und legt
keine lokale Testmatrix an. Für normale lokale Entwicklung und Tests bleibt
die Projektumgebung auf Python 3.14. Die vollständige Versionsmatrix wird
über den manuellen GitHub-CI-Workflow geprüft.

Dev-Chats können bei Bedarf einzelne andere Interpreter direkt verwenden,
ohne die Projektumgebung umzubauen. Falls `uv` nicht auf `PATH` liegt,
verwende dafür `~/.local/bin/uv`:

```bash
uv python list --only-installed
uv python find --managed-python --no-project 3.11
```

Der zweite Befehl gibt den ausführbaren Interpreterpfad aus. Beispielsweise
lässt sich ein bewusst gewähltes Skript ohne Projekt-Synchronisierung so
ausführen:

```bash
python311="$(uv python find --managed-python --no-project 3.11)"
"$python311" mein_skript.py
```

Die zusätzlichen Interpreter erhalten dadurch keine eigene Kopie der
Dev-Pakete; diese liegen in der regulären `.venv` für Python 3.14. Dev führt keine Tests aus, sondern liefert eine Pflichtauswahl je Commit.
Apply prüft diese zusätzlich zur gefilterten N=3-Gruppe; die Messhistorie
läuft dabei weiter. Siehe [Testing.md](docs/development/Testing.md). Der Umgebungsaufbau startet keine Tests und ändert weder Apply-Rotation
noch CI, Control oder den PatchHarbor-Watcher.


Die aktuelle [Planerweiterung](docs/implementation/milestones/M21.md) ergänzt
Implementierungs-/Commitpläne, gemeinsame Text-/JSON-Ergebnisse und explizites
Force nach [Spezifikation Anhang X](docs/specification/SpecRoad_Spezifikation.md).
Sie ist zunächst ein offener Implementierungsumfang. Der [Restplan](docs/implementation/SpecRoad_Implementierungsplan.md)
zieht technische Arbeiten vor; menschliche Fach-/Sprach-/Bedienabnahmen und die
ausdrückliche Benutzungsfreigabe bleiben zuletzt. Ein Planungsbundle erklärt
keines dieser neuen Produktfeatures für bereits umgesetzt oder abgenommen.
