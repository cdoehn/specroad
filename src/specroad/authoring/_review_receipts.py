"""Committed results and replay for the two single-review services."""
from ..changes import (AuthoringError, prepare_authoring_request, read_transaction_completion,
                       resolve_normative_request)
from ..changes._lock_files import LockFiles
from ..changes.receipt_read import _CompletionProof, _read_confirmed_request
from ..diagnostics import Diagnostic, code_metadata
from ..model.paths import artifact_path
from ._review_operations import replay_operation


def review_result(record, completion, *, replayed):
    from ..changes.plan_impact import completion_impacts
    return {'format_version': '1.0.0', 'command_id': 'relation.review',
        'review_id': record['id'], 'relation_id': record['relation_id'],
        'source_id': record['source_id'], 'target_id': record['target_id'],
        'decision': record['decision'], 'review_state': record['review_state'],
        'maturity': record['maturity'], 'revision': record['revision'],
        'path': artifact_path('relation_review', record['id'], record['id'].split('-')[0]),
        'write_state': 'committed', 'replayed': replayed, 'completion': completion.data,
        **completion_impacts(completion)}


def coupled_result(operation, completion, *, plan_sha256, target_root, replayed=False):
    data = operation.data
    record = data['record']
    negative = record['decision'] == 'rejected'
    diagnostic = Diagnostic('SRV027', 'error', 'review_outcome', code_metadata('SRV027')['meaning'],
        rule_id='core:relation-review-status', artifact_id=record['source_id'],
        rationale='current_review_rejected',
        related_ids=(record['relation_id'], record['target_id'], record['id']))
    withdrawals = [{'artifact_id': item['target'], 'base_revision': item['expected_revision'],
        'target_revision': item['expected_revision'] + 1, 'from': 'approved', 'to': 'proposed',
        'relation_id': record['relation_id'], 'review_id': record['id'], 'reason': item['reason']}
        for item in data['approval_withdrawals']]
    return {**review_result(record, completion, replayed=replayed),
        'plan_sha256': plan_sha256, 'target_model_root_sha256': target_root,
        'approval_withdrawals': withdrawals, 'relation_status': 'invalid' if negative else 'current',
        'assessment_status': 'failed' if negative else 'passed',
        'assessment_scope': 'recorded_review_outcome_only',
        'diagnostics': [diagnostic.as_dict()] if negative else [], 'approval_granted': False}


def replay_single(source, intent, actor, request_id, *, coupled):
    """Only the coupled outcome service may reconstruct approval withdrawals."""
    if request_id is None:
        return None
    receipt = _read_confirmed_request(source, request_id)
    if receipt is None:
        return None
    transaction = receipt.data['transaction_id']
    with LockFiles(source.boundary.root) as files:
        proof = _CompletionProof(files, source, transaction)
        journal = proof.journal.data
        expected = {'path': receipt.path, 'sha256': receipt.sha256}
        if journal['receipts']['request'] != expected:
            raise AuthoringError('request_receipt_changed', exit_code=6)
        operations = journal['authoring_binding']['operations']
        if (len(operations) != 1 or operations[0]['op'] != 'relation_review_record'
                or 'target_id' not in operations[0]['record']
                or (coupled and operations[0]['record']['decision'] not in ('confirmed', 'rejected'))):
            raise AuthoringError('request_operations_conflict', pointer='/request_id', exit_code=6)
        saved = operations[0]
        withdrawals = saved['approval_withdrawals'] if coupled else []
        operation = replay_operation(intent, saved['record'], withdrawals)
        request = prepare_authoring_request(command_id='relation review', actor=actor,
            operations=[operation.data], request_id=request_id)
        resolution = resolve_normative_request(source, request).data
        if resolution['action'] != 'replay' or resolution['receipt'] != expected:
            raise AuthoringError('request_receipt_changed', exit_code=6)
        proof.check()
        completion = read_transaction_completion(source, transaction)
        proof.check()
        if coupled:
            return coupled_result(operation, completion, replayed=True, plan_sha256=journal['plan_sha256'],
                                  target_root=journal['target_model_root_sha256'])
        return review_result(operation.data['record'], completion, replayed=True)
