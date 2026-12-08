# Bundle 842 — native Planfelder im vorhandenen Sprachvertrag

29. November 2026. Das native saubere Result
`81dd849e0d6ad8eb630970f1024144108139fcbcb9204918e1ad0c78c974099a`
bestätigt Bundle 841 vollständig: **21.n.R** mit 26.727 bestandenen Tests
und Commit `b2056d959f69671910dc45b1a00b014b7f27cf08`, danach
**21.n.C** mit 26.812 bestandenen Tests und Commit
`d0bb876e39c362e6f8414ad791f359d1bace27a1`. Bestätigt sind **933/999**
Produktpositionen. Es besteht kein offener Commitrest. Diese ursprünglichen
Tests gelten nur für ihre damals geprüften Builds.

[PLAN-LANGUAGE-842](../decisions/plan-language-842.md) ergänzt die notwendige
native Originalbytebindung im geschlossenen Analyzerkontext sowie additive
Work-v3-Defaults. Der Klärungspräfix zählt keine Produktposition weiter.
Die vollständige ungeteilte Sprachgruppe erhält drei echte Zustände:

- **21.o.W:** eigenständige Text-/Sprachsubjects mit typabhängigen Defaults,
  vollständigen Projektionen und getrennten Originalbytebindungen, passivem
  explizitem Kontext, nativer Aktualitätsprüfung und kompatibler Workfortsetzung.
  Profile, Glossar und SRX benutzen ihre vorhandenen deterministischen APIs.
- **21.o.R:** explizite Notizen, Unicode/RTL und lange Originalwerte, kurze Titel,
  deutsche Requirements mit fremdsprachigen Plänen und privaten Sprachtags,
  ehrliches unavailable, Originalbyteänderungen bei gleicher Revision/Projektion,
  Kontextkollisionen, fehlende/verlinkte Quellen und Änderungen während Capture,
  vollständige große Auswahlen, frühe/späte Workfortsetzung und alte v1/v2-Werte.
- **21.o.C:** vollständige versiegelte Auswahlprüfung in einem Work-eigenen
  Validator bündeln. Fachlogik und sämtliche W/R-Testbytes bleiben erhalten.

Die unabhängigen kleinen Fixtures enthalten wirkliche Markdownoriginale und
native Requirements. Coretests prüfen genaue Subject-/Hash-/Sprach-/Bytewerte,
Fehlerverträge, originale Reports und unveränderte Projektdateien. Adaptertests
nutzen die bereits vorhandene echte py3langid-Library in ihren unterstützten
isolierten Laufzeiten; diese synthetischen Integrationsfälle sind keine
menschlich geprüfte Sprachkorpusabnahme. Keine zweite Regelengine entsteht.

Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Statische
Prüfung, reine Collection und native Paketvalidierung sind keine bestandenen
Verhaltenstests. Jede der vier Stages erhält ihre eigene fällige gefilterte
N=3-Gruppe plus ungefilterte Pflichtauswahl vor dem Commit. Der Endstand wird
nicht vorab installiert. Neue Testnummern werden angehängt; alte bleiben.

Die Zielzähler **934/935/936** gelten erst nach dem jeweils erfolgreichen
21.o.W/R/C-Gate und Commit. **21.p.W** bleibt der nächste vollständige Schritt.
Die frühere Empfehlung von etwa zwei Gruppen ist ein Arbeitsrichtwert;
21.o liefert einen vollständigen eigenen Sprach-/Workvertrag. 21.p wird hier
weder teilweise implementiert noch aufgeteilt oder als erledigt markiert.
Gemeinsame Endintegration, finale Ressourcenmessungen nach RESOURCE-FINAL-809,
Sprachkorpus 19.t und menschliche Endabnahmen bleiben offen. Keine Release-,
Review- oder Messfreigabe und kein Budgetreset werden behauptet.
