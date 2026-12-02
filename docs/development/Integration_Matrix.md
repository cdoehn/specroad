# Aktuelle technische Integrationsmatrix

`verification/integration_matrix.json` bindet die 87 Regressionen und acht
neuen E2E-Szenarien an exakte native Testidentitäten. Das unabhängige Sollinventar
steht in `verification_support.integration_contract`. Ganze benannte Familien
schließen sämtliche aktuell gesammelten Parametervarianten ein. Der bestehende
R-01–R-47-Vertrag bleibt zusätzlich unverändert und darf nicht verkürzt werden.

`required_integration_plan` bereitet nur den nativen Pflichtplan vor. Erst
Apply führt dessen Vereinigung mit der fälligen gefilterten N=3-Gruppe aus.
Pflichtfälle überstimmen Filter und Rotation; Überschneidungen laufen einmal.
Collection, Zuordnungen und ein erfolgreicher früherer Build sind keine neue
Ausführung. Neue/geänderte Testdateien und Helferverbraucher bleiben ebenfalls
verpflichtend; die Matrix ersetzt nicht die allgemeine Testauswahlpolicy.

Die vorhandenen Abnahmeberichte erhalten ein additives Feld
`integration_matrix`. Historische Projekte ohne Matrix liefern dort `null`.
Die vollständige Abnahme validiert ihren einen Originalreport; die Apply-
Abnahme verwendet ausschließlich ihr zuvor unabhängig verifiziertes Gate.
Jeder Fall enthält ausgeführte und fehlende Identitäten, echte Outcomes und
die aktuellen Quell-/Spec-/Katalog-/Collection-/Reportbindungen. `passed`
bedeutet nur vollständig bestandene gebundene technische Testmenge. `partial`
bezeichnet eine teilweise ausgeführte Menge, `open` fehlende Ausführung;
negative, alte oder ungültige Evidenz bleibt `failed`, `stale` oder `invalid`.

`all_technical_cases_passed` ist keine vollständige Requirement-, Suite- oder
Releasefreigabe. Menschliche Reviews, originale fachliche Abnahmen und finale
CPU-/RSS-Nachweise behalten ihre eigenen bestehenden Verträge und bleiben im
technischen Bericht `not_evaluated`. Einzelne Katalogfälle bleiben unabhängig
davon als teilweise implementiert oder offen ausgewiesen. Originalbelege
verschiedener Builds werden nicht zu einem gemeinsamen Erfolg verrechnet.

Die Python-Matrix führt reale CPython-3.10–3.14-Interpreter und beide tatsächlich
gebauten Distributionen aus. Sie prüft deren Originalbytes, isolierte Prozesse,
Offline-Grenzen, Plan-/JSON-/Force-Wirkungen, Relokation, neue Umgebungen ohne
Pip, echte angebotene Sprachadapter, vollständige Work-Fortsetzung und den
nativen PatchHarbor-Transport. Synthetische Hostentscheidungen dieser Tests
werden ausdrücklich nicht als menschliche Produktfreigaben ausgegeben.
