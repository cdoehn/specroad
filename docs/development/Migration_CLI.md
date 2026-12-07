# Öffentliche Migration und M16-Integration

Unterstützt wird ausschließlich der neu festgelegte, eingefrorene synthetische
Quellvertrag reference-0.1-v1 v1.0.1 nach Q.0. Es gibt keine Zusage für reale
Altprojekte oder undokumentierte 0.2-Entwürfe; --from-spec wird nicht geraten.

1. Erzeuge einen Migrationsplan mit der vollständigen Quelle und ihrer expliziten Mappingdatei. Die Eingaben stehen unter `specroad migrate plan --help`. Sichere den ausgegebenen Plan und die Hashes. Fehlende Mappings müssen vor dem nächsten Schritt geklärt sein.
2. Prüfe vor dem Schreiben die vollständige Quellsicherung und deren Ziel. Unter `specroad migrate apply --help` findest du die Aufrufe für einen gespeicherten Plan, neue Planungseingaben oder einen abgeschlossenen Work-Stand. Binde den Vorgang an seine Transaktion. Vorhandene abweichende Sicherungen bleiben erhalten.

Die Host-Anbindung liefert `PublicationAuthority` und `ModelGates` in `InvocationContextBuilder` frisch. Ein bestätigter Request liefert bei Wiederholung seinen historischen Ausgang.

`specroad migrate verify` benötigt Originalplan/-bericht, vollständiges
Source-ZIP und explizite Plan-/Input-/Report-/Backuphashes sowie die ursprüngliche
Transaktion. Es prüft die tatsächlichen Zielbytes, das aktuelle Zielmodell und
die native abgeschlossene Operation lesend. Historische Integrität ist keine
aktuelle Evidence, menschliche Freigabe oder Releasebereitschaft.

--work-dir beziehungsweise explizite Schrittbudgets bei plan/verify liefern eine
native passive Fortsetzung. work resume/export/restore/cancel behalten alle
ursprünglichen Eingaben und bestätigten Phasen. Das abgeschlossene Planungs-
ergebnis kann mit migrate apply --work-dir und frischen Projekt-/Backup-/
Transaktions- und Hostbindungen ausgeführt werden. Ein portables Verify-Ergebnis
ist eine Prüfung bereitgestellter Zielbytes, kein späterer Live-Snapshot.

Vollständige aktuelle Projektbundles bewahren die nativ qualifizierten alten
Originale und abgeschlossenen Migrationsreceipts. Native Qualifikation liest diese mit den
passenden Quellalgorithmen und erhält ihre Bytes. Ein isolierter alter Baseline-
Snapshot wird dadurch nicht zu einem vollständigen aktuellen 0.2-Projekt erklärt.

Die Tests verwenden ausschließlich synthetische Projekte und tatsächliche
Datei-, Backup-, Journal-, Work- und Paketpfade. Keine Verhaltensausführung
in Dev. Jede Stage hat ihr eigenes Apply-Gate aus N=3 und ungefilterter Pflichtauswahl;
C erhält die R-Verhaltenstests unverändert. M16 ist erst nach diesem tatsächlichen Abschluss abgenommen.
