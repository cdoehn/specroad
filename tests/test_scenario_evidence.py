"""Small actual native runner observations exercise the scenario coverage boundary."""
import pytest

from support.acceptance_catalog import materialize, seed
from verification_support.acceptance import assemble_acceptance
from verification_support.common import CatalogError, json_bytes, sha256
from verification_support.scenarios import scenario_report


def actual_run(tmp_path_factory, outcome):
    path = tmp_path_factory.mktemp('scenario-evidence')
    prepared = seed(path/'source', outcome=outcome, integration=True)
    root, collection, binding, report = materialize(path/'reader', prepared)
    inventory = assemble_acceptance(root, collection, binding=binding, report=report)
    assert inventory['run_status'] == 'current'
    original = dict(source_sha256=inventory['source_sha256'],
                    specification_sha256=inventory['specification_sha256'],
                    catalog_sha256=inventory['catalog_sha256'], collection_sha256=inventory['collection_sha256'],
                    selected_run=binding, report_sha256=sha256(json_bytes(report)))
    cases = inventory['cases']
    case = next(c for c in cases if c['test_ids'])
    observed = report['test_outcomes']
    workflow = set(observed)
    row = {'scenario_id': 'SR-SCN-0001', 'evidence_id': 'SR-E2E-0001',
           'test_case_ids': [case['test_case_id']], 'workflow_nodes': sorted(workflow)}
    return cases, ('a'*64, [(row, workflow, workflow | set(case['test_ids']))]), observed, original


def test_partial_or_stale_observations_cannot_complete_a_scenario(tmp_path_factory):
    cases, loaded, outcomes, binding = actual_run(tmp_path_factory, 'passed')
    complete = scenario_report(loaded, cases, 'current', outcomes, evidence_binding=binding)
    assert complete['scenarios'][0]['technical_status'] == 'passed'
    assert complete['evidence_binding'] == binding and not complete['release_approved']
    first = next(iter(outcomes))
    partial = scenario_report(loaded, cases, 'current', {first: outcomes[first]}, evidence_binding=binding)
    row = partial['scenarios'][0]
    assert row['technical_status'] == 'partial'
    assert set(row['missing_workflow_test_ids']) == set(outcomes) - {first}
    stale = scenario_report(loaded, cases, 'stale', outcomes, evidence_binding=binding)
    assert stale['scenarios'][0]['executed_tests'] == 0 and stale['evidence_binding'] is None
    assert not stale['all_automated_scenarios_passed']


def test_a_success_label_requires_native_evidence_and_every_selected_result(tmp_path_factory):
    cases, loaded, outcomes, binding = actual_run(tmp_path_factory, 'skipped')
    with pytest.raises(CatalogError, match='native execution binding'):
        scenario_report(loaded, cases, 'current', outcomes)
    identity, = [name for name, outcome in outcomes.items() if outcome == 'skipped']
    report = scenario_report(loaded, cases, 'current', outcomes, evidence_binding=binding)
    assert report['scenarios'][0]['failed_test_ids'] == [identity]
    assert report['scenarios'][0]['technical_status'] == 'failed' and not report['all_automated_scenarios_passed']
