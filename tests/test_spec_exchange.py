"""Small native differential and fault tests for directory publication."""
from datetime import datetime, timezone
import errno
import os
from pathlib import Path
import shutil
import stat
from unittest.mock import patch
from uuid import UUID

import pytest

from specroad.authoring import native_generic
from specroad.changes import (_guarded_publication, _spec_exchange, guarded_write,
                             inspect_write_state, locking, project_lock,
                             publish_guarded_change, read_guarded_completion)
from specroad.changes.write_guard_values import MARKER_PATH
from specroad.cli.results import serialize_result
from specroad.model.errors import ModelError
from specroad.security import SafetyViolation
from support.folds import create, edit, goal
from support.native_plan_authoring import files
from support.processes import run_python
from support.publication import ALLOW, TRANSACTION, options, prepared
from support.scenario_authoring import run_as_author
from support.targets import ACTOR, TIME
from test_source_batch import COMMAND, sample

LOCK = UUID(int=6, version=4)
PRIVATE = Path(MARKER_PATH).parent / 'staging' / 'spec'


def _prepare(root, count=8):
    artifacts = [goal(i) for i in range(count)]
    fresh = goal(count, revision=1, created_at=TIME, updated_at=TIME, created_by=ACTOR, updated_by=ACTOR)
    ops = [edit(row, 'Updated') for row in artifacts[:-1]] + [create(fresh)]
    _, _, check = prepared(root, artifacts=artifacts, operations=ops)
    return check


def _publish(root, check, jobs=1):
    with patch.object(locking, 'uuid4', return_value=LOCK), project_lock(root, **options(check)) as held:
        return publish_guarded_change(check, held_lock=held, authority=ALLOW, jobs=jobs)


def test_exchange_matches_file_writer_results_receipts_and_unmodified_bytes(tmp_path):
    def write(root, jobs):
        check = _prepare(root)
        unchanged, = set(root.glob('spec/goals/*.json')) - {root / d.path for d in check.request.documents}
        unchanged.chmod(0o640)
        # Rebind after the deliberate mode change.
        check = _prepare(root)
        before = unchanged.stat()
        ino = (root / 'spec').stat().st_ino
        seen = []
        with patch.object(guarded_write, '_checkpoint', seen.append):
            result = _publish(root, check, jobs)
        swapped = 'tree_exchanged' in seen
        assert swapped == (ino != (root / 'spec').stat().st_ino)
        assert swapped == (before.st_ino != unchanged.stat().st_ino)
        assert stat.S_IMODE(unchanged.stat().st_mode) == 0o640
        assert unchanged.stat().st_mtime_ns == before.st_mtime_ns
        assert not (root / PRIVATE.parent).exists()
        assert inspect_write_state(root)['state'] == 'clean'
        retry = read_guarded_completion(root, TRANSACTION, expected_project_id='sample')
        assert retry.data['replayed']
        return swapped, (result, retry, files(root))

    with patch.object(_spec_exchange, '_MIN_FILES', 9):
        used, expected = write(tmp_path / 'reference', 1)
        assert not used
    used, observed = write(tmp_path / 'exchange', 2)
    assert used and observed == expected


def test_source_batch_keeps_exact_cli_bytes_exit_and_request_replay(tmp_path):
    root = tmp_path / 'p'
    sample(root)
    shutil.copytree(root, tmp_path / 'second')

    def attempt(limit, jobs):
        events = []
        args = [*COMMAND, '--request-id', 'tree-batch', '--jobs', str(jobs)]
        with patch.object(_spec_exchange, '_MIN_FILES', limit), \
             patch.object(guarded_write, '_checkpoint', events.append), \
             patch.object(locking, 'uuid4', return_value=LOCK), \
             patch.object(native_generic, 'datetime') as clock, \
             patch.object(native_generic, 'uuid4', side_effect=[UUID(int=1), UUID(int=2)]):
            clock.now.return_value = datetime(2026, 12, 16, tzinfo=timezone.utc)
            result = run_as_author(root, args)
        assert result.exit_code == 0, result.as_dict()
        assert ('tree_exchanged' in events) == (limit == 2)
        before = files(root)
        replay = run_as_author(root, args)
        assert replay.exit_code == 0 and replay.result['outcome']['replayed']
        assert files(root) == before
        return result.exit_code, serialize_result(result), serialize_result(replay), before

    expected = attempt(8, 1)
    root.rename(tmp_path / 'first')
    (tmp_path / 'second').rename(root)
    assert attempt(2, 2) == expected


def test_full_checks_do_not_multiply_with_effects(tmp_path):
    counts = []
    original = _guarded_publication._Session.guard
    for size in (8, 12):
        root = tmp_path / str(size)
        check = _prepare(root, size)
        with patch.object(_guarded_publication._Session, 'guard', autospec=True, side_effect=original) as guard, \
             patch.object(_spec_exchange, '_exchange', wraps=_spec_exchange._exchange) as swap:
            _publish(root, check)
            assert swap.call_count == 1
            counts.append(guard.call_count)
    assert counts[0] == counts[1] > 0


