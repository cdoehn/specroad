# Ressourcenbeobachter v3

Der äußere GNU-time-Prozess startet den Analyzer-Elternprozess. Dieser startet
den zweiten GNU-time-Prozess, der den Analyzer-Worker ausführt. Eine neue PID
kann vor `exec()` noch den Prozessnamen ihres Elternprozesses tragen. Der
Beobachter bestimmt die Rolle deshalb aus der beobachteten Elternkette. Vor
der Zuordnung einer RSS-Probe prüft er Eltern-PID und Startzeit erneut.
Das Endinventar muss mit den Selbstmeldungen der beiden Analyzer-Prozesse und
den beiden GNU-time-Berichten übereinstimmen.

`prepare.py.gz`, `parent.py.gz` und `worker.py.gz` stammen aus
`../measured_v1/`. Frühere Rohdaten und ihre Auswertung bleiben ihrer
ursprünglichen Beobachterversion zugeordnet.
