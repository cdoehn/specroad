# Bundle 870 — vollständiger Korrekturrest 21.v.R/C nach 869

2. Dezember 2026. Maßgeblich ist das native Fehler-Result
`b262baccfbc96863c0a2566104a95c4344dc40512234a3f5da88eeaa54ef0ad3`.
Bundle 869 hat keinen Commit erzeugt: 21.v.R scheiterte mit 19 gemeldeten
Fehlern bei 28.230 bestandenen Tests nach 4.997,22 Sekunden. 21.v.C wurde
nicht installiert. Die vorbereiteten Zielmarkierungen sind kein erfolgreicher
Abnahmenachweis. Bestätigt bleiben 955/999 Produktpositionen bis 21.v.W.
Der bereits committete Klärungspräfix LEGACY-CLI-868 bleibt mit
`e2ae1e989bcb7773ca542466ed7e327da6a744b2` erhalten und wird nicht wiederholt.

Die vollständigen offenen IDs 21.v.R und 21.v.C samt Rollen `implementation`
bleiben erhalten. Die Korrektur bindet den ursprünglichen öffentlichen Plan
`fd37eda7bfc876c8834a35595574ccc4cabc972b12bfe528ad30e65e81a8a1a4`
und sämtliche aktuellen Vorherbytes einschließlich aller 835 erhaltenen
Änderungspfade. X.14 und die aktiven Katalogbindungen bleiben unverändert;
es gibt keine neue normative Lücke und keinen zusätzlichen Klärungscommit.

Die gemeinsamen Ursachen der fehlgeschlagenen Fälle werden korrigiert:

- Strukturierte Flags werden im Import-Fixture nur bei gesetztem Wert
  übergeben. Ein normales `import apply` erhält kein unzulässiges
  `--dry-run: false`. Die strenge produktive Eingabeprüfung bleibt erhalten.
- ReqIFZ-Fixtures verwenden den vorhandenen unabhängigen ZIP-Erzeuger mit
  regulären Unix-Dateirechten und portablen Metadaten. Die echten XML-,
  Attachment- und überschüssigen Originalbytes bleiben vollständig erhalten;
  weder Container-Sicherheitsprüfungen noch Verlustdiagnosen werden abgeschwächt.
- Die Vollprojekt-CLI-Validierung registriert die vorhandenen nativen
  Fachprüfungen mit ihren tatsächlichen Modell-, Original-, Ressourcen- und
  Hosteingaben. Explizite ID-/Konfigurationsauswahl und die leere Git-Auswahl
  bleiben erhalten. Quellen und Lese-Preflight werden vor Rückgabe erneut
  geprüft. Partielle Validierung behält ihren bestehenden eigenen Vertrag.
- Die Historienprüfung des Format-Writers darf nach seiner eigenen
  Konfigurationsnormalisierung einen frisch gebundenen Leser verwenden.
  Zulässig sind nur die ursprünglichen Bytes oder die exakt vorbereiteten
  Normalisierungsbytes bei unveränderter Wurzel, Herkunft und Legacybindung.
  Eine dritte Darstellung oder eine semantische Konfigurationsänderung wird
  abgewiesen. Der allgemeine ProjectSource-Vertrag bleibt unverändert streng.
- Registrytests unterscheiden den bedingten Format-Akteurvertrag von
  gewöhnlichen Writern und prüfen die fehlenden Pflichtakteure vor Zugriff.
  `import plan` behält seinen lesenden Vertrag und sein äußeres Root-Envelope;
  der tatsächliche Plan trägt weiterhin seine vollständigen nativen Bindungen.

Fünf kleine zusätzliche Fälle prüfen ungültige Dokumentrollen, eine echte
Quellenänderung nach nativer Validierung und die beiden unzulässigen
Konfigurationsvarianten sowie fehlende/aktuelle/veränderte externe
Originaleingaben bei erhaltener leerer Git-Auswahl. Der bestehende Format-Publikationsfall prüft zusätzlich
die unveränderte semantische Wurzel, die exakten Konfigurations-Zielbytes und
den tatsächlichen Transaktionsabschluss. Die Fixtures enthalten nur die
benötigten Artefakte und das kleine vollständige Sprachregister. Vorhandene
Test-IDs, Parametervarianten, Originaldaten und Oracles bleiben erhalten.

C übernimmt alle Reparaturen und unverändert alle R-Testbytes. Seine ursprüngliche
Extraktion der eingehenden Ressourcen bleibt eine eigenständige strukturelle
Änderung. Beide Stufen behalten die vollständige Pflichtauswahl des offenen
Plans einschließlich betroffener Helferverbraucher und der neuen Regressionen.
Neue Testnummern werden ausschließlich angehängt. Keine Skips, verkürzten
Prüfungen, künstlichen Laufzeitgrenzen oder simulierten Integrationsnachweise.

Dev führt nur statische/Syntaxprüfung, native Collection und Paketvalidierung
aus; keine Testkörper, Fixtures oder Test-Unterprozesse. Jede Stage erhält ihr
eigenes N=3-plus-Pflichtgate vor dem Commit. Ziel 956 nach R und 957 nach C wird
erst durch den jeweiligen erfolgreichen Apply-Commit bestätigt. Die vollständige
Folge 21.w bleibt als nächste Priorität erhalten; dieses Bundle schließt zunächst
den belegten fehlerhaften Abnahmerest. Die 742 Einzelbilanzen, echten menschlichen
Reviews, finale Integration und RESOURCE-FINAL-809 bleiben verbindlich und offen,
soweit nicht durch ihre eigenen Originalbelege abgeschlossen.
