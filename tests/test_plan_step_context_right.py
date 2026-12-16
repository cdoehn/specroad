"""Small native projects for step selection, status, and complete graph evidence."""
from hashlib import sha256

from specroad.cli.application import execute
from specroad.model.canonical import canonical_json_sha256
from support.native_plan_authoring import files
from support.plan_coverage import binding, claim, pair, project, requirement
from support.plan_graph import aid
from support.plan_sources import token
from support.records import record_value
from test_plan_context import result


def _read(root, step, *flags):
    return execute(['plan', 'context', '--format', 'json', '--step', step, *flags], cwd=root).result


def _rejected(outcome, reason):
    assert outcome.exit_code == 3 and outcome.diagnostics, outcome.as_dict()
    assert any(d.rationale == reason for d in outcome.diagnostics), outcome.as_dict()
    assert outcome.result is None and outcome.result_ref is None


def _model(tmp_path, pairs, artifacts):
    return project(tmp_path / 'project', pairs, artifacts, bundled=False, artifacts=[])


def _prerequisite(n, plan, entry):
    return dict(plan_id=plan['id'], entry_id=entry['id'], relation_id='REL-' + token(n))


def test_repeated_number_requires_qualification_and_never_grants_approval(tmp_path):
    req = requirement(1)
    left, done = pair(2, [req], [binding(req, 2)], implemented=True)
    right, todo = pair(3, [req], [binding(req, 3)])
    done['display_id'] = todo['display_id'] = '15.C'
    root = _model(tmp_path, [(left, done), (right, todo)], [req])
    before = files(root)

    for step, flags, reason in (
        ('15.C', (), 'plan_context_step_ambiguous'),
        ('15', (), 'plan_context_step_missing'),
        (aid('PENTRY', 909), (), 'plan_context_step_missing'),
        (left['id'], (), 'plan_context_step_wrong_type'),
        (done['id'], ('--plan', right['id']), 'plan_context_step_owner_mismatch'),
        ('15.C', ('--plan', aid('IPLAN', 909)), 'plan_context_plan_required'),
    ):
        _rejected(_read(root, step, *flags), reason)

    for plan, entry in ((left, done), (right, todo)):
        payload = result(_read(root, '15.C', '--plan', plan['id']))
        assert payload == result(_read(root, entry['id']))
        context = payload['context']
        assert context['entry_id'] == entry['id'] and context['plan_id'] == plan['id']
        assert not context['approval_granted'] and not context['write_authorized']
        progress = context['progress']
        assert progress['stored_completed'] is entry['implemented']
        assert progress['completed_required'] == int(entry['implemented'])
        assert progress['readiness']['ready'] and not progress['readiness']['worker_started']
        assert not progress['git_status_evaluated']
        assert {n['id'] for n in context['nodes']} == {plan['id'], entry['id'], req['id']}
    assert files(root) == before


def test_stored_checkmark_does_not_remove_a_blocker(tmp_path):
    req = requirement(1)
    a, first = pair(2, [req])
    b, next_entry = pair(3, [req], implemented=True)
    ref = _prerequisite(104, a, first)
    next_entry['prerequisites'] = [ref]
    root = _model(tmp_path, [(a, first), (b, next_entry)], [req])
    before = files(root)
    context = result(_read(root, next_entry['id']))['context']
    ready = context['progress']['readiness']
    assert ready['stored_completed'] and ready['contradiction'] and not ready['ready']
    assert ready['blockers'] == [dict(reason='not_completed', artifact_id=first['id'],
        path=[next_entry['id'], first['id']], relation_ids=[ref['relation_id']])]
    assert not ready['approval_granted'] and not ready['worker_started']
    assert files(root) == before


def test_cross_plan_claims_keep_declaring_carriers_without_sibling_work(tmp_path):
    req = requirement(1)
    member = pair(10, [req], [binding(req, 10)])
    owners = [pair(11, [req]), pair(12, [req])]
    # The same claim token is legal under two distinct owning plans.
    for owner, _ in owners:
        owner['coverage_claims'] = [claim(req, 13, [member])]
    root = _model(tmp_path, [*owners, member], [req])
    before = files(root)
    plan, entry = member
    context = result(_read(root, entry['id']))['context']
    nodes = {n['id']: n for n in context['nodes']}
    assert set(nodes) == {plan['id'], entry['id'], req['id']}
    paths = nodes[req['id']]['paths']
    assert len(paths) == 3 and all(p['source_id'] == entry['id'] for p in paths)
    assert {(p['plan_id'], p['claim_id']) for p in paths if p['type'] == 'contribution'} == {
        (owner['id'], owner['coverage_claims'][0]['claim_id']) for owner, _ in owners}
    originals = context['plan_carriers']
    assert {c['plan_id'] for c in originals} == {p['id'] for p, _ in [*owners, member]}
    for carrier in originals:
        raw = before[carrier['path']]
        assert carrier['source'].encode() == raw and carrier['sha256'] == sha256(raw).hexdigest()


def test_missing_declared_subject_prevents_a_partial_step_result(tmp_path):
    req = requirement(1)
    plan, entry = pair(3, [req], [binding(req, 3)])
    evidence = record_value('evidence')
    evidence['subjects'][0]['artifact_id'] = requirement(99)['id']
    root = _model(tmp_path, [(plan, entry)], [req, evidence])
    _rejected(_read(root, entry['id']), 'plan_context_target_missing_or_wrong_type')


def test_cycle_in_other_plan_cannot_be_hidden_by_empty_preview(tmp_path):
    req = requirement(1)
    a, first = pair(2, [req])
    b, second = pair(3, [req])
    first['prerequisites'] = [_prerequisite(105, b, second)]
    second['prerequisites'] = [_prerequisite(106, a, first)]
    separate = pair(4, [req])
    root = _model(tmp_path, [(a, first), (b, second), separate], [req])
    _rejected(_read(root, separate[1]['id'], '--limit', '0'), 'plan_prerequisite_cycle')


def test_preview_is_separate_from_missing_groups_and_the_full_hash(tmp_path):
    req = requirement(1)
    plan, entry = pair(3, [req])
    root = _model(tmp_path, [(plan, entry)], [req])
    payload = result(_read(root, entry['id'], '--offset', '0' * 5000 + '1', '--limit', '1'))
    context = payload['context']
    ids = sorted([entry['id'], plan['id']])
    assert payload['page'] == dict(offset=1, limit=1, total=2, node_ids=ids[1:])
    assert [n['id'] for n in context['nodes']] == ids
    assert context['missing_links'] == sorted(context['groups'])
    assert not any(context['groups'].values()) and context['complete']
    beyond = result(_read(root, entry['id'], '--offset', '3'))
    assert beyond['page']['node_ids'] == []
    assert beyond['context'] == context and beyond['context_sha256'] == canonical_json_sha256(context)
    _rejected(_read(root, entry['id'], '--limit', '9' * 5000), 'nonfinite_number')
