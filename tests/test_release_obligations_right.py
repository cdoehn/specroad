"""SR120-01.R. Small closed graphs for ambiguous or incomplete release paths."""
from copy import deepcopy

from specroad.cli.application import execute
from specroad.model.canonical import canonical_json_bytes
from specroad.planning import ReleaseReadinessContext, assess_release_readiness
from support.acceptance_cli import project
from support.domain import domain_value
from support.languages import small_restore_registry
from support.read_only import inventory, no_write_attempts
from support.records import record_value, ref
from support.relations import edge, rid
from support.targets import model
from test_relation_review_status import review
from test_release_obligations import work_list
from test_release_profile_preview import authenticate, profile_source
from test_release_readiness import (NOW, POLICY, RELEASE, SCOPE_RELEASE, context, native_bindings,
                                   release_case, services)
from test_release_readiness_right import refresh_reviews
from test_release_scope import bindings_for
from test_verification_evaluation import descriptor
from test_verification_required_checks import condition


def release():
    return domain_value('release', scope_descriptor=deepcopy(SCOPE_RELEASE),
                        readiness_policy=deepcopy(POLICY))


def explained(records, **options):
    ctx = context(records, language_registry=small_restore_registry(), **options)
    return compare_blocked(ctx)


def compare_blocked(ctx, **options):
    return compare_reports(ctx, **options)[0]


def compare_reports(ctx, **options):
    with no_write_attempts():
        ordinary = assess_release_readiness(ctx, **options)
        detailed = assess_release_readiness(ctx, explain=True, **options)
    data = detailed.data
    view = work_list(data)
    del data['explanation']
    assert ordinary.exit_code == detailed.exit_code == 3
    assert canonical_json_bytes(ordinary.data) == canonical_json_bytes(data)
    return view, data


def test_a_reached_older_release_does_not_import_its_own_incoming_seeds():
    earlier, indirect = ref('REL', '1'), ref('REL', '4')
    adjacent = ref('REQ', '2')
    excluded = ref('REQ', '3')
    component = ref('COMP')
    records = [
        release(),
        domain_value('release', id=earlier), domain_value('release', id=indirect),
        domain_value('requirement', relations=[
            edge('scheduled_for', RELEASE, 1),
            edge('scheduled_for', earlier, 2),
            edge('duplicates', adjacent, 3),
            edge('depends_on', component, 4)]),
        domain_value('requirement', id=adjacent, relations=[
            edge('scheduled_for', earlier, 5), edge('scheduled_for', indirect, 8)]),
        domain_value('component', relations=[edge('depends_on', ref(), 6)]),
        domain_value('requirement', id=excluded, relations=[edge('scheduled_for', earlier, 7)])]
    view = explained(records)
    nodes = {row['id']: row for row in view['scope_paths'] if row['kind'] == 'artifact'}
    assert excluded not in nodes
    assert nodes[ref()]['parent']['identity'] == RELEASE
    for target, link in ((earlier, 2), (adjacent, 3), (component, 4)):
        assert nodes[target]['parent']['identity'] == ref()
        assert nodes[target]['relation_id'] == rid(link)
    links = {item['id']: item for item in view['groups']['relations']['items']}
    assert nodes[indirect]['parent']['identity'] == adjacent
    assert nodes[indirect]['relation_id'] == rid(8)
    assert set(links) == {rid(i) for i in (1, 2, 3, 4, 5, 6, 8)}
    assert links[rid(4)]['external_dependency'] is True
    assert links[rid(6)]['external_dependency'] is False
    assert links[rid(3)]['external_dependency'] is None
    assert explained(list(reversed(records)))['scope_paths'] == view['scope_paths']


def test_an_obsolete_rejection_remains_historical_and_never_approves_a_new_context():
    decision = domain_value('decision')
    source = domain_value('requirement', relations=[
        edge('scheduled_for', RELEASE, 1), edge('derived_from', decision['id'], 2)])
    old = review(dict(source, relations=source['relations'][1:]), decision, decision='rejected')
    source['statement'] = 'Every report must include the release identity.'
    source['revision'] += 1
    view = explained([release(), source, decision, old])
    missing, stale = view['groups']['relations']['items']
    assert missing['status'] == 'missing' and missing['review'] is None
    assert stale['status'] == 'stale' and stale['next_action'] == 'review_changed_context'
    assert stale['review']['id'] == old['id'] and not stale['review']['selected']
    assert stale['review']['decision'] == 'rejected' and stale['review']['reason'] == old['reason']
    assert stale['review_in_scope'] is False


