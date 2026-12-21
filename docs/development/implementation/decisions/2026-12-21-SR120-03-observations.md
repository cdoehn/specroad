# SR120-03.R · Zuordnung von KI-Befunden

Entscheidung SR120-03-AI vom 21. Dezember 2026, delegiert gemäß
SPECROAD-DECISION-1. Der [Plan für 03.R](../Release_1.2.0.md#sr120-03)
verlangt eine erkennbare Herkunft von KI-Befunden. Die gemeinsame Anzeige
in [§11.13.1](../../../specification/SpecRoad_Spezifikation.md#relation-review-set)
brauchte dafür eine genaue Zuordnungsregel. Maßgeblich sind SR-REQ-0142,
SR-REQ-0177, SR-REQ-0278 und SR-REQ-0281.

Die Feldverträge von Evidence und die Zuordnung in
`verification/_run_candidates.py` erlauben eine Suche nach expliziten
Subject-IDs. Ein Treffer nur über die Quelle könnte dieselbe Beobachtung
allen ihren Beziehungen zuschreiben. Eine Einschränkung auf aktuelle Läufe
würde eine zusätzliche Auswahl und Produktdaten verlangen und frühere
Befunde ausblenden. Die Anzeige nennt deshalb nur direkte Endpunkte und
Beobachtungen mit beiden IDs. Sie weist Herkunft und Zusammenhang aus.
Die Laufbewertung bleibt beim eigenen Prüfbefehl.

Die Bindung betrifft nur die angeforderte Sammelansicht. Ältere offene
Ansichten sind neu zu erstellen. Bestehende Records, Einzelprüfungen,
strikte Freigaben und abgeschlossene Receipts ändern sich nicht. Eine
spätere Änderung dieser Anzeige kann wieder eine Sichtung verlangen.
Es entsteht keine neue Autorität, keine Projektausnahme und kein
Bedarf an externen Annahmen. Die Prüfungen für Teiltreffer, Ablehnung,
Authentifizierung und die unabhängigen Freigabepflichten sind mit 03.R
abzunehmen. Der Erfolg dieses Schritts steht noch aus.
