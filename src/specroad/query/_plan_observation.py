"""Read and recheck the complete current input inventory for plan observations."""
from hashlib import sha256
from ..storage.resource_discovery import current_model_paths
from ..storage.relations import read_source_relations
from ..model.paths import PathClass
from ..model.errors import ModelError
from .show import _preflight


def observe_plan(source, evaluate, *, validation_scope, with_records=False, include_sources=True):
    _preflight(source)
    names = current_model_paths(source)
    values, originals = [], {}
    records, plans = [], []
    for path in names:
        kind = source.classify(path)
        if kind is PathClass.PLAN:
            plan = source.read_plan(path)
            plans.append(plan)
            originals[path] = plan.source_bytes
            values.extend(p.data for p in plan.projections)
        elif kind is PathClass.ARTIFACT:
            record = read_source_relations(source, path)
            records.append(record)
            originals[path] = record.source_bytes
            values.append(record.data)
        else:
            originals[path] = source.read_normative(path)
    if with_records:
        from ..graph.plan_sources import records as plan_records
        result = evaluate(values, tuple(records) + plan_records(plans))
    else:
        result = evaluate(values)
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
    observation = {**result, 'validation_scope': validation_scope}
    if include_sources:
        observation['sources'] = [dict(path=p, sha256=sha256(raw).hexdigest()) for p, raw in originals.items()]
    return observation
