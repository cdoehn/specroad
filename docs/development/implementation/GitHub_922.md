# GitHub-Folgearbeiten nach 0.2.0

Dieser Auftrag folgt auf den [abgeschlossenen Implementierungsplan](../archive/implementation/SpecRoad_Implementierungsplan.md). Er betrifft die Dokumentprüfung aus Abschnitt 10.14, die GitHub-Distribution und den bestehenden Transportvertrag im [Produktvertrag](../../specification/SpecRoad_Spezifikation.md). Die erste Stufe bindet die gemeinsam beauftragten Änderungen im Produktvertrag und im Testkatalog. Die zweite Stufe führt Distribution und Rücktransport ein und erhält ein eigenes Apply-Gate.

| Apply-Position | Umfang und Abnahme |
| --- | --- |
| GH-922-REFERENCES | Pro vollständigem Dokumentprüflauf genau einen unveränderlichen Lesestand bedarfsgerecht aufbauen. Die Reihenfolge der lokalen und globalen Prüfungen und die Bindungen der Einzelauflösung bleiben erhalten. CLI-Berichte, Ausgabekanäle und Exitcodes mit der unabhängigen Testreferenz für gültige und fehlerhafte Eingaben vergleichen. Mehrere strikte Läufe mit beiden ausführbaren Builds auf demselben eingefrorenen Projekt messen. |
| GH-922-CHATBOT | Das Release liefert exakt die gebauten PYZ-Dateien mit Lizenzhinweisen, Starthilfe und einem lesenden Git-Diff-Werkzeug für den lokalen Betreiber. Das bestehende Release-Gate bindet das ZIP an die Prüfsummen und prüft beide Programme isoliert. Ein vollständiger Bearbeitungsweg trägt neue, geänderte und entfernte Projektdateien zum unveränderten Checkout zurück. Für parallele Bearbeitung den separaten Drei-Wege-Ablauf mit Konfliktentscheidung, Vorschau und Sicherung prüfen. |

Für den Vergleich aus [Issue 3](https://github.com/cdoehn/specroad/issues/3) enthalten die Tests einen unabhängigen alten Algorithmus. Der reproduzierbare Leistungsversuch erzeugt einmalig ein synthetisches Projekt auf dem Messplatz. Die Variante mit 640 Anforderungen, 177 Verweisblöcken, einem Dokument und einem Abschnitt umfasst 819 Artefakte. Jede Variante erhält denselben Pfad. Der Treiber wechselt die Ausführungsreihenfolge, prüft die Quelldateien vor und nach jedem Lauf und vergleicht stdout, stderr und Exitcode byteweise. Die kleinen Verhaltensfixtures im Apply-Gate bleiben davon unabhängig.

```bash
PYTHONPATH=src:tests python3 -B -m support.reference_project /external/frozen --requirements 640 --references 177
python3 -IB tools/dev/benchmark_document_references.py /external/frozen /build/before/specroad.pyz /build/after/specroad.pyz --trials 3
```

Die Messung der strikten CLI-Prüfung am 10. Dezember 2026 unter Linux x86-64 mit CPython 3.14.4 ergab folgende Wandzeiten in Sekunden. Alt- und Neubuild lasen für jede Größe genau dieselben Dateien.

| Artefakte | Verweise | Bisherige Läufe | Median | Neue Läufe | Median | Bericht |
| ---: | ---: | --- | ---: | --- | ---: | ---: |
| 230 | 48 | 26,968 / 26,827 / 26,830 | 26,830 | 7,584 / 7,559 / 7,576 | 7,576 | 161.937 Bytes |
| 819 | 177 | 285,019 / 285,904 / 285,100 | 285,100 | 27,069 / 26,742 / 27,138 | 27,069 | 564.816 Bytes |

Alle sechs Läufe je Größe ergaben Exitcode 0, bytegleiches stdout und leeres stderr. Auf acht zusätzlichen kleinen Eingaben wurden beide ausführbaren Builds jeweils mit und ohne `--strict` verglichen. Alle 16 Vergleiche stimmten bei stdout, stderr und Exitcode überein. Fehlendes Ziel, doppelte Beziehungs-ID, Hierarchiezyklus, ungültiger Absatz und kombinierte Fehler ergaben jeweils Exitcode 3.

[Release-ZIP und Chatbot-Einstieg](https://github.com/cdoehn/specroad/issues/1) · [Bearbeitungsweg und Rücktransport](https://github.com/cdoehn/specroad/issues/2)
