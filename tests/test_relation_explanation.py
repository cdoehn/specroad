"""Formal decisions, historical context and technical candidates are distinct."""
from specroad.authoring.relation_status import relation_status_report
from specroad.cli.result_schemas import validate_result_document
from specroad.verification._run_candidates import exclusion_reason
from test_relation_review_status import endpoints, review
from test_relation_status_policy import bound
from test_verification_run_selection import case, observation


def test_explanation_uses_selected_record_and_never_promotes_an_obsolete_decision():
    source, target = endpoints()
    valid = review(source, target)
    later = review(source, target, number=21, decision='rejected', time='2027-01-01T00:00:00Z',
                   source_context_sha256='0' * 64)
    model = bound([source, target, later, valid])
    result = relation_status_report(model, target['id'], explain=True)
    validate_result_document('acceptance-read-v1', dict(format_version='acceptance-read-v1',
        command_id='relation.status', observation=result))
    explanation = result.pop('explanation')
    assert explanation['check_inputs'] is None
    assert result == relation_status_report(model, target['id'])
    assert explanation['counts']['formal_review'] == {'current': 1}
    row, = explanation['rows']
    original = row['formal_review']['proof']
    assert original['id'] == valid['id'] and original['reviewer'] == valid['reviewer']
    assert original['selected'] and not row['formal_review']['changes']
    source['statement'] = 'Same title, different condition.'
    source['revision'] += 1
    updated = relation_status_report(bound([source, target, valid]), explain=True)
    changed, = updated['explanation']['rows']
    review_state = changed['formal_review']
    assert review_state['status'] == 'suspect' and not review_state['proof']['selected']
    delta, = review_state['changes']
    assert delta['before'] == valid['source_context_sha256'] and delta['after'] != delta['before']
    assert delta['path'] == [valid['relation_id'], source['id']]


def test_legacy_state_exclusion_is_distinct_from_a_failed_run():
    records, evaluation, _, key = case(with_test=True)
    item = observation(records, evaluation, key, result='failed')
    contract = next(record for record in records if record['id'] == key['contract_id'])
    assert exclusion_reason(item, key, contract, evaluation.data) is None
    item['run_context']['subject_state_sha256'] = '1' * 64
    assert exclusion_reason(item, key, contract, evaluation.data) == 'subject_state_changed'


def inputs_for(records, cfg, key, *, original=False, external=b'build', runs=('ci:observed',)):
    from specroad.configurations import resolve_configuration
    from specroad.migration.model_inputs import records as native_records
    from specroad.model.canonical import canonical_json_bytes
    from specroad.verification.check_inputs import PATH
    from support.targets import model
    from test_verification_evaluation import descriptor
    supplied = model(records)
    configuration = resolve_configuration(native_records(supplied), cfg)
    data = relation_status_report(supplied, configuration_id=cfg, explain=True)['explanation']['check_inputs']
    assert data is not None
    raw = canonical_json_bytes(data)
    files = {PATH: raw + (b'\n' if original else b''), 'build/product': external}
    evaluation = descriptor(evaluation_id='EVAL-' + '0' * 25 + ('1' if original else '2'),
        configuration=configuration, inputs=files, required_runs=[{**key, 'run_ids': list(runs)}])
    return dict(evaluation=evaluation, inputs=files, input_roles={path: 'input' for path in files})


def decision(records, cfg, current, previous=None):
    from support.targets import model
    result = relation_status_report(model(records), configuration_id=cfg, explain=True,
        evaluation=current, original_evaluation=previous)
    assert not result['approval_granted']
    row, = result['explanation']['rows']
    assert result['explanation']['counts']['verification'] == {row['verification']['status']: 1}
    return row['verification']


def test_only_originally_bound_inputs_can_explain_equivalent_runs():
    records, _, cfg, key = case(with_test=True)
    old = inputs_for(records, cfg, key, original=True)
    now = inputs_for(records, cfg, key)
    assert old['evaluation'].state_sha256 != now['evaluation'].state_sha256
    passed = observation(records, old['evaluation'], key, result='passed')
    records.append(passed)
    assert decision(records, cfg, now)['status'] == 'recheck'
    result = decision(records, cfg, now, old)
    assert result['status'] == 'reusable', result
    proof, = result['checks'][0]['evidence']
    assert proof['id'] == passed['id'] and proof['basis'] == 'equivalent'
    assert proof['configuration_hash'] is not None
    assert proof['configuration_hash'] == now['evaluation'].data['configuration_hash']
    assert proof['run_context'] == passed['run_context'] and proof['kind'] == 'technical'
    failure = observation(records, old['evaluation'], key, token='2', result='failed')
    result = decision(records + [failure], cfg, now, old)
    assert result['status'] == 'failed' and len(result['checks'][0]['evidence']) == 2


