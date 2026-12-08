# Bundle 903 · Abschlussprüfung in 20.n.R

## Bestätigter Ausgangsstand

Apply hat `20.n.W` als `939449def8673f29288bcf787dbdd5fd57a2df41` übernommen. Für diesen Stand bestanden 17.519 der 30.291 gesammelten Tests. Von den 790 primären Fällen waren 219 technisch vollständig ausgeführt, 537 teilweise ausgeführt, 20 ohne Testausführung und 14 als persönliche Prüfung vorgesehen. Die automatisierten Integrationsfälle waren vollständig abgedeckt. Bei den Szenarien fehlte ein Teil der geforderten Ausführung.

| Original | SHA-256 |
| --- | --- |
| Result von Bundle 902 | `17103b36e476f7cf1a32e8753b6144e3870837f95ffebbf54918e158d4ae3426` |
| Abnahmebericht von 20.n.W | `dd24006fbd14172fc9abe50949080ac9adf077ae83b7ec27f06875f1aa9011dc` |
| Testbeobachtungen von 20.n.W | `9196a190a7bd4311a6af2b7fee2bd7ded2c2623d18ae55e579b5342950a718d1` |

## Abnahme auf dem R-Stand

Der Testplan für R umfasst jede Datei der aktuellen Collection. Apply führt die Vereinigungsmenge mit seiner regulären Rotationsgruppe einmal aus. Der native Bericht führt je Verifikation die fehlenden technischen Beobachtungen, offenen Implementierungsangaben, persönlichen Fälle und TD-001-Ausnahmen auf. Als Planposition nennt er den Zielstand vor dem Commit. Das Apply-Result belegt, ob der Commit tatsächlich entstand.

Der Prüfer für den Kandidaten von SpecRoad 0.2.0 hat das Archiv mit SHA-256 `9ba8909c1f1857d222f345843fff19888efef845a4e1f1e427ee0ea5050d6885` erneut vollständig gelesen. Sein Originalbeleg und das im Archiv enthaltene Manifest binden den Core, die Zipapp, die Laufzeit und alle fünf Sprachpakete. Für eine §14-Messzelle vergleicht der Abschlussbericht die Bindungen aus der nativen Prüfung der Originalmessung mit dem angegebenen Build, Prüfverfahren, Fixture, Interpreter und Auslieferungsformat.

## Offene Nachweise

Die persönliche Bedienabnahme deckt SR-TC-0181, SR-TC-0186 und SR-TC-0187 am geprüften Core ab. Diese Zuordnung stammt aus dem Commit `a0f1cb90e47b4c1cef31181bce965a1fb6155087` und dem dort gebundenen Originalbericht. Für folgende Fälle fehlt noch ein persönlicher Nachweis. [Bedienabnahme](bundle-900-bedienabnahme.md)

| Testfälle | Gegenstand der Prüfung |
| --- | --- |
| SR-TC-0021 | Menschenlesbare JSON-Normalform |
| SR-TC-0102 bis SR-TC-0106 | Markdown-Renderlauf, Dokumentkopf, Sortierung, Anker und Umfang der Spezifikationsansicht |
| SR-TC-0472 | Darstellung von Hinweiskästen und Seitenumbrüchen in den Ausgabeformaten |
| SR-TC-0600 | Betriebsdokumentation zu Arbeitszielen, Fortsetzung, Blockern und Prozessabbruch |
| SR-TC-0654, SR-TC-0655 und SR-TC-0672 | Verbindlichkeit, unveränderter Wortlaut, Sprache und Schreibrichtung |

Die §14-Matrix umfasst 60 Kombinationen. Der übernommene Beleg für das kleine Referenzprojekt unter CPython 3.14 im Modulbetrieb dokumentiert ein ungültiges Messfenster. Für die anderen 59 Kombinationen enthält der Ausgangsstand keinen Beleg. Die getrennte T.10-Messung am selben Core bestand. Die abschließende Benutzungsfreigabe setzt die vollständigen Nachweise und eine ausdrückliche Entscheidung des zuständigen Nutzers voraus. [Erste Abschlussbilanz](bundle-902-abschlussnachweis.md)
