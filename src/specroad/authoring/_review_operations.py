"""One relation decision. The caller owns selection, authority and allocation."""
from ..changes import ChangeOperation
from ..changes.review_record import prepare_review_record


def operation_data(intent, record, withdrawals):
    """Keep the original source guards, including the hash-only guard of a set."""
    return {'op': 'relation_review_record', 'source': intent['source'],
            'target': record['target_id'], 'record': record, 'approval_withdrawals': withdrawals,
            **{key: intent[key] for key in ('expected_revision', 'expected_sha256') if key in intent}}


def confirmed_data(intent, context, identity, *, actor, planned_at):
    record = prepare_review_record(context, identity, actor=actor, planned_at=planned_at,
        decision=intent['decision'], reason=intent['reason'], comment=intent.get('comment'))
    return operation_data(intent, record, [])


def replay_operation(intent, record, withdrawals):
    """Keep the recorded actor, time and observations, but reapply all caller input."""
    value = {key: item for key, item in record.items() if key != 'comment'}
    value.update({key: intent[key] for key in ('relation_id', 'decision', 'reason')})
    if 'comment' in intent:
        value['comment'] = intent['comment']
    return ChangeOperation(operation_data(intent, value, withdrawals))