def test_changed_or_unavailable_external_bytes_and_run_choice_block_transfer():
    records, _, cfg, key = case(with_test=True)
    old = inputs_for(records, cfg, key, original=True)
    records.append(observation(records, old['evaluation'], key, result='passed'))
    changed = inputs_for(records, cfg, key, external=b'other')
    result = decision(records, cfg, changed, old)
    assert result['status'] == 'recheck' and 'external_input_changed' in result['reasons']
    assert result['checks'][0]['changes'][0]['path'][-1] == 'build/product'
    now = inputs_for(records, cfg, key, runs=('ci:new',))
    result = decision(records, cfg, now, old)
    assert 'run_ids_changed' in result['reasons']
    assert result['checks'][0]['missing_run_ids'] == ['ci:new']
    forged = dict(old, inputs={**old['inputs'], 'build/product': b'other'})
    assert decision(records, cfg, inputs_for(records, cfg, key), forged)['status'] == 'recheck'


def test_changed_oracle_identifies_its_contract_even_with_unchanged_ids():
    records, _, cfg, key = case(with_test=True)
    old = inputs_for(records, cfg, key, original=True)
    records.append(observation(records, old['evaluation'], key, result='passed'))
    contract = records[1]
    contract['oracle'] = 'Every required field is present and nonempty.'
    contract['revision'] += 1
    result = decision(records, cfg, inputs_for(records, cfg, key), old)
    assert result['status'] == 'recheck'
    change, = [c for c in result['checks'][0]['changes'] if c['field'] == 'oracle']
    assert change['before'] != change['after']
    assert change['path'] == [records[0]['relations'][0]['relation_id'], key['contract_id']]


def test_legacy_proof_stays_global_and_cannot_be_upgraded_after_the_run():
    from test_verification_evaluation import INPUTS
    records, evaluation, cfg, key = case(with_test=True, expected=('ci:observed',))
    legacy = dict(evaluation=evaluation, inputs=INPUTS, input_roles={p: 'input' for p in INPUTS})
    records.append(observation(records, evaluation, key, result='passed'))
    assert decision(records, cfg, legacy)['status'] == 'global_only'
    result = decision(records, cfg, inputs_for(records, cfg, key), legacy)
    assert result['status'] == 'recheck'
    assert 'original_check_inputs_missing' in result['reasons']


def test_registered_explanation_returns_bound_data_without_mutating_the_project(tmp_path):
    from specroad.cli.application import execute
    from support.linked_authoring import linked_project
    from support.native_plan_authoring import files
    root = tmp_path / 'project'
    records, _, _, key = case(configured=False, with_test=True)
    linked_project(root, records)
    before = files(root)
    command = ['relation', 'status', key['subject_artifact_id'], '--format', 'json']
    response = execute([*command, '--explain'], cwd=root).result
    payload = response.as_dict()['result']
    assert payload, response.as_dict()
    validate_result_document('acceptance-read-v1', payload)
    explanation = payload['observation']['explanation']
    assert explanation['counts']['relations'] == 1
    assert explanation['rows'][0]['formal_review']['proof'] is None
    assert explanation['check_inputs']['checks'][0]['contract_id'] == key['contract_id']
    assert not explanation['approval_granted']
    from specroad.model.canonical import canonical_json_bytes as jcs
    from specroad.verification.check_inputs import PATH
    from test_verification_evaluation import descriptor
    measured = tmp_path / 'measured'
    measured.mkdir()
    raw = jcs(explanation['check_inputs'])
    (measured / PATH).write_bytes(raw)
    evaluation = descriptor(inputs={PATH: raw}, required_runs=[{**key, 'run_ids': ['ci:observed']}])
    source = tmp_path / 'descriptor.json'
    source.write_bytes(evaluation.source_bytes)
    inventory = tmp_path / 'roles.json'
    inventory.write_bytes(jcs(dict(format_version='verification-files-v1', root=str(measured),
                                   roles={PATH: 'input'})))
    args = [*command, '--explain', '--evaluation', str(source), '--evaluation-inputs', str(inventory),
            '--original-evaluation', str(source), '--original-evaluation-inputs', str(inventory)]
    result = execute(args, cwd=root).result.as_dict()['result']['observation']['explanation']
    assert result['evaluation']['binding_status'] == 'ready'
    assert result['original_evaluation'] == result['evaluation']
    assert result['counts']['verification'] == {'recheck': 1}  # No Evidence exists.
    assert execute([*command, '--original-evaluation', 'missing.json'], cwd=root).result.exit_code == 2
    assert files(root) == before
