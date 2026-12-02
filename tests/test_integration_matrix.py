"""A four-test native run exercises binding semantics; no production pass is forged."""
import pytest

from support.acceptance_catalog import seed, materialize
from support.read_only import inventory
from verification_support.acceptance import assemble_acceptance
from verification_support.integration_matrix import required_integration_plan


@pytest.fixture(scope='module')
def observed(tmp_path_factory):
    return seed(tmp_path_factory.mktemp('integration-observed'), regressions=True, integration=True)


@pytest.fixture
def current(tmp_path, observed):
    return materialize(tmp_path / 'project', observed)


def test_closed_inventory_is_open_without_a_current_execution(current):
    root, collection, _, _ = current
    before = inventory(root)
    result = assemble_acceptance(root, collection)['integration_matrix']
    assert [row['case_id'] for row in result['cases']] == [
        *['R-%02d' % n for n in range(1, 88)], *['SR-E2E-%04d' % n for n in range(47, 55)]]
    assert result['counts']['open'] == 95 and not result['all_technical_cases_passed']
    assert all(not row['test_outcomes'] and row['evidence_binding'] is None for row in result['cases'])
    assert inventory(root) == before


def test_original_current_run_is_bound_without_granting_human_or_resource_acceptance(current):
    root, collection, binding, evidence = current
    before = inventory(root)
    result = assemble_acceptance(root, collection, binding=binding, report=evidence)['integration_matrix']
    assert result['counts']['passed'] == 95 and result['all_technical_cases_passed']
    for row in result['cases']:
        assert row['test_outcomes'] == {identity: evidence['test_outcomes'][identity] for identity in row['test_ids']}
        assert row['unexecuted_test_ids'] == []
        assert row['evidence_binding']['selected_run'] == binding
        assert row['evidence_binding']['source_sha256'] == collection['source_sha256']
        assert not row['original_requirements_accepted']
    assert result['human_acceptance'] == result['resource_acceptance'] == 'not_evaluated'
    assert not result['release_approved'] and not result['original_specification_accepted']
    assert inventory(root) == before


def test_required_native_plan_selects_each_exact_identity_once(current):
    root, collection, _, _ = current
    before = inventory(root)
    plan = required_integration_plan(root, collection, '21.w.W')
    assert plan['test_ids'] == sorted(collection['nodeid_to_test_id'].values())
    assert plan['test_files'] == [] and plan['commit_id'] == '21.w.W'
    assert inventory(root) == before
