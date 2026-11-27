"""Current complete sources for read-only plan progress; no caches or Git."""
from hashlib import sha256
from ..storage.project import ProjectSource
from ..storage.resource_discovery import current_model_paths
from ..storage.relations import read_source_relations
from ..model.paths import PathClass
from ..model.errors import ModelError
from ..graph.plan_progress import plan_progress
from .show import _preflight


def read_plan_progress(root, target):
    return _read_plan_progress(ProjectSource(root), target)


def _read_plan_progress(source, target):
    _preflight(source)
    names = current_model_paths(source)
    values, originals = [], {}
    for path in names:
        kind = source.classify(path)
        if kind is PathClass.PLAN:
            plan = source.read_plan(path)
            originals[path] = plan.source_bytes
            values.extend(p.data for p in plan.projections)
        elif kind is PathClass.ARTIFACT:
            record = read_source_relations(source, path)
            originals[path] = record.source_bytes
            values.append(record.data)
        else:
            originals[path] = source.read_normative(path)
    result = plan_progress(values, target)
    _preflight(source)
    for path, original in originals.items():
        try:
            raw = source.read_plan_bytes(path) if source.classify(path) is PathClass.PLAN else source.read_normative(path)
        except FileNotFoundError as error:
            raise ModelError('plan_observation_source_changed', path=path) from error
        if raw != original:
            raise ModelError('plan_observation_source_changed', path=path)
    if current_model_paths(source) != names:
        raise ModelError('plan_observation_inventory_changed')
    source.check_current()
    return {**result, 'validation_scope':'current_project_plan_checkbox_progress',
        'sources':[dict(path=p, sha256=sha256(raw).hexdigest()) for p, raw in originals.items()]}
