"""Independent Markdown carriers with small mixed document/Plan observations."""
from specroad.changes import TargetModel
from specroad.model.canonical import canonical_json_bytes
from specroad.model.paths import artifact_path
from specroad.storage.plan_markdown import parse_plan
from support.model import configuration_value
from support.plan_models import plan, entry
from support.plan_graph import aid, edge
from support.plan_sources import block, token
from support.records import record_value, block_value, ref
from support.srx import expression_document, binary, field, literal
from support.targets import model, SCOPE

PLAN = aid('IPLAN', 10)
PARENT, DONE, OPEN, OPTIONAL = [aid('PENTRY', n) for n in (1, 2, 3, 4)]
PATH = artifact_path('implementation_plan', PLAN, 'SR')


def carrier(*, rows=None, plan_changes=None):
    p = plan(); p.update(id=PLAN, **(plan_changes or {}))
    parts = [block('# [21] Delivery', p, 'Original plan prose.\n\n')]
    rows = rows if rows is not None else [
        {'n': 1, 'level': 2, 'implemented': True},
        {'n': 2, 'level': 3, 'implemented': True},
        {'n': 3, 'level': 3, 'implemented': False},
        {'n': 4, 'level': 2, 'implemented': False, 'required': False}]
    for row in rows:
        value = entry(); value.update(id=aid('PENTRY', row['n']),
            parent_relation_id='REL-' + token(1000 + row['n']))
        value.update({k:v for k,v in row.items() if k not in ('n', 'level')})
        parts.append(block('#' * row.get('level', 2) + ' [' + ('x' if value['implemented'] else ' ') +
            '] [E' + str(row['n']) + '] Work ' + str(row['n']), value, 'Entry prose.\n\n'))
    return b''.join(parts)


def supplied(values=(), *, raw=None, binding=None):
    base = model(values, config=configuration_value(schema_version='0.3.0'), binding=binding)
    return TargetModel(base.source_files['specroad.json'], base.binding, base.documents,
        profile=base.profile, resource_files=base.resource_files,
        plan_sources=[parse_plan(carrier() if raw is None else raw, path=PATH)])


def column(pointer, kind='artifact_field', data_type='string', missing='error'):
    return {'source': {'kind': kind, 'pointer': pointer}, 'heading': pointer,
            'data_type': data_type, 'format': 'plain', 'missing': missing}


def view(*, target=PARENT, columns=None, projections=None):
    return record_value('view', scope_descriptor=dict(SCOPE),
        filter=expression_document(binary('eq', field('/id'), literal(target))),
        columns=columns if columns is not None else [
            column('/implemented', data_type='boolean'),
            column('/percent', 'plan_progress', 'number'),
            column('/derived_completed', 'plan_progress', 'boolean')],
        relation_projections=projections or [], sort=[], grouping=[])


def document_values():
    reference = block_value('artifact_ref'); reference['id'] = ref('BLOCK', '1')
    reference['relations'] = [edge(2002, 'references', PARENT)]
    from specroad.query import NormalizedQuery
    query = block_value('query'); query['id'] = ref('BLOCK', '2'); query['relations'] = []
    query['payload'] = {'query': NormalizedQuery(filters={'type':['plan_entry']},
        select=['/implemented'], limit=20).data,
        'columns': [{'field':'/id'}, {'field':'/implemented'}], 'empty_policy': 'omit'}
    return [record_value('document', document_role='supporting',
            relations=[edge(2000, 'contains', ref('SEC'), position=0)]),
        record_value('section', relations=[edge(2001, 'contains', reference['id'], position=0),
            edge(2003, 'contains', query['id'], position=1)]), reference, query]
