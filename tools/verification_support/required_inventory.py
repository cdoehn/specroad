"""One current-source/collection boundary for closed native contract inventories."""
from pathlib import Path

from .catalog_contract import validate_preflight_report
from .commit_tests import validate_plan
from .common import CatalogError
from .identity import source_identity


def required_inventory_plan(root, collection, commit_id, *, loader, rows, reason, label):
    root = Path(root)
    source = source_identity(root)
    if not validate_preflight_report(root, collection, source):
        raise CatalogError('Current complete collection required for ' + label + ' selection')
    loaded = loader(root, collection)
    if loaded is None:
        raise CatalogError('No ' + label + ' inventory; no complete ' + label + ' gate')
    value, digest = loaded
    plan = {'format_version': 1, 'commit_id': commit_id,
        'test_ids': sorted({identity for row in value[rows] for identity in row['test_ids']}),
        'test_files': [], 'reason': reason(digest)}
    if source_identity(root) != source:
        raise CatalogError(label.capitalize() + ' inputs changed during selection')
    return validate_plan(plan, commit_id)
