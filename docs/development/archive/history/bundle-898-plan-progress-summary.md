# Bundle 898 · Kurzabfrage für Planfortschritt und Blocker

Grundlage vom 6. Dezember 2026 ist das bestätigte W/R/C-Ergebnis von Bundle 897
mit SHA-256 `c26b03c09bf2c4ab9d97bc49802445cc066ffdd08984bc2845a4d4a5cc619991`.

- W ergänzt die Kurzabfrage für Plan und Eintrag am selben Quellenstand wie die Vollausgabe.
- R gleicht startbereite und blockierte Ziele, mehrfach erreichte Voraussetzungen, ungültige Ziele und die Fortsetzung eines Checkpoints ab.
- C vereinheitlicht die Auswertung und dokumentiert den Aufruf in der Hilfe. Die Gegenprobe an einem externen Implementierungsplan vergleicht Pflichtzähler, Blocker und die tatsächlich ausgegebenen JSON-Bytes.

Jeder Zwischenstand erhält ein eigenes Apply-Gate. Die reguläre Planposition ist 20.l.R.
