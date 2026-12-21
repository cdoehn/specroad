"""Repetition and substitution across independent observations of the same domain IDs."""
from copy import deepcopy
from dataclasses import replace

import pytest

from specroad.cli.application import execute
from specroad.cli.result_schemas import validate_result_document
from specroad.model.canonical import canonical_json_bytes as jcs, canonical_json_sha256 as digest
from specroad.model.errors import ModelError
from specroad.planning import assess_release_readiness
from specroad.planning.external_runs import external_run_request
from specroad.verification import VerificationEvaluation
from specroad.verification._external_run_slots import expected_slots, group_submissions
from support.acceptance_cli import project
from support.languages import small_restore_registry
from support.read_only import inventory, no_write_attempts
from support.records import ref
from test_external_release_runs import authority, fixture, package
from test_release_readiness import POLICY, RELEASE, context, gates
from test_release_readiness_right import refresh_reviews
from test_verification_run_replacements import decision, selection
from test_verification_run_selection import case, observation, select


def prepared(values, **kw):
    return context(values, language_registry=small_restore_registry(), **kw)


def slots_for(*runs):
    rows, descriptor, configuration, _ = case(direct=True, expected=runs)
    selection = select(rows, descriptor, configuration).data
    return expected_slots(selection, descriptor, 'a' * 64)


def test_another_run_cannot_inherit_a_previous_assignment():
    old, new = slots_for('ci:one'), slots_for('ci:two')
    [previous], [current] = old, new
    assert old[previous]['key'] == new[current]['key'] and previous != current
    with pytest.raises(ModelError) as caught:
        group_submissions(new, [(ref('EVD'), previous)], stored_ids=())
    assert caught.value.reason == 'external_run_slot_unknown'


def test_each_expected_run_survives_grouping_and_duplicates_never_override():
    slots = slots_for('ci:one', 'ci:two')
    first, second = slots
    left, right = ref('EVD', '1'), ref('EVD', '2')
    rows = [(right, first), (left, first)]
    assert group_submissions(slots, rows, stored_ids=()) == {first: (left, right), second: ()}
    for offered, stored in ((rows, (left,)), ([*rows, (right, second)], ())):
        with pytest.raises(ModelError) as caught:
            group_submissions(slots, offered, stored_ids=stored)
        assert caught.value.reason == 'external_run_evidence_duplicate'


def independent_case(run):
    records, evaluation = fixture(run=run)
    # No release edit between calls. A provisional selection cannot authorize release.
    records[0]['readiness_policy'] = dict(POLICY)
    records = refresh_reviews(records)
    number = '1' if run == 'ci:one' else '2'
    evaluation = VerificationEvaluation(jcs(dict(evaluation.data, evaluation_id='EVAL-' + number * 26)))
    ctx = prepared(records, evaluation=evaluation)
    document = package(ctx, records, evaluation, token=number)
    return ctx, document, authority(document)


def assess(ctx, payload, grant=None, *, explain=False):
    # The synthetic host can authorize even malformed originals. The reader
    # must independently enforce identity, selection, time and content.
    allowed = authority(payload) if grant is None else grant
    return assess_release_readiness(ctx, external_runs=jcs(payload),
                                    run_authority=lambda _: allowed, explain=explain)


def relations(result):
    rows = result.data['explanation']['groups']['relations']['items']
    return {row['relation_type']: row for row in rows}


def fingerprint(row):
    return (row['review'] or {}).get('review_binding_sha256')


def test_second_selection_needs_its_own_original_even_with_unchanged_sources():
    a, first, grant_a = independent_case('ci:one')
    b, second, grant_b = independent_case('ci:two')
    assert a._model.source_files == b._model.source_files
    before = assess_release_readiness(b).sha256
    left = assess(a, first, grant_a, explain=True)
    right = assess(b, second, grant_b, explain=True)
    assert first['observations'] != second['observations']
    assert left.data['input_sha256'] != right.data['input_sha256']
    assert relations(left) == relations(right)
    assert set(relations(left)) == {'scheduled_for', 'verified_by'}
    assert all(fingerprint(row) for row in relations(left).values())
    for result in left, right:
        validate_result_document('release-readiness-v2', result.data)
        assert all(r['status'] == 'current' and not r['open'] and r['review_in_scope']
                   for r in relations(result).values())
        assert gates(result)['verification']['status'] == 'passed'
        assert result.data['external_runs']['status'] == 'verified'
        assert result.data['provisional'] and not result.data['ready']
    assert grant_a.target_sha256 != grant_b.target_sha256
    for offered, permission, failure in (
            (first, grant_a, 'external_run_target_changed'),
            (second, grant_a, 'external_run_grant_target_changed'),
            (second, replace(grant_b, revoked=True), 'external_run_grant_revoked'),
            (second, replace(grant_b, expires_at='2026-10-22T00:00:00Z'), 'external_run_grant_not_current')):
        detail = assess(b, offered, permission).data['external_runs']
        assert detail['reasons'] == [failure] and not detail['assignments']
    assert assess_release_readiness(b).sha256 == before
    assert assess(b, second, grant_b, explain=True).sha256 == right.sha256


