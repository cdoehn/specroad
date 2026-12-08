# Bundle 866 — vollständiger Rest 21.u.R/C

1. Dezember 2026. Das native Result
`f012f751bdd4f105f89b237c9dfa0ede5a25d70da9d583c3bd624b39e0bb147e`
bestätigt Bundle 865 vollständig und sauber. Der Commit
`443b4c00af06304973d992dfe4c2c5c30329126d` hat sein normales
N=3-plus-Pflichtgate mit **12.775 bestandenen Tests** abgeschlossen.
Der Testlauf dauerte 6.283,20 Sekunden. Dies sind Originaldaten dieses Builds,
keine Ressourcenmessung oder Abnahme der hier vorbereiteten Folgestände.
Bestätigt bleiben **952/999** Produktpositionen einschließlich 21.u.W.
Alle zehn Testdatenoptimierungen und ihre großen Referenzfälle bleiben erhalten.

Die bisher unveröffentlichte R/C-Vorbereitung aus 859/860 wird ausschließlich
als geprüfter Änderungsumfang auf diesen aktuellen Snapshot übertragen:

- **21.u.R:** Exakte Byteposition und offener Metadatenzaun über Lexikfenster;
  kein Teilobjekt erzeugt eine scheinbar vollständige Planprojektion.
  Verschwundene Quellen und geänderte Konfiguration vor der Versiegelung sind
  Konflikte. Unversiegelte Workdaten dürfen auch beim Paketimport keine
  selbstenthaltenen Originale vortäuschen. Die eigene vollständige Quelle
  bleibt nach Versiegelung bei Export, Restore, verlorenen Ursprungspfaden
  und späteren Liveänderungen maßgeblich. Alle ursprünglichen Hashprüfungen
  im passiven Datenvertrag bleiben erhalten, zusätzlich zur Prüfung bei Nutzung.
- **21.u.C:** Passive Vertragsprüfung, Zugriff auf eigene Originalbytes und
  exakte Journalsukzessoren werden aus dem ausführenden Adapter extrahiert.
  Keine neue Fachregel; sämtliche Testdateien bleiben bytegleich zu R.

Zwölf zusätzliche Verhaltenstestfälle verwenden kleine vollständige native
Projekte für Metadatenfenster, Quellenverlust/-änderung, Nanosekundenbindung,
echten Export/Restore, tiefe Listen, späte Syntaxfehler und große unverkleinerte
Ergebnisse. Die vorhandenen unabhängigen W-Oracles, großen Plan-/Graphreferenzen,
Merge-/Analyzer-Fälle und Originalbytevergleiche bleiben vollständig verpflichtend.
Es gibt weder Testskip noch neue Zeitgrenze, Sampling oder simulierte Native-Gates.

Die 96 zugewiesenen alten IDs bleiben einzeln in
`verification/plan_resource_work_coverage.json` erfasst. Ihre bisherigen
Testbindungen, Status und offenen Abnahmen bleiben erhalten; zusätzliche
R-Fälle belegen nur den jeweils zugeordneten Planumfang. SR-TC-0779/R-87 wird
um diese konkreten Verhaltensbindungen ergänzt. Keine pauschale Hochstufung.
Die bestehende Fachgrundlage X.10/X.13 und O/P genügt; Spezifikation und
Entscheidungsvertrag bleiben unverändert, ein Klärungspräfix ist nicht nötig.

Jede Stage wird separat hergestellt und erhält vor ihrem Commit das eigene
normale N=3-plus-Pflichtgate. Die Zielzähler **953** und **954** gelten erst nach
dem jeweiligen erfolgreichen Commit. Erfolgreiches W und OFF-PLAN-Commits
werden nicht wiederholt; ein vorbereiteter C-Endstand wird nicht vorab installiert.

Die danach priorisierte vollständige Gruppe **21.v** verlangt den Einzelabgleich
aller 742 alten IDs mit tatsächlichem Code und Originalresults. Dazu fehlen
noch die Originalresults dieser R/C-Stages. Wie bereits in 859 begründet,
kann ihre vollständige Abnahme nicht vor diesen Ergebnissen vorbereitet werden;
ein vorgezogener Teilbericht würde den vorgeschriebenen Einzelabgleich nicht
erfüllen. Deshalb endet dieses Bundle mit dem vollständigen Rest 21.u.R/C,
ohne 21.v aufzuteilen oder dessen Abnahme zu behaupten. Anschließend 21.v.W.
21.w/x, menschliche Reviews und die finale Pflicht RESOURCE-FINAL-809 bleiben offen.

Dev prüft statisch, sammelt Tests ohne Testkörper und validiert das native
Paket. Verhalten, Laufzeiten der neuen Fälle und Ressourcen wurden hier nicht
gemessen; erst die jeweiligen Apply-Gates liefern neue Ausführungsbelege.
