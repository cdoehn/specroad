# SpecRoad – vollständiger W/R/C-Implementierungsplan

**Status:** abgeschlossen mit `20.n.C` am 8. Dezember 2026. Der Fortschrittsblock belegt 999 von 999 Positionen. [Abschlussbericht](../history/bundle-908-planabschluss.md)
**Planrevision:** 672 · **Stand:** 6. Dezember 2026 · **Zielrelease:** 0.2.0 · **Spezifikationsstand:** 0.2.126

Dieser Plan konkretisiert die vom Nutzer bestätigten **21 Meilensteine in 333 Schritte und 999 einzeln beschriebene W/R/C-Commits**. Bei seiner Anlage enthielt er keine abgeschlossene Produktimplementierung; der folgende Fortschrittsblock wird commitweise nach erfolgreicher Verhaltensabnahme aktualisiert. Die ursprünglichen Positionen bleiben erhalten; ausdrücklich geänderte Ausführungsfolgen stehen im Fortschrittsblock und in den betroffenen Voraussetzungen; die früher genehmigte lesende Voraussetzung RESTORE-PROPOSAL-PREREQUISITE wurde nach der damaligen Spezifikation innerhalb von 15.l.R vorgezogen und bleibt als normaler Prüfkern erhalten. Jeder Schritt behält seinen konkreten Arbeitsumfang und seine eigene Verhaltensabnahme.

Die Aufteilung vom 6. November 2026 ist ein reiner OFF-PLAN-Dokumentationsschritt. Die fachliche Planrevision, Produktpositionen und ihre Abnahmen werden dadurch nicht geändert. Zähler werden nur anhand erfolgreicher Apply-Commits fortgeschrieben.

[Sprachprüfung für 19.t](decisions/19t-ki-sprachreview.md) dokumentiert die zugelassenen Einzelprüfungen und die gesonderte MIT-Freigabe des Projektinhabers. 19.t.R/C prüfen den auf neun Sprachen begrenzten Detektor einschließlich „Sprache nicht erkannt“ auf demselben Bestand von 225 Beispielen. Jedes Gate erhebt eigene Ergebnisse.

Vor der Arbeit: [Projektregeln](../../README.md), [Grundlagen](rules/Grundlagen.md), [gemeinsame Arbeitsregeln](../../Plan_Arbeitsregeln.md) und [Planpflege](../../implementation/AGENTS.md) lesen. Danach nur den betroffenen Meilenstein, seine verlinkten Ergänzungen und benötigten Matrizen lesen. Die Dateien bilden gemeinsam den vollständigen Plan.

[PLAN-IMPACT-830](decisions/plan-impact-830.md) präzisiert die notwendige
21.j-Bindungsauswahl und den vollständigen Planungskontext 21.k. Bundle 829
ist sauber bestätigt; der Klärungsstand zählt keine Produktposition weiter.

[PLAN-PROPOSALS-835](decisions/plan-proposals-835.md) bindet die gemeinsame
Spec-/Plan-Operationsfolge für 21.l. Bundle 834 ist vollständig bestätigt
(924/999); diese Klärung zählt keine Produktposition weiter. Der gesamte
21.l-Scope und die nachfolgende Gruppe 21.m bleiben ungeteilt.

[Bundle 835](../history/bundle-835-joint-proposals.md) erhält den bestätigten Stand 924/999 und
führt 21.l vollständig mit getrennten Apply-Gates fort. Die folgenden
Zielzähler gelten erst nach dem jeweiligen erfolgreichen Gate; danach 21.m.W.

[Korrektur 836](../history/bundle-836-proposal-plan-consumers.md) erhält den erfolgreich übernommenen
Klärungscommit PLAN-PROPOSALS-835 und korrigiert die neun Fehler aus 21.l.W.
Bestätigt bleiben 924/999; der vollständige offene W/R/C-Rest behält eigene
Gates. Die folgenden Zielzähler sind bis zum jeweiligen Commit keine Abnahme.

[Korrektur 837](../history/bundle-837-proposal-impact-oracle.md) bestätigt 21.l.W und **925/999**
Produktpositionen. Ein fehlerhafter Impact-Testvergleich in R wird repariert;
der vollständige Rest 21.l.R/C behält seine eigenen Gates. Die folgenden
Zielzähler gelten erst nach dem jeweiligen Commit; anschließend 21.m.W.

[PLAN-MERGE-838](decisions/plan-merge-838.md) bindet die nativen Markdownprojektionen
für die vollständigen Gruppen 21.m und 21.n. Bundle 837 ist sauber bestätigt,
927/999; die Klärung zählt keine Produktposition weiter.

[Bundle 838](../history/bundle-838-plan-merge.md) bestätigt 21.l.R/C und **927/999**.
Die vollständigen Gruppen 21.m und 21.n behalten getrennte echte W/R/C-Gates;
die folgenden Zielzähler gelten erst nach dem jeweiligen erfolgreichen Commit.
Danach folgt 21.o.W; gemeinsame Endabnahmen bleiben offen.

[Korrektur 839](../history/bundle-839-plan-merge-sources.md) erhält den bestätigten Klärungscommit
PLAN-MERGE-838 und **927/999** Produktpositionen. Der gemeinsame
Plan-Quellzugriff wird repariert; alle sechs offenen Stages 21.m.W/R/C
und 21.n.W/R/C behalten eigene Gates. Die folgenden Zielzähler sind erst
nach ihrem jeweiligen erfolgreichen Apply-Commit erreicht.

[Korrektur 840](../history/bundle-840-plan-merge-validation-sources.md) bestätigt **21.m.W/R/C** und
**930/999** Produktpositionen. Die vollständige Diagnose-Bytebindung
wird in beiden Mergeprüfstellen repariert; der gesamte offene Rest
21.n.W/R/C behält seine IDs, Rollen und eigenen Gates. Die folgenden
Zielzähler gelten erst nach dem jeweiligen erfolgreichen Commit.

[Korrektur 841](../history/bundle-841-plan-merge-right-oracles.md) bestätigt **21.n.W** und **931/999**
Produktpositionen. Der vollständige Rest 21.n.R/C korrigiert die
Work-Testvoraussetzung und den präzisen Diagnosevergleich; IDs, Rollen
und eigene Gates bleiben erhalten. Die folgenden Zielzähler gelten
erst nach dem jeweiligen erfolgreichen Commit. Danach folgt 21.o.W.

[PLAN-LANGUAGE-842](decisions/plan-language-842.md) präzisiert die native
Planquellenbindung und kompatible Analyzerfortsetzung für die ungeteilte Gruppe
21.o. Bundle 841 bestätigt 21.n.R/C sauber, 933/999. Die Klärung zählt keine
Produktposition weiter; 21.p und die übrige priorisierte Folge bleiben offen.

[Bundle 842](../history/bundle-842-plan-language.md) bestätigt 21.n.R/C und **933/999**.
Die vollständige Gruppe 21.o behält eigene W/R/C-Gates; die folgenden Zielzähler
gelten erst nach dem jeweiligen Commit. Danach folgt 21.p.W; Endabnahmen bleiben offen.

[Korrektur 843](../history/bundle-843-plan-language-work-oracle.md) bestätigt den Klärungspräfix und
**21.o.W**, damit **934/999** Produktpositionen. Der vollständige Rest
21.o.R/C korrigiert die Work-Testannahme zu kurzen Titeln und ergänzt
den vollständig unavailable-Fall. IDs, Rollen und eigene Gates bleiben;
die folgenden Zielzähler gelten erst nach ihrem jeweiligen Commit.

[Korrektur 844](../history/bundle-844-factored-host-forecasts.md) bestätigt **21.o.R** und **935/999**
Produktpositionen. Der vollständige C-Rest erhält die Sprachbereinigung und
behebt die belegte Größenabweisung des Hostprofils ohne Test-/Messwertverlust.
Der folgende Zielstand 936/999 gilt erst nach dem eigenen erfolgreichen C-Gate.

[PLAN-VIEWS-845](decisions/plan-views-845.md) präzisiert X.10.2 für den
vollständigen nächsten Schritt 21.p. Klärung zählt keine Produktposition;
936/999 bestätigt, eigene W/R/C-Gates und Endabnahmen bleiben erforderlich.

[Bundle 845](../history/bundle-845-plan-read-projections.md) bestätigt 21.o.C und **936/999**.
Die volle Gruppe 21.p behält eigene W/R/C-Gates; diese Zielzähler gelten erst
nach ihrem jeweiligen Commit. 21.q und die Endabnahmen bleiben offen.

[Korrektur 846](../history/bundle-846-partial-plan-readers.md) erhält den bestätigten Klärungscommit
PLAN-VIEWS-845 und **936/999** Produktpositionen. Der vollständige offene
Rest 21.p.W/R/C repariert partielle Leser, Planreferenzen und die neuen
Diff-Testvoraussetzungen. Die folgenden Zielstände gelten erst nach
ihren eigenen erfolgreichen Gates; anschließend bleibt 21.q.W offen.

[Korrektur 847](../history/bundle-847-native-null-device-oracle.md) erhält den vollständigen offenen
Rest 21.p.W/R/C nach einem Fehler im Nullgeräte-Zugriff des Testorakels.
Bestätigt bleiben 936/999 Produktpositionen; die folgenden Zielstände
benötigen weiterhin ihre eigenen Apply-Gates. Danach bleibt 21.q.W offen.

[Korrektur 848](../history/bundle-848-plan-graph-error-oracle.md) bestätigt **21.p.W** und **937/999**
Produktpositionen. Der vollständige offene Rest 21.p.R/C korrigiert
den nativen Fehlervergleich im neuen View-Test und erhält eigene Gates.
Die folgenden Zielstände gelten erst nach dem jeweiligen Commit.

[Korrektur 849](../history/bundle-849-transport-fixture-limit.md) bestätigt **21.p.R** und **938/999**
Produktpositionen. Nur 21.p.C bleibt offen: vollständige ursprüngliche
Strukturkonsolidierung mit korrigierter Empfangstest-Grenze und nativer
Fehlerdiagnose. Der folgende Zielstand benötigt weiterhin sein eigenes Gate.

[PLAN-BASELINES-850](decisions/plan-baselines-850.md) präzisiert X.10.3
für den vollständigen Schritt 21.q. 21.p.C ist bestätigt, 939/999;
die Klärung zählt keine Produktposition weiter. Eigene Gates bleiben Pflicht.

[Bundle 850](../history/bundle-850-plan-baselines-release.md) bestätigt 21.p.C und **939/999**.
Die volle Gruppe 21.q behält eigene W/R/C-Gates; diese Zielzähler gelten erst
nach dem jeweiligen Commit. 21.r und Endabnahmen bleiben offen.

[Korrektur 851](../history/bundle-851-scope-inventory-errors.md) erhält den bestätigten Klärungscommit
PLAN-BASELINES-850 und **939/999** Produktpositionen. Zwei Fehlerklassen in
21.q.W werden korrigiert; der gesamte offene Rest 21.q.W/R/C behält seine
IDs, Rollen und eigenen Gates. Die folgenden Zielzähler sind erst nach dem
jeweiligen erfolgreichen Commit erreicht. Danach bleibt 21.r.W offen.

[PLAN-EXCHANGE-852](decisions/plan-exchange-852.md) präzisiert X.10.4 für den
vollständigen Schritt 21.r; 21.q.C ist bestätigt (942/999). Die Klärung zählt
keine Produktposition weiter.

[Bundle 852](../history/bundle-852-plan-exchange.md) bestätigt 21.q.C (942/999).
Die vollständige Gruppe 21.r erhält eigene W/R/C-Gates; Zielzähler gelten erst
nach dem jeweiligen erfolgreichen Commit. 21.s und Endabnahmen bleiben offen.

[Korrektur 853](../history/bundle-853-plan-exchange-host-gates.md) erhält PLAN-EXCHANGE-852 und
**942/999** bestätigte Produktpositionen. Sieben Fehler des W-Gates werden
mit vollständigen nativen Testeingaben korrigiert. Der gesamte offene Rest
21.r.W/R/C behält seine IDs, Rollen und eigenen Gates; Zielzähler gelten erst
nach erfolgreichen Commits. Danach bleiben 21.s und die Endabnahmen offen.

[Korrektur 854](../history/bundle-854-plan-exchange-source-grammar.md) erhält den bestätigten
W-Commit und **943/999** Produktpositionen. Sechs R-Fehler betreffen ungültige
Testquellen; die bestehende LF-/Backtick-Grammatik bleibt verbindlich. Der ganze
offene Rest 21.r.R/C behält seine eigenen Gates; Zielzähler 944/945 gelten erst
nach erfolgreichen Commits. Danach bleibt 21.s.W priorisiert.

[PLAN-BUNDLE-CONTEXT-855](decisions/plan-bundle-context-855.md) präzisiert
X.10.5 vor 21.s; 21.r.C ist bestätigt (945/999). Die Klärung erhöht keinen
Produktplanzähler. Beide folgenden W/R/C-Gruppen bleiben vollständig.

[Bundle 855](../history/bundle-855-plan-transport-output.md) bestätigt 21.r.C (945/999).
Die vollständigen Gruppen 21.s/21.t behalten eigene W/R/C-Gates; die folgenden
Zielzähler gelten erst nach dem jeweiligen erfolgreichen Commit.

[Korrektur 856](../history/bundle-856-partial-source-oracles.md) erhält die erfolgreiche
Klärung und 21.s.W, damit **946/999** bestätigte Produktpositionen. Der eine
R-Fehler betrifft die Quellenfehler-Erwartung im Test. Der vollständige Rest
21.s.R/C und 21.t.W/R/C behält alle IDs/Rollen und eigene Gates; Zielzähler
947 bis 951 gelten erst nach erfolgreichen Commits. Danach folgt 21.u.W.