def test_an_unresolvable_slot_never_leaves_a_partial_path_in_the_work_list():
    records, _ = release_case()
    contract = next(v for v in records if v['artifact_type'] == 'verification')
    contract['evidence_slots'][0]['test_id'] = ref('TEST', '5')
    view = explained(records)
    assert 'scope_incomplete' in view['provisional_reasons'] and not view['scope_paths']
    assert view['scope_error']['reason']
    assert any(item['gate_id'] == 'scope' and item['next_action'] == 'resolve_scope'
               for item in view['groups']['other']['items'])


def test_preview_never_inherits_a_second_role_or_redoes_the_host_review():
    records, _ = release_case()
    records[0]['readiness_policy'].update(format_version='1.2.0',
        review_profile=dict(profile='ai-assisted', version='1.0.0', release_version='2.3.0'))
    observed = []

    def verify(request, claim):
        observed.append(claim.data['kind'])
        return authenticate(request, claim)

    ctx = context(refresh_reviews(records), language_registry=small_restore_registry(),
                  profile_provider=profile_source('ai-assisted', 'ai_review', verify=verify))
    gates = services(ctx)
    with no_write_attempts():
        result = assess_release_readiness(ctx, gates=gates, explain=True, preview_profile='regulated')
    data = result.data
    assert observed == ['activation', 'ai_review']
    assert result.exit_code == 0 and data['profile_decision']['eligible']
    assert not data['profile_preview']['candidate']['eligible']
    assert not any(group['open_count'] for group in work_list(data)['groups'].values())


def test_current_review_outside_the_observed_closure_is_not_a_missing_vote():
    decision = domain_value('decision')
    source = release()
    source['relations'] = [edge('derived_from', decision['id'], 1)]
    vote = review(source, decision)
    supplied = model([source, decision, vote])
    ctx = ReleaseReadinessContext(supplied, RELEASE, evaluated_at=NOW,
                                  scope_bindings=bindings_for(supplied))
    view = compare_blocked(ctx)
    [link] = view['groups']['relations']['items']
    assert link['status'] == 'current' and link['open']
    assert link['review']['id'] == vote['id'] and link['review']['selected']
    assert link['review_in_scope'] is False
    assert 'required_relation_review_outside_scope' in link['reasons']
    assert link['next_action'] == 'include_required_review'


def test_invalid_endpoints_preserve_the_individual_causes_when_scope_fails():
    source = release()
    source['relations'] = [edge('depends_on', RELEASE, 1), edge('derived_from', ref('DEC'), 2)]
    ctx = ReleaseReadinessContext(model([source]), RELEASE, evaluated_at=NOW, scope_bindings=None)
    view = compare_blocked(ctx)
    assert view['scope_error'] and view['scope_paths'] == []
    first, second = view['groups']['relations']['items']
    assert 'self_relation_forbidden' in first['reasons']
    assert 'missing_relation_target' in second['reasons']
    for link in (first, second):
        assert link['status'] == 'invalid' and link['review_in_scope'] is None
        assert link['review'] is None and link['next_action'] == 'repair_relation'


def test_unresolved_applicability_and_a_closed_configuration_boundary_are_distinct():
    source = release()
    target = domain_value('requirement', id=ref('REQ', '2'), applicability=condition('windows'))
    records = [source, domain_value('requirement', relations=[
        edge('scheduled_for', RELEASE, 1), edge('conflicts_with', target['id'], 2)]),
        target, record_value('configuration')]
    unresolved = explained(records)
    assert unresolved['scope_error'] is None and unresolved['scope_paths']
    assert 'scope_incomplete' in unresolved['provisional_reasons']
    assert any(row['subject_id'] == target['id'] and 'scope_applicability_unresolved' in row['reasons']
               for row in unresolved['groups']['other']['items'])
    source['scope_descriptor']['configuration_id'] = ref('CFG')
    blocked = explained(records, configuration_id=ref('CFG'))
    assert not blocked['scope_paths']
    assert blocked['scope_error']['reason'] == 'scope_configuration_dependency'
    error = blocked['scope_error']['diagnostic']
    assert error['code'] == 'SRV141' and error['configuration_id'] == ref('CFG')
    assert (error['source_id'], error['target_id'], error['relation_id'], error['pointer']) == (
        ref(), target['id'], rid(2), '/relations/1/target')


