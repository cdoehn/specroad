"""One measured input covers three checks, only two depend on the change."""
import json

from specroad.authoring.relation_status import relation_status_report
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.verification.check_inputs import PATH
from support.domain import domain_value, relation
from support.records import ref, record_value
from support.targets import model
from test_verification_evaluation import descriptor
from test_relation_explanation import decision, inputs_for
from test_relation_review_status import review
from test_relation_status_policy import bound, policy
from test_verification_required_checks import condition, configured, edge
from test_verification_run_selection import case, observation


def network():
    records, keys = [], []
    for token in '123':
        ident, contract = ref('REQ', token), ref('VER', token)
        records.extend((domain_value('requirement', id=ident, relations=[edge(contract, int(token))]),
                        record_value('verification', id=contract, subjects=[ident])))
        keys.append(dict(subject_artifact_id=ident, contract_id=contract, test_id=None,
                         check_id='overall'))
    records[2]['relations'].append(dict(relation('depends_on', records[0]['id']),
                                        relation_id='REL-' + '0' * 25 + '4'))
    configuration = configured(records)
    return records, keys, configuration


def selection(records, keys, configuration, token, *, supplied=None):
    target = model(records) if supplied is None else supplied
    native = relation_status_report(target, explain=True,
        configuration_id=configuration.configuration_id)['explanation']['check_inputs']
    assert native is not None
    return measured_files(native, keys, configuration, token)


def measured_files(native, keys, configuration, token, **extra):
    files = {PATH: jcs(native), 'build/product': b'unchanged'}
    runs = [dict(key, run_ids=['ci:one']) for key in keys]
    descriptor_value = descriptor(evaluation_id='EVAL-' + token * 26, inputs=files,
                                  configuration=configuration, required_runs=runs, **extra)
    return dict(evaluation=descriptor_value, inputs=files, input_roles={p: 'input' for p in files})


def explain(records, configuration, current, previous=None, *, supplied=None, endpoint=None):
    target = model(records) if supplied is None else supplied
    return relation_status_report(target, endpoint, explain=True, configuration_id=configuration.configuration_id,
                                  evaluation=current, original_evaluation=previous)['explanation']


def verification(report, token):
    row, = [r for r in report['rows'] if r['target_id'] == ref('VER', token)]
    return row['verification']


def measured():
    records, keys, configuration = network()
    first = selection(records, keys, configuration, '1')
    for key, token in zip(keys, '123'):
        records.append(observation(records, first['evaluation'], key, token=token,
                                   run='ci:one', result='passed'))
    return records, keys, configuration, first


def test_prerequisite_and_direct_check_change_without_tainting_the_third():
    records, keys, configuration, first = measured()
    records[0].update(statement='Reject negative inputs.', revision=2)
    second = selection(records, keys, configuration, '2')
    current = explain(records, configuration, second, first)
    assert current['counts']['relations'] == 4
    assert current['counts']['verification'] == {'recheck': 2, 'reusable': 1, 'not_applicable': 1}
    indirect = next(row for row in current['rows']
                    if row['source_id'] == ref('REQ', '2') and row['target_id'] == ref('VER', '2'))
    link = records[2]['relations'][1]['relation_id']
    assert any(change['path'] == [indirect['relation_id'], ref('REQ', '2'), link, ref('REQ', '1')]
               for change in indirect['verification']['checks'][0]['changes'])
    single = explain(records, configuration, second, first, endpoint=ref('REQ', '3'))
    assert single['counts']['verification'] == {'reusable': 1}
    assert single['check_inputs'] == current['check_inputs']


def test_repacked_current_index_cannot_fabricate_an_original_measurement():
    records, keys, configuration, first = measured()
    records[1].update(oracle='A separate reviewer must confirm all rows.', revision=2)
    second = selection(records, keys, configuration, '2')
    false_original = dict(first, inputs=second['inputs'])
    result = explain(records, configuration, second, false_original)
    assert result['original_evaluation']['binding_status'] == 'incomplete'
    assert result['counts']['verification'] == {'recheck': 3, 'not_applicable': 1}


