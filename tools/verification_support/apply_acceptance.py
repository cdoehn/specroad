"""Per-case observations of one verified Apply selection, never a full-suite pass.

This supplements, rather than replaces, the complete-run acceptance contract.
It does not merge gates from different source states or convert implementation
notes, human obligations or unexecuted tests into successful verification.
"""
from collections import Counter
from pathlib import Path

from .acceptance import assemble_acceptance
from .apply_gate import verify_commit_gate
from .analyzer_matrix import analyzer_matrix
from .multilingual import multilingual_report
from .scenarios import load_scenarios, scenario_report
from .common import CatalogError, read_object, sha256
from .identity import source_identity
from .integration_matrix import load_integration_matrix, integration_report


def assemble_apply_acceptance(root, directory, *, source, head, test_plan, development=None):
    """Bind every current case to its actually observed subset in a native gate."""
    root, directory = Path(root), Path(directory)
    names = ('selection.json', 'catalog.json', 'observations.json', 'runtime-snapshot.json')
    inputs = {name: (directory / name).read_bytes() for name in names}
    proof = verify_commit_gate(root, directory, source=source, head=head, test_plan=test_plan,
                               development=development)
    collection, _ = read_object(directory / 'catalog.json')
    selection, _ = read_object(directory / 'selection.json')
    observed, _ = read_object(directory / 'observations.json')
    inventory = assemble_acceptance(root, collection)
    integration = integration_report(load_integration_matrix(root, collection), 'current', observed,
        evidence_binding={'source_sha256': source, 'base_commit': head,
            'commit_id': test_plan['commit_id'],
            'specification_sha256': inventory['specification_sha256'],
            'catalog_sha256': inventory['catalog_sha256'],
            'collection_sha256': inventory['collection_sha256'],
            'selection_sha256': proof['selection_sha256'],
            'observations_sha256': proof['observations_sha256']})
    multilingual = multilingual_report(integration, 'current')
    if test_plan['commit_id'] in ('20.d.W', '20.d.R', '20.d.C') and (
            multilingual is None or not multilingual['all_technical_checks_passed']):
        raise CatalogError('20.d requires current R-48 through R-87, U.3 and the frozen corpus on every supported ABI')
    rows = []
    actual = observed['test_outcomes']
    if test_plan['commit_id'] in ('20.k.W', '20.k.R', '20.k.C'):
        from .analyzer_matrix import PYTHON_MINORS, corpus_test_id, observation
        jobs = [corpus_test_id(minor) for minor in PYTHON_MINORS]
        jobs.extend('tests/test_plan_language_adapter.py::test_existing_real_adapter_preserves_native_mixed_plan_subjects['
                    + minor + ']' for minor in PYTHON_MINORS)
        jobs.append('tests/test_release_candidates.py::test_actual_candidate_resources_and_separate_abi_packages_start_offline')
        if observation(jobs, actual, 'current')['status'] != 'passed':
            raise CatalogError('20.k requires the offered release member, real corpus and mixed Plan worker on every ABI')
    for original in inventory['cases']:
        row = dict(original)
        expected = set(row['test_ids'])
        present = sorted(expected.intersection(actual))
        missing = sorted(expected.difference(actual))
        if not expected:
            state = 'no_automated_tests'
        elif missing:
            state = 'partially_executed' if present else 'not_executed'
        else:
            state = 'selected_scope_passed'
        # A partial implementation remains partial even when all of its mapped
        # tests pass. Neither this status nor a source hash authenticates reviews.
        row.update(status=state, evidence_id=None, executed_test_ids=present,
            unexecuted_test_ids=missing,
            test_outcomes={identity: actual[identity] for identity in present},
            evidence_binding=None if not present else {
                'source_sha256': source, 'base_commit': head,
                'commit_id': test_plan['commit_id'],
                'manifest_sha256': row['manifest_sha256'],
                'specification_sha256': inventory['specification_sha256'],
                'selection_sha256': proof['selection_sha256'],
                'observations_sha256': proof['observations_sha256']},
            implementation_complete=(row['implementation_status'] == 'implemented'
                and not row['open_items']),
            original_requirement_accepted=False)
        rows.append(row)
    scenarios = scenario_report(load_scenarios(root, collection, rows, integration), rows, 'current', actual,
        evidence_binding={'source_sha256': source, 'base_commit': head, 'commit_id': test_plan['commit_id'],
            'specification_sha256': inventory['specification_sha256'], 'catalog_sha256': inventory['catalog_sha256'],
            'collection_sha256': inventory['collection_sha256'], 'selection_sha256': proof['selection_sha256'],
            'observations_sha256': proof['observations_sha256']})
    if test_plan['commit_id'] in ('20.b.W', '20.b.R', '20.b.C') and (
            scenarios is None or not scenarios['all_automated_scenarios_passed']):
        raise CatalogError('20.b needs every current public workflow and its complete automated TC scope')
    result = {'format_version': 1, 'purpose': 'selected_apply_acceptance_inventory',
        'source_sha256': source, 'base_commit': head, 'commit_id': test_plan['commit_id'],
        'specification_sha256': inventory['specification_sha256'],
        'catalog_sha256': inventory['catalog_sha256'],
        'fixture_registry_sha256': inventory['fixture_registry_sha256'],
        'collection_sha256': inventory['collection_sha256'],
        'original_report_sha256': {name: sha256(raw) for name, raw in inputs.items()},
        'gate': proof, 'test_scope': selection['test_scope'],
        'collected_tests': inventory['collected_tests'], 'executed_tests': len(actual),
        'mapped_tests': inventory['mapped_tests'],
        'unmapped_test_ids': inventory['unmapped_test_ids'],
        'catalog_complete': inventory['catalog_complete'],
        'cases': rows, 'case_counts': dict(sorted(Counter(row['status'] for row in rows).items())),
        'integration_matrix': integration, 'scenario_matrix': scenarios,
        'multilingual_regression': multilingual,
        'analyzer_matrix': analyzer_matrix(rows, integration, 'current', actual),
        'legacy_case_count': sum('legacy_acceptance' in row for row in rows),
        'full_suite_passed': None, 'original_specification_accepted': False,
        'release_approved': False, 'release_gate': 'not_evaluated'}

    if test_plan['commit_id'] in ('20.n.W', '20.n.R', '20.n.C'):
        from analyzer_benchmark.acceptance import read_plan_progress
        from .final_acceptance import final_assessment, final_behavior
        from .final_inputs import assessed_inputs
        result['final_behavior'] = final_behavior(result, collection, actual)
        summary = result['final_behavior']
        if (set(summary['requirements']) != {f'SR-REQ-{index:04d}' for index in range(1, 791)}
                or set(summary['verifications']) != {f'SR-VER-{index:04d}' for index in range(1, 62)}
                or len(scenarios['scenarios']) != 54
                or not {f'R-{index:02d}' for index in range(1, 88)} <= {
                    row['case_id'] for row in integration['cases']}):
            raise CatalogError('Final report requires the complete normative inventory')
        result['final_inputs'] = assessed_inputs(root, result['cases'], test_plan['commit_id'])
        assessment = final_assessment(summary, result['final_inputs'], read_plan_progress(root))
        result['final_assessment'] = assessment
        result['release_obligations'] = assessment['release']['obligations']
        result['release_gate'] = assessment['release']['gate']
    if (source_identity(root) != source
            or any((directory / name).read_bytes() != raw for name, raw in inputs.items())):
        raise CatalogError('Apply acceptance inputs changed during assembly')
    return result