def test_two_stale_artifacts_of_one_run_preserve_both_original_findings_on_one_check():
    records, _ = release_case()
    first = next(v for v in records if v['artifact_type'] == 'evidence')
    first['subjects'][0]['verification_context_sha256'] = '0' * 64
    second = deepcopy(first)
    second['id'] = ref('EVD', '5')
    records.append(second)
    contract = next(v for v in records if v['artifact_type'] == 'verification')
    contract['relations'].append(edge('produces', second['id'], 90))
    ctx = context(refresh_reviews(records), language_registry=small_restore_registry())
    view, data = compare_reports(ctx, gates=services(ctx))
    [check] = [row for row in view['groups']['checks']['items'] if row['status'] == 'stale']
    assert check['subject_id'] == ref('CAP') and check['next_action'] == 'renew_evidence'
    [run] = check['runs']
    assert {e['id'] for e in run['evidence']} == {first['id'], second['id']}
    assert all(e['freshness'] == 'stale' and 'required_evidence_stale' in e['reasons']
               for e in run['evidence'])
    [row] = [r for r in view['groups']['other']['items']
             if r['gate_id'] == 'coverage' and r['subject_id'] == check['subject_id']]
    assert 'evidence_stale' in row['reasons']
    coverage = next(g for g in data['gates'] if g['gate_id'] == 'coverage')
    findings = [coverage['findings'][i] for i in row['finding_indices']]
    assert sorted(f['evidence_ids'] for f in findings if f['reason'] == 'evidence_stale') == [
        [first['id']], [second['id']]]


def test_a_stored_manifest_without_original_bytes_or_roles_cannot_close_a_check():
    records, _ = release_case()
    supplied = context(records, language_registry=small_restore_registry())._model
    ctx = ReleaseReadinessContext(supplied, RELEASE, evaluated_at=NOW,
                                  scope_bindings=native_bindings(supplied))
    view = compare_blocked(ctx)
    assert view['provisional']
    assert {'evaluation_input_bytes_required', 'evaluation_input_roles_required'} <= set(
        view['provisional_reasons'])
    checks = view['groups']['checks']
    assert checks['total'] == checks['open_count'] == 3
    assert all(item['next_action'] == 'bind_evaluation_inputs' for item in checks['items'])


def test_an_explicit_cli_conflict_still_exits_six_without_a_partial_explanation(tmp_path):
    source = release()
    source['readiness_policy']['verification_evaluation'] = descriptor().data
    root = tmp_path / 'project'
    project(root, artifacts=[source])
    other = tmp_path / 'other.json'
    other.write_bytes(descriptor(subject_id='another-build').canonical_bytes)
    args = ['release', 'readiness', RELEASE, '--project', str(root),
            '--format', 'json', '--evaluation', str(other)]
    before = inventory(root)
    with no_write_attempts():
        ordinary = execute(args, cwd=root).result
        detailed = execute([*args, '--explain'], cwd=root).result
    assert before == inventory(root)
    assert ordinary.exit_code == detailed.exit_code == 6
    assert ordinary.diagnostics == detailed.diagnostics and detailed.diagnostics
    assert ordinary.result is detailed.result is None


def test_expiry_at_evaluation_time_reopens_only_the_active_profile_role():
    records, _ = release_case()
    records[0]['readiness_policy'].update(format_version='1.2.0',
        review_profile=dict(profile='solo', version='1.0.0', release_version='2.3.0'))
    ctx = context(refresh_reviews(records), language_registry=small_restore_registry(),
                  profile_provider=profile_source('solo', expires_at=NOW))
    view = compare_blocked(ctx, gates=services(ctx), preview_profile='ai-assisted')
    [row] = [r for r in view['groups']['other']['items'] if r['profile_reviews']]
    assert row['required_actor'] == 'self_review' and 'profile_self_review_missing' in row['reasons']
    assert {(item['kind'], item['status']) for item in row['profile_reviews']} == {
        ('activation', 'confirmed'), ('exception', 'expired_exception')}


def test_direct_and_shared_milestone_paths_preserve_every_membership_obligation():
    first, second = ref('MS', '1'), ref('MS', '2')
    direct, shared = ref('TASK'), ref('TASK', '1')
    view = explained([
        release(),
        domain_value('milestone', id=first, relations=[edge('part_of', RELEASE, 1)]),
        domain_value('milestone', id=second, relations=[edge('part_of', RELEASE, 2)]),
        domain_value('task', id=direct, relations=[
            edge('part_of', second, 3), edge('scheduled_for', first, 4),
            edge('scheduled_for', RELEASE, 8)]),
        domain_value('task', id=shared, relations=[
            edge('scheduled_for', second, 5), edge('scheduled_for', first, 7),
            edge('part_of', first, 6)])])
    paths = [row for row in view['scope_paths'] if row['kind'] == 'artifact']
    assert len(paths) == 5
    assert {row['id']: (row['parent']['identity'], row['relation_id'])
            for row in paths if row['via'] == 'incoming_seed'} == {
        first: (RELEASE, rid(1)), second: (RELEASE, rid(2)),
        direct: (RELEASE, rid(8)), shared: (first, rid(6))}
    obligations = view['groups']['relations']
    assert obligations['total'] == obligations['open_count'] == 8
    assert {row['id'] for row in obligations['items']} == {rid(i) for i in range(1, 9)}
