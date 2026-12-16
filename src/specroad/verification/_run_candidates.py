"""Pure per-check candidate selection over a privately frozen JSON snapshot.

The public adapter owns native validation, scope and contract resolution. This
function neither resolves a model nor reads files, clocks or external results.
"""
from ..storage.json_syntax import parse_json_object
from ._subject_binding import subject_context_sha256


def candidate_check(snapshot):
    """Return the complete observed/expected union without changing its inputs."""
    inputs = parse_json_object(snapshot)
    key = inputs['key']
    expected = inputs['expected_run_ids']
    contract = inputs['contract']
    selected = inputs['evaluation_binding']
    runs = {run_id: [] for run_id in expected}
    used = set()
    for item in inputs['evidence']:
        value, binding = item['record'], item['binding']
        run = value['run_context']
        if exclusion_reason(value, key, contract, selected) is not None:
            continue
        policy = value['configuration_policy']
        observation = {**binding, 'result': value['result'], 'subjects': value['subjects'],
            'run_context': run, 'configuration_hash': value['configuration_hash'],
            'configuration_policy': policy}
        runs.setdefault(run['run_id'], []).append(observation)
        used.add(value['id'])
    check = {**key, 'expected_run_ids': expected,
        'runs': [{'run_id': run_id, 'expected': run_id in expected, 'evidence': runs[run_id]}
                 for run_id in sorted(runs, key=lambda item: item.encode('utf-8'))]}
    return check, used


def exclusion_reason(value, key, contract, selected):
    """Explain candidate membership only. A matching run can still fail."""
    run = value['run_context']
    if run is None:
        return 'run_context_missing'
    if run['subject_id'] != selected['evaluated_subject']['subject_id']:
        return 'run_subject_changed'
    if run['subject_state_sha256'] != selected['evaluated_subject']['state_sha256']:
        return 'subject_state_changed'
    if run['check_id'] != key['check_id'] or run['test_id'] != key['test_id']:
        return 'check_key_changed'
    subjects = {item['artifact_id']: item for item in value['subjects']}
    ids = {key['subject_artifact_id'], key['contract_id']}
    if key['test_id'] is not None:
        ids.add(key['test_id'])
    if not ids <= subjects.keys():
        return 'run_subjects_incomplete'
    if 'configuration_hash' not in value:
        return 'configuration_missing'
    policy = value.get('configuration_policy')
    same = value['configuration_hash'] == selected['configuration_hash']
    if policy == 'bound':
        return None if same else 'configuration_changed'
    if policy != 'independent' or contract.get('configuration_policy') != 'independent':
        return 'configuration_policy_unconfirmed'
    if not same and subjects[key['contract_id']]['verification_context_sha256'] != subject_context_sha256(contract):
        return 'configuration_contract_changed'
    return None
