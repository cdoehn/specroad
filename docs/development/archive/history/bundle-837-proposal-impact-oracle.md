# Bundle 837 — Impactvergleich der gemeinsamen Proposalanwendung

28. November 2026. Das native Result
`059971d7e5203098fab95748cb0b06e790d17100a18648e7fc4c3d58cda13508`
bestätigt **21.l.W** als Commit
`f15d1798502276c4f2dd8c8d540d7f1b63cb563f` mit **26.599 bestandenen Tests**.
Damit sind **925/999** Produktpositionen bestätigt. **21.l.R** scheiterte danach
mit **einem Fehler und 26.785 bestandenen Tests**; C wurde nicht ausgeführt.
Die R-Zielcheckliste im erhaltenen Arbeitsstand belegt keinen erfolgreichen
R-Commit. Der vollständige Snapshot entspricht dem angekündigten R-Zustand.

Der Fehler liegt im bestehenden Verhaltenstest
`test_same_joint_write_has_expected_preview_and_actual_postwrite_impact`:
Er verlangt `sources` auch in der Vorschau. Der vorhandene Vertrag besitzt
zwei Hashdomänen: `inputs` bindet in beiden Berichten die vollständigen
semantischen Graphwerte; `sources` bindet zusätzlich die physischen Original-
und Zieldateien des tatsächlichen Writers. Der normale Vorschaupfad über
`_target_checks._describe` liefert diesen zusätzlichen Dateibericht nicht.
Dies ist weder ein fehlgeschlagener Write noch eine normative Spezifikationslücke.

Die Reparatur vergleicht die gemeinsamen `inputs` und prüft beide Hashdomänen
zusätzlich gegen unabhängig eingelesene Vorher-/Nachherinventare: sortierte
Artefaktwerte sowie Dateipfade und SHA-256 der Originalbytes. Beide Bindungen
müssen die tatsächliche Änderung zeigen. Vorschau und Publikation behalten
die identischen vollständigen Impacttreffer für Plan und Eintrag. Vollständigkeit,
Vergleichsbasis und der schreibfreie Dry-run werden ausdrücklich geprüft.
Der echte native Review-/Apply-Pfad und alle anderen bestehenden Oracles
bleiben erhalten. Produktcode und Berichtformat werden hierfür nicht geändert.

Das Bundle setzt ausschließlich den vollständigen offenen Rest **21.l.R**,
**21.l.C** mit den ursprünglichen IDs, Rollen `implementation`, Nachrichten,
Abnahmen und separaten Gates fort. Die bereits erfolgreichen Klärungs- und
W-Commits werden nicht wiederholt. `correction_of` bindet genau R/C des Plans
`cbc242ab14ba265a61767285bde94103e6fbc443a263638f30f9ec2e3a513e30`.
Alle Vorherbytes kommen aus dem neuen Result; sämtliche uncommitteten
R-Änderungen gehören weiter zum ersten Commit-Scope. C erhält dieselben
Testbytes und die vollständige ursprüngliche strukturelle Bereinigung.

Alle ursprünglichen Pflichtauswahlen, Test-IDs und Nummern bleiben erhalten;
der fehlgeschlagene Test ist in beiden Gates ausdrücklich verpflichtend.
Dev führt keine Testkörper, Fixtures oder Test-Unterprozesse aus. Statische
Prüfung, reine Collection und native Paketvalidierung sind keine bestandene
Verhaltensabnahme. Erst das jeweilige Apply-Gate erlaubt den R- beziehungsweise
C-Commit und die Zielzähler **926/927**. Danach folgt unverändert **21.m.W**
als Beginn der vollständigen Mergegruppe. Keine Planaufteilung oder neue
Klärung wird eingeführt. Die Spezifikation 0.2.111 und aktiven Hashbindungen
bleiben unverändert. Finale Ressourcenmessungen, gemeinsame Integration und
menschliche Abnahmen bleiben offen.
