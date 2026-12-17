"""Read the same parent-side phase boundaries as the validation cache."""
from io import StringIO
import json
from uuid import UUID

import pytest

from specroad.cli import main
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.contracts import CommandUsageError
from specroad.cli.requests import CommandRequest
from specroad.cli.self_description import describe_command
from specroad.model._schema import validate_builtin
from specroad.model.errors import ModelError
from specroad.validation._progress import Progress
from support.read_only import inventory
from support.reference_project import records, write


def test_nested_phases_keep_heartbeat_separate_from_confirmed_work():
    now = 100
    progress = Progress(lambda: now)
    progress.boundary(dict(phase='artifacts', event='start', total=3, done=0, jobs=6))
    progress.boundary(dict(phase='contexts', event='start', total=2, done=0, jobs=6))
    assert progress.snapshot()['active_jobs'] == 0
    progress.job('shared', running=True)
    assert progress.snapshot()['active_jobs'] == 1
    now += 10
    progress.boundary(dict(phase='contexts', event='end', total=2, done=2,
                           hits=1, recomputed=1, jobs=0, fallback=None))
    progress.job('shared', running=False)
    first = progress.snapshot()
    now += 1_000_000_000
    progress.confirm('artifacts', 0)
    second = progress.snapshot()
    assert first['last_progress_ns'] == second['last_progress_ns'] == 10
    assert second['elapsed_ns'] - first['elapsed_ns'] == 1_000_000_000
    assert second['active_jobs'] == 0 and second['completed'] == {'contexts': 2}
    assert second['active'] == [dict(phase='artifacts', done=0, total=3, percent=0)]


def test_abandoned_attempt_does_not_count_twice_on_retry():
    progress = Progress(lambda: 0)
    start = dict(phase='evidence', event='start', total=1, done=0, jobs=1)
    progress.boundary(start)
    progress.boundary(dict(start, event='end', jobs=0, fallback='discarded'))
    assert progress.snapshot()['last_progress_ns'] is None
    progress.boundary(start)
    progress.boundary(dict(start, event='end', jobs=0, done=1, hits=0, recomputed=1))
    assert progress.snapshot()['completed'] == {'evidence': 1}


def test_live_status_is_independent_of_json_and_sarif_and_follows_delivery(tmp_path):
    project, outside = tmp_path / 'project', tmp_path / 'private'
    outside.mkdir(mode=0o700)
    values = records(1)
    write(project, values)
    original = inventory(project)
    flags = ['validate', '--project', str(project), '--strict', '--format']
    expected = execute([*flags, 'json', '--progress', 'off']).result
    from specroad.cli.serialization import serialize_result
    assert expected.exit_code == 0
    runs = set()
    for fmt, quiet in [('json', []), ('sarif', ['--quiet'])]:
        target = outside / (fmt + '.json')
        during = []

        class Sink(StringIO):
            def flush(self):
                during.append(json.loads(target.read_bytes()))
                super().flush()

        out, err = Sink(), StringIO()
        code = main([*flags, fmt, '--status-file', str(target), '--progress', 'always', *quiet],
                    stdout=out, stderr=err)
        assert code == 0
        assert out.getvalue() == serialize_result(expected, fmt) + '\n'
        assert bool(err.getvalue()) == (not quiet)
        status = json.loads(target.read_bytes())
        assert status['kind'] == 'validation-progress-v1' and status['format_version'] == '1.0.0'
        assert status['state'] == 'succeeded' and status['exit_code'] == code
        assert status['active_jobs'] == 0 and not status['active']
        assert status['completed']['profiles'] == len(values)
        assert status['completed']['model'] == status['completed']['recheck'] == 1
        assert 0 <= status['last_progress_ns'] <= status['elapsed_ns']
        assert status['heartbeat_unix_ns'] > 0
        assert during and all(r['state'] == 'running' and r['exit_code'] is None
                              and r['run_id'] == status['run_id'] for r in during)
        runs.add(UUID(status['run_id']))
    assert len(runs) == 2 and inventory(project) == original


def test_relative_status_binding_counts_evidence_with_and_without_reuse(tmp_path, monkeypatch):
    from test_evidence_jobs import _sample

    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))
    project, outside = tmp_path / 'project', tmp_path / 'private'
    outside.mkdir(mode=0o700)
    values = [*records(0)[:2], *_sample()]
    write(project, values)
    before = inventory(project)
    for mode in ('read-write', 'read'):
        request = CommandRequest('validate', {
            '--project': 'project', '--progress': 'off', '--status-file': 'private/' + mode,
            '--cache': mode, '--cache-dir': 'cache', '--strict': True, '--format': 'json'})
        result = execute_request(request, cwd=tmp_path).result
        assert result.exit_code == 0
        cache = result.as_dict()['summary']['validation_cache']
        assert cache['published'] is (mode == 'read-write')
        end, = [e for e in cache['phases'] if e['phase'] == 'evidence' and e['event'] == 'end']
        assert end['hits'] == (2 if mode == 'read' else 0)
        final = json.loads((outside / mode).read_bytes())
        assert final['completed']['artifacts'] == len(values)
        assert final['completed']['evidence'] == end['done'] == 2
        assert final['state'] == 'succeeded' and final['active_jobs'] == 0
    assert inventory(project) == before


def test_status_target_requires_fresh_external_file_and_preserves_existing_bytes(tmp_path):
    project, outside = tmp_path / 'project', tmp_path / 'private'
    outside.mkdir(mode=0o700)
    write(project, records(1))
    original = inventory(project)
    occupied = outside / 'existing'
    occupied.write_bytes(b'preserve this file')
    for target, code in [(occupied, 6), (project / 'forbidden', 7)]:
        result = execute(['validate', '--status-file', str(target)], cwd=project).result
        assert result.exit_code == code
    assert list(outside.iterdir()) == [occupied]
    assert occupied.read_bytes() == b'preserve this file'
    assert inventory(project) == original


def test_progress_options_publish_only_explicit_write_effects():
    registry = builtin_registry()
    description = describe_command(registry, 'validate')
    writer, = description['variants']
    for options, external in [
        ({'--progress': 'auto'}, False),
        ({'--progress': 'always', '--quiet': True}, False),
        ({'--progress': 'off', '--status-file': 'run.json'}, True),
        ({'--status-file': 'run.json', '--cache': 'read'}, True),
        ({'--status-file': 'run.json', '--cache': 'read-write', '--cache-dir': 'cache'}, True),
    ]:
        request = CommandRequest('validate', options)
        validate_builtin(request.as_dict(), description['request_schema'])
        scope = 'external_output' if external else 'none'
        assert registry.bind_request(request).command.effect_scope.value == scope
        if external:
            validate_builtin(request.as_dict(), writer['request_schema'])
        else:
            with pytest.raises(ModelError):
                validate_builtin(request.as_dict(), writer['request_schema'])
    for options in ({'--progress': 'sometimes'}, {'--status-file': 'run.json', '--cache': 'read-write'}):
        request = CommandRequest('validate', options)
        with pytest.raises(CommandUsageError):
            registry.bind_request(request)
        with pytest.raises(ModelError):
            validate_builtin(request.as_dict(), description['request_schema'])
