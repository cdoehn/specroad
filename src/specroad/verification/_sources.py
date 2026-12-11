"""Reads confined to one verification pass over an owned model snapshot."""
from functools import cached_property

from ..graph.references import RelationReferences
from ..model.errors import ModelError


class VerificationReads:
    def __init__(self, owned_model):
        from ..migration.model_inputs import records
        self.model = owned_model
        self.records = records(owned_model)
        self.index = {record.identity.id: record for record in self.records}
        self._references_checked = False
        self._edges = {}

    def check_references(self):
        if not self._references_checked:
            RelationReferences(self.records)
            self._references_checked = True

    @cached_property
    def model_root_sha256(self):
        from ..changes.target_model import _default_scope
        return self.model.manifest([r.data for r in self.records], _default_scope()).sha256

    def verified_by_edges(self, source, target_id):
        from ..model.domain_schemas import DOMAIN_TYPES
        from ..storage.domain_artifact import DomainArtifact
        from ..storage.record_artifact import RecordArtifact
        source_id = source.identity.id
        if source_id not in self._edges:
            reader = DomainArtifact if source.identity.artifact_type in DOMAIN_TYPES else RecordArtifact
            reader(source.source_bytes, path=source.path)
            self.check_references()
            targets = {}
            for position, relation in enumerate(source.relations):
                if relation.type == 'verified_by':
                    targets.setdefault(relation.target, []).append((position, relation))
            self._edges[source_id] = targets
        if target_id not in self._edges[source_id]:
            raise ModelError('verification_relation_required', path=source.path, pointer='/relations')
        return self._edges[source_id][target_id]


def contract_sources(model, subject_id, target_id, *, target_field):
    """Preserve the public entrypoints' input checks before reading any sources."""
    from ..changes.target_model import TargetModel
    if type(model) is not TargetModel:
        raise ModelError('verification_target_model_required')
    arguments = (('subject_id', subject_id), (target_field, target_id))
    for field, value in arguments:
        if type(value) is not str:
            raise ModelError('artifact_id_required', pointer='/' + field)
    reads = VerificationReads(model.snapshot())
    for field, value in arguments:
        if value not in reads.index:
            raise ModelError('verification_artifact_not_found', pointer='/' + field)
    return reads, reads.index[subject_id], reads.index[target_id]
