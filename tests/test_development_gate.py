"""Small development-push contracts, using the native selection and gate verifier."""
import json
from types import SimpleNamespace

import pytest

from test_apply_commit_plan import setup_gate
from verification_support import apply_gate, apply_rotation, development as dev
from verification_support.commit_tests import resolve_required, union_selection
from verification_support.ci_packages import estimate_on_host
from verification_support.common import json_bytes
from verification_support.development_packages import (
    balanced_shards, checked_times, estimated_tests, matrix_reports, package_plan,
)
from test_ci_packages import receipts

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


def test_long_jobs_spread_across_hosts_before_filling_worker_queues():
    tests = [dict(nodeid=str(i), estimate_ns=seconds * 10**9)
             for i, seconds in enumerate([8, 7, 6, 5, 4, 3, 2, 1])]
    shards = balanced_shards(tests, 2, 2)
    assert [s['estimated_seconds'] for s in shards] == [9, 9]
    assert set(shards[0]['tests']) == {0, 2, 5, 7}
    assert sorted(i for s in shards for i in s['tests']) == list(range(8))
    assert len(balanced_shards(tests[:2], 20, 4)) == 2
    assert balanced_shards(tests, 1, 1)[0]['estimated_seconds'] == 36
    for invalid in (0, True, 257):
        with pytest.raises(ValueError):
            balanced_shards(tests, invalid, 4)


def test_new_test_estimates_use_siblings_without_changing_the_frozen_filter():
    pairs = {'a::1': 'first', 'a::2': 'new', 'b::1': 'b', 'c::1': 'c', 'd::1': 'unknown'}
    snapshot = dev.snapshot({'first': 12, 'b': 7, 'c': 1}, pairs.values())
    before = json_bytes(snapshot)
    planned = estimated_tests(dict(nodeid_to_test_id=pairs), snapshot,
                              {'a::2': 'new', 'd::1': 'unknown'})
    assert [t['estimate_ns'] for t in planned] == [12, 7]
    assert json_bytes(snapshot) == before


def test_timing_merge_only_credits_latest_attempts_inside_the_assigned_job():
    plan = dict(tests=[dict(nodeid='n', test_id='x'), dict(nodeid='m', test_id='y')],
                plan_sha256='bound', shards=[dict(tests=[0]), dict(tests=[1])])
    row = dict(test_id='x', duration_ns=8, attempt=1)
    record = dict(plan_sha256='bound', shard=0, tests=[row])
    assert checked_times(plan, 0, record, complete=True) == [row]
    for changes in (dict(tests=[]), dict(tests=[row, row]), dict(shard=1), dict(plan_sha256='old'),
                    dict(tests=[dict(row, test_id='y')]), dict(tests=[dict(row, duration_ns=None)])):
        with pytest.raises(ValueError):
            checked_times(plan, 0, {**record, **changes}, complete=True)
    row['duration_ns'] = None
    times = {'x': 7, 'y': 3}
    dev.update_times(times, checked_times(plan, 0, record, complete=False))
    assert times == {'x': None, 'y': 3}


def test_development_matrix_rechecks_required_union_and_rejects_mixed_receipts(tmp_path, monkeypatch):
    root, pairs, plan, _ = setup_gate(tmp_path, monkeypatch)
    plan['commit_id'] = SHA
    raw = (root / apply_rotation.REGISTRY).read_bytes()
    registry = json.loads(raw)
    monkeypatch.setattr(dev, 'git', lambda _, cmd, *args:
                        SHA + '\n' + PARENT if cmd == 'rev-parse' else raw.decode())
    resources = dict(format_version=1, available_cpus=1, worker_limit=12, workers=1,
                     nested=False, nice_minimum=10)
    matrix = dict(context=dict(sha=SHA, sequence=803, run_id=7, attempt=1, python='3.14'),
                  host_resources=resources, runners=2)
    push = dev.Push(SHA, PARENT, 803, {f'case.{i}': i for i in range(12)}, matrix)
    out = tmp_path / 'gate'
    out.mkdir()
    apply_rotation.run_catalog_preflight(root, out / 'catalog.json')
    catalog = json.loads((out / 'catalog.json').read_bytes())
    snapshot = push.snapshot(pairs.values())
    (out / 'runtime-snapshot.json').write_bytes(json_bytes(snapshot))
    rotation = apply_rotation.select_partition(pairs, registry, 803, registry)
    filtered, runtime = apply_rotation.filter_latest(rotation, snapshot, allow_empty=True)
    selected, required = union_selection(filtered, pairs, plan, runtime)
    receipt = apply_rotation.selection_receipt(registry, raw, selected, SHA, 803, runtime, required)
    packages = package_plan(matrix, catalog, snapshot, selected, receipt)
    (out / 'packages.json').write_bytes(json_bytes(packages))
    jobs = receipts(packages)
    for result in jobs:
        job = result['shard']
        result.update(format_version=2, kind='specroad-ci-package-result-v2', workers=1,
                      host_resources=resources, estimated_seconds_actual_host=estimate_on_host(packages, job, 1))
        result['observation']['host_resources'] = dict(resources, nice_actual=11)
        path = out / 'parts' / str(job) / 'package-result.json'
        path.parent.mkdir(parents=True)
        path.write_bytes(json_bytes(result))
    report, observed = matrix_reports(out, matrix, catalog, snapshot, selected, required,
                                      runtime, registry, receipt)
    assert set(observed['test_outcomes']) == {'case.3', 'case.6', 'case.9', 'case.10', 'case.11'}
    assert report['full_suite_passed'] is None and report['packages'] == 2
    (out / 'observations.json').write_bytes(json_bytes(observed))
    (out / 'selection.json').write_bytes(json_bytes(report))
    args = dict(source='a' * 64, head=SHA, test_plan=plan, development=push)
    assert apply_gate.verify_commit_gate(root, out, **args)['tests'] == 5
    for changed in [jobs[0], dict(result, selected_passed=False), dict(result, plan_sha256='stale'),
                    dict(result, context=dict(matrix['context'], attempt=2)),
                    dict(result, observation=jobs[0]['observation'])]:
        path.write_bytes(json_bytes(changed))
        with pytest.raises(ValueError):
            apply_gate.verify_commit_gate(root, out, **args)
    path.parent.rename(out / 'foreign')
    with pytest.raises(ValueError):
        apply_gate.verify_commit_gate(root, out, **args)


