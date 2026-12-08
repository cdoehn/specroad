# PLAN-PROPOSALS-835 — gemeinsame gespeicherte Operationsfolge

Datum: 28. November 2026. Autorität: delegiert gemäß SPECROAD-DECISION-1,
2.4.1–2.4.3.1 und dem gebundenen Vertrag 4 mit freigegebener optionaler Klärung.

## Lücke und belegte Ausgangslage

Das saubere Result mit SHA-256
`ea793b3da039ac2b7b1dc9bf70e7c1b125cb988df8ebd69524fcc12b683b7803`
bestätigt Bundle 834 und 21.k.C, 924/999. SR-REQ-0761/0762 und X.8 fordern
Spec-only, Plan-only und gemeinsame Proposals. X.11.1 bindet bisher den einzelnen
nativen Planaufruf. `plan_source_operation.check_envelope` und
`plan_candidates.prepare` akzeptieren genau eine Planoperation; die Verkettung
vollständiger Träger und ihre Endmetadaten sind noch nicht festgelegt.

## Alternativen und Entscheidung

Getrennte Proposals würden die geforderte gemeinsame atomare Änderung und neue
gegenseitige Referenzen verhindern. Eine neue frei beschreibbare JSON-Schattenform
würde die Originalbytes und den bestehenden Writer umgehen. Gewählt wird die
kleinste Erweiterung: bestehende `plan_edit`-Intents in derselben geordneten
Change-Plan-Folge, exakt verkettete Inventare, ursprüngliche Dateiguards,
gemeinsame Endprüfung und einmalige Metadaten gemäß bestehender Policy.
Die normative Regel steht ausschließlich in X.11.1, die Abnahmen bei 21.l.

## Grenzen, Kompatibilität und Rücknahme

Der bestätigte Umfang bleibt unverändert; 21.l und 21.m werden nicht geteilt.
Einzeloperationen und historische Originale bleiben bytekompatibel. Es gibt
keine neue Schreibautorität, implizite menschliche Entscheidung, gelockerte
Sicherheit, neue Messung oder Budgetänderung. Die Erweiterung ist versioniert
und auf den noch offenen Proposalpfad begrenzt; eine spätere Revision erhält
bestehende gespeicherte Programme und Belege. Keine externen Tatsachen oder
persönlichen Einzelreviews werden vorausgesetzt oder behauptet.

## Nachweise

Vorbereitet werden positive native Spec-/Plan-/Mischfolgen einschließlich
neuer Referenzen, Mehrfachänderung derselben Projektion und einmaliger atomarer
Publikation; negativ gebrochene Vorherketten, deklarierte Fremdergebnisse,
ID-Wiederverwendung, offene Referenzen/Zyklen und veraltete Approvals. Explizites
Force behält negative Befunde und tatsächlichen Schreibzustand. Metadaten,
Vorher-/Nachherimpact und unveränderte Quellen sind unabhängige Oracles.
Die vollständige Umsetzung und jedes einzelne Apply-Gate stehen noch aus.
