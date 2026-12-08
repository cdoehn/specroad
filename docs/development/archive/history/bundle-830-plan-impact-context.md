# Bundle 830 — Planimpact, Neubindung und gebundener Planungskontext

## Bestätigte Grundlage

Result `84970db90c4c676d53db4948330fa89173bc59f69eba79f30eeece16c09d6f95`
bestätigt den sauberen Abschluss von Bundle 829: **9.418 bestandene Tests**,
darunter **1.952 Pflichtfälle**, und Commit
`1aff11f6cb10c3dae1b4e4e09e5aa19602acedd4`. Der technische Katalogfix ist
übernommen; die geprüfte installierte Control-Version entspricht diesem Stand.
Es gibt keinen offenen Commitrest. Bestätigter Produktfortschritt: **918/999**,
Nächster Schritt **21.j.W**. Erfolgreiche Commits werden nicht wiederholt.

## Vollständige Folge

[PLAN-IMPACT-830](../decisions/plan-impact-830.md) klärt die notwendige native
Neubindungsauswahl, endliche vollständige Impactbelege sowie die geschlossene
Auswahl und verlustfreie Ausgabe des gebundenen Planungskontexts. Ein einziger
Klärungspräfix, danach die vollständigen ungeteilten Gruppen **21.j.W/R/C** und
**21.k.W/R/C**, jeweils in Planreihenfolge und mit eigenem Apply-Gate.
Kein vorsorglich verkleinerter Schritt, keine zusätzliche Produktposition.

21.j.W bindet normale Authoring-Vorschauen und Writes, Imports, Migration,
Merge, Proposalcheck/-Apply, Force und lesende Plan-/Requirementbeobachtungen
an den gemeinsamen Graphen. Requirementrevision und Kontexthash, konkrete
Planstellen, Checkboxen, alte Bindungen und Claims bleiben getrennt sichtbar.
`plan rebind` ändert nur ausdrücklich gewählte Bindungen und reguläre
Auditfelder. Der gespeicherte Auftrag wird aus Originalbytes rekompiliert;
seine nativen Requirementzielwerte werden beim Apply erneut verglichen.

21.j.R ergänzt qualifizierte Claims, mehrere alte Bindungsstände, native
Admission unveränderbarer migrierter Originale und beobachtete No-ops. Die
Oracles prüfen entfernte Kanten, deterministische Pfade, manuelle Änderungen
bei gleicher Revision, Replay, Originalaudit, unzulässige interne Eingaben,
mehrere Bindungen, Proposalchecks und Force. Historische Replays ohne
Inhaltsinventur bleiben ausdrücklich unvollständig. 21.j.C trennt Inventur
und Pfadbelege vom Bericht; alle W/R-Tests bleiben bytegleich.

21.k.W liefert `plan context --input selection.json` für Requirements,
Release-/Milestone- und Variantenauswahl sowie ausdrücklich gewählten Kontext.
Alle aktuellen Originalträger werden mit vorhandener nativer Snapshotarbeit
gebunden. Graph, Tasks, Pläne, Code-/Test-/Evidencebezüge und ganze Markdown-
Träger bleiben erhalten. Die Vorschauseite ändert keine fachliche Auswahl;
große Resultate werden vollständig über einen geprüften privaten `result_ref`
geliefert. Derselbe Aufbau lässt sich über ReadCommandWork im laufenden
Prozess fortsetzen. Keine dauerhafte Checkpoint- oder Code-8-Behauptung.

21.k.R ergänzt unabhängige Grenzfalloracles und Schutz der Auslieferung:
Variantengrenzen, physischer Trägerkontext, neue/entfernte oder gleichrevidierte
Quellen, geänderte Auswahl während externer Ausgabe, Scratchpfade, echte
Ausgabefehler, Captureänderung und Abbruch. 21.k.C konsolidiert die geschlossene
Auswahl und Originalprüfungen ohne Verhaltensänderung und bei bytegleichen Tests.

## Ausstehende Apply-Abnahme

Die Produktzähler **919 bis 924** sind Zielstände der jeweiligen eigenen
Commit-Gates, keine bereits bestandene Abnahme. Jede Stage erhält die fällige
gefilterte N=3-Gruppe plus ungefilterte Pflichtauswahl. Neue/geänderte Testdateien,
alle transitive Verbraucher geänderter Testhelfer, gemeinsame Writer,
Plan-/Graph-/Kontext- und historische Schreibregressionen, Snapshot/Read-Work,
private Resultausgabe und CLI-Bootstrap/-Beschreibung sind verpflichtend.
Die Testnummern werden ausschließlich angehängt; die 29.046 bestehenden
Testidentitäten bleiben erhalten.

Dev führt nur statische Prüfung, reine Collection und native Paketvalidierung
aus: keine Testkörper, Fixtures oder Test-Unterprozesse. Neue Ressourcenmessungen
bleiben gemäß RESOURCE-FINAL-809 aufgeschoben; der finale buildgebundene Nachweis
bleibt pending. 21.w/x-Gesamtintegration und menschliche Schlussabnahmen bleiben
offen. Nach erfolgreichem 21.k.C folgt **21.l.W**. Keine Serviceaktion, kein
Budgetreset und keine Produktbenutzungsfreigabe wird mit diesem Bundle erteilt.
