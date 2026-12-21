"""Small independent Appendix J selection and history cases."""
from copy import deepcopy

import pytest

from specroad.authoring.relation_status import relation_status_report
from specroad.changes import AuthoringError, TargetError
from specroad.changes._review_confirmation import authenticate, claim_for
from specroad.changes._review_selection import checked_selection
from specroad.cli.result_schemas import validate_result_document
from specroad.model.canonical import canonical_json_sha256 as digest
from specroad.model.errors import ModelError
from specroad.validation import ReviewVerification, ReviewVerifier
from support.domain import domain_value
from support.profiles import profile_data
from support.relations import aid, edge
from support.targets import model
from test_relation_review_sets import decisions
from test_relation_review_status import ACTOR, review
from test_verification_run_selection import case, observation


def inspect_selection(owned, ids):
    return relation_status_report(owned, review_ids=ids)['review_set']


def selected_rows(owned, ids, digest, chosen):
    _, selected = checked_selection(owned, ids, digest, chosen)
    return [value for value, context in selected.values()]


def pair():
    goals = [domain_value('goal', id=aid('goal', i)) for i in (1, 2)]
    links = [edge('addresses', goal['id'], number=i) for i, goal in enumerate(goals, 1)]
    source = domain_value('requirement', relations=links)
    return [source, *goals], [item['relation_id'] for item in links]


def test_exact_subset_keeps_other_decisions_out_and_cannot_reuse_a_stale_view():
    values, ids = pair()
    owned = model(values)
    observed = inspect_selection(owned, ids)
    before = observed['selection_sha256']
    assert not observed['approval_granted']
    assert before == inspect_selection(owned, list(reversed(ids)))['selection_sha256']
    assert [row['relation_id'] for row in selected_rows(owned, ids, before, ids[1:])] == ids[1:]
    for chosen in ([], ids + ids, ['unseen']):
        with pytest.raises(TargetError):
            selected_rows(owned, ids, before, chosen)
    for displayed in ([], ids + ids, ['unseen']):
        with pytest.raises(TargetError):
            inspect_selection(owned, displayed)
    only = inspect_selection(owned, ids[:1])
    with pytest.raises(TargetError, match='review_relation_not_displayed'):
        selected_rows(owned, ids[:1], only['selection_sha256'], ids[1:])
    edited = deepcopy(values)
    edited[1]['statement'] += ' Changed.'
    with pytest.raises(TargetError, match='review_selection_changed'):
        selected_rows(model(edited), ids, before, ids[1:])


def test_current_rejection_is_visible_and_blocks_the_whole_chosen_group():
    values, ids = pair()
    denied = review(values[0], values[1], decision='rejected')
    owned = model([*values, denied])
    observed = inspect_selection(owned, ids)
    rows = {row['relation_id']: row for row in observed['selection']['relations']}
    assert rows[ids[0]]['history'] == [denied]
    assert rows[ids[0]]['status']['reason'] == 'current_review_rejected'
    assert rows[ids[0]]['requires_individual_resolution']
    assert not rows[ids[1]]['requires_individual_resolution']
    with pytest.raises(TargetError, match='review_selection_requires_individual_resolution'):
        selected_rows(owned, ids, observed['selection_sha256'], ids)
    assert selected_rows(owned, ids, observed['selection_sha256'], ids[1:]) == [rows[ids[1]]]
    restored = review(values[0], values[1], number=21, time='2026-10-12T00:00:00Z')
    revised = model([*values, restored, denied])
    with pytest.raises(TargetError, match='review_selection_changed'):
        selected_rows(revised, ids, observed['selection_sha256'], ids[1:])
    current = inspect_selection(revised, ids)
    first, second = selected_rows(revised, ids, current['selection_sha256'], ids)
    assert first['history'] == [denied, restored] and first['status']['selected_review_id'] == restored['id']
    assert not first['requires_individual_resolution'] and second == rows[ids[1]]


