"""Provenance is scoped to the particular runtime, regression and verification case."""
from verification_support.analyzer_matrix import analyzer_matrix


def test_a_current_core_observation_does_not_cover_another_runtime_or_distribution():
    core = 'tests/test_analyzer_core_matrix.py::test_core_preserves_the_request_without_the_optional_engine[3.12]'
    rows = [{'case_id': 'R-%02d' % n, 'test_ids': [core] if n == 58 else ['other']}
            for n in range(48, 76)]
    cases = [{'test_case_id': 'SR-TC-0705', 'primary_verification_id': 'SR-VER-0047', 'test_ids': [core]}]
    observed = {core: 'passed', 'other': 'skipped'}
    matrix = analyzer_matrix(cases, {'cases': rows}, 'current', observed)
    jobs = {row['python_minor']: row for row in matrix['jobs']}
    assert jobs['3.12']['core']['status'] == 'partial'
    assert jobs['3.12']['core']['test_outcomes'] == {core: 'passed'}
    assert jobs['3.11']['core']['status'] == jobs['3.12']['addon']['status'] == 'open'
    assert matrix['regressions']['R-58']['status'] == 'passed'
    assert matrix['regressions']['R-59']['status'] == 'failed'
    assert matrix['verifications']['SR-VER-0047']['SR-TC-0705']['status'] == 'passed'
    assert not matrix['resource_measurement_assessed'] and not matrix['release_approved']
    stale = analyzer_matrix(cases, {'cases': rows}, 'stale', observed)
    assert all(row['core']['status'] == row['addon']['status'] == 'stale' for row in stale['jobs'])
    assert not stale['regressions']['R-58']['test_outcomes']
