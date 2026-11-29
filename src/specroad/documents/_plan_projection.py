"""Shared typed Plan projection and original carrier bindings, without discovery."""
from ..model.errors import ModelError


def typed_value(record):
    from ..model.versions import PLAN_TYPES
    from ..model.plan_projection import PlanProjection
    from ..model.domain_schemas import DOMAIN_TYPES
    from ..storage.domain_artifact import DomainArtifact
    from ..storage.record_artifact import RecordArtifact
    if record.identity.artifact_type in PLAN_TYPES:
        return PlanProjection(record.data).data
    reader = DomainArtifact if record.identity.artifact_type in DOMAIN_TYPES else RecordArtifact
    return reader(record.source_bytes, path=record.path).data


def plan_binding(record):
    from ..model.versions import PLAN_TYPES
    if record.identity.artifact_type not in PLAN_TYPES:
        return {}
    digest = getattr(record, 'carrier_sha256', None)
    from ..model.paths import artifact_path
    value = record.data
    owner = value.get('plan_id', value['id'])
    expected = artifact_path('implementation_plan', owner, value['id'].split('-')[0])
    if (type(digest) is not str or len(digest) != 64
            or any(c not in '0123456789abcdef' for c in digest) or record.path != expected):
        raise ModelError('document_plan_original_binding_required')
    value = record.data
    return {'plan_source': {'plan_id': value.get('plan_id', value['id']),
                           'path': record.path, 'byte_sha256': digest}}


def relation_pointers(records):
    result = {}
    for record in records:
        value = record.data
        for number, row in enumerate(value['relations']):
            result[row['relation_id']] = '/relations/' + str(number)
        for name in ('prerequisites', 'requirement_bindings'):
            for number, row in enumerate(value.get(name, ())):
                result[row['relation_id']] = '/' + name + '/' + str(number)
        for number, edge in enumerate(r for r in record.relations if r.type == 'contains'):
            if value['artifact_type'] in ('implementation_plan', 'plan_entry'):
                result[edge.identity.id] = '/children/' + str(number)
    return result
