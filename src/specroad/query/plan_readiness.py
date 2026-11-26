"""Read-only readiness of complete current Markdown sources, not a worker."""
from hashlib import sha256
from ..storage.project import ProjectSource
from ..storage.resource_discovery import current_model_paths
from ..model.paths import PathClass
from ..model.errors import ModelError
from ..graph.plan_readiness import plan_readiness
from .show import _preflight


def read_plan_readiness(root, target):
    source = ProjectSource(root)
    _preflight(source)
    def paths():
        return tuple(p for p in current_model_paths(source) if source.classify(p) is PathClass.PLAN)
    names = paths()
    plans = tuple(source.read_plan(path) for path in names)
    result = plan_readiness([p.data for s in plans for p in s.projections], target)
    for plan in plans:
        source.check_plan_current(plan)
    if paths() != names:
        raise ModelError('plan_readiness_inventory_changed')
    _preflight(source)
    source.check_current()
    return {**result, 'validation_scope':'current_project_plan_prerequisites',
        'sources':[{'path':s.path, 'sha256':sha256(s.source_bytes).hexdigest()} for s in plans]}
