"""Bound the working set without weakening the native Evidence inventory."""
from copy import deepcopy
from unittest.mock import patch

import pytest

from specroad.model.canonical import canonical_json_bytes
from specroad.model.errors import ModelError
from specroad.planning import assess_release_readiness
from specroad.verification import _run_candidates
from specroad.verification import assess_verification_runs
from support.records import ref
from support.run_inventory import previous_selection
from support.targets import model
from test_release_readiness import context, release_case, services
from test_verification_run_selection import case, observation


@pytest.mark.parametrize('direct', [False, True])
def test_slot_index_preserves_all_dispositions_and_only_visits_possible_runs(direct):
    records, evaluation, cfg, key = case(direct=direct)
    current = observation(records, evaluation, key, run='ci:expected')
    later = observation(records, evaluation, key, token='2', run='ci:other', result='passed')
    unknown = observation(records, evaluation, key, token='0')
    unknown.update(run_context=None, unbound_reason='No run supplied')
    items = [current, later, unknown]
    for token, (field, value) in enumerate((
            ('subject_id', 'other-product'), ('subject_state_sha256', 'e' * 64),
            ('check_id', 'other'), ('test_id', None if direct else ref('TEST'))), 3):
        item = observation(records, evaluation, key, token=str(token), run=f'ci:run{token}')
        item['run_context'][field] = value
        items.append(item)
    wrong = observation(records, evaluation, key, token='7', run='ci:configuration')
    wrong['configuration_hash'] = 'f' * 64
    supplied = model(records + [wrong, *reversed(items)])
    before = supplied.source_files
    with previous_selection():
        reference = assess_verification_runs(supplied, evaluation, configuration_id=cfg)
    with patch.object(_run_candidates, 'exclusion_reason', wraps=_run_candidates.exclusion_reason) as visits:
        actual = assess_verification_runs(supplied, evaluation, configuration_id=cfg)
    assert [call.args[0]['id'] for call in visits.call_args_list] == [current['id'], later['id'], wrong['id']]
    assert actual.sha256 == reference.sha256
    assert canonical_json_bytes(actual.data) == canonical_json_bytes(reference.data)
    assert len(actual.data['selection']['evidence_inventory']) == 8
    assert len(actual.data['checks'][0]['excluded_evidence']) == 6
    assert supplied.source_files == before


@pytest.mark.parametrize('invalid', ['unqualified', 'conflict', 'duplicate'])
def test_unselectable_inventory_still_rejects_bad_history_before_lookup(invalid):
    records, evaluation, cfg, key = case()
    old = observation(records, evaluation, key, run='ci:old')
    old['run_context']['subject_state_sha256'] = 'd' * 64
    extra = []
    if invalid == 'unqualified':
        old['run_context']['run_id'] = 'old'
        reason = 'namespaced_evidence_run_id_required'
    elif invalid == 'conflict':
        extra.append(observation(records, evaluation, key, token='2', run='ci:old'))
        reason = 'evidence_run_identity_conflict'
    else:
        extra.append(deepcopy(old))
        reason = 'target_duplicate_path'
    with pytest.raises(ModelError) as error:
        assess_verification_runs(model(records + [old, *extra]), evaluation, configuration_id=cfg)
    assert error.value.reason == reason


@pytest.mark.parametrize('outcome', ['ready', 'failed', 'missing'])
def test_readiness_matches_snapshot_selection_through_all_eight_gates(outcome):
    values, _ = release_case()
    item = next(v for v in values if v['artifact_type'] == 'evidence')
    if outcome == 'failed':
        item['result'] = 'failed'
    if outcome == 'missing':
        item['run_context']['run_id'] = 'ci:unexpected'
    before = deepcopy(values)
    with previous_selection():
        old = context(values)
        expected = assess_release_readiness(old, gates=services(old))
    current = context(values)
    actual = assess_release_readiness(current, gates=services(current))
    assert actual.exit_code == expected.exit_code == (0 if outcome == 'ready' else 3)
    assert len(actual.data['gates']) == 8
    assert current._verification.sha256 == old._verification.sha256
    assert actual.sha256 == expected.sha256
    assert canonical_json_bytes(actual.data) == canonical_json_bytes(expected.data)
    assert values == before
