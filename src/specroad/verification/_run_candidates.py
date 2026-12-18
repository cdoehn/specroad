"""Pure per-check candidate selection over a privately owned inventory.

The public adapter owns native validation, scope and contract resolution. This
function neither resolves a model nor reads files, clocks or external results.
"""
from collections import defaultdict

from ._required_keys import required_subjects
from ._subject_binding import subject_context_sha256, subject_issue


class EvidenceBySubject:
    """Index validated rows in inventory order. Never infer a slot or a result."""

    def __init__(self, rows, *, evaluated_subject=None):
        # Relation explanations also need other builds and other slots. Only
        # an evaluated run selection can rule them out before checking a pair.
        self._by_slot = evaluated_subject is not None
        self._by_subject = defaultdict(list)
        for record, binding in rows:
            run = record['run_context']
            if self._by_slot and run_state_issue(run, evaluated_subject) is not None:
                continue
            ids = frozenset(subject['artifact_id'] for subject in record['subjects'])
            item = ids, record, binding
            for identity in ids:
                self._by_subject[self._bucket(identity, run)].append(item)

    def _bucket(self, identity, slot):
        if self._by_slot:
            return identity, slot['test_id'], slot['check_id']
        return identity

    def for_pair(self, key):
        # Both endpoints are mandatory. Leave additional subject bindings,
        # configuration, contract and freshness to the actual decision.
        bucket = self._bucket(key['subject_artifact_id'], key)
        for ids, record, binding in self._by_subject.get(bucket, ()):
            if key['contract_id'] in ids:
                yield record, binding


def candidate_check(key, expected, contract, selected, evidence):
    """Return the complete observed/expected union without changing its inputs."""
    runs = {run_id: [] for run_id in expected}
    used = set()
    for value, binding in evidence:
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


def run_state_issue(run, subject):
    """Absence of an evaluation does not establish a product mismatch."""
    if run is None:
        return 'run_context_missing'
    if subject is not None:
        if run['subject_id'] != subject['subject_id']:
            return 'run_subject_changed'
        if run['subject_state_sha256'] != subject['state_sha256']:
            return 'subject_state_changed'
    return None


def check_exclusions(value, key, contract, configuration_hash, subjects, missing):
    """Yield the selection reason and its detailed diagnostic in native order.

    Selection stops at the first exclusion. The disposition report retains
    simultaneous problems, including both slot fields and all missing IDs.
    """
    run = value['run_context']
    for field in ('check_id', 'test_id'):
        if run[field] != key[field]:
            yield 'check_key_changed', field + '_mismatch'
    if missing:
        yield 'run_subjects_incomplete', 'subject_binding_missing'
    if 'configuration_hash' not in value:
        yield 'configuration_missing', 'configuration_binding_missing'
        return
    if 'configuration_policy' not in value:
        yield 'configuration_policy_unconfirmed', 'configuration_binding_missing'
        return
    same = value['configuration_hash'] == configuration_hash
    if value['configuration_policy'] == 'bound':
        if not same:
            yield 'configuration_changed', 'configuration_mismatch'
    elif (value['configuration_policy'] != 'independent'
          or contract.get('configuration_policy') != 'independent'):
        yield 'configuration_policy_unconfirmed', 'independent_contract_required'
    elif not same and key['contract_id'] in subjects:
        if subject_issue(subjects[key['contract_id']], subject_context_sha256(contract), contract=True):
            yield 'configuration_contract_changed', 'contract_context_changed'


def exclusion_reason(value, key, contract, selected):
    """Explain candidate membership only. A matching run can still fail."""
    issue = run_state_issue(value['run_context'], selected['evaluated_subject'])
    if issue:
        return issue
    subjects = {item['artifact_id']: item for item in value['subjects']}
    missing = required_subjects(key) - subjects.keys()
    for reason, _ in check_exclusions(value, key, contract, selected['configuration_hash'], subjects, missing):
        return reason
    return None
