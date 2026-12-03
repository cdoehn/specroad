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

## Verwendung ohne Arbeitskopie

Das Quellpaket enthält den eigenständigen Installer unter `tools/install_specroad.py`. Das Wheel liefert denselben Installer und diese Anleitung unter `share/specroad` im verwalteten Präfix. Man kann den Installer aus einer geprüften Auslieferung in ein eigenes Verzeichnis kopieren und von dort für alle drei Aktionen aufrufen. Das optionale Sprachpaket folgt der Wahl bei der ersten Installation.
