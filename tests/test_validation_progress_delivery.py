"""Read the actual external document across delivery and process boundaries."""
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
import json
from threading import Event
from uuid import UUID

import pytest

from specroad.cli import main
from specroad.cli.application import execute
from specroad.validation._progress_delivery import Delivery
from support.processes import run_core
from support.reference_project import records, write


@pytest.fixture
def roots(tmp_path):
    project, monitor = tmp_path / 'project', tmp_path / 'monitor'
    write(project, records(0))
    monitor.mkdir(mode=0o700)
    return project, monitor


def _args(project, path):
    return ['validate', '--project', str(project), '--format', 'json', '--status-file', str(path)]


def test_stderr_failure_invalidates_start_and_end_even_if_the_file_is_writable(roots):
    project, monitor = roots
    for stage in ('start', 'end'):
        target = monitor / stage
        delivered = Event()

        class Report(StringIO):
            def flush(self):
                delivered.set()

        class BrokenDisplay(StringIO):
            def write(self, text):
                if stage == 'start' or delivered.is_set():
                    raise BrokenPipeError()
                return super().write(text)

        code = main([*_args(project, target), '--progress', 'always'],
                    stdout=Report(), stderr=BrokenDisplay())
        final = json.loads(target.read_bytes())
        assert code == final['exit_code'] == 5 and final['state'] == 'failed'


def test_continuing_reader_and_reopening_reader_get_whole_snapshots(roots):
    project, monitor = roots
    path = monitor / 'state'
    with ThreadPoolExecutor(max_workers=1) as reader:
        class Report(StringIO):
            def flush(self):
                # Hold one reader across the atomic publication. It sees
                # the old snapshot even after the name points to the new one.
                self.previous = reader.submit(path.open, 'rb').result()

        output = Report()
        code = main(_args(project, path), stdout=output, stderr=StringIO())
        with output.previous as stream:
            previous = reader.submit(json.load, stream).result()
        current = json.loads(reader.submit(path.read_bytes).result())
    assert previous['state'] == 'running' and previous['exit_code'] is None
    assert current['state'] == 'succeeded' and current['exit_code'] == code == 0
    assert previous['elapsed_ns'] <= current['elapsed_ns']
    assert previous['run_id'] == current['run_id']
    assert list(monitor.iterdir()) == [path]


def test_hard_exit_during_output_leaves_only_a_nonresumable_running_record(roots):
    project, monitor = roots
    path = monitor / 'last'
    args = _args(project, path)
    result = run_core("""
import io, os
from specroad.cli import main
class Stop(io.StringIO):
    def flush(self):
        os._exit(91)
main(""" + repr(args) + """, stdout=Stop(), stderr=io.StringIO())
""", project)
    assert result.returncode == 91, result.stderr
    snapshot = path.read_bytes()
    record = json.loads(snapshot)
    assert UUID(record['run_id']).version == 4 and record['heartbeat_unix_ns'] > 0
    assert record['state'] == 'running' and record['exit_code'] is None
    assert execute(args, cwd=project).result.exit_code == 6
    assert path.read_bytes() == snapshot


def test_external_status_cannot_be_a_code_or_cache_input(roots, monkeypatch):
    project, monitor = roots
    source, cache = monitor / 'source', monitor / 'cache'
    state = monitor / 'state'
    monkeypatch.setenv('XDG_STATE_HOME', str(state))
    for root in (source, cache, state / 'specroad-validation-v1'):
        root.mkdir(mode=0o700, parents=True)
        args = _args(project, root / 'status')
        if root == source:
            args.extend(['--code-root', str(source)])
        else:
            args.extend(['--cache', 'read-write', '--cache-dir', str(cache)])
        result = execute(args, cwd=project).result
        assert result.exit_code == 7, result.as_dict()
        assert not list(root.iterdir())


def test_idle_or_active_work_never_certifies_an_unfinished_phase():
    for work in ('phase', 'worker'):
        outputs = []
        delivery = Delivery(outputs.append, on_failure=outputs.append)
        progress = delivery.start()
        if work == 'phase':
            progress.boundary(dict(phase='inventory', event='start', total=None))
        else:
            progress.job('pending', running=True)
        with pytest.raises(ValueError):
            delivery.finish('succeeded', 0)
        assert all(record['state'] == 'running' for record in outputs[:-1])
        assert outputs[-1]['state'] == 'failed' and outputs[-1]['exit_code'] == 5
    partial = Delivery(outputs.append)
    partial.start()
    partial.finish('partial', 0)
    assert outputs[-1]['state'] == 'partial' and outputs[-1]['exit_code'] == 0


def test_failed_periodic_publication_prevents_a_later_success(monkeypatch):
    now = 0
    delivered = []
    failed = []

    def write_once(record):
        if delivered:
            raise OSError('lost progress stream')
        delivered.append(record)

    delivery = Delivery(write_once, on_failure=failed.append, clock=lambda: now)

    def advance(_interval):
        nonlocal now
        now += 10**9
        return now > 10**9

    monkeypatch.setattr(delivery.stop, 'wait', advance)
    delivery.start()
    with pytest.raises(OSError):
        delivery.finish('succeeded', 0)
    assert len(delivered) == len(failed) == 1
    assert delivered[0]['state'] == 'running' and failed[0]['state'] == 'failed'
    assert failed[0]['exit_code'] == 5 and failed[0]['run_id'] == delivered[0]['run_id']
