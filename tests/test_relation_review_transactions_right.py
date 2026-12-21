"""One native write per isolated project, with explicit fault and conflict boundaries."""
from copy import deepcopy

from specroad.authoring.project_sources import AuthoringSources
from specroad.authoring.relation_status import relation_status_report
from specroad.changes import guarded_write, inspect_write_state
from specroad.changes.receipt_values import request_receipt_path
from specroad.cli.application import execute
from specroad.model.canonical import canonical_json_bytes as jcs, canonical_json_sha256 as digest
from specroad.validation import ReviewVerification
from support.native_plan_authoring import ACTOR, files, values
from test_invocation_lock import conflict
from test_relation_review_sets import example, decisions, host, write


def request(root):
    ids = example(root)
    view = relation_status_report(AuthoringSources(root).model, review_ids=ids)['review_set']
    data = decisions(ids, view)
    return data, view['selection']


def grant(data, view):
    return ReviewVerification(digest(view), digest(dict(data, reviewer=ACTOR, request_id='read-17')),
                              True, True)


def test_one_confirmed_id_leaves_its_sibling_unreviewed_and_prevents_reentry(tmp_path):
    data, view = request(tmp_path)
    data['confirmations'] = data['confirmations'][1:]
    proof = grant(data, view)
    attempts = []

    def authorize(selection, claim):
        if not attempts:
            attempts.append(execute(['relation', 'status'], cwd=tmp_path).result)
        return proof

    builder = host(authorize)
    success = write(tmp_path, data, builder)
    assert success.exit_code == 0, success
    conflict(attempts[0])
    after = files(tmp_path)
    rows = relation_status_report(AuthoringSources(tmp_path).model)['relations']
    assert [row['status'] for row in rows] == ['unreviewed', 'current']
    changed = deepcopy(data)
    changed['confirmations'][0]['reason'] = 'New claim against an old receipt.'
    retry = write(tmp_path, changed, builder)
    assert retry.exit_code == 6
    assert files(tmp_path) == {**after, 'review.json': jcs(changed)}


def test_revoked_authority_fails_before_any_decision_is_published(tmp_path):
    data, view = request(tmp_path)
    proof = grant(data, view)
    checks = []

    def authorize(selection, claim):
        checks.append(claim)
        if len(checks) == 1:
            return proof
        return ReviewVerification(proof.input_sha256, proof.review_sha256, True, False)

    original = values(tmp_path)
    blocked = write(tmp_path, data, host(authorize))
    assert blocked.exit_code != 0 and len(checks) > 1
    assert inspect_write_state(tmp_path)['state'] == 'clean'
    assert values(tmp_path) == original
    assert not (tmp_path / request_receipt_path('read-17')).exists()


def test_bad_second_answer_never_approves_the_first(tmp_path):
    data, view = request(tmp_path)
    original = values(tmp_path)
    data['confirmations'][1]['reason'] = ' '
    calls = []

    def authorize(selection, claim):
        calls.append(claim)
        return grant(data, view)

    result = write(tmp_path, data, host(authorize))
    assert result.exit_code != 0 and not calls
    assert values(tmp_path) == original
    assert not (tmp_path / request_receipt_path('read-17')).exists()


def test_interrupted_group_never_publishes_an_effective_partial_approval(tmp_path, monkeypatch):
    data, view = request(tmp_path)
    proof = grant(data, view)
    reached = []

    def interrupt(event):
        if event == 'effect_replaced:0':
            reached.append(event)
            raise OSError('synthetic interruption')

    monkeypatch.setattr(guarded_write, '_checkpoint', interrupt)
    result = write(tmp_path, data, host(lambda selection, claim: proof))
    assert reached and result.exit_code != 0
    state = inspect_write_state(tmp_path)
    assert state['state'] == 'corrupted' and state['manual_git_restore_required']
    assert not (tmp_path / request_receipt_path('read-17')).exists()
    blocked = files(tmp_path)
    assert execute(['relation', 'status'], cwd=tmp_path).result.exit_code != 0
    assert write(tmp_path, data, host(lambda *_: proof)).exit_code != 0
    assert files(tmp_path) == blocked
