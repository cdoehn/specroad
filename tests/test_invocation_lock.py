"""One physical project per CLI invocation, independent of writer authority."""
from contextlib import contextmanager
import errno
import fcntl
import io
import json
import os
import shutil
import subprocess
from unittest.mock import patch

import pytest

from specroad.changes import project_lock
from specroad.changes import _invocation_owner as owner
from specroad.changes._lock_files import LockFiles
from specroad.changes.lock_values import ProjectLockError
from specroad.cli import main
from specroad.cli.application import dispatch_result, execute_request
from specroad.cli.registry import CommandRegistry
from specroad.security import ProjectBoundary
from support.model import configuration_file
from support.project_locks import child_program, options
from support.read_only import inventory, no_write_attempts
from support.reference_project import records, write


def status(root):
    result = dispatch_result(['lock', 'status', '--project', str(root)])
    assert result.exit_code == 0, result.as_dict()
    assert not result.result['exclusive_access_proven']
    return result.as_dict()['summary']['project_use']


def conflict(result):
    assert result.exit_code == 6 and not result.complete, result.as_dict()
    assert result.diagnostics[0].code == 'CORE_CONFLICT'
    assert result.details['project_use']['state'] == 'busy'
    assert result.details['preflight']['reason'] == 'project_in_use'
    assert not result.details['preflight']['normal_operation_started']
    assert not result.force['used']