def test_new_edge_and_profile_change_each_invalidate_the_entire_inspection():
    values, ids = pair()
    view = inspect_selection(model(values), ids)
    third = domain_value('goal', id=aid('goal', 3))
    added = edge('addresses', third['id'], number=3)
    new_source = dict(values[0], relations=[*values[0]['relations'], added])
    updated = model([new_source, *values[1:], third])
    different_rules = model(values, profiles=[profile_data(profile_id='core'), profile_data()])
    for changed in updated, different_rules:
        with pytest.raises(TargetError, match='review_selection_changed'):
            selected_rows(changed, ids, view['selection_sha256'], ids[:1])
    with pytest.raises(TargetError, match='review_selection_changed'):
        selected_rows(updated, [*ids, added['relation_id']], view['selection_sha256'], [added['relation_id']])
    for options in (dict(configuration_id='other'), dict(evaluation={}), dict(original_evaluation={})):
        with pytest.raises(TargetError, match='review_set_requires_explicit_ids_only'):
            relation_status_report(updated, review_ids=ids, **options)


def test_only_linked_ai_evidence_is_shown_and_it_cannot_override_a_rejection():
    values, evaluation, _, key = case(with_test=True)
    denied = review(values[0], values[1], decision='rejected')
    actor = {'producer_type': 'ai', 'producer_id': 'synthetic-assessor'}
    note = observation(values, evaluation, key, producer=actor, result='passed')
    unrelated = observation(values, evaluation, key, token='2', producer=actor)
    unrelated['subjects'] = [s for s in note['subjects'] if s['artifact_id'] != key['contract_id']]
    technical = observation(values, evaluation, key, token='3')
    ids = [denied['relation_id']]
    report = relation_status_report(model([*values, denied, technical, unrelated, note]), review_ids=ids)
    payload = dict(format_version='acceptance-read-v1', command_id='relation.status', observation=report)
    validate_result_document('acceptance-read-v1', payload)
    view = report['review_set']
    finding, = view['selection']['ai_findings']
    assert finding == dict(evidence_id=note['id'], producer=actor, result='passed',
        origin=note['origin'], produced_at=note['produced_at'], run_context=note['run_context'],
        artifact_sha256=digest(note), relation_ids=ids, currentness_checked=False, approval_granted=False)
    row, = view['selection']['relations']
    assert row['history'] == [denied] and row['requires_individual_resolution']
    assert row['status']['selected_review_id'] == denied['id']
    assert not view['approval_granted'] and view['selection_sha256'] == digest(view['selection'])
    finding['approval_granted'] = True
    with pytest.raises(ModelError):
        validate_result_document('acceptance-read-v1', payload)


def test_invalid_or_expanded_claim_and_mutated_verifier_input_are_never_authority():
    values, ids = pair()
    view = inspect_selection(model(values), ids)
    intent = dict(decisions(ids, view), command_id='relation.review')
    first = intent['confirmations'][0]
    for answers in ([], [first, first], [dict(first, decision='rejected')], [dict(first, actor=ACTOR)]):
        with pytest.raises(ModelError):
            claim_for(dict(intent, confirmations=answers), ACTOR, 'group')
    for bad in (dict(intent, source=values[0]['id']), dict(intent, selection_sha256='bad')):
        with pytest.raises(AuthoringError):
            claim_for(bad, ACTOR, 'group')
    with pytest.raises(AuthoringError, match='review_set_request_id_required'):
        claim_for(intent, ACTOR, None)
    claim = claim_for(intent, ACTOR, 'group')
    proof = ReviewVerification(view['selection_sha256'], digest(claim), True, True)

    def mutate(selection, received):
        selection['relations'].pop()
        received['confirmations'].clear()
        return proof

    with pytest.raises(AuthoringError, match='review_set_authentication_failed'):
        authenticate(ReviewVerifier('synthetic', '1', mutate), view['selection'], claim)
    assert digest(view['selection']) == proof.input_sha256 and digest(claim) == proof.review_sha256
    partial = dict(claim, confirmations=[first])
    with pytest.raises(AuthoringError, match='review_set_authentication_failed'):
        authenticate(ReviewVerifier('synthetic', '1', lambda *_: proof), view['selection'], partial)
