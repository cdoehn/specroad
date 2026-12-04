# Bundle 889 – Analyzermatrix und fachliche Abnahmen

Das saubere Result von Bundle 888 (SHA-256 `54f73d4eb640176022b27e3ef838bbea67288d86de6816903eba6a2d81d4e699`) bestätigt 19.t.R/C mit 8489 und 8338 ausgeführten Tests. Die freigegebene MIT-Korpusausgabe hat SHA-256 `663ece2b09ae0860caeaa78cb623dc7e8306ad6349f8bf64f9a90257f0e76aba`. Im Original von 19.t.C waren alle 180 langen Fälle korrekt. Bei den 45 kurzen Fällen waren 32 korrekt und 13 unbestimmt. Das aktuelle Gate prüft dieselben Texte erneut. RESOURCE-FINAL-809 verlangt den CPU-/RSS-Nachweis am endgültigen Build in 20.n. Die technische Laufzeitmatrix allein erteilt keine Releasefreigabe.

19.y.W führt denselben eingefrorenen Satz von 225 Texten mit dem realen Adapter jeder der fünf unterstützten CPython-Minorversionen aus. Der separat gebaute Core und das passende Zusatzpaket müssen denselben Build haben. Das Gate umfasst die Core-, Plan-/JSON-/Force-, Sprach-, Ressourcenverhaltens- und Fortsetzungsfälle.

19.y.R prüft das Verhalten des eigenständigen Core mit fehlender Engine auf jeder ABI. Alle zu R-48 bis R-75 und SR-VER-0047 bis 0050 gehörenden nativen Testidentitäten sind Pflicht. Fehlende Wheels, Modellfehler und unvollständige Fortsetzungen sind beobachtbare Fehlerfälle.

19.y.C bündelt den Aufbau der geprüften Offlineinstallationen pro ABI. Der Test mit verändertem Modell verwendet ein eigenes Verzeichnis. Eingaben, separate Prozesse, Paketprüfungen, Fehleroracles und das Pflichtgate aus R bleiben erhalten.

20.b.W verbindet alle 54 öffentlichen Szenariowege mit ihren SR-E2E-Identitäten und den genauen SR-TC-Mindestumfängen aus § 15.6. Jede benötigte native Testidentität wird pro Gate einmal ausgewählt. Die Auswertung weist offene menschliche Anteile und fehlende Beobachtungen aus.

20.b.R prüft fehlende, veraltete, negative und nicht zugelassene Nachweise. Für jede Szenariokette bleiben die konkreten Tests und die exakten nichtautomatisierten Teile sichtbar.

20.b.C bündelt die gemeinsame Auswertung der nativen Beobachtungen und die kleinen Szenariofixtures. Die öffentlichen Abläufe, Pflichtumfänge und Fehleroracles aus W/R werden erneut ausgeführt.