def test_relation_edit_changes_only_the_associated_check():
    records, keys, configuration, first = measured()
    edge_value = records[0]['relations'][0]
    edge_value['rationale'] = 'Use the narrowed contract.'
    second = selection(records, keys, configuration, '2')
    result = explain(records, configuration, second, first)
    assert result['counts']['verification'] == {'recheck': 1, 'reusable': 2, 'not_applicable': 1}
    change, = verification(result, '1')['checks'][0]['changes']
    assert change['field'] == 'relation' and change['path'] == [edge_value['relation_id']]
    assert change['before'] != change['after']


def test_redirected_prerequisite_names_both_old_and_new_targets():
    records, keys, configuration, first = measured()
    link = records[2]['relations'][1]
    link['target'] = ref('REQ', '3')
    second = selection(records, keys, configuration, '2')
    result = explain(records, configuration, second, first)
    assert [verification(result, i)['status'] for i in '123'] == ['reusable', 'recheck', 'reusable']
    check, = verification(result, '2')['checks']
    changes = {c['path'][-1]: c for c in check['changes'] if c['field'] == 'prerequisite'}
    assert changes[ref('REQ', '1')]['after'] is None
    assert changes[ref('REQ', '3')]['before'] is None
    assert all(c['path'][-2] == link['relation_id'] for c in changes.values())


def test_independent_test_oracle_is_part_of_the_slot():
    records, _, cfg, key = case(with_test=True)
    old = inputs_for(records, cfg, key, original=True)
    records.append(observation(records, old['evaluation'], key, result='passed'))
    records[2]['oracle'] = 'Check only integers.'
    result = decision(records, cfg, inputs_for(records, cfg, key), old)
    assert result['status'] == 'recheck'
    assert any(c['field'] == 'oracle' and c['path'][-1] == key['test_id']
               for c in result['checks'][0]['changes'])


def test_severity_rule_change_reaches_all_checks_even_with_a_display_filter():
    records, keys, configuration = network()

    def policy_model(level):
        return bound(records, [policy(kinds=('verified_by',), severity=level)])

    old = selection(records, keys, configuration, '1', supplied=policy_model('warning'))
    records.append(observation(records, old['evaluation'], keys[2], run='ci:one', result='passed'))
    changed = policy_model('error')
    now = selection(records, keys, configuration, '2', supplied=changed)
    result = explain(records, configuration, now, old, supplied=changed, endpoint=ref('REQ', '3'))
    assert result['counts']['relations'] == 1 and len(result['check_inputs']['checks']) == 3
    assert verification(result, '3')['status'] == 'recheck'
    assert [c['field'] for c in verification(result, '3')['checks'][0]['changes']] == ['rules']


def test_moved_source_lines_preserve_measured_inputs_and_formal_context(tmp_path):
    from support.model import put
    from test_source_batch import PATH as source_path, RAW, sample, update, outcome, record
    root = tmp_path / 'project'
    mapping, target = sample(root)
    outcome(root)
    requirement = record(root, 'requirement', target)
    source = record(root, 'source', mapping['source_id'])
    contract = record_value('verification', subjects=[target])
    key = dict(subject_artifact_id=target, contract_id=contract['id'], test_id=None, check_id='overall')

    def inventory():
        req = json.loads(requirement.read_bytes())
        req['relations'] = [edge(contract['id'], 1)]
        return [req, contract, json.loads(source.read_bytes())]

    records = inventory()
    configuration = configured(records)
    first = selection(records, [key], configuration, '1')
    formal = review(records[0], contract)
    proof = observation(records, first['evaluation'], key, run='ci:one', result='passed')
    update(root, target, records[0]['revision'])
    put(root, source_path, b'\n' + RAW)
    entry, = outcome(root)['source_map']['entries']
    assert entry['start_line'] == 3 and entry['status'] == 'unchanged'
    moved = inventory() + [records[-1], formal, proof]
    result = explain(moved, configuration, first)
    assert result['counts']['formal_review'] == {'current': 1}
    assert result['counts']['verification'] == {'reusable': 1}
    assert jcs(result['check_inputs']) == first['inputs'][PATH]


