# PLAN-VIEWS-845 — bestehende Leser an native Pläne binden

29. November 2026; delegiert gemäß SPECROAD-DECISION-1 und Vertrag 4.
Quelle: erfolgreiches Result
`62c23d72ec56fc00bfb6cc06ca61fe6dcd14e4fdd526d661fec0e146571bed47`.
936/999 Positionen bestätigt; 21.p ist vollständig offen.

X.5–X.10 und SR-REQ-0772/0777 verlangen gemeinsame lesende Funktionen,
Fortschritt und Originalbindungen. Der bestätigte Code hat bereits den nativen
Parser, Plan-/Relationsgraph und Fortschrittsprovider. Allgemeiner Quelldiff
und mehrere Dokumentleser berücksichtigen jedoch nur JSON-Artefakte. Ein
Viewselektor für den vorhandenen berechneten Fortschritt sowie die getrennte
Originalbytebindung fehlen im bisherigen geschlossenen Ergebnisvertrag.

Geprüfte Alternativen: gespeicherte JSON-Schattenpläne widersprechen X.2;
ein aus ausgewählten Zeilen neu gerechneter Fortschritt verändert X.6;
stilles Weglassen oder bloße Checkboxanzeige erfüllt 21.p nicht. Gewählt ist
die kleinste additive Integration der vorhandenen nativen Provider mit einer
getrennten Quellenbindung. Die neue Version betrifft Dokumentation und
additive Ausgabe-/Workdaten, nicht Modellidentitäten oder historische Quellen.
Kein weiterer Sprachdienst, kein eigener Graph und keine zweite Regelengine.

Normativ ist X.10.2. 21.p.W implementiert den vollständigen Query-/Trace-/Why-/
Diff-/Dokument-/View-/Diagrammausschnitt, 21.p.R prüft große, partielle und
konfigurierte Auswahlen, Quellenwechsel und gespeicherte gegenüber berechneten
Werten; 21.p.C bereinigt ausschließlich gemeinsame Leser. Alle drei erhalten
ein eigenes Apply-Gate. Positive Oracles vergleichen unabhängige ID-/Kanten-
und Fortschrittsmengen, negative Originalbyte-/Inventar-/Pfadfehler und die
unveränderten Projektdateien. Keine Rendering-/Markdown-Snapshottests.

Die Entscheidung bleibt innerhalb des bestätigten Scopes und wahrt alle
Grenzen aus 2.4.1: keine Scopeausweitung, kein Datenverlust, keine zusätzlichen
externen Fakten, Sicherheits- und menschliche Reviewpflichten unverändert.
Bestehende Nicht-Plan-Ausgaben und v1-Work bleiben erhalten. Rücknahme kann die
additiven Leser entfernen, ohne Originalquellen umzuschreiben; gespeicherte
v2-Arbeit darf dabei nicht als v1 umgedeutet werden. Umsetzung und Apply-Abnahme
sind offen. 21.q und finale Ressourcen-, Sprachkorpus- und Produktabnahmen
bleiben eigenständig offen; diese Entscheidung erteilt keine Releasefreigabe.
