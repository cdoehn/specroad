"""Reconcile native §14 check receipts by fixture, interpreter, and distribution."""
from .common import CatalogError, _hash, read_object

PRESETS = ('standard-small', 'standard-large', 'plans-many', 'plans-deep', 'plans-overlap', 'constrained')
MINORS = ('3.10', '3.11', '3.12', '3.13', '3.14')


def reference_matrix(directory, records, build, declared_minors):
    if list(declared_minors) != list(MINORS):
        raise CatalogError('Final reference matrix differs from the supported CPython minors')
    expected = {(preset, minor, dist) for preset in PRESETS for minor in MINORS for dist in ('module', 'pyz')}
    observed = {}
    for record in records:
        key = (record['preset'], record['python_minor'], record['distribution'])
        if key not in expected or key in observed or record['core_build_sha256'] != build:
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
        observed[key] = {**record, 'native_verification': check}
    pending = expected - observed.keys()
    return {'expected_cells': len(expected), 'observed_cells': [observed[k] for k in sorted(observed)],
            'unmeasured_cells': sorted(pending),
            'all_cells_reported_within_targets': not pending and all(
                row['native_verification']['measurement_status'] == 'verified_observations' for row in observed.values())}
