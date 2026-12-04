"""Current native observations for the two distributions and their distinct ABIs."""

from .outcomes import technical_scope_status


PYTHON_MINORS = ('3.10', '3.11', '3.12', '3.13', '3.14')


def corpus_test_id(minor):
    name = ('test_real_default_worker_on_the_entire_frozen_edition' if minor == '3.14'
            else 'test_frozen_edition_on_other_supported_minors[' + minor + ']')
    return 'tests/test_t10_corpus_adapter.py::' + name


def observation(expected, actual, status):
    names = sorted(set(expected))
    seen = {name: actual[name] for name in names if status == 'current' and name in actual}
    missing = [name for name in names if name not in seen]
    state = technical_scope_status(status, observed=seen, missing=missing,
                                   failed=any(outcome != 'passed' for outcome in seen.values()))
    return {'status': state, 'test_outcomes': seen, 'missing_test_ids': missing}


def analyzer_matrix(cases, integration, status, actual):
    """Report each real job independently. A portable build is not a tested platform."""
    if integration is None:
        return None
    ids_by_regression = {r['case_id']: r['test_ids'] for r in integration['cases']}
    if not any(n.startswith('tests/test_analyzer_core_matrix.py::') for n in ids_by_regression.get('R-58', ())):
        return None
    jobs = []
    for minor in PYTHON_MINORS:
        standalone = ['tests/test_analyzer_core_matrix.py::test_core_preserves_the_request_without_the_optional_engine[' + minor + ']']
        plan = 'tests/test_plan_python_matrix.py::test_native_plan_json_and_force_use_actual_isolated_distribution'
        standalone.extend(plan + '[' + route + '-' + minor + ']' for route in ('module', 'pyz'))
        addon = [corpus_test_id(minor),
                 'tests/test_analyzer_reference_matrix.py::test_original_backend_and_failures_on_each_supported_runtime[' + minor + ']',
                 'tests/test_analyzer_resume.py::test_real_analysis_survives_every_checkpoint_in_a_fresh_process[' + minor + ']']
        jobs.append({'python_minor': minor, 'platform': 'linux-x86_64',
                     'core': observation(standalone, actual, status),
                     'addon': observation(addon, actual, status)})
    verifications = {}
    for number in range(47, 51):
        name = 'SR-VER-%04d' % number
        verifications[name] = {case['test_case_id']: observation(case['test_ids'], actual, status)
                               for case in cases if case['primary_verification_id'] == name}
    regressions = {'R-%02d' % n: observation(ids_by_regression['R-%02d' % n], actual, status)
                   for n in range(48, 76)}
    return {'jobs': jobs, 'regressions': regressions, 'verifications': verifications,
            'resource_policy': 'RESOURCE-FINAL-809', 'resource_measurement_assessed': False,
            'release_approved': False}
