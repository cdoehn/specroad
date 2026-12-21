"""Bind an explicit human decision to one inspected view and request.

The persisted descriptor lets a reader reconstruct the exact claim. It cannot
replace the live verifier supplied by the invocation's trusted host.
"""
from copy import deepcopy
from re import fullmatch

from ..model.canonical import canonical_json_sha256 as digest
from ..validation import ReviewVerification, ReviewVerifier
from ._common import _text
from ._review_selection import checked_selection, selection_ids
from .request_ids import AuthoringError
from .target_values import TargetError


FORMAT = 'relation-review-set-v1'


def claim_for(intent, actor, request_id):
    if (set(intent) != {'command_id', 'format_version', 'displayed_ids',
                        'selection_sha256', 'confirmations'}
            or intent['command_id'] != 'relation.review' or intent['format_version'] != FORMAT
            or type(intent['displayed_ids']) is not list
            or type(intent['confirmations']) is not list):
        raise AuthoringError('explicit_review_set_required')
    if actor['actor_type'] != 'human':
        raise AuthoringError('human_review_required', exit_code=7)
    if not request_id:
        raise AuthoringError('review_set_request_id_required')
    if (type(intent['selection_sha256']) is not str
            or not fullmatch('[a-f0-9]{64}', intent['selection_sha256'])):
        raise AuthoringError('review_selection_digest_required', pointer='/selection_sha256')
    displayed = selection_ids(intent['displayed_ids'])
    answers = {}
    for answer in intent['confirmations']:
        if (type(answer) is not dict or set(answer) != {'relation_id', 'decision', 'reason'}
                or answer['decision'] != 'confirmed' or type(answer['relation_id']) is not str
                or answer['relation_id'] in answers):
            raise AuthoringError('explicit_individual_confirmation_required')
        _text(answer['reason'], '/confirmations/reason')
        answers[answer['relation_id']] = answer
    chosen = selection_ids(list(answers))
    if not set(chosen) <= set(displayed):
        raise TargetError('review_relation_not_displayed')
    return dict(format_version=FORMAT, reviewer=actor, request_id=request_id,
                displayed_ids=displayed, selection_sha256=intent['selection_sha256'],
                confirmations=[answers[key] for key in chosen])


def from_operations(ops, actor):
    """Recover the claim from the marker and every record, including singletons."""
    marker = ops[0]['review_set']
    if any('reason' not in op['record'] or 'comment' in op['record']
           or op['approval_withdrawals'] or 'expected_sha256' not in op or 'expected_revision' in op
           for op in ops):
        raise TargetError('review_set_record_mismatch')
    answers = [{key: op['record'][key] for key in ('relation_id', 'decision', 'reason')}
               for op in ops]
    claim = claim_for(dict(command_id='relation.review', format_version=marker['format_version'],
        displayed_ids=marker['displayed_ids'], selection_sha256=marker['selection_sha256'],
        confirmations=answers), actor, marker['request_id'])
    if (claim['confirmations'] != answers or claim['displayed_ids'] != marker['displayed_ids']
            or digest(claim) != marker['review_sha256']):
        raise TargetError('review_set_binding_mismatch')
    return claim


def inspect_claim(model, claim):
    return checked_selection(model, claim['displayed_ids'], claim['selection_sha256'],
                             [row['relation_id'] for row in claim['confirmations']])


def authenticate(verifier, selection, claim):
    if type(verifier) is not ReviewVerifier:
        raise AuthoringError('review_set_verifier_required', exit_code=7)
    bound = digest(claim)
    view, decision = deepcopy(selection), deepcopy(claim)
    try:
        observation = verifier.check(view, decision)
        if (type(observation) is ReviewVerification and observation.authenticated_human is True
                and observation.current is True and observation.input_sha256 == claim['selection_sha256']
                and observation.review_sha256 == bound and digest(view) == claim['selection_sha256']
                and digest(decision) == bound):
            return dict(format_version=FORMAT, displayed_ids=claim['displayed_ids'],
                        selection_sha256=claim['selection_sha256'], request_id=claim['request_id'],
                        review_sha256=bound, verifier_id=verifier.verifier_id, version=verifier.version)
    except Exception:
        pass  # Never include provider exceptions or untrusted proof material in diagnostics.
    raise AuthoringError('review_set_authentication_failed', exit_code=7)
