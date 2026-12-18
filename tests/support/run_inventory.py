"""Small, test-only reference for the pre-SR110-08 candidate snapshots."""
from contextlib import contextmanager
from unittest.mock import patch

from specroad.model.canonical import canonical_json_bytes
from specroad.storage.json_syntax import parse_json_object
from specroad.verification import run_selection
from specroad.verification._run_candidates import exclusion_reason


class _PreviousPairs:
    """Scan both endpoints in original inventory order, without a slot index."""

    def __init__(self, rows, *, evaluated_subject):
        self.rows = tuple(rows)

    def for_pair(self, key):
        for value, binding in self.rows:
            ids = {s['artifact_id'] for s in value['subjects']}
            if key['subject_artifact_id'] in ids and key['contract_id'] in ids:
                yield value, binding


def _previous_check(key, expected, contract, selected, evidence):
    state = {k: selected['evaluated_subject'][k] for k in ('subject_id', 'state_sha256')}
    inputs = parse_json_object(canonical_json_bytes({
        'key': key, 'expected_run_ids': expected, 'contract': contract,
        'evaluation_binding': {'evaluated_subject': state, 'configuration_hash': selected['configuration_hash']},
        'evidence': [{'record': record, 'binding': binding} for record, binding in evidence]}))
    key = inputs['key']
    expected = inputs['expected_run_ids']
    runs = {run_id: [] for run_id in expected}
    used = set()
    for item in inputs['evidence']:
        value = item['record']
        run = value['run_context']
        if exclusion_reason(value, key, inputs['contract'], inputs['evaluation_binding']) is not None:
            continue
        runs.setdefault(run['run_id'], []).append({**item['binding'], 'result': value['result'],
            'subjects': value['subjects'], 'run_context': run, 'configuration_hash': value['configuration_hash'],
            'configuration_policy': value['configuration_policy']})
        used.add(value['id'])
    return {**key, 'expected_run_ids': expected,
            'runs': [{'run_id': run_id, 'expected': run_id in expected, 'evidence': runs[run_id]}
                     for run_id in sorted(runs, key=lambda item: item.encode('utf-8'))]}, used


@contextmanager
def previous_selection():
    with patch.object(run_selection, 'EvidenceBySubject', _PreviousPairs), \
         patch.object(run_selection, 'candidate_check', _previous_check):
        yield
