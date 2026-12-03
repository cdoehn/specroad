# SpecRoad installieren, aktualisieren und entfernen

Ein Release stellt das Core-Wheel für uv und pipx bereit. Dieselbe Datei versorgt persönliche und systemweite Installationen auf Linux x86-64. Modulverzeichnis und Zipapp stehen weiterhin als portable Ausgaben zur Verfügung. Beim Bau aus der Quelle erzeugt der PEP-517-Build mit setuptools auch die Build-Identität und die Transportartefakte.

```sh
uv build --wheel --out-dir /pfad/zur/freigabe
```

Der folgende Aufruf verwendet das Werkzeug aus der SpecRoad-Auslieferung. Das freigegebene Wheel und bei Bedarf seine passenden Analyzer-Abhängigkeiten liegen im Verzeichnis `/srv/specroad/wheels`. uv oder pipx und ein passendes Python müssen installiert sein. Als Administrator verwendet man ein systemweit zugängliches Python. Die Sitzung eines gewöhnlichen Benutzers muss `~/.local/bin` beziehungsweise `/usr/local/bin` im Suchpfad haben.

| Variante | Installation | Upgrade | Deinstallation |
|---|---|---|---|
| uv persönlich | `python3 tools/install_specroad.py install --manager uv --scope user --wheelhouse /srv/specroad/wheels` | `python3 tools/install_specroad.py upgrade --manager uv --scope user --wheelhouse /srv/specroad/wheels` | `python3 tools/install_specroad.py uninstall --manager uv --scope user` |
| uv systemweit | `sudo python3 tools/install_specroad.py install --manager uv --scope system --wheelhouse /srv/specroad/wheels` | `sudo python3 tools/install_specroad.py upgrade --manager uv --scope system --wheelhouse /srv/specroad/wheels` | `sudo python3 tools/install_specroad.py uninstall --manager uv --scope system` |
| pipx persönlich | `python3 tools/install_specroad.py install --manager pipx --scope user --wheelhouse /srv/specroad/wheels` | `python3 tools/install_specroad.py upgrade --manager pipx --scope user --wheelhouse /srv/specroad/wheels` | `python3 tools/install_specroad.py uninstall --manager pipx --scope user` |
| pipx systemweit | `sudo python3 tools/install_specroad.py install --manager pipx --scope system --wheelhouse /srv/specroad/wheels` | `sudo python3 tools/install_specroad.py upgrade --manager pipx --scope system --wheelhouse /srv/specroad/wheels` | `sudo python3 tools/install_specroad.py uninstall --manager pipx --scope system` |

Für das optionale Sprachpaket ergänzt man bei der Installation `--language`. Die ABI-passenden Wheels aus dem geprüften Offlinepaket nach Anhang T gehören dann mit in das Verzeichnis. Ein Upgrade sucht eine neuere Version des ursprünglich installierten Paketnamens im angegebenen Verzeichnis. Das Verzeichnis und das Installationswerkzeug für administrative Aufrufe müssen aus einer vertrauenswürdigen, administrativ verwalteten Quelle stammen.

Der installierte Einstiegspunkt lautet `specroad version --format=json`. Im installierten Paket enthält `specroad/_installed/` die portable `specroad.pyz`, die originale `patchharbor-2.0.1.pyz`, die Lizenz und die Hashes. Diese Dateien können anhand der Release-Hashes ausdrücklich an den Transport übergeben werden. Für die systemweite uv-Installation liegen die Tool-Umgebungen in `/opt/uv/tools`, bei pipx in `/opt/pipx`. Beide bieten `/usr/local/bin/specroad` an. Pro Befehlsverzeichnis übernimmt ein Manager die Pflege. Persönliche Projekte und Daten liegen außerhalb der Tool-Umgebung.

[uv-Toolverwaltung](https://docs.astral.sh/uv/concepts/tools/) · [pipx-Befehlsreferenz](https://pipx.pypa.io/stable/docs/)

## Installationsabnahme

Das Werkzeug `tools/verify_install_matrix.py` erwartet das vollständige ältere und das zu prüfende jüngere SpecRoad-Wheel sowie zwei verschiedene unprivilegierte Konten. Es läuft als Administrator in einem frischen, netzlosen Linux-Testcontainer. Das Image enthält beide Paketmanager im Systempfad, `/usr/bin/python3` mit venv-Unterstützung und dem Modul `packaging` und zwei Benutzer mit eigenen Home-Verzeichnissen. Werkzeuge und Wheels werden für beide Benutzer lesbar eingehängt. Für die Anwenderdaten erzeugt der Prüfer ein echtes SpecRoad-Projekt. Pro Variante zeichnet er die ausgeführten Versionen, UID, Wheel-Hashes, Build-ID und das Ergebnis der Deinstallation auf.

```sh
podman run --rm --network none \
  -v "$PWD/tools:/opt/specroad-tools:ro" -v "$PWD/wheel-pruefung:/wheels:ro" \
  -v "$PWD/berichte:/reports:rw" specroad-install-test \
  /usr/bin/python3 /opt/specroad-tools/verify_install_matrix.py \
  --previous /wheels/alt/specroad-0.2.0.dev0-py3-none-any.whl \
  --current /wheels/neu/specroad-0.2.0-py3-none-any.whl \
  --users leser1 leser2 --report /reports/core.json
```

Für den zweiten Durchlauf im frischen Container ergänzt man `--language-wheels /wheels/sprache` und einen neuen Berichtspfad. Der Bericht weist fehlende Voraussetzungen oder einen abgebrochenen Durchlauf als offen aus. Die Versionsnamen im Beispiel stehen für tatsächlich gebaute Artefakte.

## Verwendung ohne Arbeitskopie

Das Quellpaket enthält den eigenständigen Installer unter `tools/install_specroad.py`. Das Wheel liefert denselben Installer und diese Anleitung unter `share/specroad` im verwalteten Präfix. Man kann den Installer aus einer geprüften Auslieferung in ein eigenes Verzeichnis kopieren und von dort für alle drei Aktionen aufrufen. Das optionale Sprachpaket folgt der Wahl bei der ersten Installation.

Für das Beispiel-Image kopiert der Betreiber die freigegebene Linux-uv-Binärdatei in einen eigenen Buildkontext neben `tools/distribution_assets/install-test.Containerfile`. Der Buildbefehl in diesem Verzeichnis lautet `podman build -t specroad-install-test -f install-test.Containerfile .`. Danach laufen die Abnahmen mit `--network none`. Der Benutzer des Containers muss in die eingehängten Berichte schreiben können.
