"""Missing/changed/negative evidence cannot stand for a current closed matrix."""
from copy import deepcopy
import json

import pytest

from support.acceptance_catalog import seed, materialize
from support.catalog_project import check, NATIVE_IDS
from support.read_only import inventory
from verification_support.acceptance import assemble_acceptance
from verification_support.commit_tests import union_selection, resolve_required
from verification_support.common import CatalogError, json_bytes
from verification_support.integration_matrix import (
    load_integration_matrix, integration_report, required_integration_plan)


@pytest.fixture(scope='module', params=['passed', 'failed', 'skipped', 'expected_failure'])
def observed(request, tmp_path_factory):
    return request.param, seed(tmp_path_factory.mktemp('integration-outcome'),
                              outcome=request.param, regressions=True, integration=True)


def test_real_failures_skips_and_xfails_are_never_integration_passes(observed, tmp_path):
    outcome, original = observed
    root, collection, binding, evidence = materialize(tmp_path / 'project', original)
    before = inventory(root)
    result = assemble_acceptance(root, collection, binding=binding, report=evidence)['integration_matrix']
    assert result['counts']['passed' if outcome == 'passed' else 'failed'] == 95
    assert result['all_technical_cases_passed'] is (outcome == 'passed')
    assert all(row['test_outcomes'][NATIVE_IDS[0]] == outcome for row in result['cases'])
    assert not result['release_approved'] and inventory(root) == before


@pytest.fixture(scope='module')
def original(tmp_path_factory):
    return seed(tmp_path_factory.mktemp('integration-bindings'), regressions=True, integration=True)


@pytest.mark.parametrize('fault', ['missing', 'duplicate', 'reordered', 'empty', 'unknown_test',
    'duplicate_test', 'missing_legacy_test', 'unknown_file', 'missing_variant',
    'unknown_field', 'wrong_spec', 'bad_version', 'invented_pass'])
def test_closed_current_inventory_rejects_gaps_ambiguity_and_invented_success(original, tmp_path, fault):
    root, collection, _, _ = materialize(tmp_path / 'project', original)
    path = root / 'verification/integration_matrix.json'
    value = json.loads(path.read_bytes()); row = value['cases'][0]
    if fault == 'missing': value['cases'].pop()
    elif fault == 'duplicate': value['cases'][-1] = deepcopy(row)
    elif fault == 'reordered': value['cases'][0], value['cases'][1] = value['cases'][1], value['cases'][0]
    elif fault == 'empty': row['test_ids'] = []
    elif fault == 'unknown_test': row['test_ids'] = ['uncollected::test_unknown']
    elif fault == 'duplicate_test': row['test_ids'] *= 2
    elif fault == 'missing_legacy_test': row['test_ids'].remove(NATIVE_IDS[0])
    elif fault == 'unknown_file': row['test_files'] = ['tests/absent.py']
    elif fault == 'missing_variant':
        row['test_files'] = [next(iter(collection['nodeid_to_test_id'])).split('::')[0]]
        row['test_ids'].remove(NATIVE_IDS[1])
    elif fault == 'unknown_field': value['extra'] = None
    elif fault == 'wrong_spec': value['specification_sha256'] = '0' * 64
    elif fault == 'bad_version': value['format_version'] = True
    elif fault == 'invented_pass': row['status'] = 'passed'
    path.write_bytes(json_bytes(value)); before = inventory(root)
    with pytest.raises(CatalogError): load_integration_matrix(root, collection)
    assert inventory(root) == before


def test_source_changed_inventory_cannot_reuse_old_collection_or_old_success(original, tmp_path):
    root, collection, binding, evidence = materialize(tmp_path / 'project', original)
    path = root / 'verification/integration_matrix.json'
    value = json.loads(path.read_bytes()); value['cases'][-1]['contract'] += ' Changed binding.'
    path.write_bytes(json_bytes(value))
    with pytest.raises(CatalogError):
        assemble_acceptance(root, collection, binding=binding, report=evidence)
    with pytest.raises(CatalogError): required_integration_plan(root, collection, '21.w.R')
    (root / 'build').mkdir()
    code, fresh = check(root); assert code == 0 and fresh['tests_run'] == 0
    result = assemble_acceptance(root, fresh, binding=binding, report=evidence)['integration_matrix']
    assert result['counts']['stale'] == 95 and not result['all_technical_cases_passed']
    assert all(not row['test_outcomes'] and row['evidence_binding'] is None for row in result['cases'])


def test_all_required_matrix_variants_override_runtime_filter_and_rotation(original, tmp_path):
    root, collection, _, _ = materialize(tmp_path / 'project', original)
    plan = required_integration_plan(root, collection, '21.w.R')
    pairs = collection['nodeid_to_test_id']; before = inventory(root)
    required = resolve_required(plan, pairs)
    first = next(iter(pairs))
    actual, proof = union_selection({first:pairs[first]}, pairs, plan,
                                   {'excluded_test_ids': sorted(pairs.values())})
    assert actual == required == pairs
    assert proof['restored_slow_test_ids'] == sorted(pairs.values())
    assert inventory(root) == before


@pytest.mark.parametrize('fault', ['missing_binding', 'wrong_hash', 'unknown_outcome', 'unknown_status'])
def test_unqualified_evidence_is_not_current_even_for_a_complete_inventory(original, tmp_path, fault):
    root, collection, binding, evidence = materialize(tmp_path / 'project', original)
    report = assemble_acceptance(root, collection, binding=binding, report=evidence)['integration_matrix']
    current = deepcopy(report['cases'][0]['evidence_binding']); status = 'current'
    if fault == 'missing_binding': current = None
    elif fault == 'wrong_hash': current['source_sha256'] = 'not-a-digest'
    elif fault == 'unknown_outcome': evidence['test_outcomes'][NATIVE_IDS[0]] = 'success_assumed'
    elif fault == 'unknown_status': status = 'historical_success'
    with pytest.raises(CatalogError):
        integration_report(load_integration_matrix(root, collection), status, evidence, evidence_binding=current)
