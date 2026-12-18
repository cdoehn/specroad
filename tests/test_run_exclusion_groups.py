"""Small full observations compare shared exclusions with per-check inventory scans."""
from copy import deepcopy
from hashlib import sha256
from unittest.mock import patch

import pytest

from specroad.cli.commands import builtin_registry
from specroad.cli.result_schemas import validate_result_document
from specroad.model.canonical import canonical_json_bytes, canonical_json_sha256
from specroad.model.errors import ModelError
from specroad.model.schema_catalog import SchemaCatalog
from specroad.planning import assess_release_readiness
from specroad.verification import (VerificationEvaluation, assess_verification_runs,
    assess_verification_coverage, prepare_verification_read_input, resume_verification_read_input)
from specroad.verification.read_input import VerificationReadBindingConflict
from support.artifacts import artifact_bytes
from support.targets import model
from test_release_readiness import NOW, POLICY, context, release_case, services
from test_release_readiness_right import refresh_reviews
from test_verification_evaluation import INPUTS
from test_verification_run_replacements import retest, selection
from test_verification_run_selection import case, observation


def _expand(assessment):
    """Independent reader for tiny cases only. Restore the original inventory order."""
    result = deepcopy(assessment)
    assert result['format_version'] == 'verification-run-assessment-v2'
    assert result['selection_sha256'] == canonical_json_sha256(result['selection'])
    result['format_version'] = 'verification-run-assessment-v1'
    groups = result.pop('exclusion_groups')
    assert set(groups) == {'historical_other_state', 'unbound'}
    inventory = [item['evidence_id'] for item in result['selection']['evidence_inventory']]
    for rows in [*groups.values(), *(c['excluded_evidence'] for c in result['checks'])]:
        ids = [row['evidence_id'] for row in rows]
        assert ids == sorted(set(ids), key=lambda identifier: identifier.encode('utf-8'))
    for check in result['checks']:
        refs = check.pop('exclusion_group_ids')
        assert refs == sorted(name for name, rows in groups.items() if rows)
        excluded = check['excluded_evidence']
        assert all(row['disposition'] == 'unselected' for row in excluded)
        for ref in refs:
            assert all(row['disposition'] == ref for row in groups[ref])
            excluded.extend(groups[ref])
        excluded.sort(key=lambda row: row['evidence_id'].encode('utf-8'))
        used = {e['evidence_id'] for run in check['runs'] for e in run['evidence']}
        assert [row['evidence_id'] for row in excluded] == [i for i in inventory if i not in used]
    return result


def test_interleaved_groups_preserve_missing_slots_freshness_and_multiple_reasons():
    records, evaluation, cfg, key = case()
    records[1]['evidence_slots'].append(dict(check_id='second', test_id=None, dimension='overall'))
    descriptor = evaluation.data
    descriptor['required_runs'].append({**descriptor['required_runs'][0], 'check_id': 'second'})
    evaluation = VerificationEvaluation(artifact_bytes(descriptor))
    rows = [observation(records, evaluation, key, token=str(i), run=f'ci:run{i}') for i in range(1, 7)]
    rows[0]['run_context']['subject_state_sha256'] = 'e' * 64
    rows[1]['subjects'][0]['verification_context_sha256'] = 'f' * 64
    rows[2].update(run_context=None, unbound_reason='Run not captured')
    rows[3]['run_context']['check_id'] = 'second'
    rows[4]['run_context']['subject_id'] = 'other-product'
    rows[5]['run_context']['check_id'] = 'other'
    rows[5]['configuration_hash'] = 'f' * 64
    supplied = model(records + list(reversed(rows)))
    before = supplied.source_files
    original = assess_verification_runs(supplied, evaluation, configuration_id=cfg)
    compact = assess_verification_runs(supplied, evaluation, configuration_id=cfg, _for_readiness=True)
    data = compact.data
    assert canonical_json_bytes(_expand(data)) == canonical_json_bytes(original.data)
    assert len(data['missing_runs']) == 2
    first, second = data['checks']
    assert [r['evidence_id'] for r in first['excluded_evidence']] == [rows[i]['id'] for i in (3, 5)]
    assert [r['evidence_id'] for r in second['excluded_evidence']] == [rows[i]['id'] for i in (1, 5)]
    assert first['excluded_evidence'][1]['reasons'] == ['check_id_mismatch', 'configuration_mismatch']
    assert [r['evidence_id'] for r in data['exclusion_groups']['historical_other_state']] == [
        rows[0]['id'], rows[4]['id']]
    first['exclusion_group_ids'].clear()
    data['exclusion_groups']['historical_other_state'][0]['reasons'].clear()
    assert second['exclusion_group_ids'] == ['historical_other_state', 'unbound']
    assert _expand(compact.data) == original.data
    assert supplied.source_files == before


