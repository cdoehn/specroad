"""Small development-push contracts, using the native selection and gate verifier."""
import json
from types import SimpleNamespace

import pytest

from test_apply_commit_plan import setup_gate
from verification_support import apply_gate, apply_rotation, development as dev
from verification_support.commit_tests import resolve_required

SHA = 'a' * 40
PARENT = 'b' * 40


def test_changed_files_and_commit_trailers_select_all_variants_once():
    trailers = ('SpecRoad-Test-File: tests/test_x.py\n'
                'SpecRoad-Test-ID: x.a\nSpecRoad-Test-Reason: Protect both inputs')
    plan = dev.required_plan(SHA, 'change', trailers,
                             ['tests/test_x.py', 'tests/support/helper.py', 'tests/sub/test_y.py'])
    pairs = {'tests/test_x.py::a': 'x.a', 'tests/test_x.py::b[1]': 'x.b',
             'tests/sub/test_y.py::c': 'y.c'}
    assert plan['reason'] == 'Protect both inputs'
    assert plan['commit_id'] == SHA
    assert resolve_required(plan, pairs) == pairs
    with pytest.raises(ValueError):
        dev.required_plan(SHA, 'change', '', ['tests/support/helper.py'])
    with pytest.raises(ValueError):
        dev.required_plan(SHA, 'change', 'SpecRoad-Test-File: tests/../outside.py', [])
    with pytest.raises(ValueError):
        dev.required_plan(SHA, 'change', 'SpecRoad-Test-Files: x', ['tests/test_x.py'])


def test_failed_selection_keeps_group_and_unfiltered_regressions():
    pending = dev.required_plan(PARENT, 'before', 'SpecRoad-Test-ID: x.a', ['tests/test_x.py'])
    prior = dict(sha=PARENT, sequence=803, run_id=7, attempt=2, base=dev.START,
                 pending=pending, format_version=1, verified=False)
    run = dict(path=dev.WORKFLOW, status='completed', conclusion='failure', event='push',
               head_branch='dev', head_sha=PARENT, id=7, run_attempt=2)
    base, seq, required = dev.next_inputs(prior, run)
    assert (base, seq) == (dev.START, 803)
    plan = dev.required_plan(SHA, 'fix', '', ['tests/test_y.py'], required)
    assert plan['test_ids'] == ['x.a']
    assert plan['test_files'] == ['tests/test_x.py', 'tests/test_y.py']
    run['conclusion'] = 'success'
    with pytest.raises(ValueError):
        dev.next_inputs(prior, run)
    prior['verified'] = True
    assert dev.next_inputs(prior, run) == (PARENT, 804, None)
    for wrong in [dict(id=8), dict(run_attempt=1), dict(head_sha=SHA), dict(event='pull_request'),
                  dict(path='other.yml'), dict(head_branch='main'), dict(status='in_progress')]:
        with pytest.raises(ValueError):
            dev.next_inputs(prior, {**run, **wrong})


def test_latest_incomplete_measurement_hides_older_success_and_keeps_unseen_ids():
    times = {'a': 12, 'b': 13, 'c': 14}
    dev.update_times(times, [{'test_id': 'a', 'attempt': 1, 'duration_ns': None},
                             {'test_id': 'b', 'attempt': 2, 'duration_ns': 91},
                             {'test_id': 'c', 'duration_ns': 1}])
    rows = dev.snapshot(times, ['b', 'a', 'c', 'new'])['tests']
    assert [r['duration_ns'] for r in rows] == [None, 91, 14, None]


def test_push_uses_parent_registry_and_independently_rechecks_exact_selection(tmp_path, monkeypatch):
    root, pairs, plan, path = setup_gate(tmp_path, monkeypatch)
    plan['commit_id'] = SHA
    path.write_text(json.dumps(plan))
    registry = (root / apply_rotation.REGISTRY).read_text()
    checkout = [SHA, PARENT]

    def read_git(directory, *args):
        assert directory == root
        if args == ('rev-parse', 'HEAD', 'HEAD^1'):
            return '\n'.join(checkout)
        assert args == ('show', PARENT + ':' + apply_rotation.REGISTRY)
        return registry

    monkeypatch.setattr(dev, 'git', read_git)
    push = dev.Push(SHA, PARENT, 803, {f'case.{i}': i for i in range(12)})
    out = tmp_path / 'gate'

    def execute(command, **kwargs):
        nodes = (out / 'nodeids.txt').read_text().splitlines()
        selected = {n: pairs[n] for n in nodes}
        assert set(selected.values()) == {'case.3', 'case.6', 'case.9', 'case.10', 'case.11'}
        observation = dict(observation_format_version=1, engine='pytest', nodeids=nodes,
                           nodeid_to_test_id=selected, suite_passed=True, errors=[], tests_run=len(nodes),
                           test_outcomes={i: 'passed' for i in selected.values()},
                           pytest_exit_code=0, worker_test_counts={'gw0': len(nodes)})
        (out / 'observations.json').write_text(json.dumps(observation))
        return SimpleNamespace(returncode=0)

    result = apply_rotation.run_apply_partition(root, out, test_plan=path, commit_id=SHA,
                                                runner=execute, development=push)
    assert result['selected_passed'] is True and result['full_suite_passed'] is None
    args = dict(source='a' * 64, head=SHA, test_plan=plan, development=push)
    proof = apply_gate.verify_commit_gate(root, out, **args)
    assert proof['partition_index'] == 2 and proof['tests'] == 5
    push.times['case.0'] = 1
    with pytest.raises(ValueError):
        apply_gate.verify_commit_gate(root, out, **args)
    checkout[1] = 'c' * 40
    with pytest.raises(ValueError):
        push.commit_context(root, json.loads(registry))
