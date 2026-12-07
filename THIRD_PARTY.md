# Mitgeliefertes Fremdmaterial

| Bestandteil | Herkunft und Bedingungen | Wo der Empfänger die Hinweise findet |
| --- | --- | --- |
| PatchHarbor 2.0.1 | Eigenständige MIT-Lizenz von Christian Döhn | [Runtime-Lizenz](tools/distribution_assets/patchharbor201/LICENSE), im PYZ unter `patchharbor/_runtime/LICENSE`, im SpecRoad-Wheel auch als `_installed/patchharbor-LICENSE`. Historische Test-PYZ 1.4.0, 1.6.0, 1.7.0 und 1.8.0 enthalten ihre eigenen Originalhinweise. |
| py3langid 0.4.0 und mitgeliefertes Referenzmodell | BSD-3-Clause. Originalcode von Marco Lui, Fork von Adrien Barbaresi. | Im unveränderten Wheel unter `py3langid-0.4.0.dist-info/licenses/LICENSE` und separat unter `licenses/py3langid/` im Sprachpaket. |
| NumPy 2.2.6 und 2.3.5 | NumPy unter BSD-3-Clause. Die Wheels enthalten weitere, versionsabhängige Rechte, unter anderem für OpenBLAS, LAPACK und die GNU-Laufzeit. | Die vollständigen Originalhinweise bleiben im jeweiligen Wheel und unter `licenses/numpy/` im Sprachpaket. Die [ergänzenden Originaltexte](tools/distribution_assets/gnu-runtime/NumPy-NOTICES.txt) decken auch die im Wheel lediglich genannten Quellpfade ab. Die [Quellzuordnung](tools/distribution_assets/gnu-runtime/SOURCES.md) gilt auch für die verlustfrei gespeicherten Test-Wheels. |
| IANA Language Subtag Registry | IANA stellt die Protokollregister unter CC0 1.0 bereit. Der aktuelle Auszug wurde aus den XML-Registerdaten von Debian liblangtag-common 0.6.7-1 in RFC-5646-Text umkodiert. | [Originalbestimmung](https://www.iana.org/help/licensing-terms), [CC0](src/specroad/IANA-CC0.txt) und [Herkunft des Snapshots](src/specroad/language_data/snapshot.json). |
| Ubuntu Sans Mono Regular 1.006 | Ubuntu Font Licence 1.0, Copyright Canonical. | Die eigenständig weitergebbare [HTML-Hilfe](docs/help/SpecRoad-Hilfe.html) enthält den vollständigen Schrifthinweis einschließlich Lizenztext unter „Schriftlizenz“. |
| Beispiele aus RFC 6902 und Zahlenvektoren aus RFC 8785 | Die beiden RFCs haben unterschiedliche Nachnutzungsregeln. | [Zuordnung, Urheber und Lizenzbedingungen](tests/data/RFC-NOTICES.txt) neben den Testdaten. |
| T.10-Sprachkorpus | Freigabe des SpecRoad-Projektinhabers unter MIT. | [Unveränderte Freigabe](reviews/licenses/language-corpus-MIT.txt) und [Reviewnachweise](reviews/README.md). |

Das [Quellarchiv auf GitHub](https://github.com/cdoehn/specroad/releases/latest/download/specroad-gnu-runtime-sources-v1.zip) gehört zu den ausgelieferten NumPy-Binärdateien. Es wird einmal pro Release angeboten. Frühere Releases und Vorabversionen führen ihren eigenen Anhang unter demselben Namen. Herkunft, Nachbau und GitHub-Workflow stehen in der [Anleitung](tools/distribution_assets/gnu-runtime/SOURCES.md).

Die optionale PDF-/DOCX-Verarbeitung verwendet, wo vorgesehen, eine separat installierte LibreOffice-Installation. Die SpecRoad-Distribution enthält keine LibreOffice-Programmdateien.
