"""Current technical integration evidence; no inferred human or release approval."""
from pathlib import Path

from .catalog_contract import validate_preflight_report
from .commit_tests import validate_plan
from .common import CatalogError
from .identity import source_identity
from .integration_contract import load_integration_matrix


def integration_report(loaded, run_status, report=None, *, evidence_binding=None):
    if loaded is None:
        return None
    if run_status not in ('not_supplied', 'current', 'stale', 'invalid'):
        raise CatalogError('Unknown integration evidence state')
    if run_status == 'current':
        if (type(report) is not dict or type(report.get('test_outcomes')) is not dict
                or type(evidence_binding) is not dict
                or not {'source_sha256', 'specification_sha256', 'catalog_sha256', 'collection_sha256'} <= set(evidence_binding)
                or not ({'report_sha256', 'selected_run'} <= set(evidence_binding)
                        or {'selection_sha256', 'observations_sha256', 'base_commit', 'commit_id'} <= set(evidence_binding))
                or any(type(value) is not str or len(value) != 64
                       or any(c not in '0123456789abcdef' for c in value)
                       for key, value in evidence_binding.items() if key.endswith('_sha256'))
                or any(type(identity) is not str or not identity or type(outcome) is not str
                       or outcome not in ('passed', 'failed', 'error', 'skipped', 'expected_failure', 'unexpected_success')
                       for identity, outcome in report['test_outcomes'].items())):
            raise CatalogError('Current integration evidence needs an exact native run binding')
    value, digest = loaded
    actual = report['test_outcomes'] if run_status == 'current' else {}
    rows = []
    for row in value['cases']:
        present = sorted(set(row['test_ids']).intersection(actual))
        missing = sorted(set(row['test_ids']).difference(actual))
        outcomes = {identity: actual[identity] for identity in present}
        if run_status == 'current':
            status = ('failed' if any(outcome != 'passed' for outcome in outcomes.values()) else
                      'passed' if not missing else 'partial' if present else 'open')
        else:
            status = 'open' if run_status == 'not_supplied' else run_status
        rows.append({**row, 'status': status, 'executed_test_ids': present,
            'unexecuted_test_ids': missing, 'test_outcomes': outcomes,
            'evidence_binding': dict(evidence_binding) if present and evidence_binding else None,
            'original_requirements_accepted': False})
    return {'format_version': 1, 'purpose': 'technical_integration_inventory',
        'inventory_sha256': digest, 'specification_sha256': value['specification_sha256'],
        'cases': rows, 'all_technical_cases_passed': all(row['status'] == 'passed' for row in rows),
        'counts': {state: sum(row['status'] == state for row in rows)
                   for state in ('open', 'partial', 'failed', 'passed', 'stale', 'invalid')},
        'human_acceptance': 'not_evaluated', 'resource_acceptance': 'not_evaluated',
        'original_specification_accepted': False, 'release_approved': False}


def required_integration_plan(root, collection, commit_id):
    """Use the native required-test union, including slow and rotated-out tests."""
    root = Path(root)
    source = source_identity(root)
    if not validate_preflight_report(root, collection, source):
        raise CatalogError('Current complete collection required for integration selection')
    loaded = load_integration_matrix(root, collection)
    if loaded is None:
        raise CatalogError('No integration inventory; no complete integration gate')
    value, digest = loaded
    plan = {'format_version': 1, 'commit_id': commit_id,
        'test_ids': sorted({t for row in value['cases'] for t in row['test_ids']}),
        'test_files': [],
        'reason': 'Complete R-01..R-87 and E2E-0047..0054 union, current inventory ' + digest
            + '; all bound variants are mandatory regardless of rotation/runtime filter. '
              'No historical run, human approval or resource measurement is substituted.'}
    if source_identity(root) != source:
        raise CatalogError('Integration inputs changed during selection')
    return validate_plan(plan, commit_id)
