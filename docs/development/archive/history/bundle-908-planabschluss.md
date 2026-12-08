# Bundle 908 · Planabschluss 20.n.C

Am 8. Dezember 2026 hat der Projektinhaber die beobachteten Laufzeiten für den Abschluss des Implementierungsplans akzeptiert und die restliche §14-Messreihe beendet. Die Entscheidung gilt für diesen Kandidaten und für `20.n.C`. Das funktionale Apply-Gate entscheidet über den Commit. Der zugehörige Apply-Bericht enthält die ausgeführten Tests und ihre Ergebnisse.

| Gegenstand | Befund |
|---|---|
| Produkt-Core | `112275dd2b4b7db0a726414721c3273d7c6e579c1057fadc108182cb7d5b7139` |
| Lokal geprüfter Kandidat | `138a1c020b4091b0e53f5725de760931aa1387198a8f1c04c1994d51a6e44d15` |
| Analyzer T.10 | Bestanden. Fünf Messläufe mit je 1.000 Texten nach dem Warm-up. Median 6,72 s CPU und 6,75 s Wallzeit. Konservative RSS-Obergrenze 364,4 MiB bei erlaubten 512 MiB. |
| Referenzmatrix §14 | 60 Kombinationen. Zwei native Prüfberichte sind ungültig. Eine weitere Kombination (`plans-overlap`, CPython 3.14, Modul) wurde auf Wunsch des Projektinhabers abgebrochen. 57 weitere wurden nicht begonnen. |
| Qualifizierte Zielverfehlung | `version` im sparsamen Profil, CPython 3.14 als Modul, benötigte im Median 0,210 s CPU bei einem Ziel von höchstens 0,200 s. |
| Validierung | Der Warm-up im kleinen Standardprofil dauerte 74,21 s. Für diese Kombination liegt kein gültiger Median vor. Der Funktionslauf `validate` im sparsamen Profil endete mit Exit 1 und der Diagnose `validation_gate_discovery_failed`. |

[Gebundene Entscheidung](../../../verification/fixtures/final-acceptance/section14-plan-decision.json) · [Native Prüfberichte und Kandidatenbindungen](../../../verification/fixtures/final-acceptance/inputs.json)

Der Plan umfasst mit dem erfolgreichen C-Commit 999 abgeschlossene Positionen. Für eine Produktfreigabe bleiben die §14-Referenznachweise, der dokumentierte Funktionsfehler und die offenen Abnahmen gesondert zu behandeln. Für 14 manuelle Fälle fehlt eine Abnahme am aktuellen Core. Der Auftrag für `20.n.C` sieht keine Veröffentlichung und keinen Versions-Tag vor.
