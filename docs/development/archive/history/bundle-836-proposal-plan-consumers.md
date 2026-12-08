# Bundle 836 — Planquellen in Proposalprüfungen

28. November 2026. Das native Fehler-Result
`397bb1a659abc93691831d8bab5f1222baca5f6d680440f9ad777283036d4eb8`
bestätigt ausschließlich den Klärungscommit **PLAN-PROPOSALS-835** mit
Commit `3a40ae18f68ff8810c838f1b0c827a7f20424477` und 7.850 bestandenen
Tests. Danach scheiterte **21.l.W** mit **neun Fehlern und 26.591 bestandenen
Tests**. Der tatsächliche Arbeitsstand entspricht vollständig dem angekündigten
W-Ziel. **924/999** Produktpositionen bleiben bestätigt; die W-Checkliste im
erhaltenen Arbeitsstand ist kein erfolgreicher Commitnachweis.

Die drei vollständigen offenen Stages **21.l.W**, **21.l.R**, **21.l.C** behalten
ihre IDs, Rollen `implementation`, Reihenfolge, Commitnachrichten und Abnahmen.
Der bereits übernommene Klärungscommit wird nicht wiederholt. `correction_of`
bindet exakt diesen Rest des ursprünglichen Plans
`96526017daaf4698a93eca146e468397e569bb4eed624a7f3b4c809640d3a8d8`.
Sämtliche Vorherbytes werden gegen das neue Result gebunden.

Die gemeinsame Ursache liegt hinter der korrekten Erfassung der Planquellen:
Core-Lint behandelte mehrere Projektionen derselben Markdowndatei als doppelte
Dateipfade. Die anschließende statische Prüfung zeigte außerdem, dass Lint und
semantischer Vergleich die neuen Planarten noch an die alten JSON-Schemata
übergaben und die Lint-Rekonstruktion abgeleitete Planbeziehungen verlor.

Die Korrektur verwendet die vorhandene native Projektionsvalidierung und das
bestehende Planschema. Nur Projektionen desselben Plans mit derselben nativen
Trägerbindung dürfen einen Pfad teilen. JSON-Duplikate, fremde Eigentümer,
unterschiedliche Trägerhashes, doppelte IDs und ungültige Referenzen bleiben
Fehler. Alle Projektionen und ihre aus den ursprünglichen Feldern neu gebildeten
Beziehungen gehen vollständig in Lint und Vergleich ein. Kein Planbestandteil
wird herausgefiltert und kein fachliches oder menschliches Review fingiert.

Die Reparatur wird in alle drei abhängigen Zustände übernommen. Die vollständigen
ursprünglichen W/R-Oracles bleiben erhalten; neun kleine zusätzliche Fälle prüfen
Trägerkollisionen, fehlende abgeleitete Referenzen, vollständige Lint-Bindungen
und gültige/ungültige Planfelder im semantischen Vergleich. Der vorhandene native
Proposalcheck prüft zusätzlich die konkreten Plan- und Requirement-IDs in Lint
und Diff. Alle neun zuvor fehlgeschlagenen Tests sowie die ursprünglichen
Pflichtauswahlen bleiben ungefiltert im jeweiligen Apply-Gate verpflichtend.

Dev führt ausschließlich statische Prüfungen, reine Collection und native
Paketvalidierung aus; keine Testkörper, Fixtures oder Test-Unterprozesse.
Jede Stage wird erst nach ihrem eigenen N=3-plus-Pflichtauswahl-Gate committed.
Der R-Zustand erhält seine vollständigen Randfälle, C seine reine Strukturänderung
und bytegleiche W/R-Tests. Kein Endzustand wird vorab installiert.

Die Zielzähler **925/926/927** gelten erst nach W/R/C-Gate und Commit. Danach
folgt die unveränderte vollständige Gruppe **21.m** mit **21.m.W**. Keine
Teilimplementierung oder Planaufteilung wird eingeführt. Die Spezifikation
0.2.111, fachliche Entscheidung PLAN-PROPOSALS-835 und aktiven Hashbindungen
bleiben unverändert. Neue Klärung ist für diese technischen Korrekturen nicht
erforderlich. Finale Ressourcenmessungen, Gesamtintegration und menschliche
Abnahmen bleiben offen; keine Messung oder Produktfreigabe wird behauptet.
