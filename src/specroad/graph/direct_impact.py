"""One-hop relation analysis, independent of later query/CLI/report adapters."""
from functools import cached_property

from ..model.canonical import canonical_json_sha256
from ..model.errors import ModelError
from .comparison_values import ComparisonResult
from .references import RelationReferences
from .indices import RelationIndex
from ._impact_projection import _group_connections


def direct_impact(artifact_id, references):
    """All directly connected artifacts, both directions, grouped by stored type."""
    return _DirectImpacts(references).for_artifact(artifact_id)


class _DirectImpacts:
    """One resolved side of a diff. An empty selection never opens the index."""

    def __init__(self, references):
        if type(references) is not RelationReferences:
            raise ModelError('resolved_relations_required')
        self.references = references

    @cached_property
    def index(self):
        return RelationIndex(self.references)

    @cached_property
    def digest(self):
        return canonical_json_sha256({
            'sources': [source.id for source in self.references.sources],
            'relations': [{'source_id': edge.source.id, 'value': edge.relation.data}
                          for edge in self.references.relations]})

    def for_artifact(self, artifact_id):
        views = self.index.for_artifact(artifact_id, direction='both')
        return ComparisonResult({'impact_version': 'direct-impact-v1', 'artifact_id': artifact_id,
            'groups': _groups(views), 'depth': 1, 'transitive': False,
            'input_relations_sha256': self.digest,
            'validation_scope': 'supplied_relation_set_only', 'write_authorized': False})


def _groups(views):
    groups = {}
    for view in views:
        edge = view.stored
        kind = edge.relation.type
        entry = {'relation_id': edge.relation.identity.id,
            'related_id': view.target.id, 'direction': 'incoming' if view.inverse else 'outgoing'}
        groups.setdefault(kind, []).append(entry)
    return _group_connections(groups)