def test_ai_pass_technical_failure_and_formal_rejection_remain_independent():
    from specroad.cli.result_schemas import validate_result_document
    records, _, cfg, key = case(with_test=True)
    current = inputs_for(records, cfg, key)
    formal = review(records[0], records[1], decision='rejected')
    passed = observation(records, current['evaluation'], key, result='passed',
                         producer={'producer_type': 'ai', 'producer_id': 'assessor'})
    failed = observation(records, current['evaluation'], key, result='failed', token='2')
    result = relation_status_report(model(records + [formal, passed, failed]), explain=True,
                                    configuration_id=cfg, evaluation=current)
    validate_result_document('acceptance-read-v1', dict(format_version='acceptance-read-v1',
                             command_id='relation.status', observation=result))
    report = result['explanation']
    row, = report['rows']
    assert row['formal_review']['reason'] == 'current_review_rejected'
    assert row['formal_review']['proof']['decision'] == 'rejected'
    assert row['verification']['observed'] == {'professional_review': 'passed', 'technical': 'failed'}
    assert row['verification']['status'] == 'failed'
    assert report['counts']['professional_review'] == {'passed': 1}
    assert report['counts']['technical'] == {'failed': 1}
    assert not report['approval_granted'] and not report['test_code_executed']


def test_malformed_neighbour_in_measured_original_is_not_ignored_by_filter():
    records, keys, configuration = network()
    now = selection(records, keys, configuration, '2')
    native = json.loads(now['inputs'][PATH])
    neighbour = native['checks'][0]
    neighbour['components'] = [c for c in neighbour['components'] if c['field'] != 'slot']
    old = measured_files(native, keys, configuration, '1')
    proof = observation(records, old['evaluation'], keys[2], run='ci:one', result='passed')
    result = explain(records + [proof], configuration, now, old, endpoint=ref('REQ', '3'))
    assert result['original_evaluation']['binding_status'] == 'incomplete'
    assert result['original_evaluation']['reasons'] == ['check_inputs_invalid']
    assert verification(result, '3')['status'] == 'recheck'
    assert 'original_check_inputs_invalid' in verification(result, '3')['reasons']


def test_reordered_or_misconfigured_components_do_not_support_reuse():
    records, keys, configuration = network()
    native = json.loads(selection(records, keys, configuration, '1')['inputs'][PATH])
    parts = native['checks'][0]['components']
    parts.reverse()
    unordered = measured_files(native, keys, configuration, '2')
    parts.reverse()
    next(c for c in parts if c['field'] == 'configuration')['sha256'] = '0' * 64
    wrong_scope = measured_files(native, keys, configuration, '3')
    mixed = json.loads(selection(records, keys, configuration, '1')['inputs'][PATH])
    next(c for c in mixed['checks'][1]['components'] if c['field'] == 'rules')['sha256'] = '1' * 64
    wrong_rules = measured_files(mixed, keys, configuration, '4')
    for invalid in (unordered, wrong_scope, wrong_rules):
        proof = observation(records, invalid['evaluation'], keys[0], run='ci:one', result='passed')
        result = explain(records + [proof], configuration, invalid)
        assert result['evaluation']['binding_status'] == 'incomplete'
        assert 'check_inputs_invalid' in verification(result, '1')['reasons']
        assert verification(result, '1')['status'] == 'recheck'


