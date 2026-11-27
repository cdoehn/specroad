# Bundle 831 — Import-Work und gebundene Impact-Ergebnisse korrigieren

## Bestätigte Quelle und vollständiger Rest

Das native Result
`833ec4a8645e58da16ec46658063082b851e223b68d73fe0af8e49c438620210`
bestätigt ausschließlich den Klärungscommit **PLAN-IMPACT-830** in
`6efd8acfafb13894898189b2d0ef6d2a230ee665`: **7.871 Tests bestanden**.
Danach scheiterte **21.j.W** mit **68 Fehlern bei 26.622 bestandenen Tests**.
Der uncommittete W-Zustand ist vollständig erhalten. Der bestätigte
Produktfortschritt bleibt **918/999**; keine weitere Produktposition gilt
durch den bereits eingespielten Zielzähler als abgeschlossen.

Die vollständige offene Folge bleibt **21.j.W/R/C und 21.k.W/R/C**, alle
mit ihrer ursprünglichen Rolle `implementation`, ihrem gesamten Umfang und
ihrem eigenen Apply-Gate. Die Korrektur bindet den exakten offenen Präfix
des vorherigen öffentlichen Commitplans
`4b84ea9fe659a5b3f8ab43b1af818e45674557f90b22c74689ba8d880595904a`.
Die erfolgreiche Klärung wird nicht wiederholt. Es gibt keine neue
Detailentscheidung oder Planaufteilung; Spezifikation und deren aktive
Hashbindungen bleiben unverändert.

## Diagnose und Korrektur

- **64 Import-/Fortsetzungsfehler:** Das geschlossene gespeicherte
  Importplanformat kannte die beiden zusätzlichen Impact-Felder noch nicht.
  Beide werden nun ausdrücklich aufgenommen und mit beiden Ansichten der
  gespeicherten Zielbewertung verglichen. Erwartungsmodus, Bindungshashes,
  Vollständigkeitszustand und fehlende Schreibbefugnis bleiben überprüft.
  Abgeschlossene Kandidaten und Zielgates werden beim Lesen nicht erneut
  ausgeführt. Gespeicherte Konsistenz ist weiterhin keine Authentizität oder
  Live-Freigabe; die tatsächliche Anwendung prüft ihre aktuellen Eingänge.
- **Ein Ausführungsfehler:** Die tatsächliche äußere Impact-Beobachtung
  erhält ihren eigenen Metadatenwert. Die bereits gebundene erwartete
  Zielbewertung bleibt byteinhaltlich gleich der Vorschau, einschließlich
  ihres erwarteten Impact-Modus.
- **Drei veraltete Testverträge:** Die beiden Reihenfolgefälle vergleichen
  weiterhin alle fachlichen Auswirkungen und Metadaten. Zusätzlich prüfen
  sie die unabhängigen Hashes der vollständigen Eingänge; umgeordnete
  Relationsarrays ändern diese Bindung. Das Schema-Oracle prüft die
  ausdrücklich ergänzten optionalen Impact-Felder sowie die weiterhin
  gültige historische Ergebnisform. Alte Pflichtfelder bleiben verpflichtend.

Alle bisherigen Testidentitäten und Parametervarianten bleiben erhalten.
Zehn weitere rehashte Checkpoint-Manipulationen prüfen abweichende äußere,
Ziel- und innere Beobachtungen, Eingangsbindung, tatsächlichen statt erwarteten
Modus, vorgetäuschte Autorität, Vollständigkeit, Vergleichsbasis, falsche
Form und fehlende Felder. C behält sämtliche W/R-Testbytes unverändert.
Alle sechs Zustände enthalten die Korrektur; die ursprünglichen fachlichen
W/R/C-Differenzen aus [Bundle 830](bundle-830-plan-impact-context.md) bleiben.

## Ausstehende Abnahme

Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Reine
Collection, Syntax- und native Bundleprüfung ersetzen keine Verhaltensabnahme.
Die vollständigen ursprünglichen Pflichtauswahlen, alle Fehlerdateien,
geänderten Tests und relevanten Helferverbraucher bleiben in jedem jeweiligen
Gate verpflichtend. N=3, Laufzeitfilter und persistente Historie bleiben
unverändert; Pflichtfälle werden nicht weggefiltert. Die bereits vergebenen
Testnummern des Fehlerstands bleiben als Präfix erhalten, weitere IDs werden
in der tatsächlichen Stage-Reihenfolge angehängt.

Zielstände **919 bis 924** gelten erst nach dem jeweiligen erfolgreichen
Gate und Commit. Nach 21.k.C folgt **21.l.W**. Finale Ressourcenmessungen
nach RESOURCE-FINAL-809, Gesamtintegration 21.w/x und menschliche Abnahmen
bleiben offen. Keine neue Ressourcenmessung, Dienstaktion, Budgetänderung
oder Produktbenutzungsfreigabe gehört zu dieser Korrektur.
