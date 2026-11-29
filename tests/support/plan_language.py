"""Small independent mixed-language originals for native Plan integration."""
from .plan_models import PLAN, ENTRY, plan, entry
from .plan_sources import block
from .domain import domain_value
from .read_only import make_project
from .model import put

PATH = 'spec/implementation-plans/' + PLAN + '.md'


def project(root, *, plan_changes=None, entry_changes=None):
    root.mkdir(parents=True, exist_ok=True)
    requirement = domain_value('requirement', language='en',
        statement='The application must retain the original statement and its complete revision history.')
    make_project(root, requirement, schema_version='0.3.0')
    p = plan(); p.update(title='Umsetzung', description='Der Plan beschreibt die vollständige Umsetzung der Anforderungen.\n\n',
        display_id='PLAN', language='de', notes=['Nicht automatisch exportieren.'])
    e = entry(); e.update(title='Build', description='The implementation preserves every original field and its declared language.\n',
        display_id='A', language='en', notes=['Explicit note.', 'Second independent note.'])
    p.update(plan_changes or {}); e.update(entry_changes or {})
    raw = (block('# [PLAN] ' + p['title'], p, p['description'])
        + block('## [ ] [A] ' + e['title'], e, e['description']))
    put(root, PATH, raw)
    put(root, 'private.txt', b'UNSELECTED PRIVATE SOURCE')
    return p, e, requirement, raw
