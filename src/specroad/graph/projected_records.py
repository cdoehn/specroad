"""One adapter for owned JSON values and their Markdown-derived graph edges."""
from ..model.canonical import canonical_json_bytes
from .relation_values import SourceRelations
from .plan_sources import projection_records

PLAN_TYPES = ('implementation_plan', 'plan_entry')


def from_values(values, *, paths=None, hashes=None):
    values = tuple(values)
    paths = {} if paths is None else paths
    plans = [v for v in values if v['artifact_type'] in PLAN_TYPES]
    ordinary = tuple(SourceRelations(canonical_json_bytes(v), path=paths.get(v['id']))
        for v in values if v['artifact_type'] not in PLAN_TYPES)
    return ordinary + projection_records(plans, paths, hashes)