def test_rebinding_one_hash_does_not_move_an_observation_to_another_run():
    _, original, _ = independent_case('ci:one')
    ctx, second, _ = independent_case('ci:two')
    [row] = original['observations']
    original['target_sha256'] = second['target_sha256']
    assert assess(ctx, original, authority(original)).data['external_runs']['reasons'] == [
        'external_run_slot_unknown']
    row['slot_sha256'] = second['observations'][0]['slot_sha256']
    assert assess(ctx, original, authority(original)).data['external_runs']['reasons'] == [
        'external_run_identity_changed']

def test_exact_replacement_keeps_the_old_failure_for_audit_and_uses_the_terminal_result():
    values, base = fixture()
    original = package(prepared(values), values, base, result='failed')['observations'][0]['evidence']
    [required] = base.data['required_runs']
    key = {k: v for k, v in required.items() if k != 'run_ids'}
    swap = decision(key, 'ci:first', [original], ('ci:second',))
    swap['authorized_at'] = '2026-10-21T19:00:00Z'
    evaluation = selection(base, [swap])
    values[0]['readiness_policy']['verification_evaluation'] = evaluation.data
    ctx = prepared(values)
    payload = package(ctx, values, evaluation)
    old, new = payload['observations']
    old['evidence'] = original
    new['evidence']['produced_at'] = '2026-10-21T20:00:00Z'
    observed = assess(ctx, payload, explain=True)
    validate_result_document('release-readiness-v2', observed.data)
    detail = observed.data['external_runs']
    assert detail['status'] == 'verified' and not detail['reasons']
    [active], [prior] = detail['assignments'], detail['superseded']
    assert active['machine_verified'] and active['run_id'] == 'ci:second'
    assert prior['terminal_run_ids'] == ['ci:second'] and not prior['machine_verified']
    assert prior['evidence_set_sha256'] == swap['replaced_evidence_set_sha256']
    assert prior['run_id'] == 'ci:first' and prior['evidence'][0]['result'] == 'failed'
    assert prior['evidence'][0]['record_sha256'] == digest(original)
    assert gates(observed)['verification']['status'] == 'passed'
    new['evidence']['result'] = 'failed'
    failed = assess(ctx, payload)
    assert gates(failed)['verification']['status'] == 'failed'
    assert failed.data['external_runs']['superseded'] == [prior]
    assert failed.data['external_runs']['status'] == 'blocked'
    new['evidence']['result'] = 'passed'
    # An additional old result changes the exact set authorized by the human.
    extra = deepcopy(old)
    extra['evidence'].update(id=ref('EVD', '3'), result='passed')
    for observations in ([old, extra, new], [new], [old]):
        changed = assess(ctx, dict(payload, observations=observations))
        detail = changed.data['external_runs']
        assert detail['status'] == 'blocked' and not detail['superseded']
        assert 'replacement_binding_changed' in detail['reasons']
        assert not any(row['machine_verified'] for row in detail['assignments'])
        assert gates(changed)['verification']['status'] == 'incomplete'


def test_stored_pass_cannot_fill_an_omitted_external_slot():
    values, base = fixture()
    data = base.data
    [required] = data['required_runs']
    required['run_ids'].append('ci:second')
    evaluation = VerificationEvaluation(jcs(data))
    values[0]['readiness_policy']['verification_evaluation'] = evaluation.data
    stored = observation(values, evaluation, required, run='ci:second', token='3', result='passed')
    stored['configuration_policy'] = 'independent'
    values.append(stored)
    ctx = prepared(values)
    payload = package(ctx, values, evaluation)
    first, second = payload['observations']
    admitted = assess(ctx, payload)
    assert admitted.data['external_runs']['status'] == 'verified'
    partial = assess(ctx, dict(payload, observations=[first]), explain=True)
    [check] = partial.data['explanation']['groups']['checks']['items']
    assert check['open'] and 'external_run_evidence_missing' in check['reasons']
    detail = partial.data['external_runs']
    assert detail['status'] == 'blocked' and detail['reasons'] == ['external_run_evidence_missing']
    assert gates(partial)['verification']['status'] == 'incomplete'
    [present, absent] = detail['assignments']
    assert present['machine_verified'] and absent['run_id'] == 'ci:second'
    assert not absent['machine_verified'] and not absent['evidence']
    second['evidence']['id'] = stored['id']
    assert assess(ctx, payload).data['external_runs']['reasons'] == ['external_run_evidence_duplicate']