[Korrektur 857](../history/bundle-857-inspection-wrapper.md) bestätigt 21.s.R/C und **948/999**.
Der einzelne W-Fehler betrifft einen testlokalen Inspektionswrapper,
der die nativen Planladeoptionen weiterreichen muss. Der vollständige
Rest 21.t.W/R/C behält IDs, Rollen und eigene Gates. Zielzähler 949 bis
951 gelten erst nach erfolgreichen Commits; danach bleibt 21.u.W offen.

[Korrektur 858](../history/bundle-858-bundle-output-scope.md) bestätigt 21.t.W und **949/999**.
Der einzelne R-Fehler betrifft die fehlende explizite Scopeoption im
Bundle-Ausgabetest. Der vollständige Rest 21.t.R/C behält IDs, Rollen
und eigene Gates. Zielzähler 950 und 951 gelten erst nach erfolgreichen
Commits; anschließend bleibt die vollständige Gruppe 21.u offen.

[Bundle 859](../history/bundle-859-plan-resource-work.md) bestätigt 21.t.R/C sauber (**951/999**).
Die vollständige Gruppe 21.u behält getrennte W/R/C-Gates. Zielzähler 952–954
gelten erst nach dem jeweiligen erfolgreichen Commit; anschließend 21.v.W.

[Korrektur 860](../history/bundle-860-plan-work-bindings.md) erhält den vollständigen Rest
21.u.W/R/C nach 16 Fehlmeldungen ohne Commit. Exakte Dateibindungen, native
Merge-Fixture und Work-Fähigkeitsoracles werden gemeinsam korrigiert.
**951/999** bleiben bestätigt; Ziele 952–954 benötigen eigene Gates.
Danach folgt die vollständige Originalresult-Bilanz 21.v.

[Manuelle Ein-Commit-Übergabe 861](../history/bundle-861-plan-work-speed.md) enthält das vollständige
korrigierte 21.u.W gemeinsam mit den beauftragten Testlaufzeitoptimierungen.
Bundle 860 erzeugte keinen Commit; **951/999** bleiben bis zum neuen Gate bestätigt.
Das Ziel **952/999** zählt ausschließlich W; 21.u.R/C bleiben vollständig offen
mit eigenen Gates. Der native Startcheckpoint erhält den gesamten Fehlerstand.

[Manueller Graph-Einzellauf 862](../history/bundle-862-small-native-graph.md) setzt nach dem kontrollierten
Abbruch von 861 den vollständigen W-/Optimierungsstand in einem Commit fort.
Der ausdrücklich beauftragte einzelne Graph-Test ersetzt diesmal die Ausführung
des normalen Gates, belegt dieses aber nicht. **951/999** bleiben bestätigt;
21.u.W-Abnahme sowie 21.u.R/C bleiben vollständig offen.

[Normales W-Abschlussgate 863](../history/bundle-863-plan-work-gate.md) baut auf dem sauberen
Commit aus 862 auf und übernimmt dessen W-/Reparatur-/Optimierungsstand bytegleich.
21.u.W erhält die vollständige ursprüngliche Pflichtauswahl plus fällige N=3-Gruppe.
Der folgende Zielzähler 952 gilt erst nach diesem eigenen erfolgreichen Gate und Commit;
21.u.R/C bleiben vollständig offen. Der manuelle Einzellauf bleibt ein gesonderter Beleg.

[Fixture-Optimierung 864](../history/bundle-864-small-native-fixtures.md) bestätigt das erfolgreiche
normale Gate aus 863 und bündelt zehn kleine Fixture-Änderungen in genau einem
OFF-PLAN-Commit mit eigenem normalem Apply-Gate. **952/999**, **21.u.R/C**
und deren vollständige Abnahmen bleiben erhalten.

[Fixture-Korrektur 865](../history/bundle-865-native-fixture-repair.md) erhält den vollständigen offenen
Einzelcommit aus 864 nach 54 Testfehlern ohne Commit. Gültige Goal-ID und
erforderliches Primärdokument korrigieren drei Testhelfer; Optimierungen und
Pflichtauswahl bleiben erhalten. Quelle ist der neue native Checkpoint des
bytegleichen Fehlerstands. Der Bundle-Zielzähler gilt erst nach dem eigenen
erfolgreichen Apply-Gate und Commit; **952/999** und **21.u.R/C** bleiben erhalten.

[Bundle 866](../history/bundle-866-plan-work-right-clean.md) bestätigt 865 sauber und erhält **952/999**.
Der vollständige Rest 21.u.R/C behält eigene Gates; Zielzähler 953/954 gelten
erst nach dem jeweiligen Commit. 21.v benötigt deren Originalresults.

[Bundle 867](../history/bundle-867-legacy-acceptance-work.md) erhält 954/999 und bilanziert alle 742 Altfälle in 21.v.W.
Der Zielzähler 955 gilt erst nach dessen eigenem Gate; danach folgt 21.v.R.

[LEGACY-CLI-868](decisions/legacy-cli-868.md) bindet die fehlenden CLI-Eingabeformen für 21.v.R.
21.v.W ist sauber bestätigt (955/999); der Klärungspräfix zählt keine Produktposition weiter.

[Bundle 868](../history/bundle-868-legacy-cli-right-clean.md) bestätigt 955/999 aus 21.v.W.
21.v.C bereitet Ziel 957 und nächste Position 21.w.W vor; gültig erst nach den getrennten eigenen R/C-Gates.

## OFF-PLAN · Installation und Transportbindung

Der gesonderte [Implementierungs- und Abnahmeauftrag](decisions/install-wheel-ph201.md)
führt drei eigene W/R/C-Gates. Produktzähler und nächste Produktposition richten
sich weiterhin nach dem regulären Plan.

