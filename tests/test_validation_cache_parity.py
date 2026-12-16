"""Differential checks against the pre-cache reader, on small native inputs."""
from dataclasses import replace
import json
from unittest.mock import patch

import pytest

from specroad.bundles import partial_validation, prepare_partial_bundle
from specroad.bundles.extraction import extract_bundle
from specroad.cli.application import execute
from specroad.cli.results import FailureKind, thaw
from specroad.cli.serialization import serialize_result
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from support import validation_reference_command as original
from support.acceptance_cli import project
from support.domain import domain_value
from support.git_objects import GitFixture
from support.inspection import inspection_project
from support.read_only import inventory
from support.reference_project import records, write
from test_partial_bundle import scope
from test_validation_cache import _phase


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))
    return tmp_path / 'cache'


def _run(root, *args):
    outcome = execute(['validate', '--format', 'sarif', *args], cwd=root).result
    details = thaw(outcome.details)
    counters = details.pop('validation_cache', None)
    # Use both native serializers on one execution. Preserve every diagnostic,
    # location, ordering, checked identity, decision and binding.
    result = replace(outcome, details=details) if counters is not None else outcome
    return (outcome.exit_code, serialize_result(result).encode(),
            serialize_result(result, 'sarif').encode()), counters


def _reference(root, *args):
    with patch.object(partial_validation, 'validate_command', original.validate_command):
        report, absent = _run(root, *args)
    assert absent is None
    return report


def _compare(root, cache, expected, *args, mode='read'):
    report, counters = _run(root, *args, '--cache', mode, '--cache-dir', str(cache))
    assert report == expected
    assert counters['mode'] == mode
    return counters


def test_native_scopes_and_full_transition_match_both_serializers(tmp_path, cache):
    root = tmp_path / 'project'
    git = GitFixture(root)
    model = project(root)
    commit = git.commit(dict(model.source_files))
    goal = next(a for a in model.artifacts if a['artifact_type'] == 'goal')
    jobs = ('--jobs', '6')
    full = _reference(root, *jobs)
    assert full[0] == 0
    cold = _compare(root, cache, full, *jobs, mode='read-write')
    assert cold['published'] and _phase(cold, 'artifacts')['hits'] == 0
    warm = _compare(root, cache, full, *jobs)
    assert _phase(warm, 'artifacts')['hits'] == len(model.artifacts)
    single = _reference(root, goal['id'], *jobs)
    assert single[0] == 0
    _compare(root, cache, single, goal['id'], *jobs)

    def changed(ids):
        flags = ('--changed-only', '--against', commit, *jobs)
        report = _reference(root, *flags)
        assert report[0] == 0
        assert json.loads(report[1])['summary']['changed_selection']['changed_ids'] == ids
        return _compare(root, cache, report, *flags)

    assert not changed([])['phases']
    goal['statement'] = 'Read the revised native statement.'
    (root / artifact_path('goal', goal['id'], 'SR')).write_bytes(jcs(goal))
    changed([goal['id']])
    # A full check of B has its own control, independent of the Git selection.
    revised = _reference(root, *jobs)
    assert revised[0] == 0 and revised != full
    transition = _compare(root, cache, revised, *jobs)
    assert _phase(transition, 'artifacts')['recomputed'] == 1


def test_partial_validation_recomputes_and_preserves_write_guard(tmp_path, cache):
    origin, root = tmp_path / 'origin', tmp_path / 'partial'
    inspection_project(origin, artifacts=[domain_value('release')])
    extract_bundle(prepare_partial_bundle(origin, scope('release')).source_bytes, root)
    before = inventory(root)
    flags = ('--partial', '--strict')
    expected = _reference(root, *flags)
    assert expected[0] == 0
    counters = _compare(root, cache, expected, *flags)
    assert counters['status'] == 'partial'
    assert not counters['published'] and not counters['phases']
    denied = execute(['validate', *flags, '--cache', 'read-write', '--cache-dir', str(cache)],
                     cwd=root).result
    assert denied.failure == FailureKind.SECURITY
    assert inventory(root) == before
    assert not cache.exists() and not (tmp_path / 'state').exists()


def test_length_budget_and_renamed_root_force_full_recomputation(tmp_path, cache):
    root = tmp_path / 'project'
    project(root)
    flags = ('--resource-profile', 'constrained')
    original_report = _reference(root, *flags)
    assert original_report[0] == 0
    assert _compare(root, cache, original_report, *flags, mode='read-write')['published']
    snapshot = cache / 'specroad-validation-v1.json'
    saved = snapshot.read_bytes()
    # Sparse length only. The bounded reader checks size before reading data.
    with snapshot.open('r+b') as stream:
        stream.truncate(32 * 1024**2)
    miss = _compare(root, cache, original_report, *flags)
    assert miss['status'] == 'read_budget' and _phase(miss, 'artifacts')['hits'] == 0
    snapshot.write_bytes(saved)
    root = root.rename(tmp_path / 'renamed')
    control = _reference(root, *flags)
    assert control[0] == 0
    moved = _compare(root, cache, control, *flags)
    assert moved['status'] == 'incompatible' and _phase(moved, 'artifacts')['hits'] == 0


def test_removed_target_preserves_diagnostics_and_last_good_snapshot(tmp_path, cache):
    root = tmp_path / 'project'
    values = records(1)
    write(root, values)
    full = _reference(root, '--strict')
    assert _compare(root, cache, full, '--strict', mode='read-write')['published']
    state = tmp_path / 'state'
    saved = inventory(cache), inventory(state)
    (root / artifact_path('requirement', values[-1]['id'], 'SR')).unlink()
    error = _reference(root, '--strict')
    assert error[0] == 3 and json.loads(error[1])['diagnostics']
    failed = _compare(root, cache, error, '--strict', mode='read-write')
    assert not failed['published'] and (inventory(cache), inventory(state)) == saved
