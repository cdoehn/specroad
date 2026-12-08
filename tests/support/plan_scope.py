"""Synthetic protocol payload paths, independent of the repository's documents."""
from hashlib import sha256
import base64

PLAN_PARTS = (
    'docs/development/implementation/milestones/M01.md',
    'docs/development/implementation/milestones/M20.md',
    'docs/development/implementation/milestones/M21.md',
    'docs/development/implementation/supplements/1-a.md',
    'docs/development/implementation/supplements/20-z.md',
    'docs/development/implementation/supplements/21-a.md',
    'docs/development/implementation/decisions/example-17.md',
    'docs/development/implementation/matrices/Requirements.md',
    'docs/development/implementation/matrices/Verifikation.md',
    'docs/development/implementation/matrices/Szenarien.md',
    'docs/development/implementation/matrices/Regressionen.md',
    'docs/development/implementation/matrices/Uebergabe.md',
    'docs/development/implementation/rules/Grundlagen.md',
    'docs/development/implementation/rules/C_Abnahme.md',
    'docs/development/implementation/audit/Audit_Nacharbeiten.md',
)
OUTSIDE_PLAN = (
    'src/example.py', 'tests/test_example.py',
    'docs/implementation/milestones/M01.md', 'docs/development/archive/history/decision.md',
    'docs/implementation/SpecRoad_Implementierungsplan.md',
    'docs/AGENTS.md', 'docs/development/implementation/AGENTS.md',
    'docs/development/implementation/decisions/AGENTS.md',
    'docs/development/Plan_Arbeitsregeln.md', 'DEVELOPMENT.md',
    'docs/development/implementation/history/decision.md',
    'docs/development/implementation/milestones/M00.md',
    'docs/development/implementation/milestones/M22.md',
    'docs/development/implementation/milestones/M1.md',
    'docs/development/implementation/supplements/0-a.md',
    'docs/development/implementation/supplements/22-a.md',
    'docs/development/implementation/decisions/example.py',
    'docs/development/implementation/decisions/sub/example.md',
    'docs/development/implementation/decisions/../AGENTS.md',
    'docs/development/implementation/decisions/.hidden.md',
    'docs/development/implementation/matrices/Other.md',
    'docs/development/implementation/rules/Other.md',
    'docs/development/implementation/audit/Other.md',
    'docs/development/implementation/decisions/example.md/extra',
    'docs/development/implementation/decisions/example.md\n',
    '/docs/development/implementation/decisions/example.md',
    'docs\\implementation\\decisions\\example.md',
)


def add_plan_payload(stage, name, raw=b'Synthetic normative plan acceptance\n'):
    stage['after'][name] = sha256(raw).hexdigest()
    stage['payloads'][name] = base64.b64encode(raw).decode()
