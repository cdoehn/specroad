# Bundle 846 — partielle Leser und native Planreferenzen korrigieren

29. November 2026. Das native Result
`80a168c0c1bc1e5901d5daccb2286ca20eec299d3817a3348ca0e21c8950f365`
bestätigt den Klärungscommit **PLAN-VIEWS-845** nach **7.904 bestandenen Tests**
in `510fc0600f31aa585eb3c82ad99c56c74ceacef1`. Das anschließende Gate
**21.p.W** endete mit **59 fehlgeschlagenen und 26.751 bestandenen Tests**.
W wurde nicht committed; der tatsächliche W-Arbeitsstand ist die neue Basis.
Bestätigt bleiben **936/999** Produktpositionen. Frühere Belege gelten nur
für ihre damaligen Builds; die Zielaussagen aus Bundle 845 sind keine Abnahme.

Die vollständige offene Folge **21.p.W/R/C** behält ihre Kennungen, Rollen
`implementation`, Commitnachrichten, Umfänge und eigenen Apply-Gates.
Die bereits übernommene Klärung wird nicht wiederholt oder verändert.
Die Fehler erfordern keine neue normative Entscheidung:

- Der Dokumentadapter verlangt keine Planquellen von einem nativen partiellen
  JSON-Lesemodell. Mitglieder, Ressourcen und gegebenenfalls vom Leser selbst
  zugelassene Planoriginale bleiben gebunden. Transportierter Konfigurations-
  kontext wird weder Dokumentmitglied noch verglichenes Artefakt.
- `artifact_ref` akzeptiert beide bereits normativen Plan-Typen aus dem
  bestehenden Typregister. Kardinalität, Typprüfung, native Graphprüfung,
  fehlende Ziele und alle übrigen Referenzarten bleiben unverändert geschützt.
- Der partielle Typfallback ohne Planträger erhält den bestehenden Aufruf
  der typisierten Projektion. Die Oracles für während der Projektion mutierte
  Aufruferdaten bleiben unverändert und verpflichtend.
- Der neue Git-Difftest erlaubt die vom nativen gepinnten Leser benötigte
  Prozess-/Pipe-Nutzung, behält Schreib-/Netzsperren und die vollständige
  Vorher-/Nachherinventur. Der genaue erwartete öffentliche JSON-Wert wird
  mit dem dafür vorgesehenen abgelösten Ergebnis verglichen. Dieselbe
  Testvoraussetzung wird in den abhängigen R/C-Gitfällen korrigiert.

**W** enthält die vollständige ursprüngliche Umsetzung mit diesen Reparaturen.
**R** erhält alle ursprünglichen Randfallprüfungen und ergänzt sechs unabhängige
Fälle für beide Planreferenztypen in den drei bestehenden Referenzmodi.
**C** erhält die reine Helferkonsolidierung; sämtliche R-Testbytes bleiben
identisch. Alle 58 im pytest-Abschluss identifizierten Fehler-Testknoten
(einschließlich des zusätzlich fehlgeschlagenen Untertests) und sämtliche
ursprünglichen Pflichtdateien/-IDs bleiben in jeder offenen Stage verpflichtend.
Vorhandene Testnummern bleiben erhalten; die sechs neuen werden an R angehängt.

Dev hat keine Testkörper, Fixtures oder Test-Unterprozesse ausgeführt.
Reine Collection, Syntax-, Katalog- und native Paketprüfung sind keine
Verhaltensabnahme. Jede Stage benötigt ihre eigene gefilterte N=3-Gruppe plus
ungefilterte Pflichtauswahl, bevor ihr Commit entsteht. Die W/R/C-Zielzähler
**937/938/939** gelten ausschließlich nach den jeweiligen erfolgreichen Gates.
Der Endstand wird nicht vorab installiert, keine erfolgreiche Stage wiederholt.

Die Übergabe führt den vollständigen offenen Rest fort. Die nächste volle
Gruppe **21.q** bleibt anschließend in der priorisierten Folge, ohne vorgezogene
Teilabnahme oder künstliche Aufteilung. Gemeinsame Endintegration 21.u/v/w/x,
Sprachkorpus 19.t, finale Ressourcenmessung nach RESOURCE-FINAL-809 sowie
menschliche Reviews und Produktfreigabe bleiben offen. Keine neue Messung,
kein Messnachweis für einen anderen Build und keine Budgetänderung.
