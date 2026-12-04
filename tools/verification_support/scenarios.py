"""Public workflow and exact requirement-case coverage for one native execution."""
from collections import defaultdict
from pathlib import Path

from .common import CatalogError, json_bytes, read_object, sha256


SCENARIOS = 'verification/scenario_matrix.json'
MINIMUM_SHA256 = '90fdad0a6268af66ff86efced0f5b6f81027549da22585d11795069d070efc6d'


def load_scenarios(root, collection, cases, integration):
    path = Path(root) / SCENARIOS
    if not path.exists() and not path.is_symlink():
        return None
    data, digest = read_object(path)
    if (set(data) != {'format_version', 'specification_sha256', 'scenarios'}
            or type(data.get('format_version')) is not int or data['format_version'] != 1 or data.get('specification_sha256') != collection['specification_sha256']
            or not isinstance(data.get('scenarios'), list) or len(data['scenarios']) != 54
            or integration is None):
        raise CatalogError('Incomplete functional scenario inventory')
    by_case = {c['test_case_id']: c for c in cases}
    families = defaultdict(set)
    for node, identity in collection['nodeid_to_test_id'].items():
        families[node.split('[', 1)[0]].add(identity)
    technical = {row['case_id']: row['test_ids'] for row in integration['cases']}
    minimum = {}
    bound = []
    for index, row in enumerate(data['scenarios'], 1):
        scenario, evidence = 'SR-SCN-%04d' % index, 'SR-E2E-%04d' % index
        if type(row) is not dict or set(row) != {'scenario_id', 'evidence_id', 'test_case_ids', 'workflow_nodes'}:
            raise CatalogError('Malformed functional scenario: ' + scenario)
        case_ids, nodes = row['test_case_ids'], row['workflow_nodes']
        if any(type(items) is not list or any(type(v) is not str for v in items)
               for items in (case_ids, nodes)):
            raise CatalogError('Invalid functional scenario identities: ' + scenario)
        if (row['scenario_id'] != scenario or row['evidence_id'] != evidence
                or not case_ids or case_ids != sorted(set(case_ids)) or not set(case_ids) <= by_case.keys()
                or not nodes or nodes != sorted(set(nodes)) or any(node not in families for node in nodes)):
            raise CatalogError('Unknown scenario, requirement case or public workflow: ' + scenario)
        for name in case_ids:
            case = by_case[name]
            if not case['test_ids'] and not (case.get('not_automated_by_user_policy') == 'TD-001'
                                              and case.get('method') == 'manual_presentation'):
                raise CatalogError('Required behavior has no executable case: ' + name)
        minimum[scenario] = case_ids
        workflows = set().union(*(families[node] for node in nodes))
        if index >= 47:
            if not technical.get(evidence):
                raise CatalogError('Missing technical E2E scope: ' + evidence)
            workflows.update(technical[evidence])
        required = workflows.union(*(by_case[c]['test_ids'] for c in case_ids))
        bound.append((row, workflows, required))
    if sha256(json_bytes(minimum)) != MINIMUM_SHA256:
        raise CatalogError('Scenario coverage differs from the contracted minimum in 15.6')
    return digest, bound


def scenario_report(loaded, cases, status, actual, *, evidence_binding=None):
    if loaded is None:
        return None
    if status not in ('current', 'stale', 'invalid', 'not_supplied'):
        raise CatalogError('Invalid native scenario observation state')
    if status == 'current':
        required = {'source_sha256', 'specification_sha256', 'catalog_sha256', 'collection_sha256'}
        if (type(evidence_binding) is not dict or not required <= evidence_binding.keys()
                or not ({'report_sha256', 'selected_run'} <= evidence_binding.keys()
                        or {'selection_sha256', 'observations_sha256', 'base_commit', 'commit_id'} <= evidence_binding.keys())
                or any(type(value) is not str or len(value) != 64 or set(value) - set('0123456789abcdef')
                       for key, value in evidence_binding.items() if key.endswith('_sha256'))):
            raise CatalogError('A current scenario report needs its native execution binding')
    inventory_sha256, scopes = loaded
    original = {case['test_case_id']: case for case in cases}
    result = []
    for row, workflows, required in scopes:
        cases_in_scope = [original[name] for name in row['test_case_ids']]
        seen = required.intersection(actual) if status == 'current' else set()
        failed = sorted(name for name in seen if actual[name] != 'passed')
        missing = required - seen
        if status != 'current':
            state = 'open' if status == 'not_supplied' else status
        elif failed:
            state = 'failed'
        elif not seen:
            state = 'open'
        else:
            state = 'partial' if missing else 'passed'
        result.append({**row, 'technical_status': state,
            'required_tests': len(required), 'executed_tests': len(seen),
            'required_test_ids_sha256': sha256(json_bytes(sorted(required))),
            'workflow_test_ids_sha256': sha256(json_bytes(sorted(workflows))),
            'missing_workflow_test_ids': sorted(workflows - seen),
            'failed_test_ids': failed,
            'failed_case_ids': [c['test_case_id'] for c in cases_in_scope
                                if set(failed).intersection(c['test_ids'])],
            'missing_test_ids_sha256': sha256(json_bytes(sorted(missing))),
            'observed_outcomes_sha256': sha256(json_bytes({n: actual[n] for n in seen})) if seen else None,
            'incomplete_case_ids': [c['test_case_id'] for c in cases_in_scope
                                    if missing.intersection(c['test_ids'])],
            'pending_case_ids': [c['test_case_id'] for c in cases_in_scope
                                 if c['implementation_status'] != 'implemented' or c['open_items']],
            'policy_excluded_case_ids': [c['test_case_id'] for c in cases_in_scope
                                         if c.get('policy_excluded_scope') or c.get('not_automated_by_user_policy')],
            'original_requirements_accepted': False})
    return {'inventory_sha256': inventory_sha256, 'scenarios': result,
            'evidence_binding': dict(evidence_binding) if status == 'current' else None,
            'all_automated_scenarios_passed': all(r['technical_status'] == 'passed' for r in result),
            'release_approved': False}
