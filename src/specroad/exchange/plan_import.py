"""Complete carrier import through the existing Plan program and import writer."""
from hashlib import sha256
from ..changes import TargetModel
from ..mappings import select_mapping
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from .plan_mapping import is_plan_mapping
from .plan_carrier import carrier_record
from .plan_codec import decode_plan_exchange
from .planning import ImportPlan, _finish_import_plan
from ._planning_candidates import _CandidateChanges


def prepare_plan_import(model, *, input_bytes, input_format, expected_input_sha256,
        mapping_resources, mapping_key, mapping_sha256, expected_sources, strategy,
        change_plan_id, request_id, actor, planned_at, scope_descriptor,
        metadata_policy_version, policy, gates=(), strict=False, reqif_limits=None):
    if type(model) is not TargetModel or type(input_bytes) is not bytes:
        raise ModelError('plan_import_inputs_required')
    if sha256(input_bytes).hexdigest() != expected_input_sha256:
        raise ModelError('plan_import_input_changed')
    selected = select_mapping(mapping_resources, key=mapping_key, expected_sha256=mapping_sha256)
    if not is_plan_mapping(selected.resource) or selected.resource.data['source_format'] != input_format:
        raise ModelError('plan_exchange_mapping_mismatch')
    from copy import deepcopy
    expected_sources = deepcopy(expected_sources)
    model = model.snapshot()
    if model.configuration.data['schema_version'] != '0.3.0':
        raise ModelError('plan_import_additive_migration_required')
    if input_format == 'reqif':
        from .exporting import _reqif_bounds
        reqif_limits, _ = _reqif_bounds(model, input_format, reqif_limits, None)
    decoded = decode_plan_exchange(input_bytes, input_format=input_format, reqif_limits=reqif_limits)
    if type(expected_sources) is not dict or set(expected_sources) != {s.path for s in decoded}:
        raise ModelError('plan_import_expected_sources_required')
    if strategy not in ('error', 'skip', 'update'):
        raise ModelError('plan_import_strategy_required')
    local = {s.path: s for s in model.plan_sources}
    accepted, objects, conflicts = [], [], []
    for s in decoded:
        old = local.get(s.path)
        observed = None if old is None else old.file_sha256
        expected = expected_sources[s.path]
        if expected is not None and (type(expected) is not str or len(expected) != 64
                or any(c not in '0123456789abcdef' for c in expected)):
            raise ModelError('plan_import_expected_sources_required')
        action = 'create' if old is None else 'skip' if strategy == 'skip' else 'adopt'
        if observed != expected or (old is not None and strategy == 'error'):
            action = 'reject'
            conflicts.append({'path': s.path, 'expected_sha256': expected,
                'observed_sha256': observed, 'reason': 'plan_import_local_conflict', 'resolved': False})
        if action in ('adopt', 'create'):
            accepted.append(s)
        objects.append(dict(artifact_id=s.projections[0].data['id'], path=s.path, action=action,
                            source_sha256=s.file_sha256))
    operations = []
    if accepted and not conflicts:
        from ..changes.plan_source_operation import prepare_operation
        intent = dict(command_id='plan.import', records=[carrier_record(s) for s in accepted])
        operations = [prepare_operation(model, intent, actor=actor, planned_at=planned_at)]
    changes = _CandidateChanges(operations, objects, [], [], conflicts)
    report = _finish_import_plan(model, [carrier_record(s) for s in decoded], selected, changes,
        input_format=input_format, input_bytes=input_bytes, strategy=strategy,
        change_plan_id=change_plan_id, request_id=request_id, actor=actor, planned_at=planned_at,
        scope_descriptor=scope_descriptor, metadata_policy_version=metadata_policy_version,
        policy=policy, gates=gates, strict=strict)
    data = report.data
    data.update(candidate_origin='decoded_plan_carriers', input_parsed=True,
        source_bindings=[{'path':s.path, 'sha256':s.file_sha256} for s in decoded],
        expected_sources=dict(expected_sources), target_carrier_bindings=[
            {'path':row['path'], 'sha256':sha256(row['after'].encode()).hexdigest()}
            for op in operations for row in op['sources'] if row['after'] is not None])
    return ImportPlan._create(data)


def assess_plan_import(raw, model, **fields):
    from ..storage.json_syntax import parse_json_object
    current = prepare_plan_import(model, **fields)
    if jcs(parse_json_object(raw)) != current.canonical_bytes:
        raise ModelError('plan_import_observation_changed')
    return current


def apply_plan_import(model, *, transaction_id, authority, plan_bytes=None, **fields):
    from ..changes import PublicationAuthority, TargetPolicy
    from .execution import _publish
    if (type(model) is not TargetModel or type(authority) is not PublicationAuthority
            or type(fields.get('policy')) is not TargetPolicy):
        raise ModelError('typed_import_execution_inputs_required')
    if type(fields.get('gates', ())) not in (list, tuple) or type(fields.get('strict', False)) is not bool:
        raise ModelError('explicit_import_execution_options_required')
    model = model.snapshot()
    fields = dict(fields)
    fields['gates'] = tuple(fields.get('gates', ()))
    report = (prepare_plan_import(model, **fields) if plan_bytes is None else
              assess_plan_import(plan_bytes, model, **fields))
    result = _publish(report, model, policy=fields['policy'], transaction_id=transaction_id,
        authority=authority, gates=fields['gates'], strict=fields.get('strict', False))
    return {**result, 'input_parsed': True}
