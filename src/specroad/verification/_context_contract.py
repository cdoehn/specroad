"""Read-only contract/check binding for an explicit configuration exception."""
from hashlib import sha256

from ..model.errors import ModelError
from .contracts import VerificationContract
from ._context_subject import owned_subject
from ._required_keys import same_slot
from ._subject_binding import recorded_subject, subject_binding, subject_issue


def prepare_contract(contract):
    """Own and bind only the invariant part of a typed contract."""
    owned = owned_subject(contract)
    value = owned.data
    binding = {**subject_binding(value),
               'source_sha256': sha256(owned.source_bytes).hexdigest(),
               'configuration_policy': value['configuration_policy']}
    return value, binding


def contract_check(data, record, contract, *, prepare=prepare_contract):
    """Bind supplied contract policy to this subject and recorded check.

    This checks the explicit contract's local declaration, not the project's
    independently resolved required-check set or authoritative run selection.
    """
    if type(contract) is not VerificationContract:
        raise ModelError('typed_verification_contract_required')
    value, binding = prepare(contract)
    subject = data['subject']
    subject_id = subject['id']
    kind = subject['artifact_type']
    digest = binding['verification_context_sha256']
    if kind in ('capability', 'requirement', 'task'):
        matches = subject_id in value['subjects']
    elif kind == 'test':
        matches = any(slot['test_id'] == subject_id for slot in value['evidence_slots'])
    else:
        matches = subject_id == value['id']
        if matches and subject_issue(data['subject_binding'], digest, contract=True):
            raise ModelError('verification_contract_subject_context_mismatch')
    if not matches:
        raise ModelError('verification_contract_subject_mismatch')
    run = record['run_context']
    if run is None:
        raise ModelError('verification_contract_check_required', pointer='/run_context')
    slots = [slot for slot in value['evidence_slots'] if same_slot(slot, run)]
    if not slots or (kind == 'test' and run['test_id'] != subject_id):
        raise ModelError('verification_contract_check_mismatch', pointer='/run_context')
    recorded = recorded_subject(record, value['id'])
    issue = subject_issue(recorded, digest, contract=True)
    reasons = [] if issue is None else [issue]
    if record['configuration_policy'] == 'independent' and value['configuration_policy'] != 'independent':
        reasons.append('independent_contract_required')
    independent = value['configuration_policy'] == 'independent' and not reasons
    return {'contract': binding,
            'recorded_contract': recorded, 'contract_check': slots[0],
            'contract_configuration_independent': independent}, reasons
