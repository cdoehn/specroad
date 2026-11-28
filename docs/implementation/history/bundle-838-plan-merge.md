# Bundle 838 — native Planfelder und gebundene Mergeanwendung

28. November 2026. Das native saubere Result
`23e7e35beaa580fa8db9ea6d15976e76286391ec6f0eb25c581df29c4a83fc63`
bestätigt Bundle 837 vollständig: **21.l.R** mit 26.673 bestandenen Tests
und Commit `be3eb9d4f4d5dc356faef7a430ac02df756f9157`, anschließend
**21.l.C** mit 26.616 bestandenen Tests und Commit
`5882f8e29d7ac2f8b360f481faed59a4f4e4ea26`. Bestätigt sind **927/999**
Produktpositionen. Kein alter Commitrest ist offen; erfolgreiche Commits
werden nicht wiederholt. Diese Testnachweise gelten nur für ihre alten Builds.

Der erste, optionale OFF-PLAN-Commit [PLAN-MERGE-838](../decisions/plan-merge-838.md)
schließt die belegte Detaillücke zwischen dem JSONdatei-Inventar aus 10.15
und den bereits geforderten nativen Planprojektionen aus X.9. Er bindet
Projektionswerte getrennt von Originalträgerbytes, Plan-Abwesenheit und
Originalspannen konservativ an dieselben Quellen. Er zählt keine Produktposition
weiter. Die beiden folgenden Gruppen bleiben vollständig und ungeteilt:

- **21.m.W:** feste Identitäten, ganze Dreiwege-Feldregel und boolesche Matrix,
  atomare Geschwisterfolgen und freie Texte, Moves, Teilbaum-Remove/Edit,
  stabile Relationsmengen, erhaltene Originalspannen und einmalige Metadaten.
- **21.m.R:** unterschiedliche Listen und Planwechsel, konkurrierende Eltern,
  neue Kinder unter gelöschtem Teilbaum, Remove/Edit in Mengen, unterschiedliche
  Missing-/Null-/Leer-/False-/Nullzahlwerte, optionale Feldentfernung,
  Quellenformatkonflikte sowie gespeicherte Relationsbesitzer und Hashbindungen.
- **21.m.C:** unveränderte Fachlogik in getrennten Teilbaum- und Zielwertmodulen;
  sämtliche W/R-Testbytes bleiben identisch.
- **21.n.W:** gebundene Einzel- und explizite Sammelentscheidungen mit eigenen
  Auditereignissen, ein vollständiges gemischtes Spec-/Planziel, dessen native
  Prüfung und Publikation mit originalen Backups und wirklichen Writerreceipts.
- **21.n.R:** veränderte Base/Ours/Theirs-Quellen, veraltete aktuelle Träger,
  neue globale Zyklen und erhaltene Außenreferenzen, neue Referenzziele im
  gemeinsamen Ziel, explizites Force-Ziel samt negativem Gate, Replay und
  Workfortsetzung mit exakten Zielbytes.
- **21.n.C:** passive Batchformprüfung und Ereignisreduktion aus dem nativen
  Adapter herauslösen; W/R-Testbytes und alle Prüfgrenzen bleiben identisch.

Unabhängig verfasste kleine Markdownträger und vollständige synthetische
Specprojekte liefern die Oracles. Die Tests lesen alle drei ursprünglichen
Werte, genaue Bytes, Metadaten, globale Befunde und echte Receipts. Synthetische
Hostbefugnis ersetzt keine Produktprüfung und erteilt keine menschliche Review-
oder Benutzungsfreigabe. Bestehende Merge-, Plan-, Historien-, Work-, Force-,
Writer- und Transaktionsregressionen bleiben begründet verpflichtend.

Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Statische
Analyse, reine Collection und native Paketprüfung sind keine Verhaltensabnahme.
Jede der sieben Stages erhält vor ihrem eigenen Commit die fällige gefilterte
N=3-Gruppe plus ungefilterte Pflichtauswahl. Der Endstand wird nicht vorab
installiert. Neue Testnummern werden nur angehängt, alte Nummern bleiben erhalten.

Die Zielzähler **928/929/930** für 21.m.W/R/C und **931/932/933** für
21.n.W/R/C gelten erst nach dem jeweiligen erfolgreichen Apply-Gate und Commit.
Danach folgt **21.o.W**. Gemeinsame Integration 21.v/w/x, finale Ressourcen-
messungen nach RESOURCE-FINAL-809 und menschliche Endabnahmen bleiben offen.
Kein Messwert, Testpass, Budgetreset, Dienststart oder Release wird behauptet.