Der anschließende OFF-PLAN-Spezifikationscommit bindet `SR-REQ-0181` an Kapitel
11.1.1. [20.l](milestones/M20.md#step-20-l) übernimmt die vollständige
Befehlshilfe, die Überführung der vorhandenen Bedienreferenzen und die
menschliche Durchsicht am Schluss. Die Produktabnahme für die Hilfe ist offen.

## Aktueller Auftrag: Planfeature vor gemeinsamer Endabnahme

[Bundle 829 — technische Klärungsvertragskorrektur](../history/bundle-829-clarification-catalog.md)
stellt vor 21.j die sichere Katalogbindung in Apply und Control her.
Bundle 828 ist vollständig bestätigt; der Produktstand bleibt **918/999**,
die nächste Position **21.j.W**. Der technische FIX ist mit seinem eigenen erfolgreichen Gate abgeschlossen.

[IMPLEMENTATION-PLANS-791](decisions/implementation-plans-791.md) erweitert die
Spezifikation und den vollständigen Rest. [M21](milestones/M21.md) umfasst
81 neue technische Commits; sämtliche 30 bisher offenen Commits bleiben.
Bestätigt sind **900/999** Positionen bis **21.d.C**. Der
[manuelle Abschluss 810](../history/bundle-810-manual-c.md) ist durch Result
`efde049bd468cef14fe4ba6b7a9b11ee036905d37193205758b96c5920aa308f`
und Commit `d7ede332a34085c04c86bfe723104a9e30f414bf` belegt.
Die ursprünglichen 27.104 erfolgreichen Tests bleiben historische Nachweise;
die ausdrücklich angeordnete EOF-Korrektur erhielt keinen neuen Testlauf.

[Bundle 811](../history/bundle-811-resource-final.md) übernimmt vor weiterer
Core-Entwicklung die bereits beauftragte [Messaufschiebung](decisions/resource-final-809.md)
als eigenen OFF-PLAN-Commit **RESOURCE-FINAL-809**. Der Produktzähler bleibt
**900/999**, der nächste reguläre Planschritt **21.e1.W**. Neue Zwischenbuilds
werden als aufgeschoben geführt; die vollständige finale Ressourcenabnahme
nach §14/T.10 bleibt offen. Der gebundene saubere Checkpoint für Bundle 812 enthält diese Umstellung
in Commit `0e053d2543db4f4a7ab6e11ad73e68cbcc722d1e`; die neue
fachliche Umsetzung von 21.e1 ist dadurch noch nicht abgenommen.
Die [verbindlichen 21.d-Abnahmen](decisions/force-contract-804.md#planabnahmen-21d)
und sämtliche Originalbelege bleiben erhalten.

Die [Einzelzuordnung aller alten Katalogreste](matrices/Uebergabe.md#restinventar-791)
ist verbindlicher Teil des Restplans. Sprach-/Herkunfts-/Bedienreviews und
Benutzungsfreigabe bleiben ganz am Schluss; Technik und Messplätze davor.
Der aktuelle Entwicklungsauftrag bedient Control nicht. Das Bundle erteilt keinen Start,
keine Installation, keinen Budgetreset und keine Produktbenutzungsfreigabe.

[Korrektur 813](../history/bundle-813-partition-resource-gate.md) setzt nach dem erfolgreichen Klärungscommit von 812 ausschließlich den offenen Rest 21.e1.W/R/C fort. Der Eingabefehler im Ressourcen-Gate entstand vor dem W-Verhaltenstest; zusätzliche Produktpositionen sind durch das Fehler-Result nicht bestätigt. Die untenstehenden Zielwerte gelten erst nach dem jeweiligen eigenen Gate.

[Korrektur 814](../history/bundle-814-force-request-correction.md) setzt nach dem unterbrochenen W-Testlauf von 813 den gesamten offenen Rest 21.e1.W/R/C fort. Repariert werden die normale Proposal-Aufrufbindung und die passive Force-Requestidentität; bestätigt bleiben 900/999 Positionen. Die Zielwerte benötigen jeweils ihr eigenes erfolgreiches Gate.

[Korrektur 815](../history/bundle-815-local-history-correction.md) führt nach dem vollständigen W-Fehlergate von 814 den gesamten offenen Rest 21.e1.W/R/C fort. Alle 61 vorherigen Fehlerfälle bestanden; zehn andere Fälle erfordern die begrenzte Leser- und Testkorrektur. Bestätigt bleiben 900/999 Positionen; jedes Ziel benötigt sein eigenes erfolgreiches Gate.

[FORCE-OPERATIONS-816](decisions/force-operations-816.md) präzisiert die Eigentümerbindung und eigene betriebliche Forceversuche. Bundle 815 ist vollständig bestätigt (903/999); der volle nächste Scope bleibt 21.e2.W/R/C mit einzelnen Apply-Gates.

[Bundle 816](../history/bundle-816-force-operations.md) führt den gesamten betrieblichen Scope 21.e2.W/R/C mit getrennten Gates fort; die folgenden Zielzähler sind erst nach dem jeweiligen erfolgreichen Apply gültig.

[Korrektur 817](../history/bundle-817-force-boundary-correction.md) erhält den bestätigten Klärungscommit von 816 und führt den vollständigen offenen 21.e2.W/R/C-Rest fort. 92 Testfehler verhindern den W-Abschluss; bestätigt bleiben 903/999 Positionen. Die folgenden Zielzähler benötigen jeweils ihr eigenes erfolgreiches Gate.

[Korrektur 818](../history/bundle-818-work-owner-binding.md) belegt den erfolgreichen W-Abschluss aus 817 (904/999 bestätigt) und korrigiert den einen verbliebenen R-Fehler. Der vollständige offene Rest bleibt 21.e2.R/C mit unveränderten Tests, Rollen und eigenen Gates; die folgenden Zielzähler sind bis dahin keine Erfolgsnachweise.

[Bundle 819](../history/bundle-819-plan-graph-readiness.md) belegt den sauberen Abschluss von 818 (906/999) und führt die vollständigen Gruppen 21.f und 21.g mit eigenen Gates fort. Zielzähler werden erst durch die jeweilige Apply-Abnahme wirksam.

[Korrektur 820](../history/bundle-820-plan-source-freshness.md) dokumentiert zwei Fehler im W-Gate von 819 und erhält den vollständigen Rest 21.f.W/R/C sowie 21.g.W/R/C. Kein Commit entstand; bestätigt bleiben 906/999 Positionen. Die folgenden Zielzähler benötigen unverändert jedes eigene erfolgreiche Apply-Gate.

[Korrektur 821](../history/bundle-821-plan-direction.md) behebt den einzelnen falschen internen Testparameter aus dem W-Gate von 820. Bestätigt bleiben 906/999 Positionen; der vollständige Rest 21.f.W/R/C und 21.g.W/R/C behält seine eigenen Gates und ursprünglichen Abnahmen.

[Korrektur 822](../history/bundle-822-plan-review-schema.md) erhält 21.f.W aus Bundle 821 (907/999 Positionen bestätigt) und behebt den einzelnen Relationsreview-Schemafehler. Der vollständige Rest 21.f.R/C und 21.g.W/R/C behält seine ursprünglichen IDs, Rollen, Umfänge und eigenen Gates.

[Korrektur 823](../history/bundle-823-plan-review-operation.md) erhält 21.f.W (907/999 bestätigt) und behebt die nach der Recordbildung wirksame Operationssperre für Plan-Reviews. Der vollständige offene Rest aus 822 bleibt 21.f.R/C und 21.g.W/R/C mit unveränderten IDs, Rollen, Umfängen und eigenen Gates.

[Korrektur 824](../history/bundle-824-plan-review-validation.md) erhält 21.f.W (907/999 bestätigt) und korrigiert die fehlende Anbindung vollständiger Projektgates im Reviewtest. Produktdateien und alle bisherigen Oracles bleiben erhalten. Der vollständige offene Rest aus 823 bleibt 21.f.R/C und 21.g.W/R/C mit unveränderten IDs, Rollen, Umfängen und eigenen Gates.

[Bundle 825](../history/bundle-825-plan-observations.md) erhält die vier erfolgreichen Commits von 824 (911/999 bestätigt), repariert den offenen 21.g.C-Import und führt 21.h/21.i vollständig fort. Der ausdrücklich freigegebene native Checkpoint erhält alle Vorherbytes; jede der sieben Stages benötigt ihr eigenes Gate.

[Korrektur 826](../history/bundle-826-plan-observation-correction.md) erhält den erfolgreichen 21.g.C-Commit aus Bundle 825 (912/999 bestätigt) und behebt sechs Fehler aus 21.h.W. Der vollständige offene Rest 21.h.W/R/C und 21.i.W/R/C behält IDs, Rollen, Umfang und eigene Gates. Die folgenden Zielzähler sind bis zum jeweiligen erfolgreichen Apply keine Abnahme.

[Korrektur 827](../history/bundle-827-worker-start-correction.md) erhält den vollständigen offenen Rest aus 826. Der belegte Speicherfehler und der Ersatzworker-Startabbruch werden korrigiert; 912/999 bleiben bestätigt, alle folgenden Zielstände benötigen ihr eigenes Apply-Gate.

[Korrektur 828](../history/bundle-828-atomic-status-read.md) erhält den erfolgreichen 21.h.W-Commit (913/999 bestätigt) und repariert das Lesen atomar ersetzter Teststatusdateien. Der neue Startcheckpoint enthält exakt den Fehlerstand; der vollständige Rest 21.h.R/C und 21.i.W/R/C behält seine eigenen Gates. Die folgenden Zielzähler sind bis dahin keine Abnahme.

[Bundle 830](../history/bundle-830-plan-impact-context.md) führt die vollständigen Gruppen 21.j und 21.k mit getrennten Apply-Gates fort. Die folgenden Zielzähler gelten erst nach dem jeweiligen Gate; danach folgt 21.l.W.

[Bundle 834](../history/bundle-834-context-storage-restart.md) erhält den bestätigten 21.k.W-Commit (922/999) und bindet den vollständigen R/C-Rest nach dem Speicherplatzfehler an den neuen nativen Startcheckpoint. Alle ursprünglichen und fehlerhaften Tests bleiben verpflichtend; Zielzähler gelten erst nach den beiden eigenen Apply-Gates.

[Korrektur 833](../history/bundle-833-context-budget-contract.md) belegt die erfolgreichen 21.j.R/C-Commits aus 832 (921/999 bestätigt) und korrigiert den einzelnen Budgetvertragsfehler im Beschreibungstest. Der vollständige offene Rest 21.k.W/R/C behält IDs, Rollen, Umfang und eigene Apply-Gates. Die Zielzähler werden erst nach diesen Gates gültig.

[Korrektur 832](../history/bundle-832-proposal-plan-snapshot.md) erhält den erfolgreichen 21.j.W-Commit und führt den vollständigen offenen Rest 21.j.R/C und 21.k.W/R/C mit der Proposalcheck-Korrektur fort. Bestätigt sind 919/999; die folgenden Zielzähler benötigen jeweils ihr eigenes Apply-Gate.

[Korrektur 831](../history/bundle-831-impact-contracts.md) erhält den erfolgreichen Klärungscommit aus 830 und korrigiert die 68 Fehler des offenen 21.j.W-Gates. Bestätigt bleiben 918/999; der vollständige Rest 21.j.W/R/C und 21.k.W/R/C behält IDs, Rollen und eigene Gates. Alle nachfolgenden Zielzähler benötigen diese Abnahmen.

## Erhaltener Verlauf und frühere Auftragsbindungen bis Bundle 790

Die folgenden früheren „aktuell/nächster/offen“-Aussagen beziehen sich jeweils
auf ihren damaligen Auftrag. Sie ersetzen nicht den folgenden zentralen
Fortschrittsblock. Fachliche Detailverträge bleiben gültig, soweit die aktive
Spezifikation sie nicht ausdrücklich ändert; Originalnachweise bleiben erhalten.

Detailentscheidungen für 17.l: [MERGE-WORK-627](decisions/merge-work-627.md) und [MERGE-CLI-633](decisions/merge-cli-633.md).
Die zweite Ergänzung bindet ausschließlich die öffentliche Übergabe an den vorhandenen nativen Writer; Produktzähler und Freigabegates bleiben im Klärungsstand unverändert.

OFF-PLAN-Auftrag: [Hostgrenze für identische Tests](decisions/test-host-once.md).

OFF-PLAN-Auftrag: [Beschleunigung des vollständigen Proposal-Dialogs](decisions/dialog-performance.md).

OFF-PLAN-Auftrag: [Remote-Testhosts und W/R/C-Abnahmen](decisions/remote-test-hosts-637.md).

OFF-PLAN-Ergänzung: [Hostdaten für lokale Testläufe](decisions/local-test-history-640.md).

Detailentscheidung für 18.a: [PROPOSAL-DATA-645](decisions/proposal-data-645.md).

Korrektur und ausdrückliche OFF-PLAN-Ergänzung: [Bundle 647 — 18.b.R/C und Control-Vollzugriff](../history/bundle-647-correction-and-access.md).

Korrektur des weiterhin offenen R/C-Rests: [Bundle 648 — Hostpool-Laufzeitschreiber](../history/bundle-648-host-history-writer.md).

OFF-PLAN-Bedienauftrag: [Expliziter Control-Budgetreset 661](decisions/control-budget-reset-661.md).

Detailentscheidung für 18.h: [REVIEW-START-662](decisions/review-start-662.md).

Detailentscheidung 18.i und ausdrückliche Control-Vorgaben: [PROPOSAL-REVIEW / CONTROL-DEFAULTS-666](decisions/review-decision-control-666.md).

Korrektur und vollständiger Rest: [Bundle 667](../history/bundle-667-control-defaults-correction.md).

Korrektur des Budgetstopps: [Bundle 668](../history/bundle-668-correction-budget-stop.md).

Proposal-Review-Korrektur und offener W/R/C-Rest: [Bundle 669](../history/bundle-669-proposal-review-correction.md).

Korrektur des exakten Commitumfangs: [Bundle 670](../history/bundle-670-proposal-scope-correction.md).

Korrektur der Review-Pfadübergabe und Beispielbindung: [Bundle 671](../history/bundle-671-proposal-review-path-correction.md).

Detailentscheidung für 18.j: [PROPOSAL-NEGATIVE-672](decisions/proposal-negative-672.md).

Korrektur des 18.j-Testadapters und vollständiger Rest: [Bundle 673](../history/bundle-673-negative-test-correction.md).

Detailentscheidung für 18.k: [PROPOSAL-APPLY-674](decisions/proposal-apply-674.md).

Korrektur des Laufprofils und vollständiger 18.k-Rest: [Bundle 675](../history/bundle-675-host-profile-correction.md).

Korrektur der Proposal-Schemata und Registrierungsabnahmen: [Bundle 676](../history/bundle-676-proposal-schema-correction.md).

Korrektur der Profilprüfung für angewendete Proposals: [Bundle 677](../history/bundle-677-proposal-profile-correction.md).

Korrektur der Ergebnisschema-Registrierung für Proposal Apply: [Bundle 678](../history/bundle-678-proposal-result-schema.md).

Unabhängige Katalogerwartung vervollständigt: [Bundle 679](../history/bundle-679-catalog-expectation.md).

Offene R/C-Korrektur nach erfolgreichem W: [Bundle 680](../history/bundle-680-proposal-apply-correction.md).

Korrektur der Prozessabbruchtests: [Bundle 681](../history/bundle-681-process-crash-deadline.md).

## Abgeschlossene OFF-PLAN-Folge: spekulative Testkopien

START/CONFIG/LIVE/MOVE ist im erfolgreichen Result von Bundle 696 vollständig
übernommen; MOVE.C wurde mit 8.901 bestandenen Tests committed. Darauf baut
der ausdrückliche Nutzerauftrag [SPECULATE-697](decisions/speculative-tests-697.md)
mit drei echten W/R/C-Ständen auf. Dieser Zielstand gilt erst nach dem eigenen
erfolgreichen Apply-Gate bis **SPECULATE.C**; die OFF-PLAN-Folge ist damit vollständig,
anschließend der unveränderte Produkt-Recovery-Rückbau. Produktzähler bleiben 762/918.

Korrektur nach fehlgeschlagenem W: [Bundle 698](../history/bundle-698-speculative-correction.md).
Bundle 697 erzeugte keinen Commit; dieser Fortschrittsblock ist weiterhin
der erst nach dem eigenen erfolgreichen Gate gültige Zielstand.

Fortsetzung nach bestätigtem W und fehlgeschlagenem R:
[Bundle 699](../history/bundle-699-speculative-ack-handshake.md).
W bleibt committed; ausschließlich der offene R/C-Rest wird korrigiert.
Die Zielwerte dieser Stage gelten weiterhin erst nach ihrem eigenen Gate.

## Aktuelle Produktfolge: Recovery zurückbauen

[RECOVERY-REMOVAL-006](decisions/recovery-removal-006.md) setzt die ausdrückliche
Nutzerentscheidung in Spezifikation 0.2.85 um. [18.s bis 18.x](milestones/M18.md#vorgezogener-umbau-nach-18k--recovery-removal-006)
werden unmittelbar nach abgeschlossenem 18.k.C und vor 18.l.W ausgeführt:
gemeinsame Prüfdienste, Schreibmarker/Receipts, normale Writer/Proposals,
Migration/Merge/Rooterzeugung, Recovery-/Restore-Workentfernung und abschließende
Format-/Git-/Integrationsabnahme. Das sind 18 neue Produktcommits.
SpecRoad bleibt bis zur ausdrücklichen Nutzerfreigabe unbenutzt.

Das aktuelle Spezifikations-/Planungsbundle ist genau ein OFF-PLAN-Commit
`RECOVERY-REMOVAL-PLAN-006` mit Nachricht
`docs(spec): Abbruchsperre und Recovery-Rueckbau vor 18.l planen`.
Es entfernt noch keinen Produktcode und schließt keine neue Produktposition.
Die historische Hauptlinien-Bundlekennung 681 bleibt im Fortschrittsblock;
die unabhängige Apply2-Übergabe heißt 006. Vorbereitet ist kein Apply-Erfolg.

OFF-PLAN-Nutzerauftrag: [Workerstandard12 und Control-Budgets20 — Bundle683](decisions/control-budget-20.md). Die Produktpositionen und der Recovery-Rückbau bleiben unverändert.

Korrektur und vollständiger OFF-PLAN-Rest: [Bundle 684 — Reset-Abnahme](../history/bundle-684-budget-reset-receipt.md).

Aktuelle vollständige Gruppe: [18.s — gemeinsame native Qualifikation, Bundle 700](../history/bundle-700-common-qualification.md). Die folgenden Zielwerte gelten erst nach dem erfolgreichen Gate dieser Stage; der Schreibmarker-/Abschlusswechsel folgt vollständig in 18.t.

[Korrektur 701](../history/bundle-701-remote-temp-monitor.md) setzt ausschließlich den offenen C-Rest fort; W/R sind durch das Result bestätigt. Die Zielwerte unten werden erst mit dem erfolgreichen C-Gate und Commit bestätigt.

OFF-PLAN-Korrektur ohne zusätzlichen Produktfortschritt: [Bundle 702 — ungestartete Scheduler-Folgetests](../history/bundle-702-scheduler-tail.md). Das erfolgreiche Result von Bundle 701 bestätigt 18.s.C; die nächste Produktposition bleibt 18.t.W.

Detailpräzisierung für 18.t: [WRITE-RECEIPTS-703](decisions/write-receipts-703.md). Die neue Belegstruktur ersetzt keine Produktfreigabe oder vorweggenommene Abnahme.

Aktuelle vollständige Gruppe: [18.t — Schreibmarker und normaler Abschluss, Bundle 703](../history/bundle-703-guarded-writer.md). Die unten stehenden Zielwerte gelten erst nach erfolgreichem Apply-Gate der jeweiligen Stage. Die folgenden vollständigen Integrationsgruppen bleiben offen.

Korrektur des vollständigen 18.t-Rests und ausdrückliche OFF-PLAN-Optimierungen: [Bundle 704](../history/bundle-704-writer-fixtures-test-overhead.md). Kein zusätzlicher Produktfortschritt; jeder Zielstand benötigt sein eigenes erfolgreiches Apply-Gate.

Nach erfolgreichem 18.t.W: [Korrektur 705](../history/bundle-705-native-validation-receipt.md) setzt den vollständigen offenen R/C- und TEST-OVERHEAD-Rest fort. Die Zielwerte gelten erst nach ihrem eigenen Apply-Gate.

18.t.R/C sind bestätigt. [Korrektur 706](../history/bundle-706-move-status-handshake.md) setzt ausschließlich den offenen TEST-OVERHEAD.W/R/C-Rest fort; kein zusätzlicher Produktfortschritt.

Ursprüngliche vollständige Gruppe: [18.u — normale Schreibadapter und Abbruchsperre, Bundle 707](../history/bundle-707-normal-write-adapters.md). Die Zielwerte dieser Stage gelten erst nach ihrem eigenen erfolgreichen Apply-Gate und Commit.

Aktuelle Korrektur des vollständigen offenen Restes: [Bundle 708](../history/bundle-708-normal-write-correction.md). Kein Commit aus Bundle 707 war erfolgreich.

Aktuelle Korrektur des vollständigen offenen Restes: [Bundle 709](../history/bundle-709-normal-write-worker-correction.md). Kein Commit aus Bundle 708 war erfolgreich.

Aktuelle Korrektur des vollständigen offenen Restes: [Bundle 710](../history/bundle-710-worker-proxy-join.md). Bundle 709 scheiterte beim Gatewayabschluss; kein Commit entstand.

Historische Korrektur: [Bundle 711](../history/bundle-711-native-collection-order.md). Bundle 710 scheiterte an der Host-Nachweisbindung; damals entstand kein Commit.

Historische Korrektur: [Bundle 712](../history/bundle-712-normal-read-mutex.md). Result 711 bestätigt 18.u.W und damit 769/918.

Historische Korrektur: [Bundle 713](../history/bundle-713-trace-writer-contract.md).

Abgeschlossene Korrektur: [Bundle 714 — 18.u.C](../history/bundle-714-completion-reader.md). Result 714 bestätigt 18.u.C mit 15.532 bestandenen Tests und Commit `6d11762a3df0b6a8435178eff2d26af270c286f8`; der technische Ausgangsstand ist sauber, 771/918.

Ausdrücklich bestätigte Fehlergarantie und ergänzende Feldbindungen für 18.v: [BOOTSTRAP-SNAPSHOT-715](decisions/bootstrap-snapshot-715.md). Result 714 bestätigt 18.u.C; der Klärungspräfix verändert keinen Produktzähler.

Ursprüngliche vollständige W/R/C-Gruppe: [Bundle 715](../history/bundle-715-snapshot-bootstrap.md). Die folgenden Zielwerte dieser Stage 18.v.C gelten erst nach ihrem eigenen erfolgreichen Apply-Gate und Commit; kein Dev-Test- oder Vollsuiteerfolg wird vorweggenommen.

Historische Korrektur: [Bundle 716 — vollständiger Rest 18.v.W/R/C](../history/bundle-716-snapshot-readers.md). Result 716 bestätigt 18.v.W, Commit `e0eebf6d4aa948ec6c59824416d07fc62df5c8fd`, und damit 772/918. R scheiterte anschließend mit drei Fehlern und 13.051 bestandenen Tests; C wurde nicht ausgebracht.

Abgeschlossene Korrektur: [Bundle 717 — Init-Abbruchoracles und vollständiger Rest 18.v.R/C](../history/bundle-717-bootstrap-failure-oracles.md). Das erfolgreiche Result mit SHA-256 `8597e7388a5ef318d44c5ae43772f07b1e3e5cae88318fec157ec2c73c8e2d32` bestätigt beide Commits und den sauberen Endstand; 774/918, zuletzt 18.v.C.

Ursprüngliche Infrastrukturfolge: [Bundle 718 — gebundene Dateilöschungen](../history/bundle-718-apply-deletion-contract.md). DELETE-CONTRACT.W/R/C erhalten getrennte Apply-Gates; der Produktzähler und die offene Position 18.w.W bleiben unverändert. Die unten angegebenen OFF-PLAN-Zielwerte gelten erst nach dem erfolgreichen Gate und Commit dieser Stage.

Aktuelle Korrektur: [Bundle 719 — Dateirechte der Löschfixtures](../history/bundle-719-deletion-fixture-modes.md). Result 718 bestätigt sieben Fehler im W-Gate und keinen Commit. Der vollständige Rest DELETE-CONTRACT.W/R/C bleibt mit getrennten Gates erhalten; die Zielwerte gelten erst nach dem jeweiligen erfolgreichen Commit.

Aktuelle Folge: [Bundle 720 — Recovery-Rückbau und Git-Wiederanlauf](../history/bundle-720-recovery-removal-git.md). Die folgenden Zielwerte gelten ausschließlich nach dem eigenen erfolgreichen Apply-Gate dieser Stage; alle späteren Stages bleiben bis dahin offen.

Historische Korrektur: [Bundle 721 — veraltete Recovery-CLI-Erwartungen](../history/bundle-721-partial-read-expectations.md). Sein Ausgangs-Result bestätigte keinen Commit.

Aktueller vollständiger Rest: [Bundle 722 — Recovery-Rückbau fortsetzen](../history/bundle-722-recovery-rest.md). Das Result von 721 bestätigt 18.w.W; 18.w.R/C und 18.x.W/R/C behalten ihre getrennten offenen Apply-Gates. Die folgenden Zielwerte gelten erst nach dem eigenen erfolgreichen Gate dieser Stage.

Aktuelle Korrektur: [Bundle 723 — Transportschemas und Lock-Regressionen](../history/bundle-723-transport-schema-lock-oracles.md). Bundle 722 scheiterte in 18.w.R ohne weiteren Commit; alle fünf offenen Stages werden mit getrennten Gates fortgeführt.

Aktuelle Korrektur nach bestätigtem 18.w.R: [Bundle 724 — Work-Prüfimport und Publikationsabweisung](../history/bundle-724-work-import-publication-oracle.md). 18.w.C und 18.x.W/R/C bleiben mit getrennten Gates offen; R wird nicht wiederholt.

Aktuelle Korrektur nach bestätigtem 18.w.C: [Bundle 725 — Git-Neubeginn-Testdaten](../history/bundle-725-git-restart-qualification.md). Der vollständige Rest 18.x.W/R/C erhält getrennte Gates; das erfolgreiche C wird nicht wiederholt.

Detailentscheidung: [AUTHORING-PROPOSAL-726](decisions/authoring-proposal-726.md).

Aktuelle Zielstände und bestätigte Quelle: [Bundle 726](../history/bundle-726-authoring-agents.md).

Stagegebundene Policy- und Gitabnahmen: [Bundle 729](../history/bundle-729-proposal-policy.md).

Korrektur nach bestätigtem W: [Bundle 730](../history/bundle-730-historical-proposal-policy.md). R/C bleiben bis zum jeweiligen erfolgreichen Gate offen; die folgenden Werte sind Stageziele.

Vollständige AI-Testeingabe im offenen R/C-Rest: [Korrektur 731](../history/bundle-731-proposal-confidence.md). Bundle 730 erzeugte keinen weiteren Commit; die Stageziele bleiben an ihre eigenen Gates gebunden.

Nach bestätigtem R: [Korrektur 732 — importfreie Authoring-Anfragen](../history/bundle-732-authoring-import.md) führt ausschließlich den offenen C-Rest fort. Bestätigt sind 788/918; die folgenden C-Zielwerte gelten erst nach dem eigenen erfolgreichen Gate.

Korrektur des Git-Scopes bei erfüllter Löschung: [Bundle 733](../history/bundle-733-uncommitted-deletion-scope.md). Bundle 732 brach vor dem Testgate ohne Commit ab; der vollständige C-Rest bleibt offen.

Native Laufzeit der Treiberregressionen: [Korrektur 734](../history/bundle-734-driver-test-runtime.md). Bundle 733 scheiterte im C-Gate an zwölf fehlenden Runtime-Imports; kein neuer Commit, vollständiger C-Rest erhalten.

Detailentscheidung für 18.o/18.p: [PROPOSAL-WORK-735](decisions/proposal-work-735.md).

Stagegebundene Quelle und Abnahmen: [Bundle 735](../history/bundle-735-proposal-work.md).

Vollständiger offener Proposal-Workrest: [Korrektur 736](../history/bundle-736-proposal-work-capabilities.md).

Nach bestätigtem 18.o.W: [Korrektur 737 — vollständiger R/C-Rest](../history/bundle-737-proposal-work-build.md).

Detailvertrag und vollständige Dialogabnahmen für 18.p: [PROPOSAL-DIALOG-738](decisions/proposal-dialog-738.md).

Stagegebundene Quelle und Abnahmen: [Bundle 738](../history/bundle-738-proposal-dialog.md).

Nach bestätigtem Klärungspräfix: [Korrektur 739 — vollständiger W/R/C-Rest](../history/bundle-739-proposal-dialog-schema.md).

Explizite OFF-PLAN-Übernahme: [Bundle 740 — Hostgrenze und Dialoglaufzeit](../history/bundle-740-host-once-dialog-performance.md).

Nach bestätigter Hostgrenze und Dialog-W: [Korrektur 741 — nativer Fehlervertrag](../history/bundle-741-dialog-error-contract.md) führt den vollständigen offenen Dialog-R/C-Rest fort.

Nach bestätigtem Dialog-R: [Korrektur 742 — sauberer C-Abschluss](../history/bundle-742-dialog-clean-whitespace.md) entfernt den Formatfehler; der vollständige C-Rest behält sein eigenes Apply-Gate. Die Zielwerte gelten erst nach dessen erfolgreichem Commit.

Detailentscheidung für 18.q/18.r: [RETURN-TRANSPORT-743](decisions/return-transport-743.md).

Vorbereitete Folge: [Bundle 743 — Rückexport und lokale Übernahme](../history/bundle-743-return-transport.md).

Korrektur und vollständiger offener Rest: [Bundle 744](../history/bundle-744-return-native-contract.md).

Nach bestätigtem Rückexport und Empfangs-W: [Korrektur 745](../history/bundle-745-return-replay-proof.md).
Die folgenden Zielwerte gelten ausschließlich nach dem erfolgreichen Apply-Gate und Commit dieser Stage.
Die Vollsuite und die getrennte Python-/Plattformmatrix bleiben für die Meilensteinfreigabe erforderlich.

Detailentscheidung für 19.a/19.b: [ANALYZER-CONTRACT-746](decisions/analyzer-contract-746.md).

Aktuelle Folge: [Bundle 746 — passive Analyzerwerte](../history/bundle-746-analyzer-values.md). Die Zielwerte gelten erst nach dem eigenen erfolgreichen Apply-Gate und Commit.

Aktuelle Detailklärung: [ANALYZER-OBSERVATION-747](decisions/analyzer-observation-747.md) für die vollständigen Gruppen 19.c/d.

Aktuelle Folge: [Bundle 747 — Subjects und Beobachtungen](../history/bundle-747-analyzer-observations.md). Die Zielwerte gelten erst nach dem jeweiligen erfolgreichen Apply-Gate und Commit.

Aktuelle Detailklärung: [ANALYZER-EVALUATION-748](decisions/analyzer-evaluation-748.md) für die vollständigen Gruppen 19.e/f.

Aktuelle Folge: [Bundle 748 — Reportpackages und lesende Auswertung](../history/bundle-748-analyzer-evaluation.md). Zielwerte gelten erst nach dem eigenen erfolgreichen Apply-Gate und Commit.

Aktuelle Detailklärung: [ANALYZER-CLI-749](decisions/analyzer-cli-749.md) für die vollständigen Gruppen 19.g/h.

Aktuelle Korrektur: [Bundle 753 — vollständige native Validierungsdaten](../history/bundle-753-native-validation-fixture.md). Bundle 752 bestätigte 19.g.W/R/C und 19.h.W; 19.h.R scheiterte an zwei unvollständigen Testaufbauten. Bestätigt sind 823/918; offen bleibt 19.h.R/C. Die folgenden Zielwerte gelten erst nach dem jeweiligen eigenen Apply-Gate und Commit.

Aktuelle Korrektur: [Bundle 756 — Analyseabdeckung](../history/bundle-756-analyzer-coverage-oracles.md). Bundle 755 scheiterte im Gate von 19.i.W an einer Listen-/Zähler-Erwartung; kein Commit entstand. Bestätigt bleiben 825/918. Der vollständige Rest 19.i.W/R/C und 19.j.W/R/C behält IDs, Rollen und eigene Gates. Die folgenden Zielwerte gelten jeweils erst nach erfolgreichem Gate und Commit.

Aktuelle Vorbereitung: [Bundle 757 — Sprachdistribution und Workerstart](../history/bundle-757-language-distribution-worker.md). Quelle bestätigt 831/918; nachfolgende Zielwerte gelten erst nach dem jeweiligen eigenen Apply-Gate. Offene plattformgebundene Freigaben bleiben ausdrücklich erhalten.

Korrektur nach bestätigtem 19.k.W/R/C: [Bundle 758 — Hostprofilgröße und vollständiger Workerrest](../history/bundle-758-host-forecast-storage.md). Bestätigt sind 834/918; 19.l.W wurde vor dem Teststart abgewiesen. Alle drei offenen IDs und Rollen bleiben erhalten. Die nachfolgenden Zielwerte gelten erst nach dem jeweiligen eigenen Apply-Gate und Commit.

Aktuelle Korrektur: [Bundle 759 — Worker-Pipes und Schreibschutz](../history/bundle-759-worker-pipe-write-guard.md). Das neue Result meldet fünf Fehler und 22081 bestandene Tests in 19.l.W, keinen neuen Commit. Bestätigt bleiben 834/918; alle drei offenen IDs und Rollen werden erhalten. Die folgenden Zielwerte gelten erst nach dem jeweiligen eigenen Apply-Gate und Commit.

Aktuelle Korrektur: [Bundle 760 — aktive Schreibschutzregressionen](../history/bundle-760-live-write-guard-binding.md). Das neue Result meldet vier fehlerhafte Regressionen und 22083 bestandene Tests in 19.l.W; kein neuer Commit. Bestätigt bleiben 834/918. Der vollständige Rest 19.l.W/R/C behält eigene Gates; Zielwerte gelten erst nach dem jeweiligen erfolgreichen Apply.

Aktuelle Korrektur: [Bundle 762 — passive Validierung](../history/bundle-762-passive-validation-project.md). Das Fehler-Result bestätigt keinen neuen Commit; 837/918 bleiben erreicht. Der vollständige offene Rest 19.m.W/R/C behält eigene Gates. Zielwerte gelten erst nach erfolgreichem Apply; 19.n bleibt offen.

Aktuelle Vorbereitung: [Bundle 763 — reale Referenzranglisten](../history/bundle-763-reference-ranking.md). Das erfolgreiche Quell-Result bestätigt 840/918. Der Zielstand 19.n.W gilt erst nach seinem eigenen Apply-Gate; die echte Runtime-Matrix für 19.n.R und die Folge bleiben offen.

Aktuelle Vorbereitung: [Bundle 764 — vollständige Referenz-Runtime-Matrix](../history/bundle-764-reference-runtime-matrix.md). Das erfolgreiche Quell-Result bestätigt 841/918. Jeder Zielstand 19.n.R/C benötigt sein eigenes Apply-Gate; alle fünf echten Runtimefälle sind verpflichtend.

Aktuelle Vorbereitung: [Bundle 765 — Text- und Scorepolicy](../history/bundle-765-text-and-score-policy.md). Das Quell-Result bestätigt 843/918. Die sechs vollständigen Zielstände 19.o/p.W/R/C behalten je ein eigenes Apply-Gate und alle fünf realen Runtimefälle; anschließend 19.q.W.

Aktuelle Korrektur und Folgegruppe: [Bundle 766 — Score-Rundung und Sprachvergleich](../history/bundle-766-score-roundoff-and-language-comparison.md). Bestätigt sind 847/918; 19.p.R/C bleibt der vollständige offene Rest, anschließend 19.q.W/R/C. Jede Stage behält ihr eigenes Gate und alle fünf tatsächlichen Runtimefälle.

Aktuelle Vorbereitung: [Bundle 767 — Sprachpolicy und Enginebindung](../history/bundle-767-language-policy-and-engine.md). Das Quell-Result bestätigt 852/918; sechs getrennte Zielstände 19.r/s.W/R/C mit eigenen Gates, danach 19.t.W.

## Nutzerauftrag vom 20. November: modulare Reviews und vorläufige Fortsetzung

[REPOSITORY-REVIEWS-768](decisions/repository-reviews-768.md) und
[Bundle 768](../history/bundle-768-repository-reviews.md) ersetzen die vorherige
nächste-19.t-Aussage ausdrücklich: nach REVIEWS.W/R/C folgt 19.u.W; danach
19.u–19.x, Rückkehr zu 19.t vor 19.y. Korpusreview, Herkunft/Nutzung und reale
Korpusabnahme bleiben offen. Die OFF-PLAN-Reviewgruppe zählt keine
Produktposition; 19.u wird ausschließlich nach seinem jeweiligen Gate gezählt. Die Zielwerte gelten erst nach dem eigenen Gate der jeweiligen
Stage. Allgemeine Tests, menschliche Befugnisse und Releasegates bleiben erhalten.

Bestätigte Basis: Result 773 schließt 19.v.W/R/C mit sauberem Commit ab. [Bundle 774](../history/bundle-774-analyzer-work-roundtrip.md) bereitet 19.w.W/R/C und 19.x.W/R/C mit getrennten Gates vor. Die Zielwerte gelten erst nach dem jeweiligen Gate und Commit; 19.t und menschliche Reviews bleiben vor 19.y erforderlich.

Aktuelle Detailentscheidung: [ANALYZER-WORK-774](decisions/analyzer-work-774.md) konkretisiert T.9.1 für 19.w/x; keine zusätzliche Produktposition oder menschliche Abnahme. Result 773 bestätigt inzwischen 19.v.W/R/C und 864/918. Die folgenden Stages gelten erst nach ihrem eigenen Apply-Gate.

## Aktueller Nutzerauftrag: technische M20-Arbeit vor menschlichen Abnahmen

[HUMAN-ACCEPTANCE-LAST-779](decisions/human-acceptance-last-779.md) erweitert die
bisherige Reihenfolgeentscheidung: zuerst die unabhängig vollständig abnehmbaren
technischen Gruppen, danach menschliche Abnahmen samt abhängigen Prüfungen und
abschließender Freigabe. Die verbindliche Folge steht im folgenden Block;
Voraussetzungen und unveränderte Abnahmen stehen in M19/M20. Der
[Nachweis zu Bundle 779](../history/bundle-779-human-acceptance-last.md) bindet die
erfolgreiche Basis 778. Produktstand 870/918 und sämtliche offenen Bewertungen
bleiben unverändert. Die Planumstellung zählt keine Produktposition.

Die [Vorbereitung von Bundle 780](../history/bundle-780-acceptance-inventory.md)
bindet 20.a an drei getrennte Apply-Gates; der belegte R-36-Rest von 20.c bleibt offen. Die folgenden Zielwerte
gelten erst nach dem jeweiligen erfolgreichen Commit; offene menschliche
Abnahmen und die noch ausstehende Releasefreigabe bleiben erhalten.

Die [Korrektur in Bundle 781](../history/bundle-781-negative-run-evidence.md)
ist für 20.a.R erfolgreich geprüft und committed. Die
[Scope-Korrektur in Bundle 782](../history/bundle-782-clean-stage-scope.md)
setzt ausschließlich das vollständige offene 20.a.C fort; seine Zielmarkierung
gilt erst nach dem eigenen erfolgreichen Gate und Commit.

Detailklärung für R-36 in 20.c: [APPROVAL-BINDING-783](decisions/approval-binding-783.md).
Der Klärungspräfix zählt keine Produktposition und erteilt keine Fachfreigabe.

[Bundle 784](../history/bundle-784-git-original-resources.md) setzt nach bestätigtem
Klärungspräfix und 20.c.W den vollständigen offenen Rest 20.c.R/C und 20.e.W/R/C
fort. Die folgenden Zielwerte gelten erst nach dem jeweiligen Apply-Gate.

## Normative Abnahmepräzisierung für 21.c

[PLAN-AUTHORING-798](decisions/plan-authoring-798.md) bindet bereits im Klärungsstand die folgenden vollständigen Abnahmen des bestehenden [21.c-Umfangs](milestones/M21.md#step-21-c). Voraussetzungen, Commit-IDs und Commit-Messages bleiben unverändert. W, R und C benötigen jeweils ihr eigenes erfolgreiches Apply-Gate vor dem Commit; dieser Text ist kein Ausführungs- oder Erfolgsnachweis.

**21.c.W:**

**Umfang:** Vollständiger zugeordneter Altumfang einschließlich nativer Roh-CLI, Historienreservierung, Fachgates und exakter gespeicherter Pläne gemäß [PLAN-AUTHORING-798](decisions/plan-authoring-798.md); plan create/update/remove und entry add/update/move/remove/check/uncheck samt gebundenem Change-Plan, Revision, Dry-run und passiver Commitmessage über den bestehenden Writer veröffentlichen.

**Verhaltensabnahme:** Echte native Writes und Dry-runs; genaue Vorher-/Nachherbytes, Requestbelege und erhaltene fremde Dateien. Abbruch bleibt normal gesperrt. Commitmessage enthält den Titel; kein Git-Schreibaufruf. Öffentliche Raw-/strukturierte Aufrufe, Originalimporte, Standard-/Requirementfreigaben, AI-Proposalumleitung und gespeicherte Pläne verwenden die vollständigen nativen Gates; ungültige Eingaben erzeugen keine Erfolgsaussage.

**21.c.R:**

**Umfang:** Planübergreifende Moves, vollständige Verweisanpassung, Kinderlöschung, concurrent source change, Idempotenz und reale Fehlerpunkte an den Markdownpublikationsgrenzen vervollständigen.

**Verhaltensabnahme:** Echte native Writes und Dry-runs; genaue Vorher-/Nachherbytes, Requestbelege und erhaltene fremde Dateien. Abbruch bleibt normal gesperrt. Commitmessage enthält den Titel; kein Git-Schreibaufruf. Öffentliche Raw-/strukturierte Aufrufe, Originalimporte, Standard-/Requirementfreigaben, AI-Proposalumleitung und gespeicherte Pläne verwenden die vollständigen nativen Gates; ungültige Eingaben erzeugen keine Erfolgsaussage. Sämtliche W-Oracles sowie die genannten Fehler-/Randfälle bleiben verpflichtend.

**21.c.C:**

**Umfang:** Gemeinsame Daten-/Policy-/Fehlerpfade für Plan- und Eintragsauthoring konsolidieren; keine fachliche Erweiterung, keine abgekürzten Prüfungen und kein Umschreiben historischer Belege.

**Verhaltensabnahme:** [Gemeinsame C-Abnahme](rules/C_Abnahme.md) vollständig; die gesamte unabhängige W/R-Pflichtmenge sowie Quellen-/Byte-/Status-/Seiteneffektoracles bleiben erhalten. Keine neuen Produktregeln in C.

## Fortschritt – einzige maßgebliche Planstelle

Bundle 798: [vollständiger Umfang und Nachweisgrenzen](../history/bundle-798-native-authoring.md).
Ziel dieser Stage **21.c.C**, erst nach ihrem eigenen Apply-Gate und Commit:
**897/996**, danach **21.d.W**. Ausgangsstand 894 bestätigt; Dev-Tests 0.

Korrektur der offenen Folge 20.f/20.g: [Bundle 786](../history/bundle-786-distribution-fixture.md). Zielwerte gelten erst nach dem jeweiligen erfolgreichen Apply-Gate.

Korrektur 20.g.C und nachfolgende Python-/Distributionsmatrix: [Bundle 787](../history/bundle-787-python-matrix.md). Zielwerte gelten erst nach dem jeweiligen erfolgreichen Apply-Gate.

Korrektur des vollständigen offenen Rests und der fehlenden Fixture-Diagnose: [Bundle 788](../history/bundle-788-nested-run-diagnostics.md). Apply-Abnahme bleibt erforderlich.

Korrektur der nativen Validierungsfälle und vollständiger Matrixrest: [Bundle 789](../history/bundle-789-validation-matrix.md). Die Zielzähler benötigen eigene Apply-Gates.

Prozess-/Journalreparatur des offenen C-Rests: [Bundle 790](../history/bundle-790-process-journal.md). W/R sind bestätigt; C benötigt sein eigenes Apply-Gate.

[Bundle 869](../history/bundle-869-legacy-cli-correction.md) bestätigt den committeden Klärungspräfix,
aber keinen R-Erfolg aus 868. Der vollständige Rest R/C wird korrigiert;
der folgende Zielstand 21.v.C gilt erst nach dessen eigenem erfolgreichen Gate.

[Bundle 870](../history/bundle-870-legacy-cli-correction.md) korrigiert den vollständig offenen
R/C-Rest nach dem Fehler-Result von 869. Kein Commit aus 869 ist erfolgreich;
der folgende Zielstand 21.v.C gilt erst nach dessen eigenem erfolgreichen Gate.

[Bundle 871](../history/bundle-871-legacy-cli-correction.md) erhält nach dem Fehler-Result von 870
den vollständigen R/C-Rest und korrigiert die belegten Testerwartungen.
Bestätigt bleiben 955/999; Ziel 21.v.C erst nach seinem eigenen Gate und Commit.

[Bundle 872](../history/bundle-872-current-integration-matrix.md) bestätigt 957/999 nach dem sauberen 871-Result.
Der folgende Zielstand 963/999 nach 21.x.C gilt erst nach dessen eigenem
erfolgreichen Apply-Gate und Commit; danach 21.y.W.

[Korrektur 873](../history/bundle-873-plan-matrix-work-continuation.md) bestätigt 21.w.W/R/C und 21.x.W,
damit **961/999**. Der vollständige Rest 21.x.R/C erhält eigene Gates;
der folgende Zielstand 21.x.C gilt erst nach seinem erfolgreichen Commit.

[Bundle 874](../history/bundle-874-final-preparation.md) bestätigt den sauberen Stand 963/999.
Der Zielstand 969/999 nach 21.z.C gilt erst nach dessen erfolgreichem
eigenem Apply-Gate und Commit; danach 20.i.W.

[Korrektur 875](../history/bundle-875-native-preparation-readers.md) erhält nach dem Fehler-Result von 874
den bestätigten Stand **963/999** und alle sechs offenen IDs/Rollen.
Native Requirement-Leser und die Trägerpfade der Revieweingänge werden
korrigiert. Der folgende Zielstand 969/999 nach 21.z.C gilt erst
nach dem eigenen erfolgreichen Apply-Gate und Commit; danach 20.i.W.

[Bundle 876](../history/bundle-876-standard-performance.md) bestätigt den sauberen Stand 969/999.
Der Zielstand 972/999 nach 20.i.C gilt erst nach dessen erfolgreichem
eigenem Apply-Gate und Commit; danach 20.j.W. Finale Ressourcenbelege bleiben offen.

[Korrektur 877](../history/bundle-877-native-measurement-invocation.md) erhält alle drei offenen IDs 20.i.W/R/C
nach vier Aufruffehlern ohne Commit. **969/999** bleiben bestätigt; die unten
vorbereitete Position 972/999 benötigt das eigene Gate von 20.i.C.
Fehlende native Profilfähigkeit bleibt offen; danach 20.j.W.

[Bundle 878](../history/bundle-878-low-resource.md) bestätigt den sauberen Stand 972/999.
Der Zielstand 975/999 nach 20.j.C gilt erst nach dessen eigenem erfolgreichen
Apply-Gate und Commit; danach 20.m.W. Finale Ressourcenbelege bleiben offen.

[Bundle 879](../history/bundle-879-low-resource-correction.md) bestätigt W und 973/999; R/C aus 878
blieben offen. Der vollständige korrigierte Rest hat eigene Gates. Die oben
angegebenen R/C-Zielstände sind weiterhin keine vorweggenommene Abnahme.

[Bundle 880](../history/bundle-880-low-resource-correction.md) führt nach fünf R-Fehlern und ohne weiteren
Commit den vollständigen Rest aus 879 fort; bestätigt bleiben W und 973/999.
R/C-Zähler und Markierungen sind ausschließlich Ziele ihrer eigenen Gates.

[Bundle 881](../history/bundle-881-low-resource-correction.md) führt nach zwei R-Fehlern und ohne weiteren
Commit den vollständigen Rest aus 880 fort; bestätigt bleiben W und 973/999.
Die Eingabe-/Work-Trennung der Fixture wird berichtigt; R/C bleiben eigene Gateziele.

[Bundle 882](../history/bundle-882-low-resource-correction.md) führt nach zwei R-Fehlern und ohne weiteren
Commit den vollständigen Rest aus 881 fort; bestätigt bleiben W und 973/999.
Der externe Bundle-Ausgabeaufruf wird berichtigt; R/C bleiben eigene Gateziele.

[Bundle 883](../history/bundle-883-release-candidates.md) bestätigt 20.j.R/C und **975/999**.
Die vollständige technische Kandidatengruppe 20.m erhält eigene W/R/C-Gates;
die folgenden Zielzähler gelten erst nach ihrem jeweiligen Commit. Danach 19.t.W
mit echten Sprachreviews und Herkunftsfreigabe; alle finalen Abnahmen bleiben offen.

[Bundle 889](../history/bundle-889-analyzer-scenarios.md) baut auf dem abgeschlossenen
19.t.C und den überprüften Originalen der eingefrorenen Ausgabe auf. Die folgenden
Zähler gelten jeweils erst nach dem eigenen erfolgreichen Apply-Gate und Commit.

[Bundle 890](../history/bundle-890-regression-offline.md) setzt nach dem bestätigten 20.b.C mit 20.d und 20.k fort. Jeder Planstand setzt sein eigenes erfolgreiches Apply-Gate voraus.

Die drei OFF-PLAN-Lizenzstufen nach 20.n.R führen ihre Verhaltenstests mit der Messausnahme aus [§2.5.9](../../../specification/SpecRoad_Spezifikation.md) aus. Die Endabnahme bleibt bei [20.n](milestones/M20.md#step-20-n).

[Bundle 903](../history/bundle-903-abschlusspruefung.md) bindet den Bericht von 20.n.R an den Kandidaten, die einzeln geprüften persönlichen Belege und die tatsächliche Testausführung.

Bundle 903 endete nach der Sammlung von 30.295 Tests vor deren Ausführung.
Das Laufprofil der fünf Testhosts benötigte 16.637.245 Byte bei einer Dateigrenze
von 16.000.000 Byte. Der letzte bestätigte Commit ist `20.n.W` (997/999).
Korrekturbundle 904 setzt ausschließlich `20.n.R` fort. Die verlustfreie
[Speicherung der Laufzeiten](../../Remote_Test_Hosts.md) benötigt mit
denselben Werten 12.720.439 Byte. Das Gate umfasst alle bisherigen Tests und
zwei zusätzliche Regressionen. Position 998 gilt erst nach dem erfolgreichen
Gate und Commit.

[Bundle 902](../history/bundle-902-abschlussnachweis.md) sammelt die erste Endbilanz in 20.n.W. Die Leistungsabnahme nach §14 und die ausdrückliche abschließende Benutzungsfreigabe sind offen.

[Bundle 900](../history/bundle-900-bedienabnahme.md) dokumentiert die persönliche Bedienabnahme am Stand von Bundle 899.

In Bundle 900 hat Apply `20.l.R` nach 9.119 bestandenen Tests als `a0f1cb90e` übernommen. Beim C-Gate fehlte die Bestätigung, dass eine spekulative Testkopie beendet war. Bundle 901 setzt bei `20.l.C` mit derselben Pflichtauswahl fort.

[Bundle 899](../history/bundle-899-plan-prerequisite-links.md) verlinkt Voraussetzungen innerhalb des exportierten HTML-Plans.

[Bundle 898](../history/bundle-898-plan-progress-summary.md) ergänzt die Kurzabfrage für Planfortschritt und Blocker.

[Bundle 897](../history/bundle-897-project-inspect.md) verbindet die Projektinspektion mit den nativen Prüfdiensten.

[Bundle 896](../history/bundle-896-plan-html.md) ergänzt vor der Durchsicht 20.l.R den Export nativer Implementierungspläne in HTML, Markdown, JSON, CSV, PDF und DOCX mit getrennten W/R/C-Gates.

[Bundle 891](../history/bundle-891-cli-hilfe.md) bereitet die öffentliche CLI-Hilfe in 20.l.W vor. Nach dem eigenen erfolgreichen Apply-Gate folgt 20.l.R mit menschlicher Durchsicht am lauffähigen Build.

[Bundle 893](../history/bundle-893-cli-hilfe.md) übernimmt Design 15 für die gesamte öffentliche CLI-Hilfe als OFF-PLAN-Änderung.

[Bundle 908](../history/bundle-908-planabschluss.md) dokumentiert den Abschluss des Implementierungsplans, die vorhandenen Messungen und die Entscheidung des Projektinhabers für `20.n.C`.

```yaml
plan_revision: 692
implementation_plan_commits_total: 999
implementation_plan_commits_completed: 999
last_completed_plan_commit: 20.n.C
next_plan_commit: null
priority_off_plan: null
next_off_plan_commit: null
last_completed_numbered_bundle: 908
implementation_state: completed
resource_measurement_policy: RESOURCE-FINAL-809
final_resource_acceptance: analyzer_passed
section14_plan_decision: duration_accepted_by_owner
section14_reference_targets: not_demonstrated
release_approved: false
prioritized_group_order: [21.a, 21.b, 21.c, 21.d, 21.e1, 21.e2, 21.f, 21.g, 21.h, 21.i, 21.j, 21.k, 21.l, 21.m, 21.n, 21.o, 21.p, 21.q, 21.r, 21.s, 21.t, 21.u, 21.v, 21.w, 21.x, 21.y, 21.z, 20.i, 20.j, 20.m, 19.t, 19.y, 20.b, 20.d, 20.k, 20.l, 20.n]
deferred_return_after: 20.m.C
deferred_plan_commits: []
deferred_review_module: language-corpus
deferred_acceptance_required_before: 19.y.W
deferred_acceptance_satisfied_by: 19.t.C
audit_followup_status: closed
next_audit_step: null
plan_setup_kind: OFF-PLAN
plan_setup_id: PLAN-SETUP
plan_setup_message: "docs(plan): add detailed SpecRoad WRC implementation plan"
```

Die ausdrücklich genehmigte [verlustfreie Aufteilung von 21.e](decisions/force-domains-812.md)
führt 21.e1 und 21.e2 mit eigenen vollständigen W/R/C-Folgen. Der Umfang und
alle alten Restfälle bleiben erhalten; Gesamtumfang jetzt **999** Positionen,
Das Quell-Result von Bundle 867 bestätigt **954** abgeschlossene Positionen einschließlich 21.u.C. Zielstand nach dem eigenen erfolgreichen Gate von **21.v.W**: **955** abgeschlossene; nächste Position **21.v.R**. Offene Produktlücken und finale Abnahmen bleiben im Plan.
Die normative Detailklärung steht in X.12.2; technische Umsetzung und
Apply-Abnahme bleiben eigene, nachfolgende Stages. 21.f folgt erst auf 21.e2.C.

[Bundle 812](../history/bundle-812-force-domains.md) enthält genau den Klärungspräfix und die vollständige fachliche
Gruppe 21.e1.W/R/C. Jeder Zielzähler wird erst durch das eigene erfolgreiche
Apply-Gate gültig; 21.e2 bleibt vollständig als nächster Rest erhalten.

## Meilensteinübersicht

| Nr. | Meilenstein | Schritte | Plan-Commits | Positionen |
|---:|---|---:|---:|---|
| 1 | [Projektgerüst und CLI-Grundlage](milestones/M01.md#m1) | 14 | 42 | 1–42 |
| 2 | [Kanonisches Datenmodell und Speicherung](milestones/M02.md#m2) | 17 | 51 | 43–93 |
| 3 | [Relationsgraph und fachliche Modellumfänge](milestones/M03.md#m3) | 11 | 33 | 94–126 |
| 4 | [SRX-Regelsprache, Profile und Validierung](milestones/M04.md#m4) | 18 | 54 | 127–180 |
| 5 | [Sichere Änderungen, Transaktionen und Recovery](milestones/M05.md#m5) | 22 | 66 | 181–246 |
| 6 | [Ressourcensparsame und fortsetzbare Verarbeitung](milestones/M06.md#m6) | 21 | 63 | 247–309 |
| 7 | [Authoring, Lebenszyklen und Relationsreviews](milestones/M07.md#m7) | 12 | 36 | 310–345 |
| 8 | [Abfragen, Traceability, Änderungsanalyse und Git-Vergleich](milestones/M08.md#m8) | 12 | 36 | 346–381 |
| 9 | [Produktkonfigurationen und Varianten](milestones/M09.md#m9) | 8 | 24 | 382–405 |
| 10 | [Baselines und unveränderbare Referenzstände](milestones/M10.md#m10) | 9 | 27 | 406–432 |
| 11 | [Dokumentmodell, Ansichten und Berichtserzeugung](milestones/M11.md#m11) | 18 | 54 | 433–486 |
| 12 | [Verifikation, Evidence und Quellcode-Traceability](milestones/M12.md#m12) | 20 | 60 | 487–546 |
| 13 | [Releases, Meilensteine, Aufgaben und Roadmap](milestones/M13.md#m13) | 8 | 24 | 547–570 |
| 14 | [Import und Export](milestones/M14.md#m14) | 15 | 45 | 571–615 |
| 15 | [Projektbundles und portabler Austausch](milestones/M15.md#m15) | 15 | 45 | 616–660 |
| 16 | [Schema- und Datenmigration](milestones/M16.md#m16) | 11 | 33 | 661–693 |
| 17 | [Semantischer Dreiwege-Merge](milestones/M17.md#m17) | 12 | 36 | 694–729 |
| 18 | [Proposals, Schreibschutz und kontrollierte KI-Bearbeitung](milestones/M18.md#m18) | 24 | 72 | 730–801 |
| 19 | [Analyzer-Schnittstelle und echte Spracherkennung](milestones/M19.md#m19) | 25 | 75 | 802–876 |
| 20 | [Gesamtabnahme und Release](milestones/M20.md#m20) | 14 | 42 | 877–918 |
| 21 | [Implementierungspläne und vollständige Integration](milestones/M21.md#m21) | 27 | 81 | 919–999 |
| **Gesamt** | **21 Meilensteine** | **333** | **999** | **1–999** |

## In Apply2 abgenommene Control-Erweiterung

[Control-Operations: Runtime-Voraussetzung und neun Control-Zustände](../../Control_Operations.md).
Die zwölf W/R/C-Commits sind über Dev2-Bundles 001–004 vollständig abgenommen.
Der [Ausführungsnachweis](../history/dev2-control-profiling-001-005.md) trennt den
erfolgreichen Repository-Stand von der noch offenen Control-Installation.
Produktfortschritt und Betriebsfreigaben bleiben unverändert.

## Manuelle Testoptimierung und Profiling

OFF-PLAN-Auftrag vom 10. November 2026:
[Testoptimierungen und Profiling mit sechs W/R/C-Abnahmen](../../Test_Optimization_Profiling.md).
Alle sechs Commits sind mit Dev2-Bundle 005 erfolgreich abgenommen; siehe
[Ausführungsnachweis](../history/dev2-control-profiling-001-005.md). Der Vergleich
der Vorher-/Nachher-Laufzeiten steht noch aus und wird ausdrücklich in 21.y vorbereitet und nach beauftragter Messung ausgewertet. Produktpositionen und Zähler
bleiben unverändert.

## Detaillierter Commitplan

Die Meilensteinlinks in der Übersicht öffnen die vollständigen W/R/C-Positionen. Ergänzende Abnahmen sind direkt beim jeweiligen Schritt verlinkt.


## Matrizen, Audit und Nachweise

- [Requirement-zu-Schritt-Matrix](matrices/Requirements.md)
- [Verifikationsregister](matrices/Verifikation.md)
- [Szenario-/E2E-Zuordnung](matrices/Szenarien.md)
- [Regressionen R-01 bis R-75](matrices/Regressionen.md)
- [Übernommene Übergabehinweise](matrices/Uebergabe.md)
- [Audit-Nacharbeiten](audit/Audit_Nacharbeiten.md)
- [Entscheidungen, Bundlehistorie und ergänzende Nachweise](../history/README.md)

Neue Berichte werden dort verlinkt; sie werden nicht erneut in diesen Einstieg kopiert.

<a id="m21"></a>[Meilenstein 21](milestones/M21.md#m21)

<a id="step-21-a"></a>[21.a](milestones/M21.md#step-21-a)

<a id="step-21-b"></a>[21.b](milestones/M21.md#step-21-b)

<a id="step-21-c"></a>[21.c](milestones/M21.md#step-21-c)

<a id="step-21-d"></a>[21.d](milestones/M21.md#step-21-d)

<a id="step-21-e"></a>[21.e](milestones/M21.md#step-21-e) · [21.e1](milestones/M21.md#step-21-e1) · [21.e2](milestones/M21.md#step-21-e2)

<a id="step-21-f"></a>[21.f](milestones/M21.md#step-21-f)

<a id="step-21-g"></a>[21.g](milestones/M21.md#step-21-g)

<a id="step-21-h"></a>[21.h](milestones/M21.md#step-21-h)

<a id="step-21-i"></a>[21.i](milestones/M21.md#step-21-i)

<a id="step-21-j"></a>[21.j](milestones/M21.md#step-21-j)

<a id="step-21-k"></a>[21.k](milestones/M21.md#step-21-k)

<a id="step-21-l"></a>[21.l](milestones/M21.md#step-21-l)

<a id="step-21-m"></a>[21.m](milestones/M21.md#step-21-m)

<a id="step-21-n"></a>[21.n](milestones/M21.md#step-21-n)

<a id="step-21-o"></a>[21.o](milestones/M21.md#step-21-o)

<a id="step-21-p"></a>[21.p](milestones/M21.md#step-21-p)

<a id="step-21-q"></a>[21.q](milestones/M21.md#step-21-q)

<a id="step-21-r"></a>[21.r](milestones/M21.md#step-21-r)

<a id="step-21-s"></a>[21.s](milestones/M21.md#step-21-s)

<a id="step-21-t"></a>[21.t](milestones/M21.md#step-21-t)

<a id="step-21-u"></a>[21.u](milestones/M21.md#step-21-u)

<a id="step-21-v"></a>[21.v](milestones/M21.md#step-21-v)

<a id="step-21-w"></a>[21.w](milestones/M21.md#step-21-w)

<a id="step-21-x"></a>[21.x](milestones/M21.md#step-21-x)

<a id="step-21-y"></a>[21.y](milestones/M21.md#step-21-y)

<a id="step-21-z"></a>[21.z](milestones/M21.md#step-21-z)

## Erhaltene Sprungmarken

Bestehende direkte Links führen weiterhin zum passenden Detailplan.

<a id="m1"></a>[Meilenstein 1](milestones/M01.md#m1)

<a id="m2"></a>[Meilenstein 2](milestones/M02.md#m2)

<a id="m3"></a>[Meilenstein 3](milestones/M03.md#m3)

<a id="m4"></a>[Meilenstein 4](milestones/M04.md#m4)

<a id="m5"></a>[Meilenstein 5](milestones/M05.md#m5)

<a id="m6"></a>[Meilenstein 6](milestones/M06.md#m6)

<a id="m7"></a>[Meilenstein 7](milestones/M07.md#m7)

<a id="m8"></a>[Meilenstein 8](milestones/M08.md#m8)

<a id="m9"></a>[Meilenstein 9](milestones/M09.md#m9)

<a id="m10"></a>[Meilenstein 10](milestones/M10.md#m10)

<a id="m11"></a>[Meilenstein 11](milestones/M11.md#m11)

<a id="m12"></a>[Meilenstein 12](milestones/M12.md#m12)

<a id="m13"></a>[Meilenstein 13](milestones/M13.md#m13)

<a id="m14"></a>[Meilenstein 14](milestones/M14.md#m14)

<a id="m15"></a>[Meilenstein 15](milestones/M15.md#m15)

<a id="m16"></a>[Meilenstein 16](milestones/M16.md#m16)

<a id="m17"></a>[Meilenstein 17](milestones/M17.md#m17)

<a id="m18"></a>[Meilenstein 18](milestones/M18.md#m18)

<a id="m19"></a>[Meilenstein 19](milestones/M19.md#m19)

<a id="m20"></a>[Meilenstein 20](milestones/M20.md#m20)

<a id="step-1-a"></a>[1.a](milestones/M01.md#step-1-a)

<a id="step-1-b"></a>[1.b](milestones/M01.md#step-1-b)

<a id="step-1-c"></a>[1.c](milestones/M01.md#step-1-c)

<a id="step-1-d"></a>[1.d](milestones/M01.md#step-1-d)

<a id="step-1-e"></a>[1.e](milestones/M01.md#step-1-e)

<a id="step-1-f"></a>[1.f](milestones/M01.md#step-1-f)

<a id="step-1-g"></a>[1.g](milestones/M01.md#step-1-g)

<a id="step-1-h"></a>[1.h](milestones/M01.md#step-1-h)

<a id="step-1-i"></a>[1.i](milestones/M01.md#step-1-i)

<a id="step-1-j"></a>[1.j](milestones/M01.md#step-1-j)

<a id="step-1-k"></a>[1.k](milestones/M01.md#step-1-k)

<a id="step-1-l"></a>[1.l](milestones/M01.md#step-1-l)

<a id="step-1-m"></a>[1.m](milestones/M01.md#step-1-m)

<a id="step-1-n"></a>[1.n](milestones/M01.md#step-1-n)

<a id="step-2-a"></a>[2.a](milestones/M02.md#step-2-a)

<a id="step-2-b"></a>[2.b](milestones/M02.md#step-2-b)

<a id="step-2-c"></a>[2.c](milestones/M02.md#step-2-c)

<a id="step-2-d"></a>[2.d](milestones/M02.md#step-2-d)

<a id="step-2-e"></a>[2.e](milestones/M02.md#step-2-e)

<a id="step-2-f"></a>[2.f](milestones/M02.md#step-2-f)

<a id="step-2-g"></a>[2.g](milestones/M02.md#step-2-g)

<a id="step-2-h"></a>[2.h](milestones/M02.md#step-2-h)

<a id="step-2-i"></a>[2.i](milestones/M02.md#step-2-i)

<a id="step-2-j"></a>[2.j](milestones/M02.md#step-2-j)

<a id="step-2-k"></a>[2.k](milestones/M02.md#step-2-k)

<a id="step-2-l"></a>[2.l](milestones/M02.md#step-2-l)

<a id="step-2-m"></a>[2.m](milestones/M02.md#step-2-m)

<a id="step-2-n"></a>[2.n](milestones/M02.md#step-2-n)

<a id="step-2-o"></a>[2.o](milestones/M02.md#step-2-o)

<a id="step-2-p"></a>[2.p](milestones/M02.md#step-2-p)

<a id="step-2-q"></a>[2.q](milestones/M02.md#step-2-q)

<a id="step-3-a"></a>[3.a](milestones/M03.md#step-3-a)

<a id="step-3-b"></a>[3.b](milestones/M03.md#step-3-b)

<a id="step-3-c"></a>[3.c](milestones/M03.md#step-3-c)

<a id="step-3-d"></a>[3.d](milestones/M03.md#step-3-d)

<a id="step-3-e"></a>[3.e](milestones/M03.md#step-3-e)

<a id="step-3-f"></a>[3.f](milestones/M03.md#step-3-f)

<a id="step-3-g"></a>[3.g](milestones/M03.md#step-3-g)

<a id="step-3-h"></a>[3.h](milestones/M03.md#step-3-h)

<a id="step-3-i"></a>[3.i](milestones/M03.md#step-3-i)

<a id="step-3-j"></a>[3.j](milestones/M03.md#step-3-j)

<a id="step-3-k"></a>[3.k](milestones/M03.md#step-3-k)

<a id="step-4-a"></a>[4.a](milestones/M04.md#step-4-a)

<a id="step-4-b"></a>[4.b](milestones/M04.md#step-4-b)

<a id="step-4-c"></a>[4.c](milestones/M04.md#step-4-c)

<a id="step-4-d"></a>[4.d](milestones/M04.md#step-4-d)

<a id="step-4-e"></a>[4.e](milestones/M04.md#step-4-e)

<a id="step-4-f"></a>[4.f](milestones/M04.md#step-4-f)

<a id="step-4-g"></a>[4.g](milestones/M04.md#step-4-g)

<a id="step-4-h"></a>[4.h](milestones/M04.md#step-4-h)

<a id="step-4-i"></a>[4.i](milestones/M04.md#step-4-i)

<a id="step-4-j"></a>[4.j](milestones/M04.md#step-4-j)

<a id="step-4-k"></a>[4.k](milestones/M04.md#step-4-k)

<a id="step-4-l"></a>[4.l](milestones/M04.md#step-4-l)

<a id="step-4-m"></a>[4.m](milestones/M04.md#step-4-m)

<a id="step-4-n"></a>[4.n](milestones/M04.md#step-4-n)

<a id="step-4-o"></a>[4.o](milestones/M04.md#step-4-o)

<a id="step-4-p"></a>[4.p](milestones/M04.md#step-4-p)

<a id="step-4-q"></a>[4.q](milestones/M04.md#step-4-q)

<a id="step-4-r"></a>[4.r](milestones/M04.md#step-4-r)

<a id="step-5-a"></a>[5.a](milestones/M05.md#step-5-a)

<a id="step-5-b"></a>[5.b](milestones/M05.md#step-5-b)

<a id="step-5-c"></a>[5.c](milestones/M05.md#step-5-c)

<a id="step-5-d"></a>[5.d](milestones/M05.md#step-5-d)

<a id="step-5-e"></a>[5.e](milestones/M05.md#step-5-e)

<a id="step-5-f"></a>[5.f](milestones/M05.md#step-5-f)

<a id="step-5-g"></a>[5.g](milestones/M05.md#step-5-g)

<a id="step-5-h"></a>[5.h](milestones/M05.md#step-5-h)

<a id="step-5-i"></a>[5.i](milestones/M05.md#step-5-i)

<a id="step-5-j"></a>[5.j](milestones/M05.md#step-5-j)

<a id="step-5-k"></a>[5.k](milestones/M05.md#step-5-k)

<a id="step-5-l"></a>[5.l](milestones/M05.md#step-5-l)

<a id="step-5-m"></a>[5.m](milestones/M05.md#step-5-m)

<a id="step-5-n"></a>[5.n](milestones/M05.md#step-5-n)

<a id="step-5-o"></a>[5.o](milestones/M05.md#step-5-o)

<a id="step-5-p"></a>[5.p](milestones/M05.md#step-5-p)

<a id="step-5-q"></a>[5.q](milestones/M05.md#step-5-q)

<a id="step-5-r"></a>[5.r](milestones/M05.md#step-5-r)

<a id="step-5-s"></a>[5.s](milestones/M05.md#step-5-s)

<a id="step-5-t"></a>[5.t](milestones/M05.md#step-5-t)

<a id="step-5-u"></a>[5.u](milestones/M05.md#step-5-u)

<a id="step-5-v"></a>[5.v](milestones/M05.md#step-5-v)

<a id="step-6-a"></a>[6.a](milestones/M06.md#step-6-a)

<a id="step-6-b"></a>[6.b](milestones/M06.md#step-6-b)

<a id="step-6-c"></a>[6.c](milestones/M06.md#step-6-c)

<a id="step-6-d"></a>[6.d](milestones/M06.md#step-6-d)

<a id="step-6-e"></a>[6.e](milestones/M06.md#step-6-e)

<a id="step-6-f"></a>[6.f](milestones/M06.md#step-6-f)

<a id="step-6-g"></a>[6.g](milestones/M06.md#step-6-g)

<a id="step-6-h"></a>[6.h](milestones/M06.md#step-6-h)

<a id="step-6-i"></a>[6.i](milestones/M06.md#step-6-i)

<a id="step-6-j"></a>[6.j](milestones/M06.md#step-6-j)

<a id="step-6-k"></a>[6.k](milestones/M06.md#step-6-k)

<a id="step-6-l"></a>[6.l](milestones/M06.md#step-6-l)

<a id="step-6-m"></a>[6.m](milestones/M06.md#step-6-m)

<a id="step-6-n"></a>[6.n](milestones/M06.md#step-6-n)

<a id="step-6-o"></a>[6.o](milestones/M06.md#step-6-o)

<a id="step-6-p"></a>[6.p](milestones/M06.md#step-6-p)

<a id="step-6-q"></a>[6.q](milestones/M06.md#step-6-q)

<a id="step-6-r"></a>[6.r](milestones/M06.md#step-6-r)

<a id="step-6-s"></a>[6.s](milestones/M06.md#step-6-s)

<a id="step-6-t"></a>[6.t](milestones/M06.md#step-6-t)

<a id="step-6-u"></a>[6.u](milestones/M06.md#step-6-u)

<a id="step-7-a"></a>[7.a](milestones/M07.md#step-7-a)

<a id="step-7-b"></a>[7.b](milestones/M07.md#step-7-b)

<a id="step-7-c"></a>[7.c](milestones/M07.md#step-7-c)

<a id="step-7-d"></a>[7.d](milestones/M07.md#step-7-d)

<a id="step-7-e"></a>[7.e](milestones/M07.md#step-7-e)

<a id="step-7-f"></a>[7.f](milestones/M07.md#step-7-f)

<a id="step-7-g"></a>[7.g](milestones/M07.md#step-7-g)

<a id="step-7-h"></a>[7.h](milestones/M07.md#step-7-h)

<a id="step-7-i"></a>[7.i](milestones/M07.md#step-7-i)

<a id="step-7-j"></a>[7.j](milestones/M07.md#step-7-j)

<a id="step-7-k"></a>[7.k](milestones/M07.md#step-7-k)

<a id="step-7-l"></a>[7.l](milestones/M07.md#step-7-l)

<a id="step-8-a"></a>[8.a](milestones/M08.md#step-8-a)

<a id="step-8-b"></a>[8.b](milestones/M08.md#step-8-b)

<a id="step-8-c"></a>[8.c](milestones/M08.md#step-8-c)

<a id="step-8-d"></a>[8.d](milestones/M08.md#step-8-d)

<a id="step-8-e"></a>[8.e](milestones/M08.md#step-8-e)

<a id="step-8-f"></a>[8.f](milestones/M08.md#step-8-f)

<a id="step-8-g"></a>[8.g](milestones/M08.md#step-8-g)

<a id="step-8-h"></a>[8.h](milestones/M08.md#step-8-h)

<a id="step-8-i"></a>[8.i](milestones/M08.md#step-8-i)

<a id="step-8-j"></a>[8.j](milestones/M08.md#step-8-j)

<a id="step-8-k"></a>[8.k](milestones/M08.md#step-8-k)

<a id="step-8-l"></a>[8.l](milestones/M08.md#step-8-l)

<a id="step-9-a"></a>[9.a](milestones/M09.md#step-9-a)

<a id="step-9-b"></a>[9.b](milestones/M09.md#step-9-b)

<a id="step-9-c"></a>[9.c](milestones/M09.md#step-9-c)

<a id="step-9-d"></a>[9.d](milestones/M09.md#step-9-d)

<a id="step-9-e"></a>[9.e](milestones/M09.md#step-9-e)

<a id="step-9-f"></a>[9.f](milestones/M09.md#step-9-f)

<a id="step-9-g"></a>[9.g](milestones/M09.md#step-9-g)

<a id="step-9-h"></a>[9.h](milestones/M09.md#step-9-h)

<a id="step-10-a"></a>[10.a](milestones/M10.md#step-10-a)

<a id="step-10-b"></a>[10.b](milestones/M10.md#step-10-b)

<a id="step-10-c"></a>[10.c](milestones/M10.md#step-10-c)

<a id="step-10-d"></a>[10.d](milestones/M10.md#step-10-d)

<a id="step-10-e"></a>[10.e](milestones/M10.md#step-10-e)

<a id="step-10-f"></a>[10.f](milestones/M10.md#step-10-f)

<a id="step-10-g"></a>[10.g](milestones/M10.md#step-10-g)

<a id="step-10-h"></a>[10.h](milestones/M10.md#step-10-h)

<a id="step-10-i"></a>[10.i](milestones/M10.md#step-10-i)

<a id="step-11-a"></a>[11.a](milestones/M11.md#step-11-a)

<a id="step-11-b"></a>[11.b](milestones/M11.md#step-11-b)

<a id="step-11-c"></a>[11.c](milestones/M11.md#step-11-c)

<a id="step-11-d"></a>[11.d](milestones/M11.md#step-11-d)

<a id="step-11-e"></a>[11.e](milestones/M11.md#step-11-e)

<a id="step-11-f"></a>[11.f](milestones/M11.md#step-11-f)

<a id="step-11-g"></a>[11.g](milestones/M11.md#step-11-g)

<a id="step-11-h"></a>[11.h](milestones/M11.md#step-11-h)

<a id="step-11-i"></a>[11.i](milestones/M11.md#step-11-i)

<a id="step-11-j"></a>[11.j](milestones/M11.md#step-11-j)

<a id="step-11-k"></a>[11.k](milestones/M11.md#step-11-k)

<a id="step-11-l"></a>[11.l](milestones/M11.md#step-11-l)

<a id="step-11-m"></a>[11.m](milestones/M11.md#step-11-m)

<a id="step-11-n"></a>[11.n](milestones/M11.md#step-11-n)

<a id="step-11-o"></a>[11.o](milestones/M11.md#step-11-o)

<a id="step-11-p"></a>[11.p](milestones/M11.md#step-11-p)

<a id="step-11-q"></a>[11.q](milestones/M11.md#step-11-q)

<a id="step-11-r"></a>[11.r](milestones/M11.md#step-11-r)

<a id="step-12-a"></a>[12.a](milestones/M12.md#step-12-a)

<a id="step-12-b"></a>[12.b](milestones/M12.md#step-12-b)

<a id="step-12-c"></a>[12.c](milestones/M12.md#step-12-c)

<a id="step-12-d"></a>[12.d](milestones/M12.md#step-12-d)

<a id="step-12-e"></a>[12.e](milestones/M12.md#step-12-e)

<a id="step-12-f"></a>[12.f](milestones/M12.md#step-12-f)

<a id="step-12-g"></a>[12.g](milestones/M12.md#step-12-g)

<a id="step-12-h"></a>[12.h](milestones/M12.md#step-12-h)

<a id="step-12-i"></a>[12.i](milestones/M12.md#step-12-i)

<a id="step-12-j"></a>[12.j](milestones/M12.md#step-12-j)

<a id="step-12-k"></a>[12.k](milestones/M12.md#step-12-k)

<a id="step-12-l"></a>[12.l](milestones/M12.md#step-12-l)

<a id="step-12-m"></a>[12.m](milestones/M12.md#step-12-m)

<a id="step-12-n"></a>[12.n](milestones/M12.md#step-12-n)

<a id="step-12-o"></a>[12.o](milestones/M12.md#step-12-o)

<a id="step-12-p"></a>[12.p](milestones/M12.md#step-12-p)

<a id="step-12-q"></a>[12.q](milestones/M12.md#step-12-q)

<a id="step-12-r"></a>[12.r](milestones/M12.md#step-12-r)

<a id="step-12-s"></a>[12.s](milestones/M12.md#step-12-s)

<a id="step-12-t"></a>[12.t](milestones/M12.md#step-12-t)

<a id="step-13-a"></a>[13.a](milestones/M13.md#step-13-a)

<a id="step-13-b"></a>[13.b](milestones/M13.md#step-13-b)

<a id="step-13-c"></a>[13.c](milestones/M13.md#step-13-c)

<a id="step-13-d"></a>[13.d](milestones/M13.md#step-13-d)

<a id="step-13-e"></a>[13.e](milestones/M13.md#step-13-e)

<a id="step-13-f"></a>[13.f](milestones/M13.md#step-13-f)

<a id="step-13-g"></a>[13.g](milestones/M13.md#step-13-g)

<a id="step-13-h"></a>[13.h](milestones/M13.md#step-13-h)

<a id="step-14-a"></a>[14.a](milestones/M14.md#step-14-a)

<a id="step-14-b"></a>[14.b](milestones/M14.md#step-14-b)

<a id="step-14-c"></a>[14.c](milestones/M14.md#step-14-c)

<a id="step-14-d"></a>[14.d](milestones/M14.md#step-14-d)

<a id="step-14-e"></a>[14.e](milestones/M14.md#step-14-e)

<a id="step-14-f"></a>[14.f](milestones/M14.md#step-14-f)

<a id="step-14-g"></a>[14.g](milestones/M14.md#step-14-g)

<a id="step-14-h"></a>[14.h](milestones/M14.md#step-14-h)

<a id="step-14-i"></a>[14.i](milestones/M14.md#step-14-i)

<a id="step-14-j"></a>[14.j](milestones/M14.md#step-14-j)

<a id="step-14-k"></a>[14.k](milestones/M14.md#step-14-k)

<a id="step-14-l"></a>[14.l](milestones/M14.md#step-14-l)

<a id="step-14-m"></a>[14.m](milestones/M14.md#step-14-m)

<a id="step-14-n"></a>[14.n](milestones/M14.md#step-14-n)

<a id="step-14-o"></a>[14.o](milestones/M14.md#step-14-o)

<a id="step-15-a"></a>[15.a](milestones/M15.md#step-15-a)

<a id="step-15-b"></a>[15.b](milestones/M15.md#step-15-b)

<a id="step-15-c"></a>[15.c](milestones/M15.md#step-15-c)

<a id="step-15-d"></a>[15.d](milestones/M15.md#step-15-d)

<a id="step-15-e"></a>[15.e](milestones/M15.md#step-15-e)

<a id="step-15-f"></a>[15.f](milestones/M15.md#step-15-f)

<a id="step-15-g"></a>[15.g](milestones/M15.md#step-15-g)

<a id="step-15-h"></a>[15.h](milestones/M15.md#step-15-h)

<a id="step-15-i"></a>[15.i](milestones/M15.md#step-15-i)

<a id="step-15-j"></a>[15.j](milestones/M15.md#step-15-j)

<a id="step-15-k"></a>[15.k](milestones/M15.md#step-15-k)

<a id="step-15-l"></a>[15.l](milestones/M15.md#step-15-l)

<a id="step-15-m"></a>[15.m](milestones/M15.md#step-15-m)

<a id="step-15-n"></a>[15.n](milestones/M15.md#step-15-n)

<a id="step-15-o"></a>[15.o](milestones/M15.md#step-15-o)

<a id="step-16-a"></a>[16.a](milestones/M16.md#step-16-a)

<a id="step-16-b"></a>[16.b](milestones/M16.md#step-16-b)

<a id="step-16-c"></a>[16.c](milestones/M16.md#step-16-c)

<a id="step-16-d"></a>[16.d](milestones/M16.md#step-16-d)

<a id="step-16-e"></a>[16.e](milestones/M16.md#step-16-e)

<a id="step-16-f"></a>[16.f](milestones/M16.md#step-16-f)

<a id="step-16-g"></a>[16.g](milestones/M16.md#step-16-g)

<a id="step-16-h"></a>[16.h](milestones/M16.md#step-16-h)

<a id="step-16-i"></a>[16.i](milestones/M16.md#step-16-i)

<a id="step-16-j"></a>[16.j](milestones/M16.md#step-16-j)

<a id="step-16-k"></a>[16.k](milestones/M16.md#step-16-k)

<a id="step-17-a"></a>[17.a](milestones/M17.md#step-17-a)

<a id="step-17-b"></a>[17.b](milestones/M17.md#step-17-b)

<a id="step-17-c"></a>[17.c](milestones/M17.md#step-17-c)

<a id="step-17-d"></a>[17.d](milestones/M17.md#step-17-d)

<a id="step-17-e"></a>[17.e](milestones/M17.md#step-17-e)

<a id="step-17-f"></a>[17.f](milestones/M17.md#step-17-f)

<a id="step-17-g"></a>[17.g](milestones/M17.md#step-17-g)

<a id="step-17-h"></a>[17.h](milestones/M17.md#step-17-h)

<a id="step-17-i"></a>[17.i](milestones/M17.md#step-17-i)

<a id="step-17-j"></a>[17.j](milestones/M17.md#step-17-j)

<a id="step-17-k"></a>[17.k](milestones/M17.md#step-17-k)

<a id="step-17-l"></a>[17.l](milestones/M17.md#step-17-l)

<a id="step-18-a"></a>[18.a](milestones/M18.md#step-18-a)

<a id="step-18-b"></a>[18.b](milestones/M18.md#step-18-b)

<a id="step-18-c"></a>[18.c](milestones/M18.md#step-18-c)

<a id="step-18-d"></a>[18.d](milestones/M18.md#step-18-d)

<a id="step-18-e"></a>[18.e](milestones/M18.md#step-18-e)

<a id="step-18-f"></a>[18.f](milestones/M18.md#step-18-f)

<a id="step-18-g"></a>[18.g](milestones/M18.md#step-18-g)

<a id="step-18-h"></a>[18.h](milestones/M18.md#step-18-h)

<a id="step-18-i"></a>[18.i](milestones/M18.md#step-18-i)

<a id="step-18-j"></a>[18.j](milestones/M18.md#step-18-j)

<a id="step-18-k"></a>[18.k](milestones/M18.md#step-18-k)

<a id="step-18-l"></a>[18.l](milestones/M18.md#step-18-l)

<a id="step-18-m"></a>[18.m](milestones/M18.md#step-18-m)

<a id="step-18-n"></a>[18.n](milestones/M18.md#step-18-n)

<a id="step-18-o"></a>[18.o](milestones/M18.md#step-18-o)

<a id="step-18-p"></a>[18.p](milestones/M18.md#step-18-p)

<a id="step-18-q"></a>[18.q](milestones/M18.md#step-18-q)

<a id="step-18-r"></a>[18.r](milestones/M18.md#step-18-r)

<a id="step-19-a"></a>[19.a](milestones/M19.md#step-19-a)

<a id="step-19-b"></a>[19.b](milestones/M19.md#step-19-b)

<a id="step-19-c"></a>[19.c](milestones/M19.md#step-19-c)

<a id="step-19-d"></a>[19.d](milestones/M19.md#step-19-d)

<a id="step-19-e"></a>[19.e](milestones/M19.md#step-19-e)

<a id="step-19-f"></a>[19.f](milestones/M19.md#step-19-f)

<a id="step-19-g"></a>[19.g](milestones/M19.md#step-19-g)

<a id="step-19-h"></a>[19.h](milestones/M19.md#step-19-h)

<a id="step-19-i"></a>[19.i](milestones/M19.md#step-19-i)

<a id="step-19-j"></a>[19.j](milestones/M19.md#step-19-j)

<a id="step-19-k"></a>[19.k](milestones/M19.md#step-19-k)

<a id="step-19-l"></a>[19.l](milestones/M19.md#step-19-l)

<a id="step-19-m"></a>[19.m](milestones/M19.md#step-19-m)

<a id="step-19-n"></a>[19.n](milestones/M19.md#step-19-n)

<a id="step-19-o"></a>[19.o](milestones/M19.md#step-19-o)

<a id="step-19-p"></a>[19.p](milestones/M19.md#step-19-p)

<a id="step-19-q"></a>[19.q](milestones/M19.md#step-19-q)

<a id="step-19-r"></a>[19.r](milestones/M19.md#step-19-r)

<a id="step-19-s"></a>[19.s](milestones/M19.md#step-19-s)

<a id="step-19-t"></a>[19.t](milestones/M19.md#step-19-t)

<a id="step-19-u"></a>[19.u](milestones/M19.md#step-19-u)

<a id="step-19-v"></a>[19.v](milestones/M19.md#step-19-v)

<a id="step-19-w"></a>[19.w](milestones/M19.md#step-19-w)

<a id="step-19-x"></a>[19.x](milestones/M19.md#step-19-x)

<a id="step-19-y"></a>[19.y](milestones/M19.md#step-19-y)

<a id="step-20-a"></a>[20.a](milestones/M20.md#step-20-a)

<a id="step-20-b"></a>[20.b](milestones/M20.md#step-20-b)

<a id="step-20-c"></a>[20.c](milestones/M20.md#step-20-c)

<a id="step-20-d"></a>[20.d](milestones/M20.md#step-20-d)

<a id="step-20-e"></a>[20.e](milestones/M20.md#step-20-e)

<a id="step-20-f"></a>[20.f](milestones/M20.md#step-20-f)

<a id="step-20-g"></a>[20.g](milestones/M20.md#step-20-g)

<a id="step-20-h"></a>[20.h](milestones/M20.md#step-20-h)

<a id="step-20-i"></a>[20.i](milestones/M20.md#step-20-i)

<a id="step-20-j"></a>[20.j](milestones/M20.md#step-20-j)

<a id="step-20-k"></a>[20.k](milestones/M20.md#step-20-k)

<a id="step-20-l"></a>[20.l](milestones/M20.md#step-20-l)

<a id="step-20-m"></a>[20.m](milestones/M20.md#step-20-m)

<a id="step-20-n"></a>[20.n](milestones/M20.md#step-20-n)

<a id="audit-nacharbeiten"></a>[Audit-Nacharbeiten](audit/Audit_Nacharbeiten.md#audit-nacharbeiten)

Off-Plan-Erweiterung: [CONTROL-HANDOFF-REBASE](../technical-notes/Handoff_Rebase.md); keine zusätzliche Produktposition.

Aktive Präzisierung für 18.g: [PROPOSAL-CHECK-657](decisions/proposal-check-657.md).

Korrektur des Hostprofileingangs und vollständiger offener Rest: [Bundle 727](../history/bundle-727-host-profile-storage.md).

Korrektur der Agententest-Aufträge und vollständiger offener Rest: [Bundle 728](../history/bundle-728-agent-request-binding.md).

Aktuelle Korrektur: [Bundle 775](../history/bundle-775-analyzer-correction-measurements.md)
setzt nach dem bestätigten Klärungscommit den vollständigen offenen 19.w/19.x-Rest
mit realen buildgebundenen Folgemessungen fort; Zielwerte gelten erst nach dem jeweiligen Apply-Gate.

Aktuelle Korrektur: [Bundle 776](../history/bundle-776-analyzer-resume-budget.md) erhält den vollständigen offenen 19.w/19.x-Rest nach dem Fehler-Result 775; jedes Ziel gilt erst nach seinem eigenen Apply-Gate und Commit.

Aktuelle Korrektur: [Bundle 777](../history/bundle-777-analyzer-resume-metrics.md) führt den vollständigen offenen 19.w/19.x-Rest aus Fehler-Result 776 fort; jedes Ziel gilt erst nach seinem eigenen Apply-Gate und Commit.

Aktuelle Korrektur: [Bundle 778](../history/bundle-778-analyzer-work-file.md) erhält den bestätigten 19.w.W-Commit und führt den vollständigen offenen 19.w.R/C- und 19.x.W/R/C-Rest fort.
