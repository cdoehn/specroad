# Installationsabnahme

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

Für das Beispiel-Image kopiert der Betreiber die freigegebene Linux-uv-Binärdatei in einen eigenen Buildkontext neben `tools/distribution_assets/install-test.Containerfile`. Der Buildbefehl in diesem Verzeichnis lautet `podman build -t specroad-install-test -f install-test.Containerfile .`. Danach laufen die Abnahmen mit `--network none`. Der Benutzer des Containers muss in die eingehängten Berichte schreiben können.
