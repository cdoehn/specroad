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
    return [r.data for r in file_records(files)]


def file_records(files):
    from ..model.configuration import ProjectConfiguration
    from ..model.paths import classify_path, PathClass
    from ..storage.json_syntax import parse_json_object
    from ..storage.plan_markdown import parse_plan
    from ..migration.model_inputs import qualified, original
    from ..graph.relations import SourceRelations
    from ..graph.plan_sources import records as plan_records
    config = ProjectConfiguration(parse_json_object(files['specroad.json']))
    legacy = qualified(files, config.project_id)
    values, plans = [], []
    for path, raw in sorted(files.items()):
        kind = classify_path(path,config)
        if kind is PathClass.PLAN:
            plans.append(parse_plan(raw,path=path,id_prefix=config.id_prefix))
        elif kind is PathClass.ARTIFACT:
            admitted = original(legacy,path,raw)
            values.append(SourceRelations.from_legacy(admitted) if admitted is not None else SourceRelations(raw,path=path))
    return values + list(plan_records(plans))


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
        result = plan_impacts(right,before=left,mode=mode,
            before_records=file_records(before) if left else None, after_records=file_records(after) if right else None)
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


def observed_noop(assessment):
    value = assessment.data
    result = {k:value[k] for k in ('plan_impacts','plan_impact')}
    result['plan_impact']['mode'] = 'observed'
    return result