def test_active_failure_under_another_id_blocks_even_with_every_requested_slot_passed():
    values, evaluation = fixture()
    [required] = evaluation.data['required_runs']
    earlier = observation(values, evaluation, required, run='ci:previous', token='5')
    earlier['configuration_policy'] = 'independent'
    values.append(earlier)
    ctx = prepared(values)
    payload = package(ctx, values, evaluation)
    report = assess(ctx, payload)
    section = report.data['external_runs']
    assert section['assignments'][0]['machine_verified']
    assert section['status'] == 'blocked' and 'current_required_evidence_failed' in section['reasons']
    assert gates(report)['verification']['status'] == 'failed'
    # A run ID previously used for another product is an identity conflict.
    earlier['run_context'].update(run_id='ci:first', subject_state_sha256='e' * 64)
    changed = prepared(values)
    report = assess(changed, package(changed, values, evaluation))
    assert report.data['external_runs']['reasons'] == ['evidence_run_identity_conflict']


def test_even_an_authorized_file_must_bind_the_current_product_subject_configuration_and_time():
    values, evaluation = fixture()
    ctx = prepared(values)
    original = package(ctx, values, evaluation)
    for field, update, reason in (
            ('record', {'id': 'ALT-EVD-' + '2'*26}, 'artifact_identity_mismatch'),
            ('run_context', {'subject_state_sha256': '3'*64}, 'external_run_identity_changed'),
            ('run_context', {'test_id': ref('TEST', '2')}, 'external_run_identity_changed'),
            ('run_context', {'check_id': 'another'}, 'external_run_identity_changed'),
            ('subject', {'revision': 20}, 'external_run_subject_changed'),
            ('subject', {'artifact_sha256': '4'*64}, 'external_run_subject_changed'),
            ('subject', {'verification_context_sha256': '5'*64}, 'external_run_subject_changed'),
            ('record', {'configuration_hash': '6'*64}, 'external_run_configuration_changed'),
            ('record', {'produced_at': '2026-10-20T23:59:59.999999999Z'}, 'external_run_time_invalid'),
            ('record', {'produced_at': '2026-10-22T00:00:00.000000001Z'}, 'external_run_time_invalid')):
        payload = deepcopy(original)
        record = payload['observations'][0]['evidence']
        target = {'run_context': record['run_context'], 'subject': record['subjects'][0], 'record': record}
        target[field].update(update)
        detail = assess(ctx, payload).data['external_runs']
        assert detail['status'] == 'rejected' and detail['reasons'] == [reason], (field, update)
        assert not detail['assignments'] and not detail['superseded']
    original['observations'][0]['evidence']['produced_at'] = '2026-10-22T00:00:00Z'
    assert assess(ctx, original).data['external_runs']['status'] == 'verified'
    original['observations'][0]['evidence']['produced_at'] = '2026-10-21T00:00:00Z'
    assert assess(ctx, original).data['external_runs']['status'] == 'verified'


def test_conflicting_descriptor_stops_both_interfaces_before_processing_an_external_claim(tmp_path):
    values, _ = fixture()
    _, changed = fixture(run='ci:other')
    with pytest.raises(ModelError) as error:
        prepared(values, evaluation=changed)
    assert error.value.exit_code == 6
    root = tmp_path / 'project'
    project(root, artifacts=values)
    selection_path = tmp_path / 'selection.json'
    selection_path.write_bytes(changed.canonical_bytes)
    file = tmp_path / 'runs.json'
    file.write_bytes(b'{}')
    before = inventory(root)
    with no_write_attempts():
        result = execute(['release', 'readiness', RELEASE, '--evaluation', str(selection_path),
                          '--external-runs', str(file), '--format', 'json'], cwd=root).result
    assert result.exit_code == 6 and result.result is None
    assert before == inventory(root)


def reviewed_result(values, evaluation):
    ctx = prepared(values)
    return assess(ctx, package(ctx, values, evaluation), explain=True)


def test_stored_repeat_rechecks_release_endpoint_and_retains_independent_review():
    values, first = fixture()
    values = refresh_reviews(values)
    a = reviewed_result(values, first)
    before = relations(a)
    assert all(fingerprint(row) for row in before.values())
    [selected] = [v for v in values if v.get('relation_id') == before['verified_by']['id']]
    assert fingerprint(before['verified_by']) == digest(dict(
        relation_rules_sha256=a.data['external_runs']['relation_rules_sha256'],
        review_sha256=digest(selected)))
    data = first.data
    data['evaluation_id'] = 'EVAL-' + '3'*26
    data['required_runs'][0]['run_ids'] = ['ci:second']
    second = VerificationEvaluation(jcs(data))
    values[0]['readiness_policy']['verification_evaluation'] = second.data
    b = reviewed_result(values, second)
    changed = relations(b)
    assert not a.data['provisional'] and not b.data['provisional']
    assert a.data['external_runs']['target_sha256'] != b.data['external_runs']['target_sha256']
    assert b.data['external_runs']['assignments'][0]['run_id'] == 'ci:second'
    assert fingerprint(before['verified_by']) == fingerprint(changed['verified_by'])
    assert changed['scheduled_for']['status'] == 'stale'
    assert not fingerprint(changed['scheduled_for'])
    assert gates(b)['relations']['status'] == 'failed'


