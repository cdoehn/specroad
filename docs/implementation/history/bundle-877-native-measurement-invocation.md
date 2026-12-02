# Bundle 877 — native Aufrufbindung der Messadapter

Das native Fehler-Result vom 2. Dezember 2026 mit SHA-256
`021ab78838ca83916f4284540ce3b5030cb98e59fbb7d4caa57ee328ba784d4d`
belegt vier fehlgeschlagene und 8622 bestandene Tests im Gate von 20.i.W.
Bundle 876 erzeugte keinen Commit. Der bestätigte Stand bleibt 969/999
bei `2a4de2f2c9edcaebc37f0518a6806eba846fd857`; der erhaltene Arbeitsstand
enthält die gesamte W-Vorbereitung. Alle offenen IDs 20.i.W/R/C mit Rolle
`implementation` bleiben als exakter Korrekturpräfix erhalten.

Die vier Fehler betreffen validate-normal/-force und plan-write-normal/-force.
Der Messadapter übergab beiden nativen Befehlen `--resource-profile standard`,
obwohl deren registrierte CLI-Verträge diesen Schalter nicht anbieten.
Die Aufrufe scheiterten deshalb mit CORE_USAGE vor dem eigentlichen Handler.
Die lesenden Befehle mit deklarierter Profiloption funktionierten bereits.

Die Korrektur bindet die Aufrufe an die vorhandenen Befehlsverträge:

- Alle bisherigen nativen Operatoren, normalen und Force-Fälle sowie echten
  Writes bleiben vollständig erhalten. Profilfähige Reader bekommen weiterhin
  den expliziten Standard-Schalter. Validate und Planwrite benutzen den ganzen
  nativen Operationspfad ohne den nicht unterstützten Schalter.
- Diese beiden Fälle erhalten eine explizite maschinenlesbare Bindung mit
  angefordertem Standardprofil, unbekanntem wirksamen Profil und `verified=false`.
  `runtime_profile_unverified` verhindert einen gültigen Profilmessbefund;
  Originalausgaben und der tatsächliche erste Versuch bleiben erhalten.
  Ein angefordertes constrained-Profil wird nicht durch einen unprofilierten
  Lauf ersetzt. Der ältere 21.y-Messadapter erhält dieselbe Aufrufkorrektur
  und verweigert solche constrained-Aufträge vor Probes und Kindprozessen.
- R prüft diese Bindung erneut aus Plan und Originalen. Der vorhandene echte
  Collector-/Verifier-Test deckt jetzt neben Query auch Validate und Planwrite
  über die gebaute PYZ ab, einschließlich unveränderter Quellen und tatsächlichem
  Write. Vier native Artefakte und zwei kurze Pläne genügen. Die vollständige
  Normal-/Force-Matrix über die Moduldistribution bleibt ebenfalls Pflicht.
- C erhält dieselbe Reparatur in den bereits vorgesehenen Extraktionen.
  Die Funktions-ASTs und alle W/R-Testbytes bleiben zwischen R und C gleich.

Ein bloß registrierter neuer Core-Schalter würde keine wirksame Profilpolitik
beweisen. Statt diese API und ihre Sicherheits-/Ressourcenverträge innerhalb
einer Messadapterkorrektur zu erweitern, wird die fehlende Unterstützung als
offene technische Voraussetzung für 20.j/20.n sichtbar erhalten. Die bestehenden
normativen Profile und Grenzen bleiben unverändert. Unprofilierte Beobachtungen
ersetzen weder Standard- noch Constrained-Abnahme. Kein finales Requirement wird
akzeptiert; die vollständigen Originalnachweise am endgültigen Build bleiben
unter RESOURCE-FINAL-809 erforderlich. Große Referenzfixtures bleiben unverändert.

Die gesamte offene Gruppe wird fortgeführt, keine erfolgreiche Stage wiederholt,
keine ID oder Rolle ausgelassen. Es gibt keinen neuen Klärungspräfix. Der nächste
reguläre Schritt bleibt 20.j.W. Diese Übergabe konzentriert sich auf den belegten
Fehler und alle davon abhängigen Zustände; die folgende Low-Resource-Gruppe wird
nicht als fertig behauptet. Zielstände 970–972/999 gelten jeweils erst nach dem
eigenen erfolgreichen Apply-Gate und Commit.

Dev hat keine Verhaltenstests oder Referenzmessungen ausgeführt. Statische
Analyse, Syntax, reine Collection und native Bundleprüfung ersetzen deren
Abnahme nicht. Alle bisherigen Test-IDs, Originalassertionen, Pflichtprüfungen
und historischen Messbelege bleiben erhalten. Jede Stage bekommt ihre eigene
begründete Pflichtauswahl zusätzlich zur fälligen N=3-Gruppe.
