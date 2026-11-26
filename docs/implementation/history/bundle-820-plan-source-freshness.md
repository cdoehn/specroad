# Bundle 820 — Originalbytes der Markdown-Pläne aktuell prüfen

Maßgebliche Quelle ist das native Fehler-Result
`661436b0dfdcfd589076cc07806cb8e402f926aab4b87400994c3889d0abb74b`.
Bundle 819 endete im Gate von **21.f.W** mit **26.387** bestandenen Tests
und genau **zwei** Fehlern. Kein Skip/XFail, Timeout oder Abbruch; kein
Commit entstand. Die folgenden fünf Stages wurden nicht installiert.
Bestätigt bleiben **906/999** Positionen und der saubere Abschluss von 818;
die erhaltenen uncommitteten W-Dateien sind Bestandteil der neuen Bindung.

## Ursache und begrenzte Korrektur

`test_shared_inventory_has_exact_stored_edges_and_one_carrier_binding`
scheiterte beim erneuten Lesen des Markdownträgers in der
Relationssnapshotprüfung mit `not_normative_input`. Der vorhandene
`ProjectSource.read_normative` ist für aktuelle JSON-Ressourcen und ausdrücklich
referenzierte Nutzdaten bestimmt. Der Plangraph hatte seine Mitgliedschaft
bereits auf Markdown erweitert, verwendete zum erneuten Hashvergleich jedoch
noch diesen bisherigen Leser. Auch der öffentliche Show-Test erreichte dadurch
keinen erfolgreichen Graphzugriff.

Sowohl die Snapshotprüfung als auch die abschließende gemeinsame Quellprüfung
für Show/Trace/Why wählen für `PathClass.PLAN` jetzt den bereits vorhandenen
`read_plan_bytes`-Pfad. Alle anderen Ressourcen bleiben beim bisherigen Leser.
Der native Planleser prüft Konfiguration, Pfadklasse und Projektgrenze und
liest die echten aktuellen Markdownbytes. Die vollständige Mitgliedschaft,
Root-/Konfigurationsbindung, SHA-256-Vergleiche und bisherigen Fehlerklassen
bleiben erhalten. Keine Änderung des allgemeinen JSON-Lesevertrags, kein
Schatten-JSON, Cache-Fallback oder Auslassen einer Aktualitätsprüfung.

Die identische Korrektur steht in allen sechs abhängigen Zielständen.
Alle Testdateien, Assertions, Varianten und stabilen Nummern bleiben gegenüber
den angekündigten Stages bytegleich. Die beiden fehlgeschlagenen Regressionen,
alle bisherigen Pflichtmengen und betroffenen Aufrufer werden erneut als
ungefilterte Pflichtauswahl gebunden. Die vorhandenen R-Fälle prüfen zusätzlich
geänderte Markdownquellen trotz altem Index, stabile Moves, Originalreviews
und vollständige Tracepfade. Es ist keine neue Spezifikationsklärung nötig;
Spezifikation 0.2.109 und aktive Katalogbindungen bleiben unverändert.

## Vollständiger offener Rest

Reihenfolge, Rollen implementation, Nachrichten und fachliche Umfänge bleiben
**21.f.W → 21.f.R → 21.f.C → 21.g.W → 21.g.R → 21.g.C**.
`correction_of` bindet genau diesen vollständigen Rest des ursprünglichen
Commitplans. Keine erfolgreiche Stage wird wiederholt, kein neuer Schritt
angehängt und keine Gruppe verkürzt. Beide C-Stände behalten ihre jeweiligen
R-Tests bytegleich; die bereits geplanten Bereinigungen bleiben erhalten.

Jeder Zustand hat weiterhin sein eigenes gefiltertes N=3-plus-Pflichtauswahl-
Gate vor seinem Commit. Ohne Commit bleibt W in Gruppe 1; danach folgt nur
bei Erfolg die Rotation 2, 0, 1, 2, 0. Die Zielzähler 907 bis 912 gelten erst
nach den einzelnen erfolgreichen Gates und Commits. Danach folgt 21.h.W.
Die finale Ressourcenabnahme und menschliche Abnahmen bleiben offen.
Dev führt ausschließlich statische Prüfung, reine Collection und native
Paketvalidierung aus; eine erneute erfolgreiche Apply-Abnahme steht aus.