def test_binding_classification_requires_the_two_exact_inputs():
    from support.catalog_project import manifest
    from verification_support.review_changes import binding_only

    original = json_bytes(manifest())
    updated = original.replace(b'a' * 64, b'b' * 64)
    case = 'SR-TC-0001'
    assert binding_only(case, original, updated, 'a' * 64, 'b' * 64)
    assert not binding_only('SR-TC-0002', original, updated, 'a' * 64, 'b' * 64)
    assert not binding_only(case, original, updated, 'f' * 64, 'b' * 64)
    assert not binding_only(case, original, updated, 'a' * 64, 'f' * 64)
    for changed in (updated + b'\n', updated.replace(b'test.actual', b'test.other'),
                    updated.replace(b'"test_ids":', b'"test_ids":[],"test_ids":'), b''):
        assert not binding_only(case, original, changed, 'a' * 64, 'b' * 64)


def test_mixed_manifest_changes_use_both_git_trees(tmp_path):
    from hashlib import sha256
    from plan_location import OLD_SPEC_PATH, SPEC_PATH
    from support.catalog_project import manifest
    from support.git_objects import GitFixture
    from test_catalog_storage import numbered
    from verification_support.review_changes import compare

    repo = GitFixture(tmp_path / 'sources')
    paths = [f'verification/requirements/SR-TC-{i:04d}.json' for i in range(1, 5)]

    def tree(name, content):
        digest = sha256(content).hexdigest()
        raw = json_bytes(dict(manifest(), specification_sha256=digest))
        return {name: content, **{path: raw.replace(b'-0001', f'-{i:04d}'.encode())
                                  for i, path in enumerate(paths, 1)}}

    old = tree(OLD_SPEC_PATH, b'previous')
    new = tree(SPEC_PATH, b'current')
    new[paths[1]] = new[paths[1]].replace(b'test.actual', b'test.other')
    new[paths[2]] = ('100755', new[paths[2]])
    del new[paths[3]]
    before = repo.commit(old)
    after = repo.commit(new, parent=before)
    assert compare(repo.root, before, after) == (set(paths[1:]), [paths[0]])
    ambiguous = repo.commit({**new, OLD_SPEC_PATH: b'previous'}, parent=before)
    assert compare(repo.root, before, ambiguous) == (set(paths), [])

    # A numbered case and its shared inputs always need review, even when
    # the only edit to the index is the new specification binding.
    def numbered_tree(content, test, *, append=False):
        data = dict(manifest(test_ids=[test]), specification_sha256=sha256(content).hexdigest())
        inputs = numbered(data, ['test.actual', 'test.other'])
        if append:
            inputs['apply_test_numbers.json']['test_ids'].append('test.appended')
            inputs['fixtures.json']['fixture_ids'].append('temporary-v2')
        return {SPEC_PATH: content, **{'verification/' + path: json_bytes(value)
                                      for path, value in inputs.items()}}

    previous = repo.commit(numbered_tree(b'old', 'test.actual'))
    current = repo.commit(numbered_tree(b'new', 'test.other', append=True), parent=previous)
    assert compare(repo.root, previous, current) == ({
        paths[0], 'verification/catalog.json', 'verification/apply_test_numbers.json',
        'verification/fixtures.json',
    }, [])
    rebound = repo.commit(numbered_tree(b'new', 'test.actual'), parent=previous)
    assert compare(repo.root, previous, rebound) == ({'verification/catalog.json'}, [])
