"""Summarize one verified Apply gate at the final plan group."""
from collections import Counter, defaultdict

from .common import CatalogError, _hash


def final_behavior(acceptance, collection, outcomes):
    """Report what this source actually exercised, including explicitly manual cases."""
    available = set(collection['nodeid_to_test_id'].values())
    if not available or not outcomes or not outcomes.keys() <= available:
        raise CatalogError('Final observations do not belong to this collection')
    if any(value != 'passed' for value in outcomes.values()):
        raise CatalogError('Final observations include an unsuccessful test')
    observations_sha = acceptance['gate']['observations_sha256']
    if not _hash(observations_sha) or observations_sha != acceptance['original_report_sha256'].get('observations.json'):
        raise CatalogError('Final test evidence differs from the original observations')

    checks = defaultdict(list)
    requirements = {}
    case_ids = set()
    manual = []
    for case in acceptance['cases']:
        requirement = case['requirement_id']
        if requirement in requirements:
            raise CatalogError('Duplicate final requirement ' + requirement)
        case_id = case['test_case_id']
        if case_id in case_ids:
            raise CatalogError('Duplicate final test case ' + case_id)
        case_ids.add(case_id)
        ids = set(case['test_ids'])
        if not ids <= available:
            raise CatalogError('Uncollected test in final requirement ' + requirement)
        seen = ids.intersection(outcomes)
        technical = ('manual' if not ids else 'passed' if seen == ids
                     else 'partial' if seen else 'not_executed')
        if case['not_automated_by_user_policy'] or case['policy_excluded_scope']:
            manual.append(case_id)
        evidence_id = observations_sha + '/' + case_id if seen else None
        requirements[requirement] = {
            'test_case_id': case_id, 'manifest_sha256': case['manifest_sha256'],
            'technical_status': technical, 'observed_tests': len(seen),
            'required_tests': len(ids), 'evidence_id': evidence_id,
            'implementation_status': case['implementation_status'],
            'open_items': list(case['open_items']),
            'policy_excluded_scope': list(case['policy_excluded_scope']),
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


def _technical_scope_covered(row, observations_sha):
    if row['technical_status'] == 'manual':
        return row['required_tests'] == row['observed_tests'] == 0 and row['evidence_id'] is None
    return (row['technical_status'] == 'passed' and row['required_tests'] > 0
            and row['observed_tests'] == row['required_tests']
            and row['evidence_id'] == observations_sha + '/' + row['test_case_id'])


def release_obligations(behavior, inputs):
    """Technical observations can prepare an owner decision, never issue it."""
    rows = behavior['requirements'].values()
    observations_sha = behavior['original_report_sha256']['observations.json']
    manual = {r['test_case_id'] for r in rows if r['technical_status'] == 'manual'}
    review = inputs['operator_review']
    candidate_check = inputs.get('candidate_verification') or {}
    required = {
        'candidate_integrity': (candidate_check.get('integrity_verified') is True
                                and candidate_check.get('candidate_sha256') == inputs['candidate']['candidate_sha256']),
        'complete_suite': behavior['suite']['all_collected_passed'],
        'requirements_complete': bool(rows) and all(row['implementation_status'] == 'implemented'
            and not row['open_items'] and _technical_scope_covered(row, observations_sha) for row in rows),
        'all_automated_scenarios': behavior['all_automated_scenarios_passed'],
        'all_technical_integrations': behavior['all_technical_cases_passed'],
        'section14_reference_matrix': inputs['section14']['all_cells_reported_within_targets'],
        'current_manual_reviews': not review['outstanding_manual_case_ids'] and manual <= set(review['covered_case_ids']),
        'language_corpus_review': bool(inputs['corpus_reviews'])
            and all(row['review_coverage_complete'] for row in inputs['corpus_reviews']),
    }
    return [name for name, satisfied in required.items() if not satisfied]


def final_assessment(behavior, inputs, plan):
    """Keep the plan target, actual gate evidence and the owner's decision distinct."""
    if plan['last_completed_plan_commit'] != behavior['commit_id']:
        raise CatalogError('Final gate does not match the plan position in this source')
    reports = {}
    requirements = behavior['requirements']
    review = inputs['operator_review']
    manual = ({r['test_case_id'] for r in requirements.values() if r['technical_status'] == 'manual'}
              - set(review['covered_case_ids'])) | set(review['outstanding_manual_case_ids'])
    excluded = set(behavior['td_001_case_ids'])
    observations_sha = behavior['original_report_sha256']['observations.json']
    for verification, requirement_ids in behavior['verifications'].items():
        rows = [requirements[key] for key in requirement_ids]
        reports[verification] = {
            'missing_test_evidence': [key for key in requirement_ids
                                      if not _technical_scope_covered(requirements[key], observations_sha)],
            'open_implementation': [key for key in requirement_ids
                                    if requirements[key]['implementation_status'] != 'implemented'
                                    or requirements[key]['open_items']],
            'outstanding_manual_case_ids': [r['test_case_id'] for r in rows if r['test_case_id'] in manual],
            'policy_excluded_case_ids': [r['test_case_id'] for r in rows if r['test_case_id'] in excluded],
        }
    obligations = release_obligations(behavior, inputs)
    plan_record = {'stage': behavior['commit_id'], 'gate_parent_commit': behavior['base_commit'],
                   'position_if_committed': plan['implementation_plan_commits_completed'],
                   'total_positions': plan['implementation_plan_commits_total']}
    if 'plan_decision' in inputs['section14']:
        plan_record['section14_duration_decision'] = inputs['section14']['plan_decision']
    return {
        'plan': plan_record,
        'verification': {'source_sha256': behavior['source_sha256'], 'suite': behavior['suite'],
                         'original_report_sha256': behavior['original_report_sha256'],
                         'by_verification_id': reports},
        'release': {'candidate_sha256': inputs['candidate']['candidate_sha256'], 'obligations': obligations,
                    'gate': 'withheld_pending_final_evidence' if obligations else 'awaiting_explicit_user_decision',
                    'release_approved': False},
    }
