"""Shared technical review inputs and criteria; no human decisions."""
from reviews.contracts import validate_module

DOCUMENTS = (
    'docs/specification/SpecRoad_Spezifikation.md',
    'docs/development/archive/implementation/SpecRoad_Implementierungsplan.md',
    'docs/development/archive/implementation/milestones/M19.md', 'docs/development/archive/implementation/milestones/M20.md',
    'docs/development/archive/implementation/milestones/M21.md',
    'docs/development/archive/implementation/decisions/human-acceptance-last-779.md',
    'docs/development/archive/implementation/decisions/resource-final-809.md',
    'README.md', 'docs/development/reviews/Technical_Acceptance.md',
    'docs/development/Final_Measurements.md',
    'verification/resource_measurement_policy.json',
)



REVIEW_TOOLS = ('__init__.py','contracts.py','evidence.py','repository.py','summary.py','reviewlib.py',
                'manage.py','index.html','GUIDE.md')



TASKS = (
    ('plan-edit', 'Planbearbeitung', 'X.2–X.6, X.8', 'IDs, Nummerierung, Hierarchie, Checkboxen, Voraussetzungen und Dry-run anhand der gebundenen nativen Eingänge praktisch prüfen.'),
    ('merge', 'Semantischer Merge', 'X.9, R-82', 'Dreiwegequellen, alle M01–M12-Konflikte, explizite Auflösung und den tatsächlich veröffentlichten Zielstand prüfen.'),
    ('impact', 'Auswirkungen und Aktualität', 'X.7–X.8, R-79/R-80', 'Requirementänderung, aktuellen/stalen Kontext, vollständigen Impact auf abgehakte Einträge und explizites Rebind prüfen.'),
    ('force', 'Allgemeines Force', 'X.12, R-86/R-87', 'Normal/Force für denselben Auftrag vergleichen; unveränderte negative Diagnosen, explizite Ziele und tatsächliche I/O-Fehler prüfen. Force ersetzt keinen menschlichen Beleg.'),
    ('text-json', 'Text und JSON', 'X.11, R-85', 'Fachdaten, Fehler, Force und Impact in pretty/JSON vergleichen; vollständige große Ergebnisdateien und ihre Hashes, Exportpayload und stderr prüfen.'),
    ('corpus-provenance', 'Korpusherkunft und Nutzung', '19.t, T.10', 'Originaltexte, Herkunft und Nutzungsbefugnis mit konkreten Originalbelegen prüfen; erst danach eingefrorene Korpusfassung und reale Adapterabnahme.'),
    ('language-competence', 'Sprachkundige Prüfung', '19.t, 19.y, T.10', 'Nur selbst beherrschte Sprachen bestätigen; natürliche Bedeutung, Grammatik und Sprachlabel unabhängig von Detektorscores prüfen. Bestehende Korpusmodule bleiben maßgeblich.'),
    ('manual-operation', 'Praktische Bedienung', '20.l, 17', 'Eine reale Sitzung mit den gebundenen Benutzer-/Betriebsanleitungen durchführen; Bedienhindernisse, Offlinebetrieb, Unterbrechung und gültigen Neucheckout dokumentieren.'),
    ('final-usage', 'Ausdrückliche Benutzungsfreigabe', '20.n, 17', 'Nach allen aktuellen technischen, sprachlichen, fachlichen und betrieblichen Belegen die tatsächliche Entscheidung des zuständigen Nutzers einholen. Ein Review-JSON alleine ist keine Produktfreigabe.'),
)



def technical_module(binding):
    module = dict(format_version=1,id='technical-acceptance',title='Technische Eingänge der gemeinsamen Endabnahme',
        purpose='Exakt gebundene Artefakte persönlich prüfen; weder Vorbereitung noch synthetische Tests ersetzen menschliche Zustimmung.',
        source=dict(kind='technical-review-package',reference=binding,
                    note='Vorbereiteter Build; menschlicher Abschluss nach 20.m.C, explizite Freigabe zuletzt.'),
        minimum_reviewers=1,criteria=['Originale und vollständige Kriterien prüfen; Änderungen und fehlende Belege konkret nennen.'],
        sections=[dict(id='technical',title='Persönliche Endabnahmen',
            attestation='Ich habe diese Punkte selbst geprüft und bin für die jeweils bestätigten fachlichen, sprachlichen oder betrieblichen Aussagen kompetent und befugt.')],
        items=[dict(id=key,section='technical',title=title,text=text,criteria=[reference],required_note=True,
            metadata=dict(artifact_manifest='artifacts.json',artifact_manifest_sha256=binding))
            for key,title,reference,text in TASKS])
    return validate_module(module)