@contextmanager
def paused(root):
    # Normal argv through native validation. Pause at the last output flush,
    # after all inner checks and their observer/writer contexts have gone.
    code = """
import io
from specroad.cli import main
class Pause(io.StringIO):
    def flush(self):
        if not getattr(self, "paused", False):
            self.paused = True
            print("ready", flush=True)
            sys.stdin.read(1)
raise SystemExit(main(['validate', '--jobs', '2', '--project', sys.argv[1],
                       '--format', 'json'], stdout=Pause()))
"""
    with subprocess.Popen(child_program(code, root), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as child:
        try:
            assert child.stdout.readline().strip() == 'ready'
            yield child
        finally:
            if child.poll() is None:
                child.communicate('x')


def test_real_cli_holds_until_delivery_and_exempts_observers_and_other_copies(tmp_path):
    root, other = tmp_path / 'project', tmp_path / 'clone'
    write(root, records(1))
    shutil.copytree(root, other)
    before = inventory(tmp_path)
    with paused(root) as child:
        info = status(root)
        assert info['state'] == 'busy'
        if 'process_id' in info:
            assert info['process_id'] == child.pid
        if 'command' in info:
            assert info['command'] == 'validate' and info['jobs'] == 2
            assert info['elapsed_seconds'] >= 0 and info['started_at']
        conflict(dispatch_result(['config', 'show'], cwd=root / 'spec'))
        conflict(dispatch_result(['project', 'inspect'], cwd=root))
        conflict(dispatch_result(['environment', 'check', '--project', str(root)]))
        conflict(execute_request({'command_id': 'query', 'options': {'--project': str(root)}}).result)
        conflict(dispatch_result(['config', 'show', '--force', '--force-reason', 'busy'], cwd=root))
        conflict(dispatch_result(['format', '--actor-type', 'human', '--actor-id', 'author',
                                  '--project', str(root)]))
        for args in (['--help'], ['version'], ['--version'], ['validate', '--help']):
            assert dispatch_result(args, cwd=root).exit_code == 0
        assert dispatch_result(['config', 'show'], cwd=other).exit_code == 0
        assert status(root)['state'] == 'busy'
    assert child.returncode == 0 and status(root)['state'] == 'idle'
    assert dispatch_result(['config', 'show'], cwd=root).exit_code == 0
    assert inventory(tmp_path) == before


def test_process_death_frees_reader_without_recovery_or_project_files(tmp_path):
    write(tmp_path, records(1))
    before = inventory(tmp_path)
    with paused(tmp_path) as child:
        assert status(tmp_path)['state'] == 'busy'
        child.kill()
        assert child.wait() < 0
    assert status(tmp_path)['state'] == 'idle'
    assert dispatch_result(['config', 'show'], cwd=tmp_path).exit_code == 0
    assert before == inventory(tmp_path)


def test_same_process_independent_dispatch_cannot_borrow_the_outer_reservation(tmp_path):
    configuration_file(tmp_path)
    original = CommandRegistry._run_handler
    observations = []

    def competing(registry, invocation):
        if invocation.command.command_id == 'config.show':
            with patch.object(ProjectBoundary, 'read_bytes', side_effect=AssertionError('model opened')):
                conflict(dispatch_result(['query', '--project', str(tmp_path)]))
            observations.append(status(tmp_path))
        return original(registry, invocation)

    with patch.object(CommandRegistry, '_run_handler', competing), no_write_attempts():
        result = dispatch_result(['config', 'show'], cwd=tmp_path)
    assert result.exit_code == 0 and [o['state'] for o in observations] == ['busy']
    assert status(tmp_path)['state'] == 'idle'


def test_native_writer_borrows_exclusion_without_releasing_or_downgrading_it(tmp_path):
    configuration_file(tmp_path)
    original = CommandRegistry._run_handler
    (tmp_path / '.specroad/locks').mkdir(parents=True, exist_ok=True)
    checked = []

    def writing(registry, invocation):
        if invocation.command.command_id == 'config.show':
            with project_lock(tmp_path, **options()) as held:
                assert held.check()
                with LockFiles(tmp_path) as other, pytest.raises(ProjectLockError) as error:
                    other.acquire()
                assert error.value.reason == 'project_lock_busy'
                assert status(tmp_path)['state'] == 'busy'
            assert not (tmp_path / '.specroad/locks/project.json').exists()
            with LockFiles(tmp_path) as reader, reader.observe_mutex() as busy:
                assert not busy
                with pytest.raises(ProjectLockError):
                    reader.require_held()
            conflict(dispatch_result(['query'], cwd=tmp_path))
            checked.append(True)
        return original(registry, invocation)

    with patch.object(CommandRegistry, '_run_handler', writing):
        result = dispatch_result(['config', 'show'], cwd=tmp_path)
    assert checked == [True] and result.exit_code == 0, result.as_dict()
    assert status(tmp_path)['state'] == 'idle'


def test_multi_root_conflict_releases_first_root_and_deduplicates_aliases(tmp_path):
    root, other = tmp_path / 'here', tmp_path / 'there'
    write(root, records(1))
    shutil.copytree(root, other)
    (tmp_path / 'history.json').write_bytes(b'{}')
    alias = tmp_path / 'alias'
    alias.symlink_to(other, target_is_directory=True)
    with LockFiles(other) as locked:
        locked.acquire()
        conflict(dispatch_result(['diff', '--against-kind', 'local', '--against', str(alias)], cwd=root))
        assert status(root)['state'] == 'idle'
        conflict(dispatch_result(['merge', 'plan', '--base', str(root), '--ours', str(root),
            '--theirs', str(other), '--history', str(tmp_path / 'history.json'),
            '--plan-id', 'MP-' + '0' * 26], cwd=root))
        assert status(root)['state'] == 'idle'
    assert dispatch_result(['diff', '--against-kind', 'local', '--against', str(root)], cwd=root).exit_code == 0


def test_configuration_errors_interrupts_and_failed_output_release_the_root(tmp_path):
    configuration_file(tmp_path)
    path = tmp_path / 'specroad.json'
    path.write_bytes(b'{')
    assert dispatch_result(['query'], cwd=tmp_path).exit_code == 3
    with LockFiles(tmp_path) as free:
        free.acquire()
    configuration_file(tmp_path)
    with patch.object(CommandRegistry, '_run_handler', side_effect=KeyboardInterrupt), pytest.raises(KeyboardInterrupt):
        dispatch_result(['config', 'show'], cwd=tmp_path)
    assert status(tmp_path)['state'] == 'idle'

    class Failed:
        def write(self, text):
            return len(text)

        def flush(self):
            assert status(tmp_path)['state'] == 'busy'
            raise OSError('output failed')

    assert main(['config', 'show', '--project', str(tmp_path), '--format', 'json'], stdout=Failed()) == 5
    assert status(tmp_path)['state'] == 'idle'


def test_unsupported_kernel_refuses_access_and_missing_owner_information_never_unblocks(tmp_path):
    configuration_file(tmp_path)
    before = inventory(tmp_path)
    with patch.object(fcntl, 'flock', side_effect=OSError(errno.ENOSYS, 'unsupported')):
        assert dispatch_result(['config', 'show'], cwd=tmp_path).exit_code == 5
        assert status(tmp_path)['state'] == 'unknown'
    with LockFiles(tmp_path) as held, patch.object(owner, '_holder', side_effect=PermissionError):
        held.acquire()
        assert status(tmp_path) == {'state': 'busy'}
        out = io.StringIO()
        assert main(['query', '--project', str(tmp_path), '--format', 'json'], stdout=out) == 6
        data = json.loads(out.getvalue())
        assert data['summary']['project_use'] == {'state': 'busy'}
        assert data['diagnostics'][0]['code'] == 'CORE_CONFLICT'
    assert before == inventory(tmp_path)


def test_bootstrap_retains_created_root_until_the_last_output(tmp_path):
    root = tmp_path / 'created'
    observations = []

    class Sink(io.StringIO):
        def flush(self):
            observations.append(status(root)['state'])
            conflict(dispatch_result(['config', 'show'], cwd=root))
            super().flush()

    sink = Sink()
    assert main(['init', str(root), '--format', 'json'], stdout=sink) == 0
    assert observations == ['busy'] and status(root)['state'] == 'idle'
    assert dispatch_result(['config', 'show'], cwd=root).exit_code == 0


def test_owner_hint_is_limited_to_command_and_job_count(tmp_path):
    if not hasattr(os, 'memfd_create'):
        pytest.skip('Linux anonymous descriptor unavailable')
    info = tmp_path.stat()
    key = info.st_dev, info.st_ino
    with owner.advertise(key, 'change.batch', '4'):
        hint = owner._label(os.getpid(), key)
        assert set(hint) == {'command', 'jobs', 'started_at', 'elapsed_seconds'}
        assert hint['command'] == 'change batch' and hint['jobs'] == 4
        assert owner._label(os.getpid(), (key[0], key[1] + 1)) == {}
    assert owner._label(os.getpid(), key) == {}
