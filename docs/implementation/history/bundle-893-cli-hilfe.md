# Bundle 893 – Design 15 für die gesamte CLI-Hilfe

Am 5. Dezember 2026 beauftragte der Projektinhaber die Übernahme des ausgewählten Hilfedesigns. `OFFPLAN-CLI-HELP-DESIGN15` baut auf dem erfolgreichen Result von Bundle 892 mit SHA-256 `7ba29767ea3de30e3dd21bf147edc6df66eefef70ef726877dd6c358bded7f36` auf. Für 20.l.W sind darin 8.979 bestandene Testausführungen belegt.

Design 15 gilt vom Einstieg bis zum ausführbaren Unterbefehl. Befehlslisten verwenden ein Buchstabenregister mit Zweigen. Farbige und farblose Terminals teilen die Gliederung, Einrückung und Umbrüche. Shell-Beispiele bleiben als einzelne Befehlszeilen kopierbar. Die Menschenansicht gibt zusätzliche Ergebnisdetails lesbar aus. `--format json` liefert die vollständige maschinenlesbare Antwort einschließlich `summary`.

Die [Offline-HTML](../../help/SpecRoad-Hilfe.html) enthält die Hauptseite, 29 Gruppen und 99 Befehle. Mit drei zusätzlichen Aliaszugängen sind 132 Pfade über die Navigation erreichbar. Der Generator `python3 tools/refresh_help_html.py` liest den ausführbaren Befehlskatalog, die JSON-Hilfe und dieselben Darstellungszeilen wie das Terminal. Er aktualisiert die eigenständig nutzbare HTML-Datei.

Der OFF-PLAN-Commit erhält ein eigenes Apply-Gate mit der fälligen N=3-Gruppe und den zugeordneten Pflichttests. Der belegte Planstand beträgt 994 von 999 Positionen. Für 20.l.R steht die praktische Durchsicht am lauffähigen Build aus.

## Korrekturbundle 894

Das Apply-Result von Bundle 893 mit SHA-256 `a22c737ce0f4ef0a34f8165b082d5d60e9e813811e59a9127cddbf39a4df70d1` belegt 8.421 bestandene und acht fehlgeschlagene Tests. Apply brach vor dem OFF-PLAN-Commit ab. Sechs Fälle zur Befehlsbeschreibung und zwei zur erzwungenen Ausführung erwarteten die JSON-Serialisierung der Summary auch in der Menschenansicht.

Die korrigierten Prüfungen vergleichen die vollständige JSON-Antwort mit dem Ergebnisobjekt. Für Pretty prüfen sie die Daten am Eingang der jeweiligen Ausgabe. Die Standard-Summary eines regulären Erfolgs entfällt dort. Bei erzwungener Ausführung bleiben der negative Validierungsstatus, die vollständigen Übersteuerungsdaten und die Diagnosen auch im Quiet-Modus zugänglich. Bundle 894 führt denselben offenen Commit mit eigenem Gate fort.

## Korrekturbundle 895

Im Apply-Lauf von Bundle 894 bestanden alle 8.400 ausgewählten Tests, darunter die acht zuvor fehlgeschlagenen Fälle. Erst beim Erstellen des Commits beanstandete Git eine zusätzliche Leerzeile nach `</html>`. Apply hat daher keinen Commit erstellt. Das Result trägt den SHA-256 `6c6ec068d7ba14e8634d9d3790624c73f2bb49b4bb6e0212bb52eb5149387845`.

Bundle 895 entfernt diese Leerzeile. Die HTML-Datei lässt sich mit dem Hilfegenerator bytegleich wiederherstellen. Der vollständige Commit-Kandidat wurde mit `git diff --cached --check` geprüft. Der offene OFF-PLAN-Commit erhält erneut sein reguläres Apply-Gate. Die praktische Durchsicht für 20.l.R steht weiterhin aus.
