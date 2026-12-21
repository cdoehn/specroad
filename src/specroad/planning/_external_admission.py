"""Invocation-only external-runs-v1. No credential or decision is read from the project."""
from dataclasses import asdict, dataclass
import re

from ..model.canonical import canonical_json_bytes
from ..model.errors import ModelError
from ..model.paths import artifact_path
from ..model.waiver_fields import waiver_time
from ..storage.json_syntax import parse_json_object
from ..storage.record_artifact import RecordArtifact
from ..verification._external_run_slots import group_submissions
from ..verification._required_keys import required_subjects
from ..verification._subject_binding import subject_binding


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


def authorize(provider, request, file_sha256, now):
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


@dataclass(frozen=True)
class AdmittedRuns:
    """Only records that passed every admission check, with all expected slots."""
    records: dict[str, tuple[RecordArtifact, dict]]
    grouped: dict[str, tuple[str, ...]]
    slots: dict[str, dict]
    contracts: dict[str, dict]


def admit(model, rows, slots, grant, now, product):
    if not rows:
        raise ModelError('external_run_evidence_missing')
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
        required = required_subjects(key)
        for identity in required:
            if identity not in bindings:
                bindings[identity] = subject_binding(documents[identity])
        if ({v['artifact_id']: v for v in value['subjects']} !=
                {identity: bindings[identity] for identity in required}):
            raise ModelError('external_run_subject_changed')
        admitted[record.id] = record, record.data
    contracts = {slot['key']['contract_id'] for slot in slots.values()}
    return AdmittedRuns(admitted, grouped, slots, {key: documents[key] for key in contracts})
