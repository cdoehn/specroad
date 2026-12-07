"""Summarize one verified Apply gate at the final plan group."""
from collections import Counter, defaultdict

from .common import CatalogError


def final_behavior(acceptance, collection, outcomes):
    """Report what this source actually exercised, including explicitly manual cases."""
    available = set(collection['nodeid_to_test_id'].values())
    if not available or not outcomes or not outcomes.keys() <= available:
        raise CatalogError('Final observations do not belong to this collection')
    if any(value != 'passed' for value in outcomes.values()):
        raise CatalogError('Final observations include an unsuccessful test')

    checks = defaultdict(list)
    requirements = {}
    manual = []
    for case in acceptance['cases']:
        requirement = case['requirement_id']
        if requirement in requirements:
            raise CatalogError('Duplicate final requirement ' + requirement)
        case_id = case['test_case_id']
        ids = set(case['test_ids'])
        if not ids <= available:
            raise CatalogError('Uncollected test in final requirement ' + requirement)
        seen = ids.intersection(outcomes)
        technical = ('manual' if not ids else 'passed' if seen == ids
                     else 'partial' if seen else 'not_executed')
        if case['not_automated_by_user_policy'] or case['policy_excluded_scope']:
            manual.append(case_id)
        evidence_id = (acceptance['gate']['observations_sha256'] + '/' + case_id
                       if seen else None)
        requirements[requirement] = {
            'test_case_id': case_id, 'manifest_sha256': case['manifest_sha256'],
            'technical_status': technical, 'observed_tests': len(seen),
            'required_tests': len(ids), 'evidence_id': evidence_id,
            'implementation_status': case['implementation_status'],
            'open_items': list(case['open_items']),
        }
        checks[case['primary_verification_id']].append(requirement)

    return {
        'source_sha256': acceptance['source_sha256'], 'base_commit': acceptance['base_commit'],
        'commit_id': acceptance['commit_id'],
        'specification_sha256': acceptance['specification_sha256'],
        'catalog_sha256': acceptance['catalog_sha256'],
        'fixture_registry_sha256': acceptance['fixture_registry_sha256'],
        'collection_sha256': acceptance['collection_sha256'],
        'original_report_sha256': dict(acceptance['original_report_sha256']),
        'requirements': requirements,
        'requirement_counts': dict(sorted(Counter(
            row['technical_status'] for row in requirements.values()).items())),
        'verifications': {key: sorted(ids) for key, ids in sorted(checks.items())},
        'scenario_inventory_sha256': acceptance['scenario_matrix']['inventory_sha256'],
        'all_automated_scenarios_passed': acceptance['scenario_matrix']['all_automated_scenarios_passed'],
        'integration_inventory_sha256': acceptance['integration_matrix']['inventory_sha256'],
        'all_technical_cases_passed': acceptance['integration_matrix']['all_technical_cases_passed'],
        'td_001_case_ids': sorted(manual),
        'suite': {'collected': len(available), 'executed': len(outcomes),
                  'all_collected_passed': outcomes.keys() == available},
    }


def release_obligations(behavior, inputs):
    """Technical observations can prepare an owner decision, never issue it."""
    required = {
        'complete_suite': behavior['suite']['all_collected_passed'],
        'requirements_complete': all(row['implementation_status'] == 'implemented'
            and not row['open_items'] and row['technical_status'] in ('passed', 'manual')
            for row in behavior['requirements'].values()),
        'all_automated_scenarios': behavior['all_automated_scenarios_passed'],
        'all_technical_integrations': behavior['all_technical_cases_passed'],
        'section14_reference_matrix': inputs['section14']['all_cells_reported_within_targets'],
        'current_manual_reviews': not inputs['operator_review']['outstanding_manual_case_ids'],
        'language_corpus_review': bool(inputs['corpus_reviews'])
            and all(row['review_coverage_complete'] for row in inputs['corpus_reviews']),
    }
    return [name for name, satisfied in required.items() if not satisfied]