def test_one_history_inventory_serves_all_slots_without_per_slot_copies():
    records, evaluation, cfg, key = case()
    descriptor = evaluation.data
    for name in ('second', 'third', 'fourth'):
        records[1]['evidence_slots'].append(dict(check_id=name, test_id=None, dimension='overall'))
        descriptor['required_runs'].append({**descriptor['required_runs'][0], 'check_id': name})
    evaluation = VerificationEvaluation(artifact_bytes(descriptor))
    history = [observation(records, evaluation, key, token=str(i), run=f'ci:old{i}') for i in range(8)]
    for item in history:
        item['run_context']['subject_state_sha256'] = 'e' * 64
    supplied = model(records + history)
    original = assess_verification_runs(supplied, evaluation, configuration_id=cfg).data
    data = assess_verification_runs(supplied, evaluation, configuration_id=cfg, _for_readiness=True).data
    assert len(data['checks']) == 4 and len(data['exclusion_groups']['historical_other_state']) == 8
    assert all(c['excluded_evidence'] == [] and c['exclusion_group_ids'] == ['historical_other_state']
               for c in data['checks'])
    assert _expand(data) == original
    assert len(canonical_json_bytes(data['checks']) + canonical_json_bytes(data['exclusion_groups'])) < (
        len(canonical_json_bytes(original['checks'])) // 2)


def test_grouped_input_replays_replacements_and_binds_the_compact_observation():
    records, evaluation, cfg, key, old, new, decision = retest()
    history = observation(records, evaluation, key, token='3', run='ci:history')
    history['run_context']['subject_id'] = 'other-product'
    supplied = model(records + [history, new, old])
    options = dict(inputs=INPUTS, input_roles={p: 'input' for p in INPUTS})
    selected = selection(evaluation, [decision])
    values = [prepare_verification_read_input(supplied, selected, configuration_id=cfg,
              evaluated_at=NOW, _for_readiness=group, **options) for group in (False, True)]
    original, grouped = values
    restored = resume_verification_read_input(supplied, grouped.work_input,
        expected_sha256=sha256(grouped.work_input).hexdigest(), **options)
    assert restored.sha256 == grouped.sha256 != original.sha256
    assert restored.data == grouped.data
    tampered = original.work_input.replace(b'verification-read-work-input-v1', b'verification-read-work-input-v2')
    with pytest.raises(VerificationReadBindingConflict):
        resume_verification_read_input(supplied, tampered, expected_sha256=sha256(tampered).hexdigest(),
                                       **options)
    left, right = [assess_verification_coverage(supplied, v).data for v in values]
    assert left['totals'] == right['totals'] and left['gaps'] == right['gaps']
    aggregation = right['aggregation']
    assert right['summary']['aggregation_sha256'] == canonical_json_sha256(aggregation)
    assert aggregation['subjects'] == left['aggregation']['subjects']
    replacement = aggregation['replacement_assessment']
    assert replacement['checks'][0]['superseded_run_ids'] == ['ci:old']
    assert aggregation['replacement_assessment_sha256'] == canonical_json_sha256(replacement)
    assert replacement['assessment_sha256'] == canonical_json_sha256(replacement['assessment'])
    assert _expand(replacement['assessment']) == left['aggregation']['replacement_assessment']['assessment']


def _coverage(data):
    gate, = [g for g in data['gates'] if g['gate_id'] == 'coverage']
    binding, = [b for b in gate['evidence_bindings'] if 'observation' in b]
    assert binding['sha256'] == canonical_json_sha256(binding['observation'])
    return binding['observation']


@pytest.mark.parametrize('outcome', ['ready', 'blocked', 'missing'])
def test_release_v2_binds_compact_coverage_and_preserves_every_gate(outcome):
    records, _ = release_case()
    if outcome == 'blocked':
        first, second, _ = [v for v in records if v['artifact_type'] == 'evidence']
        first['run_context'].update(subject_state_sha256='e' * 64, run_id='ci:old')
        second.update(run_context=None, unbound_reason='No original context')
        records = refresh_reviews(records)
    if outcome == 'missing':
        records[0]['readiness_policy'] = deepcopy(POLICY)
        records = refresh_reviews(records)

    def ungrouped(*args, **kwargs):
        return prepare_verification_read_input(*args, **dict(kwargs, _for_readiness=False))

    with patch('specroad.planning.readiness.prepare_verification_read_input', ungrouped):
        baseline = context(records)
        reference = assess_release_readiness(baseline, gates=services(baseline))
    ctx = context(records)
    report = assess_release_readiness(ctx, gates=services(ctx))
    data = report.data
    assert report.exit_code == reference.exit_code == (0 if outcome == 'ready' else 3)
    assert report.sha256 == canonical_json_sha256(data)
    assert data['format_version'] == 'release-readiness-v2'
    assert data['binding']['verification_input_sha256'] == ctx._verification.sha256
    assert data['input_sha256'] == canonical_json_sha256(data['binding'])
    assert data['status'] == reference.data['status']
    assert len(data['gates']) == 8
    for actual, expected in zip(data['gates'], reference.data['gates'], strict=True):
        for field in ('gate_id', 'status', 'subject_ids', 'findings'):
            assert actual[field] == expected[field]
    observed = _coverage(data)
    previous = _coverage(reference.data)
    assessment = observed['aggregation']['replacement_assessment']['assessment']
    assert _expand(assessment) == previous['aggregation']['replacement_assessment']['assessment']
    assert observed['diagnostics'] == previous['diagnostics']
    if outcome == 'missing':
        assert not assessment['checks'] and observed['selection_status'] == 'missing'
    if outcome == 'blocked':
        assert {k: len(v) for k, v in assessment['exclusion_groups'].items()} == {
            'historical_other_state': 1, 'unbound': 1}
    schema_id = builtin_registry().resolve('release.readiness').protocol.result_schema
    assert schema_id == data['format_version']
    assert SchemaCatalog().get(schema_id).version == '2.0.0'
    validate_result_document(schema_id, data)
    if outcome == 'ready':
        assessment['checks'][0]['exclusion_group_ids'] = ['unbound']
        with pytest.raises(ModelError):
            validate_result_document(schema_id, data)
    if outcome == 'blocked':
        check = assessment['checks'][0]
        for invalid in ([], ['historical_other_state'], ['unbound'], ['unbound', 'unbound'],
                        ['unknown'], ['unbound', 'historical_other_state']):
            check['exclusion_group_ids'] = invalid
            with pytest.raises(ModelError):
                validate_result_document(schema_id, data)
        assert report.sha256 == canonical_json_sha256(report.data)
