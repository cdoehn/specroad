# Technische Releasekandidaten

`tools/build_release.py` erzeugt ausdrücklich einen offline nutzbaren Kandidaten
für SpecRoad 0.2.0. Es installiert nichts und startet keine Tests, Dienste oder
Automatik. Die Eingänge sind vertrauenswürdige versionierte Corequellen, eine
vollständige lokale Wheelablage nach `language_packaging/inventory.py` und die
gebundene PatchHarbor-2.0.1-Distribution mit Originalmanifest und Lizenz.
Fehlende oder ersetzte Eingänge ergeben keinen Kandidaten.

```sh
python3 -I -B tools/build_release.py --wheelhouse /absolute/wheels \
  --patchharbor-directory /absolute/runtime --output /absolute/new-candidate.zip
```

Das ZIP enthält `core/module/`, `core/specroad.pyz`, getrennte Sprachpakete für
CPython 3.10–3.14 unter `language/` und originale PatchHarbor-Dateien unter
`runtime/`. `candidate.json` bindet vollständige Datei-, Ressourcen-, ABI- und
Runtimeinventare. Die äußere ZIP und die Core-PYZ haben feste Memberreihenfolge,
Zeitstempel und reguläre Modi; eingebettete Wheels bleiben unveränderte Originale.
Die bestehende Core-Identität `specroad-dev-payload-v1` wird beibehalten, nicht
als Releaseevidenz umgedeutet. Der ausgegebene Gesamthash muss separat erhalten
werden. Vorhandene Ziele werden nicht überschrieben.

Der Core benötigt nur einen passenden CPython-Interpreter. Die Zusatzpakete
enthalten Modell, originale Wheels, Lizenzen und ihren eigenen Hashvertrag.
`language_packaging.verify.probe_package` prüft eine ausdrücklich ausgewählte
installierte Runtime; `probe_matrix` verlangt alle fünf tatsächlichen Runtime-
und Paketpaare. Eine andere ABI ist keine passende Ersatzruntime.
Kandidaten starten mit leeren getesteten/verifizierten Versionslisten und ohne
Releasefreigabe. Technische Testergebnisse ersetzen weder menschliche Reviews
noch die finalen buildgebundenen Ressourcen- und Plattformnachweise nach 20.n.
Der separate sprachkundig zu prüfende Korpus gehört nicht zum Kandidatenfreeze.

Die unabhängige passive Inhaltsprüfung führt keine Kandidatenmodule aus:

```sh
python3 -I -B tools/verify_release.py /absolute/candidate.zip --expected-sha256 FULL_SHA256
```

Sie prüft die exakten Payloads und eingebetteten Originalpakete. Integrität ist
kein Nachweis der Herkunft eines selbst ausgedachten Erwartungshashes und keine
Produktfreigabe. Das Build-Rezept führt dieselbe Inhaltsprüfung vor Publikation
seines neuen Kandidaten aus. Temporäre Prüfdateien gehören nur dieser Prüfung.

### GNU-Quellarchiv auf GitHub

Die GitHub-Aktion **Release source archive** erzeugt aus den beiden fest gebundenen CentOS-Originalen den Anhang `specroad-gnu-runtime-sources-v1.zip`. Ein vorhandenes identisches Asset wird bestätigt. Bei abweichenden Bytes bricht die Aktion ab. Der ZIP-Bau und die reguläre Installation benötigen keinen Download der GNU-Quellen. Beim Push eines Versionstags (z. B. `v0.2.0`) ergänzt die Aktion den vorhandenen Release-Entwurf oder legt einen Entwurf für den bereits vorhandenen Tag an. Erst nach dem sichtbaren Quellanhang veröffentlicht der Maintainer den Entwurf auf GitHub. Das funktioniert auch mit unveränderlichen Releases. Beim Veröffentlichen prüft die Aktion den vorhandenen Anhang und ergänzt ihn bei veränderlichen Releases gegebenenfalls. Über „Actions → Release source archive → Run workflow“ lässt sich ein bestehender getaggter Entwurf erneut vorbereiten. Die Aktion erteilt keine fachliche Releasefreigabe. [Quelldateien und Herkunft](../../tools/distribution_assets/gnu-runtime/SOURCES.md).

Ein unveränderlicher Core-Snapshot versorgt Modul, PYZ und alle fünf Add-ons;
das Einzelpaket-Rezept verwendet dieselbe Komposition. Die Bytes und Gates
bleiben erhalten, wiederholte Core-Verzeichnis-Builds entfallen.

Das installierbare SpecRoad-Wheel für uv und pipx wird aus denselben Corequellen als eigenes Releaseartefakt neben dem Kandidaten-ZIP gebaut. Die Versionsangabe und die Core-Build-ID müssen übereinstimmen. Quelle, Bau und Abnahme der vier Installationswege sind im [Installationsleitfaden](Install_SpecRoad.md) beschrieben.
