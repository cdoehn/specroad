"""One tiny actual Apply gate proves selected evidence without a full-suite claim."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess

import pytest

from support.catalog_project import make_catalog_project, execute
from verification_support.apply_acceptance import assemble_apply_acceptance
from verification_support.common import json_bytes
from verification_support.commit_tests import POLICY, POLICY_VALUE
from verification_support.identity import source_identity
from verification_support.runtime_history import LOCAL


def test_actual_subset_gate_keeps_unexecuted_partial_and_manual_cases_separate(tmp_path):
    ids = [f'tests/test_subject.py::test_{number}' for number in range(4)]
    root = make_catalog_project(tmp_path / 'repo', ids=ids,
        source='\n'.join(f'def test_{number}():\n    assert {number} >= 0\n' for number in range(4)))
    case_path = root / 'verification/requirements/SR-TC-0001.json'
    first = json.loads(case_path.read_bytes())
    first.update(implementation_status='implemented', open_items=[], test_ids=[ids[0]])
    partial = {**first, 'test_case_id': 'SR-TC-0002', 'requirement_id': 'SR-REQ-0002',
        'implementation_status': 'partial', 'test_ids': [ids[1], ids[2]],
        'open_items': ['The unimplemented behavior is not approved by passing mapped tests.']}
    manual = {**first, 'test_case_id': 'SR-TC-0003', 'requirement_id': 'SR-REQ-0003',
        'implementation_status': 'open', 'method': 'manual_presentation',
        'oracle': {'kind': 'manual_presentation'}, 'test_ids': [],
        'not_automated_by_user_policy': 'TD-001', 'policy_excluded_scope': ['human_document_rendering'],
        'open_items': ['A real human review is still absent.']}
    for row in (first, partial, manual):
        (case_path.parent / (row['test_case_id'] + '.json')).write_bytes(json_bytes(row))
    index_path = root / 'verification/catalog.json'
    index = json.loads(index_path.read_bytes())
    index['test_case_ids'] = index['required_test_case_ids'] = [row['test_case_id'] for row in (first, partial, manual)]
    index_path.write_bytes(json_bytes(index))
    from support.integration_matrix import seed_matrix
    matrix = seed_matrix(root, [ids[0]])
    matrix['cases'][86]['test_ids'] = ids[1:3]
    (root / 'verification/integration_matrix.json').write_bytes(json_bytes(matrix))
    (root / '.gitignore').write_text('build/\n__pycache__/\n*.pyc\n')
    (root / POLICY).write_bytes(json_bytes(POLICY_VALUE))
    (root / 'verification/test_runtime_policy.json').write_bytes(json_bytes({
        'format_version': 1, 'selection': 'latest_valid_fifth', 'database': LOCAL}))
    hooks = root / 'build/empty-hooks'; hooks.mkdir()
    def git(*args):
        return subprocess.run(['git', '-c', 'user.name=Apply Fixture',
            '-c', 'user.email=fixture@example.invalid', '-c', 'core.hooksPath=' + str(hooks), *args],
            cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True).stdout
    git('init'); git('add', '--', '.'); git('commit', '-m', 'fixture input')
    head = git('rev-parse', 'HEAD').decode().strip()
    (root / 'verification/apply_test_numbers.json').write_bytes(json_bytes({
        'format_version': 2, 'anchor_commit': head, 'rotation_anchor_commit': head,
        'partition_count': 3, 'test_ids': ids}))
    plan = {'format_version': 1, 'commit_id': 'step.W', 'test_ids': [ids[1]],
        'test_files': [], 'reason': 'Observe a real partial case without running its other mapped test.'}
    plan_path = root / 'build/plan.json'; plan_path.write_bytes(json_bytes(plan))
    source = source_identity(root)
    gate = root / 'build/gate'
    process = execute(root, 'run_apply_tests.py', ['--test-plan', str(plan_path),
        '--commit-id', plan['commit_id'], '--outdir', str(gate), '--local'])
    assert process.returncode == 0, (process.stdout + process.stderr).decode()
    report = assemble_apply_acceptance(root, gate, source=source, head=head, test_plan=plan)
    assert report['executed_tests'] == 3 and report['collected_tests'] == 4
    rows = report['cases']
    assert [row['status'] for row in rows] == ['selected_scope_passed', 'partially_executed', 'no_automated_tests']
    assert rows[1]['executed_test_ids'] == [ids[1]] and rows[1]['unexecuted_test_ids'] == [ids[2]]
    assert not rows[1]['implementation_complete'] and rows[1]['open_items'] == partial['open_items']
    assert rows[2]['not_automated_by_user_policy'] == 'TD-001' and rows[2]['evidence_binding'] is None
    assert all(row['original_requirement_accepted'] is False for row in rows)
    assert report['full_suite_passed'] is None and report['release_approved'] is False
    integration = report['integration_matrix']
    assert integration['counts']['passed'] == 94 and integration['counts']['partial'] == 1
    assert not integration['all_technical_cases_passed']
    uncompleted = integration['cases'][86]
    assert uncompleted['case_id'] == 'R-87' and uncompleted['executed_test_ids'] == [ids[1]]
    assert uncompleted['unexecuted_test_ids'] == [ids[2]]
    assert uncompleted['evidence_binding']['observations_sha256'] == report['gate']['observations_sha256']
    assert integration['human_acceptance'] == integration['resource_acceptance'] == 'not_evaluated'
    assert not integration['release_approved']
    assert report['original_report_sha256']['observations.json'] == sha256((gate / 'observations.json').read_bytes()).hexdigest()
    assert report == assemble_apply_acceptance(root, gate, source=source, head=head, test_plan=plan)
    output = root / 'build/selected-acceptance.json'
    verified = execute(root, 'verify_apply_commit.py', ['--gate', str(gate),
        '--source', source, '--head', head, '--test-plan', str(plan_path),
        '--acceptance-output', str(output)])
    assert verified.returncode == 0, (verified.stdout + verified.stderr).decode()
    assert json.loads(verified.stdout) == report['gate']
    assert json.loads(output.read_bytes()) == report
    original_output = output.read_bytes()
    duplicate = execute(root, 'verify_apply_commit.py', ['--gate', str(gate),
        '--source', source, '--head', head, '--test-plan', str(plan_path),
        '--acceptance-output', str(output)])
    assert duplicate.returncode != 0 and output.read_bytes() == original_output
    for name in ('selection.json', 'catalog.json', 'observations.json'):
        path = gate / name
        raw = path.read_bytes(); value = json.loads(raw)
        if name == 'selection.json': value['selected_passed'] = False
        elif name == 'catalog.json': value['source_sha256'] = '0' * 64
        else: value['test_outcomes'][ids[0]] = 'skipped'
        path.write_bytes(json_bytes(value))
        try:
            with pytest.raises(ValueError):
                assemble_apply_acceptance(root, gate, source=source, head=head, test_plan=plan)
        finally:
            path.write_bytes(raw)
    changed = deepcopy(plan); changed['reason'] = 'A different binding cannot reuse this gate.'
    with pytest.raises(ValueError):
        assemble_apply_acceptance(root, gate, source=source, head=head, test_plan=changed)
    case_path.write_bytes(json_bytes({**first, 'test_ids': [ids[1]]}))
    with pytest.raises(ValueError):
        assemble_apply_acceptance(root, gate, source=source, head=head, test_plan=plan)