def test_endpoint_or_statement_change_reopens_just_the_affected_human_decisions():
    values, evaluation = fixture()
    values = refresh_reviews(values)
    original = reviewed_result(values, evaluation)
    baseline = relations(original)
    assert fingerprint(baseline['verified_by']) and fingerprint(baseline['scheduled_for'])
    for field in ('source', 'target', 'statement'):
        changed = deepcopy(values)
        if field == 'source':
            changed[1]['statement'] = 'The report must identify both endpoints.'
        elif field == 'target':
            changed[2]['oracle'] = 'Check both endpoint identities.'
        else:
            changed[1]['relations'][1]['rationale'] = 'The verification contract covers both endpoints.'
        result = reviewed_result(changed, evaluation)
        current = relations(result)
        assert result.data['external_runs']['status'] == 'verified'
        assert current['verified_by']['status'] == 'stale'
        assert current['verified_by']['next_action'] == 'review_changed_context'
        assert not fingerprint(current['verified_by'])
        if field == 'source':
            assert current['scheduled_for']['status'] == 'stale'
        else:
            assert fingerprint(current['scheduled_for']) == fingerprint(baseline['scheduled_for'])
        assert not result.data['ready']


def test_active_rules_participate_in_the_binding_and_a_preview_never_changes_it():
    values, evaluation = fixture()
    values = refresh_reviews(values)
    ctx = prepared(values)
    payload = package(ctx, values, evaluation)
    before = assess(ctx, payload, explain=True)
    grant = authority(payload)
    preview = assess_release_readiness(ctx, explain=True, external_runs=jcs(payload),
        run_authority=lambda _: grant, preview_profile='regulated')
    assert relations(before) == relations(preview)
    values[0]['readiness_policy'].update(format_version='1.2.0',
        review_profile=dict(profile='solo', version='1.0.0', release_version='1.2.0'))
    changed = prepared(values)
    assert assess(changed, payload).data['external_runs']['reasons'] == ['external_run_target_changed']
    updated = assess(changed, package(changed, values, evaluation), explain=True)
    old, new = relations(before)['verified_by'], relations(updated)['verified_by']
    assert old['review']['id'] == new['review']['id']
    assert fingerprint(old) and fingerprint(new) and fingerprint(old) != fingerprint(new)
    assert 'profile_activation_missing' in updated.data['profile_decision']['supplemental_blockers']
    assert not updated.data['ready']


def test_all_technical_checks_can_pass_but_missing_context_or_rejection_still_blocks():
    values, evaluation = fixture()
    values = refresh_reviews(values)
    review = next(v for v in values if v.get('target_id') == ref('VER'))
    algorithm = review.pop('context_hash_algorithm')
    ctx = prepared(values)
    before = assess_release_readiness(ctx, explain=True)
    assert relations(before)['verified_by']['status'] == 'current'
    uncertain = assess(ctx, package(ctx, values, evaluation), explain=True)
    row = relations(uncertain)['verified_by']
    assert 'relation_review_binding_unconfirmed' in row['reasons']
    assert row['next_action'] == 'review_changed_context' and not fingerprint(row)
    assert gates(uncertain)['relations']['status'] != 'passed'
    assert assess_release_readiness(ctx, explain=True).sha256 == before.sha256
    review.update(context_hash_algorithm=algorithm, decision='rejected')
    rejected = reviewed_result(values, evaluation)
    row = relations(rejected)['verified_by']
    assert row['status'] == 'rejected' and not fingerprint(row)
    assert gates(rejected)['relations']['status'] == 'failed'
    assert rejected.data['external_runs']['status'] == 'verified'
    assert not rejected.data['ready']


def test_an_unapproved_scope_cannot_obtain_external_assignments():
    values, evaluation = fixture()
    payload = package(prepared(values), values, evaluation)
    values[0].pop('scope_descriptor')
    ctx = prepared(values)
    with pytest.raises(ModelError, match='external_run_selection_unbound'):
        external_run_request(ctx)
    detail = assess(ctx, payload).data['external_runs']
    assert detail['reasons'] == ['external_run_selection_unbound']
    assert not detail['assignments'] and detail['grant'] is None
