"""Original-byte adapters for the same passive X.8 graph observation."""
from ..model.canonical import canonical_json_sha256 as digest
from ..model.errors import ModelError
from ..graph.plan_impact import plan_impacts, incomplete


def file_values(files):
    from ..model.configuration import ProjectConfiguration
    from ..model.paths import classify_path, PathClass
    from ..storage.json_syntax import parse_json_object
    from ..storage.plan_markdown import parse_plan
    configuration = parse_json_object(files['specroad.json'])
    if configuration['schema_version'] == '0.1.0':
        from ..migration.reference01 import inventory_bytes
        inventory = inventory_bytes({p:b for p,b in files.items() if not p.startswith('.specroad/')})
        return [o.data for o in inventory.originals if o.role == 'artifact' and o.snapshot_root == inventory.model_root_sha256]
    config = ProjectConfiguration(configuration)
    values = []
    for path, raw in sorted(files.items()):
        kind = classify_path(path,config)
        if kind is PathClass.PLAN:
            values.extend(p.data for p in parse_plan(raw,path=path,id_prefix=config.id_prefix).projections)
        elif kind is PathClass.ARTIFACT:
            values.append(parse_json_object(raw,path=path))
    return values


def file_impacts(before, after, *, mode):
    from hashlib import sha256
    inputs = {side:digest([dict(path=p,sha256=sha256(raw).hexdigest()) for p,raw in sorted(files.items())])
              for side,files in (('before',before),('after',after))}
    try:
        left,right = file_values(before),file_values(after)
        # Pre-plan formats have no plan carriers. Their native inventory is
        # still admitted above; do not parse legacy values as modern records.
        if not any(v.get('artifact_type') in ('implementation_plan','plan_entry') for v in left+right):
            left,right = [],[]
        result = plan_impacts(right,before=left,mode=mode)
    except (ModelError, KeyError) as error:
        result = incomplete(getattr(error,'reason','plan_impact_inventory_unavailable'),mode=mode)
    result['plan_impact']['sources'] = inputs
    return result


def historical_impacts():
    return incomplete('historical_content_inventory_unavailable',mode='actual')


def completion_impacts(completion):
    from ..storage.json_syntax import parse_json_object
    raw = getattr(completion, '_plan_impact', None)
    if raw is not None:
        return parse_json_object(raw)
    return historical_impacts()
