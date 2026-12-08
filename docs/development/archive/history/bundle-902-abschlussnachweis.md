# Bundle 902 · Erste Abschlussbilanz

Bundle 901 bestätigte `20.l.C` mit 8.996 bestandenen Tests. Das zugehörige Result hat den SHA-256 `5e544ef74ba6457e80c102a5e0fb38732e180eb92438db04178ff34712542145`. Der Ausgangsstand umfasst 996 von 999 Planpositionen. Die folgende Position 997 zählt erst mit dem eigenen erfolgreichen Apply-Gate und Commit von `20.n.W`.

Der Abschnitt `final_behavior` im nativen Apply-Abnahmebericht ordnet die tatsächlich ausgeführten Tests jeder Anforderung, ihrem primären Testfall und ihrer Verifikation zu. Die Evidence-ID verbindet den SHA-256 der Originalbeobachtungen mit dem Testfall. Teilweise ausgeführte Fälle, die TD-001-Ausnahmen und die ausstehenden Einzelabnahmen bleiben sichtbar. Die gebundenen Szenario- und Integrationsmatrizen enthalten die einzelnen Ergebnisse. Derselbe Bericht verzeichnet den Stand des Kandidaten, der Ressourcenmessungen und der Originalreviews.

## Gemessener Gegenstand

Der nativ geprüfte Kandidat für 0.2.0 hat den SHA-256 `9ba8909c1f1857d222f345843fff19888efef845a4e1f1e427ee0ea5050d6885`. Der Core-Build `8a0d320e09693d48f535e32c4753794c3446b729300ea10ff2a51ebf601f8a79` entspricht dem persönlich geprüften Bedienstand aus Bundle 900. Der Bericht weist die Prüfung des Sprachkorpus und die persönlichen Belege für die Bedienfälle SR-TC-0181, SR-TC-0186 und SR-TC-0187 einzeln aus.

Der T.10-Referenzlauf mit 1.000 Texten unter CPython 3.14.7 bestand. Nach dem Warm-up wurden fünf Messläufe durchgeführt. Die maximale CPU-Zeit betrug 6,88 Sekunden, die konservative RSS-Obergrenze 382.214.144 Bytes. Die Belege unter `verification/fixtures/analyzer-resources-builds/` gehören zu diesem Core und zum ausgeführten ABI-Paket.

## Offene Freigabekriterien

Auf dem kleinen §14-Referenzprojekt mit 1.000 Artefakten, 5.000 Beziehungen und 10 MiB schloss die normale Validierung im Modulbetrieb unter CPython 3.14.7 fachlich mit Exit 0 ab. Der Warm-up benötigte 74,34 Sekunden. Die Messreihe wurde wegen gleichzeitig beobachteter CPU-Aktivität als ungültig eingestuft. Ein belastbarer Median zum Grenzwert von 2 Sekunden fehlt. Der native Prüfausgang und die Bindungen der Einzelbeobachtungen stehen unter `verification/fixtures/final-acceptance/`. Die übrigen Messkombinationen sind offen.

`final_resource_acceptance` bleibt offen. Der Leistungsbefund und die übrigen persönlichen Nachweise sind vor dem Abschluss zu behandeln. Die bereits bestätigte Bedienprüfung behält ihren dokumentierten Umfang. Eine ausdrückliche Benutzungsfreigabe steht am Ende der vollständigen Abnahme.
