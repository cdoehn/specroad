"""Final evidence is selected by source and actual observations, never estimated."""
import pytest

from verification_support.common import CatalogError
from verification_support.final_acceptance import final_behavior


def report():
    fields = ('source_sha256', 'specification_sha256', 'catalog_sha256',
              'fixture_registry_sha256', 'collection_sha256')
    common = dict(manifest_sha256='b' * 64, primary_verification_id='v',
                  implementation_status='partial', open_items=['human assessment'],
                  not_automated_by_user_policy=None, policy_excluded_scope=[])
    automated = dict(common, requirement_id='r1', test_case_id='t1', test_ids=['a', 'b'])
    manual = dict(common, requirement_id='r2', test_case_id='t2', test_ids=[],
                  not_automated_by_user_policy='TD-001')
    return {**dict.fromkeys(fields, 'a' * 64), 'base_commit': 'e' * 40,
            'commit_id': '20.n.W', 'gate': {'observations_sha256': 'c' * 64},
            'cases': [automated, manual],
            'scenario_matrix': {'inventory_sha256': 'd' * 64, 'all_automated_scenarios_passed': False},
            'integration_matrix': {'inventory_sha256': 'e' * 64, 'all_technical_cases_passed': False},
            'original_report_sha256': {'observations.json': 'c' * 64}}


def test_final_case_bindings_distinguish_partial_manual_and_complete_execution():
    collection = {'nodeid_to_test_id': {'one': 'a', 'two': 'b'}}
    partial = final_behavior(report(), collection, {'a': 'passed'})
    assert partial['requirements']['r1']['technical_status'] == 'partial'
    assert partial['requirements']['r1']['evidence_id'] == 'c' * 64 + '/t1'
    assert partial['requirements']['r2']['evidence_id'] is None
    assert partial['td_001_case_ids'] == ['t2']
    assert partial['verifications'] == {'v': ['r1', 'r2']}
    assert partial['suite'] == {'collected': 2, 'executed': 1, 'all_collected_passed': False}
    full = final_behavior(report(), collection, {'a': 'passed', 'b': 'passed'})
    assert full['requirement_counts'] == {'manual': 1, 'passed': 1}
    assert full['suite']['all_collected_passed']
    assert full['requirements']['r1']['implementation_status'] == 'partial'
    assert full['requirements']['r1']['open_items'] == ['human assessment']


def test_final_report_rejects_foreign_or_unexecuted_evidence():
    collection = {'nodeid_to_test_id': {'one': 'a', 'two': 'b'}}
    for outcomes in ({'foreign': 'passed'}, {'a': 'skipped'}, {}):
        with pytest.raises(CatalogError):
            final_behavior(report(), collection, outcomes)


def test_reference_matrix_keeps_missing_cells_and_rejects_foreign_or_duplicate_receipts(tmp_path):
    import json
    from hashlib import sha256
    from verification_support.final_references import MINORS, reference_matrix

    build = 'd' * 64
    raw = json.dumps({'kind': 'specroad-standard-performance-check',
                      'results_sha256': 'a' * 64, 'failures': ['validate-normal:invalid_observation'],
                      'measurement_status': 'invalid', 'release_accepted': False}).encode()
    (tmp_path / 'standard-small-3.14-module-check.json').write_bytes(raw)
    cell = {key: 'a' * 64 for key in ('method_sha256', 'runtime_sha256', 'fixture_sha256',
                                       'platform_sha256', 'plan_sha256', 'results_sha256')}
    cell.update(core_build_sha256=build, preset='standard-small', python_minor='3.14',
                distribution='module', native_check_sha256=sha256(raw).hexdigest())
    summary = reference_matrix(tmp_path, [cell], build, MINORS)
    assert len(summary['unmeasured_cells']) == 59
    assert summary['observed_cells'][0]['native_verification']['measurement_status'] == 'invalid'
    assert not summary['all_cells_reported_within_targets']
    for changed in ([cell, cell], [{**cell, 'core_build_sha256': 'b' * 64}],
                    [{**cell, 'results_sha256': 'b' * 64}]):
        with pytest.raises(CatalogError):
            reference_matrix(tmp_path, changed, build, MINORS)