def test_same_descriptor_identity_cannot_bind_two_descriptions_of_one_product():
    records, keys, configuration, first = measured()
    replacement = measured_files(json.loads(first['inputs'][PATH]), keys, configuration, '1',
                                 created_at='2026-10-21T00:00:00Z')
    assert replacement['evaluation'].state_sha256 == first['evaluation'].state_sha256
    result = explain(records, configuration, replacement, first)
    assert 'evaluation_identity_conflict' in result['reasons']
    assert result['counts']['verification'] == {'recheck': 3, 'not_applicable': 1}


def test_missing_stale_and_conflicting_evidence_remain_distinguishable():
    records, _, configuration, current = measured()
    missing = records.pop()
    records[-1]['subjects'][0]['verification_context_sha256'] = '0' * 64
    report = explain(records, configuration, current)
    assert verification(report, '1')['status'] == 'reusable'
    assert 'subject_context_changed' in verification(report, '2')['reasons']
    assert verification(report, '2')['observed']['technical'] == 'historical'
    assert 'evidence_missing' in verification(report, '3')['reasons']
    assert verification(report, '3')['observed']['technical'] == 'absent'
    missing['run_context']['subject_state_sha256'] = '1' * 64
    conflict = explain(records + [missing], configuration, current)
    assert conflict['reasons'] == ['evidence_run_identity_conflict']
    assert conflict['counts']['verification'] == {'recheck': 3, 'not_applicable': 1}


def test_partial_run_coverage_and_partial_subjects_stay_visible_alongside_a_pass():
    records, _, cfg, key = case(with_test=True)
    current = inputs_for(records, cfg, key, runs=('ci:observed', 'ci:other'))
    records.append(observation(records, current['evaluation'], key, result='passed'))
    result = decision(records, cfg, current)
    assert result['status'] == 'recheck' and result['observed']['technical'] == 'incomplete'
    assert result['checks'][0]['missing_run_ids'] == ['ci:other']
    second = observation(records, current['evaluation'], key, token='2', result='passed', run='ci:other')
    partial = observation(records, current['evaluation'], key, token='3')
    partial['subjects'] = [s for s in partial['subjects'] if s['artifact_id'] != key['test_id']]
    result = decision(records + [second, partial], cfg, current)
    assert result['status'] == 'recheck' and 'run_subjects_incomplete' in result['reasons']
    assert result['checks'][0]['missing_run_ids'] == []


def test_excluded_subject_is_distinct_from_an_invalid_configuration():
    records, _, configuration = network()
    records[0]['applicability'] = condition('windows')
    excluded = explain(records, configuration, None)
    result = verification(excluded, '1')
    assert result['status'] == 'not_applicable' and result['reasons'] == ['outside_selected_configuration']
    invalid = relation_status_report(model(records), explain=True, configuration_id=ref('CFG', '4'))
    report = invalid['explanation']
    assert report['reasons'] == ['configuration_missing']
    assert verification(report, '1')['status'] == 'recheck'


def test_stale_current_index_identifies_the_changed_slot_without_an_original():
    records, _, configuration, first = measured()
    records[1]['preconditions'] = ['Use a signed fixture.']
    report = explain(records, configuration, first)
    assert 'current_check_inputs_mismatch' in report['reasons']
    check, = verification(report, '1')['checks']
    assert check['status'] == 'recheck'
    assert any(part['field'] == 'preconditions' and part['path'][-1] == records[1]['id']
               for part in check['changes'])


