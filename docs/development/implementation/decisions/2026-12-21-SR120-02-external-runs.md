# SR120-02 · Externe technische Laufbelege

Entscheidung vom 21. Dezember 2026 nach SPECROAD-DECISION-1 für
SR-REQ-0125, SR-REQ-0132, SR-REQ-0141, SR-REQ-0142 und SR-REQ-0450.
Der Auftrag lässt den Ort der Aktivierung und den Transport offen.

Ein regulärer Import verändert die Fachdateien. Ein temporäres Projekt mit
zusätzlichen `produces`-Kanten erzeugt für jeden Lauf neue Reviewpflichten.
Ein Flag an der Kante könnte der Einreicher selbst setzen. Die vorhandenen
Reviewprofile beschreiben die nötigen Rollen für die Freigabe. Eine Änderung
ihrer Bedeutung könnte Entscheidungen anderer Projekte verändern.

Deshalb gilt [§10.5.6.3](../../../specification/SpecRoad_Spezifikation.md)
für eine explizite Auswahl pro Aufruf. Der vertrauenswürdige Host muss die
Aktivierung unabhängig von der eingereichten Datei am exakten Ziel bestätigen.
Ein vollständiges Original pro Ziel und Erzeuger verhindert die Auswahl nur
erfolgreicher Zeilen aus einem Lauf. Der Host bezieht den Dateihash und den
zulässigen Zeitraum aus seinem geschützten Laufregister und prüft beim
Abruf den aktuellen Widerrufsstand. Ein Projekt kann keinen Prüfdienst
installieren. Ohne belegte Befugnis bleibt die Bewertung gesperrt.

Der Prüfer übernimmt aus der strikten Auswertung die Pflichtmenge, die
Produktprüfung und die Prüfung von Ausnahmen. Er bewertet die gemeinsame
Belegmenge nach den bisherigen Regeln. Der zusätzliche Bericht unterscheidet
eine maschinell bestätigte Zuordnung von der gesamten Freigabe. Vorhandene
Kanten behalten alle Pflichten. Freigabekontext, gespeicherte Work-Eingaben
und Baselines enthalten keinen wiederverwendbaren externen Berechtigungsbeleg.
Das Weglassen der Option führt zum unveränderten strikten Verfahren zurück.

[Plan, Abnahmen und Grenzen](../Release_1.2.0.md#sr120-02)
