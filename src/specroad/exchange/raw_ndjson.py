"""Native NDJSON preservation and explicit single-plan transport admission."""
from hashlib import sha256
from ..model.canonical import canonical_json_bytes as jcs, canonical_json_sha256 as digest
from ..model.errors import ModelError


def preserve(model, changes, decoded):
    from .raw_import_structure import _Operations
    program = _Operations(model, changes)
    rows = decoded.objects
    kept = []
    preserved_pointers = set()
    for observation in changes.objects:
        i = observation['candidate_index']
        identity = observation['artifact_id']
        source = rows[i]['object']
        if identity not in program.state or observation['action'] not in ('create', 'adopt', 'skip', 'noop'):
            continue
        old = program.state[identity]
        carrier = dict(format_version='native-ndjson-original-v1', object_kind='artifact',
            object=source, source_sha256=decoded.source_sha256)
        extensions = dict(old.get('extensions', {}))
        existing = extensions.get('specroad.ndjson.original')
        if observation['action'] in ('create', 'adopt'):
            if existing is not None and (type(existing) is not dict or existing.get('format_version') != carrier['format_version']):
                raise ModelError('raw_import_original_extension_conflict')
            extensions['specroad.ndjson.original'] = carrier
            program.update(identity, 'extensions', extensions)
            existing = carrier
        if existing == carrier:
            for loss in changes.losses:
                if loss.get('candidate_index') == i and loss.get('reason') == 'unmapped_external_field':
                    preserved_pointers.add(loss['pointer'])
                    kept.append(dict(candidate_index=i, artifact_id=identity, pointer=loss['pointer'],
                        disposition='preserved', target_pointer='/extensions/specroad.ndjson.original/object',
                        value_sha256=digest(loss['value'])))
    changes.losses[:] = [row for row in changes.losses if row.get('pointer') not in preserved_pointers]
    changes.diagnostics[:] = [row for row in changes.diagnostics
        if not (row.get('reason') == 'unaccepted_import_loss' and row.get('pointer') in preserved_pointers)]
    return kept


def plan_transport(model, decoded, raw, request, mapping, *, policy, gates, strict):
    from ..changes import ChangePlan
    from ..changes.target import assess_change_target
    from ..changes.target_model import _default_scope
    from ._planning_candidates import _CandidateChanges
    from .planning import _finish_import_plan
    # Independent saved plans can describe incompatible bases and result roots.
    # Never concatenate or rebase them merely because they share a byte stream.
    if len(decoded.objects) != 1 or decoded.objects[0]['object_kind'] != 'change_plan':
        raise ModelError('raw_import_single_native_plan_required')
    original = ChangePlan(jcs(decoded.objects[0]['object']))
    value = original.data
    if (value['format_version'] != '1.2.0' or value['metadata_policy_version'] != 'change-metadata-v1'
            or any(value[k] != request[k] for k in ('actor', 'planned_at', 'request_id'))
            or value['base']['scope_descriptor'] != _default_scope()
            or request['new_artifacts'] or request.get('documents')
            or request['csv_profile'] is not None or request['reqifz_documents']):
        raise ModelError('raw_import_native_plan_binding_changed')
    # First check the original base, operations, declared results and self-hash.
    # Its historical validation flags cannot substitute for fresh target gates.
    assessed = assess_change_target(original, model, policy=policy, gates=gates, strict=strict)
    changes = _CandidateChanges(list(value['operations']), [], [], [], [])
    report = _finish_import_plan(model, [], mapping, changes, input_format='ndjson', input_bytes=raw,
        strategy=request['strategy'], change_plan_id=request['change_plan_id'], request_id=request['request_id'],
        actor=request['actor'], planned_at=request['planned_at'], scope_descriptor=_default_scope(),
        metadata_policy_version='change-metadata-v1', policy=policy, gates=gates, strict=strict,
        preconditions=value['preconditions'])
    if report.data['target_model_root_sha256'] != value['expected_result']['model_root_sha256']:
        raise ModelError('raw_import_native_plan_target_changed')
    return report
