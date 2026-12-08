# Bundle 855 — Planträgertransport und gemeinsame CLI-Ergebnisse

30. November 2026. Das native Result
`b8d4c493f628c8319cab3feae8c574baee90141fc6b3d494c1d47057ded79b42`
bestätigt Bundle 854 vollständig: 21.r.R/C mit 26938 beziehungsweise 27029
bestandenen Tests, sauberer Endcommit
`1261b2b5e6eabf91dca3566f4b1eed32989f4b91`. Bestätigt sind 945/999
Produktpositionen, kein offener Korrekturrest. Diese Tests belegen nur ihre
jeweiligen Vorgängerbuilds.

[PLAN-BUNDLE-CONTEXT-855](../decisions/plan-bundle-context-855.md) präzisiert
zuerst X.10.5: Original-Markdownträger als separater Prüfkontext einer externen
Planrelation. Keine Schatten-JSON-Dateien, neue Scope-Mitglieder oder Freigaben.
Dieser notwendige Klärungspräfix zählt keine Produktposition weiter.

- 21.s.W: Voll-/Teilprojektbundles binden originale Planträger, native
  Projektionen und vollständige Closure. Tatsächliche öffentliche
  PatchHarbor-APIs transportieren gemischte Spec-/Plan-Proposals in beiden
  portablen Distributionen. Der Empfang erzeugt ausschließlich einen Draft;
  erst ein getrenntes lokales Review gestattet das fachliche Apply.
- 21.s.R: Vollständige Kontextprüfung, Originalabweichungen und unbekannte
  Quellen, Verlagerung, wiederholter Empfang anhand des originalen Results,
  passive Manipulationen, verweigerte Hostbefugnis und unterbrochener Empfang.
  Keine automatisch wiederholten unklaren Schreibfolgen.
- 21.s.C: Gemeinsame Träger-/Projektbeobachtung und native Closurekopplung,
  ohne neue Fachregeln oder Änderungen an den W/R-Testbytes.
- 21.t.W: Geschlossene Inventur aller öffentlichen Befehle und Varianten,
  vollständige gemeinsame Ergebnisdaten für pretty/json einschließlich
  forced/validation_status und Diagnosedetails; Projektinspektion mit nativen
  Planprojektionen und exakt begrenztem Teilkontext.
- 21.t.R: Erkennbare JSON-Auswahl bei frühen strukturierten Eingabefehlern,
  echte getrennte Export-/Bundle-Payloads, unbekannte Befehle und fehlender
  Root, große ungekürzte Ergebnisse, quiet und SARIF. Lieferfehler erhalten
  beobachtete negative Force-/Impactdaten, melden aber fehlende Fertigstellung.
- 21.t.C: Gemeinsame Lieferfehlerprojektion und Entfernung der zuvor
  abgelösten unvollständigen privaten Spezialpresenter. Alle W/R-Oracles bleiben.

Jede Stage enthält ihren eigenen vollständigen Zustand, ihre begründete
Pflichtauswahl und ihr Apply-Gate aus fälliger N=3-Gruppe plus ungefilterten
Pflichttests. Erst nach erfolgreichem Gate wird committed, erst danach der
nächste Zustand ausgebracht. Erfolgreiche Vorgängercommits werden nicht
wiederholt. Der komplette Umfang beider W/R/C-Gruppen bleibt ungeteilt.

Dev führt ausschließlich Syntax, reine Collection und native Paketvalidierung
aus: keine Testkörper, Fixtures, Test-Unterprozesse oder Ressourcenmessungen.
Die Zielzähler 946 bis 951 gelten erst nach ihrem jeweiligen erfolgreichen
Apply-Commit. Testnummern werden nur angehängt, historische Evidenz bleibt
unverändert. 21.u und alle gemeinsamen Endabnahmen einschließlich der offenen
finalen Ressourcenmessung RESOURCE-FINAL-809 bleiben erforderlich.
