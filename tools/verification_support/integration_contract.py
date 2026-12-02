"""Closed X.13/R integration inventory, separate from historical R-01..47."""
from pathlib import Path

from .common import CatalogError, read_object
from .regression_contract import load_regressions

# Independent normative case inventory; never inferred from the submitted rows.
CASE_IDS = tuple('R-%02d' % n for n in range(1, 88)) + tuple(
    'SR-E2E-%04d' % n for n in range(47, 55))
MATRIX_PATH = 'verification/integration_matrix.json'


def load_integration_matrix(root, collection):
    root = Path(root)
    path = root / MATRIX_PATH
    if not path.exists() and not path.is_symlink():
        return None  # Historical projects retain their original contract.
    value, digest = read_object(path)
    if (set(value) != {'format_version', 'specification_sha256', 'cases'}
            or type(value['format_version']) is not int or value['format_version'] != 1
            or value['specification_sha256'] != collection['specification_sha256']
            or type(value['cases']) is not list or len(value['cases']) != len(CASE_IDS)):
        raise CatalogError('Invalid current R-01..R-87 / E2E-0047..0054 inventory')
    pairs = collection['nodeid_to_test_id']
    available = set(pairs.values())
    for expected, row in zip(CASE_IDS, value['cases']):
        if (type(row) is not dict or set(row) != {'case_id', 'contract', 'test_ids', 'test_files'}
                or row['case_id'] != expected
                or type(row['contract']) is not str or not row['contract'].strip()):
            raise CatalogError('Invalid integration case: ' + expected)
        for key in ('test_ids', 'test_files'):
            items = row[key]
            if (type(items) is not list or any(type(t) is not str or not t for t in items)
                    or items != sorted(set(items))):
                raise CatalogError('Ambiguous integration bindings: ' + expected)
        if not row['test_ids'] or not set(row['test_ids']) <= available:
            raise CatalogError('Integration case needs current executable tests: ' + expected)
        for name in row['test_files']:
            selected = {identity for node, identity in pairs.items() if node.split('::')[0] == name}
            if not selected or not selected <= set(row['test_ids']):
                raise CatalogError('Integration case omits a collected family variant: ' + expected)
    legacy = load_regressions(root, collection)
    if legacy is not None:
        for old, current in zip(legacy[0]['regressions'], value['cases']):
            if not set(old['test_ids']) <= set(current['test_ids']):
                raise CatalogError('Integration matrix drops a legacy regression: ' + old['regression_id'])
    return value, digest
