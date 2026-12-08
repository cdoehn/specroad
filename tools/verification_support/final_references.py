"""Reconcile native §14 check receipts by fixture, interpreter, and distribution."""
from .common import CatalogError, _hash, read_object

PRESETS = ('standard-small', 'standard-large', 'plans-many', 'plans-deep', 'plans-overlap', 'constrained')
MINORS = ('3.10', '3.11', '3.12', '3.13', '3.14')
BINDING_FIELDS = ('preset', 'python_minor', 'distribution', 'core_build_sha256', 'method_sha256',
                  'runtime_sha256', 'fixture_sha256', 'platform_sha256', 'plan_sha256')


def reference_matrix(directory, records, build, declared_minors):
    if list(declared_minors) != list(MINORS):
        raise CatalogError('Final reference matrix differs from the supported CPython minors')
    expected = {(preset, minor, dist) for preset in PRESETS for minor in MINORS for dist in ('module', 'pyz')}
    observed = {}
    source_results = set()
    within_targets = set()
    for record in records:
        key = (record['preset'], record['python_minor'], record['distribution'])
        if (key not in expected or key in observed or record['core_build_sha256'] != build
                or record['results_sha256'] in source_results):
            raise CatalogError('Foreign or duplicate reference measurement')
        preset, minor, distribution = key
        name = f'{preset}-{minor}-{distribution}-check.json'
        check, check_sha = read_object(directory / name)
        expected_kind = 'specroad-low-resource-check' if preset == 'constrained' else 'specroad-standard-performance-check'
        if (check['kind'] != expected_kind or record['native_check_sha256'] != check_sha
                or check['results_sha256'] != record['results_sha256']
                or any(not _hash(record[field]) for field in
                       ('method_sha256', 'runtime_sha256', 'fixture_sha256', 'platform_sha256', 'plan_sha256', 'results_sha256'))
                or check['measurement_status'] not in ('verified_observations', 'invalid')
                or (check['measurement_status'] == 'invalid') != bool(check['failures'])
                or check['release_accepted'] is not False):
            raise CatalogError('Reference result or measurement binding differs from the native check')
        binding = check.get('reference_binding')
        if binding is not None and binding != {field: record[field] for field in BINDING_FIELDS}:
            raise CatalogError('Native reference check belongs to another measurement cell or input')
        source_results.add(record['results_sha256'])
        if binding is not None and check['measurement_status'] == 'verified_observations':
            within_targets.add(key)
        observed[key] = {**record, 'native_verification': check, 'reference_binding_verified': binding is not None}
    pending = expected - observed.keys()
    return {'expected_cells': len(expected), 'observed_cells': [observed[k] for k in sorted(observed)],
            'unmeasured_cells': sorted(pending), 'cells_within_targets': sorted(within_targets),
            'all_cells_reported_within_targets': within_targets == expected}


def plan_duration_decision(directory, expected_sha, candidate, matrix):
    """Attach the owner's build-specific disposition to the plan record."""
    decision, digest = read_object(directory / 'section14-plan-decision.json')
    checks = sorted(row['native_check_sha256'] for row in matrix['observed_cells'])
    cell = decision.get('interrupted_cell')
    if (digest != expected_sha or decision.get('plan_commit') != '20.n.C'
            or decision.get('scope') != 'section14_duration_for_plan_completion'
            or decision.get('decision') != 'accepted_by_project_owner'
            or decision.get('release_approved') is not False
            or decision.get('core_build_sha256') != candidate['core_build_sha256']
            or decision.get('candidate_sha256') != candidate['candidate_sha256']
            or decision.get('native_check_sha256') != checks
            or not isinstance(cell, list) or cell not in [list(key) for key in matrix['unmeasured_cells']]):
        raise CatalogError('Final plan duration decision differs from the candidate or its measurements')
    return {**decision, 'record_sha256': digest}
