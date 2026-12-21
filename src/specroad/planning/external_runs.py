"""Bind the external inventory to the independently verified readiness selection."""
from dataclasses import asdict
from hashlib import sha256

from ..model.canonical import canonical_json_bytes, canonical_json_sha256
from ..model.errors import ModelError
from ..model.waiver_fields import waiver_time
from ..storage.json_syntax import parse_json_object
from ..verification._external_run_slots import expected_slots
from ..verification.evaluation import VerificationEvaluation
from ._external_admission import ExternalRunGrant as ExternalRunGrant, admit, authorize


VERSION = 'external-runs-v1'


def external_run_file_schema():
    """Closed local document including the native Evidence field contract."""
    from ..model._field_shapes import _array, _object
    from ..model.record_schemas import record_schema
    record = record_schema('evidence')
    definitions = record.pop('$defs')
    record.pop('$id')
    record.pop('$schema', None)
    digest = {'$ref': '#/$defs/hash'}
    row = _object({'slot_sha256': digest, 'evidence': record})
    return {'$id': VERSION, '$defs': definitions, **_object({'format_version': {'const': VERSION},
            'target_sha256': digest, 'observations': _array(row)})}


def _review_rules(data, verification):
    # The selection of product runs is not a rule for human relation reviews.
    # A Release used as an endpoint still has its entire Appendix J context.
    from ..graph._review_projection import CONTEXT_ALGORITHM, CONTEXT_EXCLUDED_FIELDS, RELATION_EXCLUDED_FIELDS
    binding = data['binding']
    return canonical_json_sha256(dict(
        context_algorithm=CONTEXT_ALGORITHM,
        endpoint_exclusions=sorted(CONTEXT_EXCLUDED_FIELDS),
        relation_exclusions=sorted(RELATION_EXCLUDED_FIELDS),
        project_id=verification['project_id'],
        project_configuration_sha256=verification['project_configuration_sha256'],
        model_resources_sha256=binding['model_resources_sha256'],
        scope_descriptor=binding['scope_descriptor'],
        configuration_sha256=binding['configuration_sha256'],
        policy={k: v for k, v in data['policy'].items() if k != 'verification_evaluation'},
        profile_rules_sha256=binding.get('profile_rules_sha256')))


def _request(context, data, verification):
    binding = data['binding']
    scope = binding['release_scope']
    if (not context._scope_matches or data['policy_reason'] or not scope
            or not scope['scope_applicability_complete'] or verification is None
            or verification['evaluation'] is None):
        raise ModelError('external_run_selection_unbound')
    aggregation = verification['aggregation']
    product = aggregation['input_binding']
    if product['binding_status'] != 'ready':
        raise ModelError('external_run_inputs_unbound')
    selection = aggregation['replacement_assessment']['assessment']['selection']
    evaluation = VerificationEvaluation(canonical_json_bytes(verification['evaluation']))
    target = dict(format_version=VERSION, project_id=verification['project_id'],
        project_configuration_sha256=verification['project_configuration_sha256'],
        release_sha256=data['selection']['release_sha256'],
        relation_rules_sha256=_review_rules(data, verification),
        release_scope_sha256=canonical_json_sha256(scope),
        profile_rules_sha256=binding.get('profile_rules_sha256'),
        product_sha256=product['state_sha256'], input_binding_sha256=aggregation['input_binding_sha256'],
        required_checks_sha256=selection['coverage']['required_set']['required_checks_sha256'],
        **{name: binding[name] for name in ('release_id', 'model_sources_sha256',
            'model_resources_sha256', 'configuration_sha256', 'policy_sha256', 'evaluation_sha256')})
    digest = canonical_json_sha256(target)
    return dict(target=target, target_sha256=digest, slots=expected_slots(selection, evaluation, digest))


def external_run_request(context):
    """Expose the required producer bindings. This request contains no authority."""
    from .readiness import ReleaseReadinessContext
    if type(context) is not ReleaseReadinessContext:
        raise ModelError('typed_release_readiness_context_required')
    verification = context._verification
    return _request(context, context.data, None if verification is None else verification.data)


def evaluate_external(context, data, raw, provider):
    """Reject the entire submission on admission error. Keep strict findings visible."""
    if type(raw) is not bytes:
        raise ModelError('external_run_bytes_required')
    bundle = parse_json_object(raw)
    from ..model._schema import _validate_native
    try:
        _validate_native(bundle, external_run_file_schema)
    except ModelError as error:
        raise ModelError('external_run_file_invalid', pointer=error.pointer) from error
    report = dict(format_version=VERSION, file_sha256=sha256(raw).hexdigest(),
                  target_sha256=bundle['target_sha256'], grant=None, status='rejected',
                  relation_rules_sha256=None, reasons=[], assignments=[], superseded=[])
    try:
        strict = context._verification
        observed = None if strict is None else strict.data
        request = _request(context, data, observed)
        if request['target_sha256'] != bundle['target_sha256']:
            raise ModelError('external_run_target_changed')
        now = waiver_time(data['binding']['evaluated_at'])
        grant = authorize(provider, request, report['file_sha256'], now)
        report['grant'] = asdict(grant)
        admitted = admit(context._model, bundle['observations'], request['slots'],
                         grant, now, observed['aggregation']['input_binding'])
        from ..verification._external_observations import combine
        verification, assignments = combine(context._model, observed, admitted)
    except ModelError as error:
        report['reasons'] = [error.reason]
        return context._verification, report
    report.update(assignments, relation_rules_sha256=request['target']['relation_rules_sha256'])
    report['status'] = 'blocked' if report['reasons'] else 'verified'
    return verification, report
