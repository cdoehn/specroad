"""Compile one explicit review set under the native writer and replay its receipt."""
from ..changes._review_confirmation import authenticate, claim_for, from_operations, inspect_claim
from ..changes.request_ids import AuthoringError
from ..changes.review_record import prepare_review_record, review_time
from ..model.identities import allocate_artifact_identity
from ..qualification.services import native_services


def is_set(intent):
    return (type(intent) is dict and intent.get('command_id') == 'relation.review'
            and 'format_version' in intent)


def verify_replay(intent, ops, actor, request_id):
    # The receipt is bound to the old model. Never authenticate a different
    # claim or create a fresh decision from a replay.
    if (not is_set(intent) or 'review_set' not in ops[0]
            or claim_for(intent, actor, request_id) != from_operations(ops, actor)):
        raise AuthoringError('request_operations_conflict', exit_code=6)


def compile_set(intent, sources, actor, request_id, time, services):
    claim = claim_for(intent, actor, request_id)
    selection, selected = inspect_claim(sources.model, claim)
    verifier = native_services(services).relation_reviewer
    marker = authenticate(verifier, selection, claim)
    for row, context in selected.values():
        time = review_time(row['history'], context, time)

    inventory = sources.identities
    ops = []
    for answer in claim['confirmations']:
        _, context = selected[answer['relation_id']]
        allocated = allocate_artifact_identity('relation_review', inventory)
        inventory = allocated.inventory
        record = prepare_review_record(context, allocated.identity, actor=actor, planned_at=time,
                                       decision=answer['decision'], reason=answer['reason'])
        ops.append(dict(op='relation_review_record', record=record, approval_withdrawals=[],
                        source=context.source.artifact_id, target=context.target.artifact_id,
                        expected_sha256=context.source.artifact_sha256))
    ops[0]['review_set'] = marker
    return ops, time, verifier
