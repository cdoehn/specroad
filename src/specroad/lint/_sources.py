"""Rebuild lint inputs, including all owners of one Markdown carrier."""
from ..graph.plan_sources import projection_records
from ..graph.relations import SourceRelations
from ..model.errors import ModelError
from ..model.versions import PLAN_TYPES


def owned_sources(sources):
    plans = [s for s in sources if s.identity.artifact_type in PLAN_TYPES]
    by_path = {}
    for source in sources:
        if source.path is not None:
            by_path.setdefault(source.path, []).append(source)
    for group in by_path.values():
        if len(group) == 1:
            continue
        # JSON documents still have exactly one owner. Only native projections
        # from the same owned Plan and carrier may share a physical path.
        if (any(s.identity.artifact_type not in PLAN_TYPES or
                s.validation_scope != 'plan_markdown_projection_and_relations' for s in group)
                or len({s.data.get('plan_id', s.identity.id) for s in group}) != 1
                or len({getattr(s, 'carrier_sha256', None) for s in group}) != 1
                or getattr(group[0], 'carrier_sha256', None) is None):
            raise ModelError('core_lint_duplicate_source_path')
    # Recompute ownership and derived edges from the original projections.
    # Copying only SourceRelations(source_bytes) would silently lose these edges.
    derived = projection_records([s.data for s in plans],
        {s.identity.id: s.path for s in plans},
        {s.identity.id: getattr(s, 'carrier_sha256', None) for s in plans})
    ordinary = tuple(SourceRelations(s.source_bytes, path=s.path) for s in sources
                     if s.identity.artifact_type not in PLAN_TYPES)
    return ordinary + derived