def test_pair_filter_preserves_inventory_and_all_simultaneous_exclusions():
    from specroad.verification import assess_verification_runs

    records, evaluation, cfg, key = case(with_test=True, expected=('ci:observed',))
    passed = observation(records, evaluation, key, result='passed')
    other = observation(records, evaluation, key, token='2')
    other['subjects'] = [s for s in other['subjects'] if s['artifact_id'] == key['test_id']]
    other['run_context'].update(check_id='different', test_id=None)
    other['configuration_hash'] = 'f' * 64
    report = assess_verification_runs(model(records + [other, passed]), evaluation, configuration_id=cfg).data
    selection = report['selection']
    assert [r['evidence_id'] for r in selection['evidence_inventory']] == [passed['id'], other['id']]
    assert selection['unselected_evidence_ids'] == [other['id']]
    check, = report['checks']
    assert check['runs'][0]['current_evidence_ids'] == [passed['id']]
    excluded, = check['excluded_evidence']
    assert excluded['evidence_id'] == other['id']
    assert excluded['reasons'] == ['check_id_mismatch', 'test_id_mismatch',
                                   'subject_binding_missing', 'configuration_mismatch']
    assert excluded['missing_subject_ids'] == sorted([key['subject_artifact_id'], key['contract_id']])


def test_changed_test_oracle_agrees_across_validation_coverage_and_explanation():
    from specroad.qualification.evidence import evidence_assessments
    from specroad.verification import assess_verification_coverage
    from test_verification_aggregation import scenario
    from test_verification_coverage import prepare
    from test_verification_evaluation import INPUTS

    records, evaluation, cfg, key = scenario(with_test=True, configured=False, policy='independent')
    passed = observation(records, evaluation, key, run='ci:expected', result='passed')
    passed['configuration_policy'] = 'independent'
    records.append(passed)
    records[2]['oracle'] = 'Report only sorted rows.'
    supplied, view = prepare(records, evaluation, cfg)
    stale, = [r for r in evidence_assessments(supplied) if r['freshness'] == 'stale']
    assert stale['subject']['artifact_id'] == key['test_id']
    assert stale['reasons'] == ['subject_context_changed']
    totals = assess_verification_coverage(supplied, view).data['totals']
    assert totals['evidence_freshness'] == {'stale': 1}
    assert totals['verification_results'] == {'stale': 1}
    legacy = dict(evaluation=evaluation, inputs=INPUTS, input_roles={p: 'input' for p in INPUTS})
    result = decision(records, cfg, legacy)
    assert result['status'] == 'recheck' and 'subject_context_changed' in result['reasons']
    proof, = result['checks'][0]['evidence']
    assert proof['id'] == passed['id'] and proof['result'] == 'passed' and proof['basis'] == 'historical'


def test_equivalent_inputs_do_not_select_a_historical_run():
    from specroad.verification import assess_verification_runs

    records, _, cfg, key = case(with_test=True)
    old = inputs_for(records, cfg, key, original=True)
    now = inputs_for(records, cfg, key)
    records.append(observation(records, old['evaluation'], key, result='passed'))
    result = decision(records, cfg, now, old)
    assert result['status'] == 'reusable'
    assert result['checks'][0]['evidence'][0]['basis'] == 'equivalent'
    report = assess_verification_runs(model(records), now['evaluation'], configuration_id=cfg).data
    assert report['evidence_dispositions'][0]['disposition'] == 'historical_other_state'
    assert report['missing_runs'] == [dict(key, run_id='ci:observed')]
    assert not report['approval_granted']


def test_a_named_contract_slot_cannot_supply_a_direct_test_overall_run():
    from specroad.verification import assess_verification_runs

    records, evaluation, cfg, key = case(direct=True, expected=('ci:observed',))
    named = dict(key, contract_id=ref('VER'), check_id='inspection')
    records.append(record_value('verification', subjects=[key['subject_artifact_id']],
        evidence_slots=[dict(check_id='inspection', test_id=key['test_id'], dimension='overall')]))
    proof = observation(records, evaluation, named, result='passed')
    report = assess_verification_runs(model(records + [proof]), evaluation, configuration_id=cfg).data
    assert report['missing_runs'] == [dict(key, run_id='ci:observed')]
    check, = report['checks']
    assert check['contract_id'] == check['test_id'] and check['check_id'] == 'overall'
    assert check['excluded_evidence'][0]['reasons'] == ['check_id_mismatch']