def test_ineligible_contents_and_unsupported_exchange_keep_the_file_path(tmp_path):
    for case in ('extra', 'unsupported'):
        root = tmp_path / case
        check = _prepare(root)
        extra = root / 'spec' / 'notes.txt'
        if case == 'extra':
            extra.write_bytes(b'local notes')
        before = (root / 'spec').stat().st_ino
        with patch.object(_spec_exchange, '_exchange', side_effect=OSError(errno.EOPNOTSUPP, 'unsupported')) as swap:
            assert _publish(root, check).data['commit_completed']
        assert swap.call_count == int(case == 'unsupported')
        assert (root / 'spec').stat().st_ino == before
        if case == 'extra':
            assert extra.read_bytes() == b'local notes'
        assert not (root / PRIVATE.parent).exists()


def test_staging_tampering_and_uncertain_exchange_never_publish_or_retry(tmp_path):
    for case in ('tamper', 'link', 'io'):
        root = tmp_path / case
        check = _prepare(root)
        outside = root / 'untouched'
        outside.write_bytes(b'untouched')
        original = files(root / 'spec')

        def inject(event):
            if event != 'before_tree_exchange' or case == 'io':
                return
            image = next((root / PRIVATE).glob('*/*.json'))
            if case == 'tamper':
                image.write_bytes(b'!' * image.stat().st_size)
            else:
                image.unlink()
                image.symlink_to(outside)

        with patch.object(guarded_write, '_checkpoint', inject), \
             patch.object(_spec_exchange, '_exchange', side_effect=OSError(errno.EIO, 'device')) as swap, \
             pytest.raises((ModelError, SafetyViolation)):
            _publish(root, check)
        assert swap.call_count == int(case == 'io')
        assert files(root / 'spec') == original and outside.read_bytes() == b'untouched'
        assert inspect_write_state(root)['state'] == 'corrupted'


def _kill(root, event):
    def stop(name):
        if name == event:
            os._exit(91)
    guarded_write._checkpoint = stop
    _publish(root, _prepare(root))


def test_real_process_loss_observes_only_a_complete_old_or_new_tree(tmp_path):
    base = Path(__file__).resolve().parents[1]
    paths = [str(base / child) for child in ('src', 'tests', 'tools')]
    for event in ('tree_staged', 'tree_exchanged', 'tree_synced', 'tree_retired'):
        root = tmp_path / event
        check = _prepare(root)
        old = files(root / 'spec')
        new = {**old, **{d.path.removeprefix('spec/'): d.content for d in check.request.documents}}
        code = (f'import sys; sys.path[:0] = {paths!r}\n'
                f'from test_spec_exchange import _kill, Path\n_kill(Path.cwd(), {event!r})')
        child = run_python(['-I', '-B', '-c', code], root)
        assert child.returncode == 91, child.stderr
        assert files(root / 'spec') == (old if event == 'tree_staged' else new)
        assert (root / MARKER_PATH).exists()
        assert inspect_write_state(root)['state'] == 'corrupted'
        with pytest.raises(ModelError):
            read_guarded_completion(root, TRANSACTION, expected_project_id='sample')


def test_private_write_and_both_exchange_sync_failures_keep_the_marker(tmp_path):
    for point in ('write', 'root', 'stage'):
        root = tmp_path / point
        check = _prepare(root)
        old = files(root / 'spec')
        new = {**old, **{d.path.removeprefix('spec/'): d.content for d in check.request.documents}}
        fired = []
        sync = os.fsync
        after = []

        def observe(event):
            if event == 'tree_exchanged':
                after.append(event)

        def fail(fd):
            if after and not fired:
                key = root if point == 'root' else root / PRIVATE.parent
                if os.path.samestat(os.fstat(fd), key.stat()):
                    fired.append(point)
                    raise OSError(errno.EIO, 'sync')
            return sync(fd)

        def no_space(*args, **kwargs):
            fired.append(point)
            raise OSError(errno.ENOSPC, 'full')

        with patch.object(guarded_write, '_checkpoint', observe), patch.object(os, 'fsync', fail), \
             patch('specroad.changes._spec_tree._write_new', side_effect=no_space
                   if point == 'write' else _guarded_publication._write_new), pytest.raises(ModelError):
            _publish(root, check, jobs=2)
        assert fired and files(root / 'spec') == (old if point == 'write' else new)
        assert (root / MARKER_PATH).is_file()
        assert inspect_write_state(root)['state'] == 'corrupted'


def test_last_input_and_authority_checks_still_block_the_swap(tmp_path):
    from specroad.changes import PublicationAuthority
    for case in ('original', 'authority'):
        root = tmp_path / case
        sample(root)
        original = files(root / 'spec')
        reached = []

        def interfere(name):
            if name == 'tree_staged':
                reached.append(name)
                if case == 'original':
                    (root / 'sources/input.md').write_bytes(b'changed source')

        def authorize(request):
            return not (case == 'authority' and reached)

        authority = PublicationAuthority('tree-authority', '1', authorize)
        with patch.object(_spec_exchange, '_MIN_FILES', 2), \
             patch.object(guarded_write, '_checkpoint', interfere), \
             patch.object(_spec_exchange, '_exchange', wraps=_spec_exchange._exchange) as swap:
            result = run_as_author(root, COMMAND, authority=authority)
        assert reached == ['tree_staged'] and result.exit_code != 0
        assert not swap.called and files(root / 'spec') == original
        assert inspect_write_state(root)['state'] == 'corrupted'
