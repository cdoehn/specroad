"""Tiny binding-engine subject, never evidence for the real normative cases."""
import json

from verification_support.common import json_bytes


def seed_matrix(root, ids):
    specification = json.loads((root / 'verification/catalog.json').read_bytes())['specification_sha256']
    cases = ['R-%02d' % n for n in range(1, 88)] + ['SR-E2E-%04d' % n for n in range(47, 55)]
    rows = [{'case_id': name, 'contract': 'Toy binding-engine subject only, not a normative pass.',
             'test_ids': sorted(ids), 'test_files': []} for name in cases]
    legacy = root / 'verification/regressions.json'
    if legacy.exists():
        for old, row in zip(json.loads(legacy.read_bytes())['regressions'], rows):
            row['test_ids'] = sorted(set(row['test_ids']) | set(old['test_ids']))
    value = {'format_version': 1, 'specification_sha256': specification, 'cases': rows}
    (root / 'verification/integration_matrix.json').write_bytes(json_bytes(value))
    return value
