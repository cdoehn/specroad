"""A single inspected model, two independent runs and a separate residual risk."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from specroad.authoring.relation_status import relation_status_report
from specroad.authoring.review_sets import compile_set
from specroad.changes import TargetError
from specroad.changes._review_selection import checked_selection
from specroad.changes.reviews import prepare_review_candidates
from specroad.cli.result_schemas import validate_result_document
from specroad.model.canonical import canonical_json_sha256 as digest
from specroad.model.identities import IdentityInventory
from specroad.planning import assess_release_readiness
from specroad.qualification.services import QualificationServices
from specroad.validation import ReviewVerification, ReviewVerifier
from support.domain import domain_value
from support.native_plan_authoring import ACTOR
from support.records import record_value, ref
from support.relations import edge, rid
from test_external_release_runs import package
from test_external_run_slots_right import assess, prepared
from test_relation_review_status import review
from test_release_readiness import POLICY, RELEASE, SCOPE_RELEASE, gates
from test_verification_evaluation import descriptor


def reference():
    risk = domain_value('risk')
    subjects = [ref('REQ', n) for n in ('1', '2')]
    slot = dict(check_id='overall', test_id=ref('TEST'))
    records = [domain_value('release', scope_descriptor=SCOPE_RELEASE, readiness_policy=dict(POLICY)),
               risk, record_value('test'), record_value('verification', subjects=subjects,
                   configuration_policy='independent', evidence_slots=[dict(slot, dimension='overall')])]
    for i, subject in enumerate(subjects, 1):
        code = record_value('code_ref', id=ref('CODE', str(i)), path=f'src/feature{i}.py')
        links = [edge('scheduled_for', RELEASE, 10 * i), edge('verified_by', ref('VER'), 10 * i + 1),
                 edge('implemented_by', code['id'], 10 * i + 2)]
        if i == 1:
            links.append(edge('mitigates', risk['id'], 13))
        requirement = domain_value('requirement', id=subject, relations=links,
                                   verification_plan_status='planned')
        records.extend([requirement, code])
        if i == 1:
            records.append(review(dict(requirement, relations=links[-1:]), risk, decision='rejected'))
    return records, [dict(slot, subject_artifact_id=subject, contract_id=ref('VER')) for subject in subjects]


def reviewed_model():
    records, checks = reference()
    model = prepared(records)._model
    displayed = [rid(i) for i in (10, 11, 12, 13, 20, 21, 22)]
    view = relation_status_report(model, review_ids=displayed)['review_set']
    chosen = [rid(i) for i in (11, 12, 21, 22)]
    data = dict(format_version='relation-review-set-v1', displayed_ids=displayed,
        selection_sha256=view['selection_sha256'], confirmations=[
            dict(relation_id=key, decision='confirmed', reason=f'Checked both endpoint statements of {key}.')
            for key in chosen])
    proof = ReviewVerification(digest(view['selection']), digest(dict(data, reviewer=ACTOR,
                               request_id='links')), True, True)
    services = QualificationServices(relation_reviewer=ReviewVerifier('synthetic', '1', lambda *_: proof))
    sources = SimpleNamespace(model=model,
        identities=IdentityInventory('SR', [v['id'] for v in records], (), ()))
    ops, time, _ = compile_set(dict(data, command_id='relation.review'), sources, ACTOR, 'links',
                               '2026-10-12T00:00:00Z', services)
    folded = prepare_review_candidates(model.artifacts, ops, metadata_policy_version='change-metadata-v1',
        actor=ACTOR, planned_at=time, model=model, source_files=model.source_files, **model.reservations)
    assert not folded.decisions
    decisions = {op['record']['relation_id']: op['record']['id'] for op in ops}
    assert list(decisions) == chosen and len(set(decisions.values())) == len(chosen)
    return folded.artifacts, checks, decisions


def test_verified_runs_do_not_supersede_rejections_missing_reviews_or_open_risks():
    values, checks, decisions = reviewed_model()
    bound_reviews = []
    for token in ('1', '3'):
        run = 'ci:batch-' + token
        evaluation = descriptor(evaluation_id='EVAL-' + token * 26,
            required_runs=[dict(key, run_ids=[run]) for key in checks])
        ctx = prepared(values, evaluation=evaluation)
        strict = assess_release_readiness(ctx)
        document = package(ctx, values, evaluation, token=token)
        result = assess(ctx, document, explain=True)
        validate_result_document('release-readiness-v2', result.data)
        assert not result.data['ready'] and not result.data['approval_granted']
        assert gates(result)['verification']['status'] == 'passed'
        assignments = result.data['external_runs']['assignments']
        assert len(assignments) == 2 and all(r['machine_verified'] and r['run_id'] == run for r in assignments)
        groups = result.data['explanation']['groups']
        rows = {r['id']: r for r in groups['relations']['items']}
        assert groups['relations']['by_status'] == {'current': 4, 'rejected': 1, 'missing': 2}
        assert rows[rid(13)]['next_action'] == 'resolve_rejection'
        assert rows[rid(10)]['next_action'] == rows[rid(20)]['next_action'] == 'review_relation'
        assert {k: rows[k]['review']['id'] for k in decisions} == decisions
        bound_reviews.append([rows[k]['review']['review_binding_sha256'] for k in decisions])
        risk, = groups['risks']['items']
        assert risk['open'] and not risk['review_verified'] and risk['required_actor'] == 'authenticated_human'
        assert 'risk_status_open' in risk['reasons'] and risk['impact'] == 'high'
        assert risk['mitigation_ids'] == [ref('REQ', '1')] and len(risk['check_ids']) == 1
        assert assess_release_readiness(ctx).sha256 == strict.sha256
    assert bound_reviews[0] == bound_reviews[1]
    missing = assess(ctx, dict(document, observations=document['observations'][:1]), explain=True)
    assert gates(missing)['verification']['status'] != 'passed'
    assert 'external_run_evidence_missing' in missing.data['external_runs']['reasons']
    assert missing.data['explanation']['groups']['checks']['open_count'] == 1


def test_editing_one_code_target_reopens_only_its_review_but_invalidates_the_whole_pending_set():
    values, _, decisions = reviewed_model()
    ids = list(decisions)
    before = relation_status_report(prepared(values)._model, review_ids=ids)['review_set']
    edited = deepcopy(values)
    next(v for v in edited if v['id'] == ref('CODE', '1'))['path'] = 'src/replaced.py'
    model = prepared(edited)._model
    with pytest.raises(TargetError, match='review_selection_changed'):
        checked_selection(model, ids, before['selection_sha256'], [rid(22)])
    after = relation_status_report(model, review_ids=ids)['review_set']
    statuses = {row['relation_id']: row['status'] for row in after['selection']['relations']}
    assert statuses[rid(12)]['status'] == 'suspect'
    assert statuses[rid(12)]['historical_review_ids'] == [decisions[rid(12)]]
    for key in (rid(11), rid(21), rid(22)):
        assert statuses[key]['status'] == 'current' and statuses[key]['selected_review_id'] == decisions[key]
