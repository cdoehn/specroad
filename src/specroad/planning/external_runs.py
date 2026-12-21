"""Invocation-only external-runs-v1. No credential or decision is read from the project."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import re

from ..model.canonical import canonical_json_bytes, canonical_json_sha256
from ..model.errors import ModelError
from ..model.paths import artifact_path
from ..model.waiver_fields import waiver_time
from ..storage.json_syntax import parse_json_object
from ..storage.record_artifact import RecordArtifact
from ..verification._external_run_slots import expected_slots, group_submissions
from ..verification._required_keys import required_subjects
from ..verification._subject_binding import subject_binding
from ..verification.evaluation import VerificationEvaluation


VERSION = 'external-runs-v1'


def _digest(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


@dataclass(frozen=True)
class ExternalRunGrant:
    """Live host authorization of one complete original file from one verified producer.

    The authority looks up its own trusted inventory by target. It never gets a
    proposed digest from the reader and must recheck authorization on each call.
    """
    authority_id: str
    grant_id: str
    target_sha256: str
    file_sha256: str
    producer_type: str
    producer_id: str
    valid_from: str
    expires_at: str
    revoked: bool

    def __post_init__(self):
        if (any(type(v) is not str or not v or v.strip() != v or '\0' in v
                for v in (self.authority_id, self.grant_id, self.producer_id))
                or self.producer_type not in ('ci', 'tool', 'monitoring')
                or type(self.revoked) is not bool
                or not _digest(self.target_sha256) or not _digest(self.file_sha256)
                or waiver_time(self.valid_from) >= waiver_time(self.expires_at)):
            raise ModelError('external_run_grant_invalid')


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


def _grant(provider, request, file_sha256, now):
    if not callable(provider):
        raise ModelError('external_run_authority_unavailable')
    try:
        # Keep the independent request immutable even for an in-process host.
        original = provider(parse_json_object(canonical_json_bytes(request)))
    except Exception as error:
        raise ModelError('external_run_authority_unavailable') from error
    if type(original) is not ExternalRunGrant:
        raise ModelError('external_run_grant_required')
    grant = ExternalRunGrant(**asdict(original))
    if grant.target_sha256 != request['target_sha256']:
        raise ModelError('external_run_grant_target_changed')
    if grant.revoked:
        raise ModelError('external_run_grant_revoked')
    if not waiver_time(grant.valid_from) <= now < waiver_time(grant.expires_at):
        raise ModelError('external_run_grant_not_current')
    if grant.file_sha256 != file_sha256:
        raise ModelError('external_run_file_changed')
    return grant


def _records(model, rows, slots, grant, now, product):
    documents = {a['id']: a for a in model.artifacts}
    reserved = set(documents).union(model.reserved_artifact_ids, model.previously_approved_ids)
    grouped = group_submissions(slots, ((row['evidence'].get('id'), row['slot_sha256'])
                                for row in rows), stored_ids=reserved)
    admitted = {}
    bindings = {}
    for row in rows:
        value = row['evidence']
        path = artifact_path('evidence', value['id'], model.configuration.id_prefix)
        record = RecordArtifact(canonical_json_bytes(value), expected_type='evidence', path=path)
        if (value['relations'] or value.get('attachments') or value.get('extensions')
                or 'applicability' in value or 'unbound_reason' in value):
            raise ModelError('external_run_nonlocal_evidence')
        producer = value['producer']
        if (producer['producer_type'], producer['producer_id']) != (grant.producer_type, grant.producer_id):
            raise ModelError('external_run_producer_forbidden')
        if not waiver_time(grant.valid_from) <= waiver_time(value['produced_at']) <= now:
            raise ModelError('external_run_time_invalid')
        slot = slots[row['slot_sha256']]
        key = slot['key']
        run = value['run_context']
        if (run is None or run['run_id'] != slot['run_id'] or run['test_id'] != key['test_id']
                or run['check_id'] != key['check_id'] or run['subject_id'] != product['subject_id']
                or run['subject_state_sha256'] != product['state_sha256']):
            raise ModelError('external_run_identity_changed')
        if ('configuration_hash' not in value or value['configuration_hash'] != product['configuration_hash']
                or value.get('configuration_policy') not in ('bound', 'independent')):
            raise ModelError('external_run_configuration_changed')
        for identity in required_subjects(key):
            if identity not in bindings:
                bindings[identity] = subject_binding(documents[identity])
        if ({v['artifact_id']: v for v in value['subjects']} !=
                {identity: bindings[identity] for identity in required_subjects(key)}):
            raise ModelError('external_run_subject_changed')
        admitted[record.id] = record
    return admitted, grouped, documents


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
        grant = _grant(provider, request, report['file_sha256'], now)
        report['grant'] = asdict(grant)
        if not bundle['observations']:
            raise ModelError('external_run_evidence_missing')
        records, grouped, documents = _records(context._model, bundle['observations'], request['slots'],
            grant, now, observed['aggregation']['input_binding'])
        from ..verification._external_observations import combine
        verification, assignments = combine(context._model, observed, documents, records, grouped, request['slots'])
    except ModelError as error:
        report['reasons'] = [error.reason]
        return context._verification, report
    report.update(assignments, relation_rules_sha256=request['target']['relation_rules_sha256'])
    report['status'] = 'blocked' if report['reasons'] else 'verified'
    return verification, report
