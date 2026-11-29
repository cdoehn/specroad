"""Explicit, read-only document input over verified partial membership.

This type is deliberately not a TargetModel. Change planners, exporters and
publication authorities keep their existing exact-type checks.
"""
from dataclasses import dataclass

from ..model.errors import ModelError
from ..validation import ModelDocument


@dataclass(frozen=True, init=False)
class PartialDocumentModel:
    def __init__(self, observation):
        from ..bundles._partial_read import PartialReadSnapshot
        if type(observation) is not PartialReadSnapshot:
            raise ModelError('partial_document_observation_required')
        observation.verify_current()
        payload = observation.payload_model
        for name in ('configuration', 'binding', 'profile', 'resource_files',
                     'resources', 'attachment_descriptors', 'language_packages'):
            object.__setattr__(self, name, getattr(payload, name))
        # The verified partial reader currently admits JSON members only.
        # Optional native carriers must come from that reader, never from
        # configuration context or outside the observed membership.
        object.__setattr__(self, 'plan_sources', getattr(payload, 'plan_sources', ()))
        object.__setattr__(self, 'partial', observation)
        object.__setattr__(self, 'documents', tuple(ModelDocument(r.path, r.source_bytes)
            for r in observation.records))
        object.__setattr__(self, '_sources_sha256', observation.observation_sha256)

    @property
    def source_files(self):
        return {**{d.path: d.content for d in self.documents},
                **{d.path: d.content for d in self.resource_files},
                **{p.path: p.source_bytes for p in self.plan_sources}}

    @property
    def artifacts(self):
        return tuple(r.data for r in self.partial.records)

    def snapshot(self):
        self.partial.verify_current()
        return self


def require_read_model(model):
    from ..changes.target_model import TargetModel
    if type(model) not in (TargetModel, PartialDocumentModel):
        raise ModelError('document_target_model_required')


def partial_observation(model):
    return model.partial if type(model) is PartialDocumentModel else None


def read_scope(model):
    from ..changes.target_model import _default_scope
    partial = partial_observation(model)
    return _default_scope() if partial is None else partial.manifest['scope_descriptor']


def read_root(model, descriptor=None):
    partial = partial_observation(model)
    if partial is not None:
        return partial.manifest['bundle_model_root_sha256']
    return model.manifest(model.artifacts, read_scope(model) if descriptor is None else descriptor).sha256


def local_references(model, records):
    from ..graph.references import RelationReferences
    from ..bundles._partial_graph import PartialGraph
    partial = partial_observation(model)
    return RelationReferences(records) if partial is None else PartialGraph(partial).references


def read_records(model):
    """Native complete projections or exactly the verified partial membership."""
    partial = partial_observation(model)
    if partial is not None:
        return partial.records
    from ..migration.model_inputs import records
    return records(model)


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
