"""Only accepted work changes counts. Active jobs survive neither return nor failure."""
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
import json
from threading import Barrier

import pytest

from specroad.runtime._validation_activity import observe, phase, track_jobs
from specroad.validation._progress import Progress


def test_loaded_model_keeps_the_same_diagnostic_with_a_listener_under_io_guard():
    import os
    from unittest.mock import patch

    from specroad.validation import validate_model
    from support.io_guards import block_imports_and_open
    from support.model_validation import artifact, doc, profile, title_gate

    documents = (doc(artifact(title="forbidden")),)
    configured, gates = profile(), (title_gate(),)
    reference = validate_model(documents, profile=configured, gates=gates)
    assert not reference.passed and reference.diagnostics[0]["reason"] == "invalid_title"
    listener = Progress(lambda: 0)
    guarded = patch.object(os, "open", side_effect=AssertionError("File I/O forbidden"))
    with observe(listener), guarded, block_imports_and_open():
        watched = validate_model(documents, profile=configured, gates=gates)
    assert watched.data == reference.data
    snapshot = listener.snapshot()
    assert not snapshot["active"]
    assert snapshot["completed"]["profiles"] == snapshot["completed"]["dependencies"] == 1
    assert snapshot["completed"]["gates"] >= 1


def test_workers_join_one_parent_across_active_phases_and_failed_results():
    progress = Progress(lambda: 0)
    rendezvous = Barrier(3)

    def partition(i):
        rendezvous.wait()
        rendezvous.wait()
        if i:
            raise OSError('rejected observation')
        return 'first'

    with observe(progress), phase('model'):
        with ThreadPoolExecutor(max_workers=2) as pool:
            run = track_jobs(partition)
            good, bad = [pool.submit(run, n) for n in range(2)]
            try:
                rendezvous.wait()
                observed = progress.snapshot()
                rendezvous.wait()
            except BaseException:
                rendezvous.abort()
                raise
            assert observed['active_jobs'] == 2
            assert observed['active'] == [dict(phase='model', total=None, done=0)]
            assert good.result() == 'first'
            with pytest.raises(OSError):
                bad.result()
        assert progress.snapshot()['active_jobs'] == 0
        assert progress.snapshot()['last_progress_ns'] is None
    assert progress.snapshot()['completed'] == {'model': 1}
    assert track_jobs(partition) is partition


def test_failed_pass_then_serial_retry_credits_only_confirmed_total():
    now = 0
    progress = Progress(lambda: now)
    with observe(progress):
        with pytest.raises(OSError), phase('evidence', 2):
            now += 10
            progress.confirm('evidence', 1)
            assert progress.snapshot()['last_progress_ns'] == 10
            raise OSError('discarded')
        assert progress.snapshot()['last_progress_ns'] is None
        with phase('evidence', 2):
            now += 10
            progress.confirm('evidence', 1)
            now += 10
            progress.confirm('evidence', 1)
            view = progress.snapshot()
            assert view['last_progress_ns'] == 20
            assert view['active'] == [dict(phase='evidence', total=2, done=1, percent=50)]
    assert progress.snapshot()['completed'] == {'evidence': 2}


def test_no_denominator_or_empty_collection_never_invents_a_rate():
    progress = Progress(lambda: 0)
    with observe(progress), phase('model'), phase('contexts', 0):
        snapshot = progress.snapshot()
        assert snapshot['active'] == [dict(phase='model', total=None, done=0),
                                      dict(phase='contexts', total=0, done=0)]
        assert snapshot['completed'] == {}


def test_observer_is_invocation_local_on_interruption():
    outer = Progress(lambda: 0)
    inner = Progress(lambda: 100)
    with observe(outer), phase('model'):
        with pytest.raises(KeyboardInterrupt), observe(inner), phase('inventory'):
            raise KeyboardInterrupt
        with phase('recheck'):
            pass
    assert inner.snapshot()['completed'] == {}
    assert outer.snapshot()['completed'] == {'model': 1, 'recheck': 1}


def test_final_status_waits_for_machine_delivery_on_failure_and_interrupt(tmp_path):
    from specroad.cli import main
    from support.reference_project import records, write

    project = tmp_path / 'project'
    write(project, records(0))
    monitor = tmp_path / 'monitor'
    monitor.mkdir(mode=0o700)
    for failure, expected, code in ((OSError, 'failed', 5), (KeyboardInterrupt, 'interrupted', 130)):
        target = monitor / expected
        seen = []

        class BrokenFlush(StringIO):
            def flush(self):
                if seen:
                    return
                seen.append(json.loads(target.read_bytes()))
                raise failure()

        argv = ['validate', '--project', str(project), '--quiet', '--format', 'json',
                '--status-file', str(target)]
        output = BrokenFlush()
        if failure is KeyboardInterrupt:
            with pytest.raises(KeyboardInterrupt):
                main(argv, stdout=output, stderr=StringIO())
        else:
            assert main(argv, stdout=output, stderr=StringIO()) == code
        assert seen and all(s['state'] == 'running' for s in seen)
        final = json.loads(target.read_bytes())
        assert final['state'] == expected and final['exit_code'] == code
        assert final['run_id'] == seen[0]['run_id']


def test_status_never_adopts_another_inode_even_with_the_same_json(tmp_path):
    from specroad.cli import main
    from support.reference_project import records, write

    project = tmp_path / 'project'
    write(project, records(0))
    monitor = tmp_path / 'monitor'
    monitor.mkdir(mode=0o700)
    target = monitor / 'state'
    displaced = monitor / 'first'

    class SwitchOnDelivery(StringIO):
        def flush(self):
            if not displaced.exists():
                target.rename(displaced)
                target.write_bytes(displaced.read_bytes())
                target.chmod(0o600)
            super().flush()

    argv = ['validate', '--project', str(project), '--format', 'json', '--status-file', str(target)]
    assert main(argv, stdout=SwitchOnDelivery(), stderr=StringIO()) == 5
    assert target.read_bytes() == displaced.read_bytes()
    assert json.loads(target.read_bytes())['state'] == 'running'
    assert set(monitor.iterdir()) == {target, displaced}


def test_status_rejects_directory_alias_and_keeps_link_target(tmp_path):
    from specroad.cli.application import execute
    from support.reference_project import records, write

    project = tmp_path / 'project'
    write(project, records(0))
    outside = tmp_path / 'outside'
    outside.mkdir(mode=0o700)
    alias = tmp_path / 'alias'
    alias.symlink_to(outside, target_is_directory=True)
    pointer = outside / 'symbolic'
    pointer.symlink_to(project / 'specroad.json')
    before = pointer.read_bytes()
    for path in (pointer, alias / 'unused'):
        response = execute(['validate', '--status-file', str(path)], cwd=project)
        assert response.result.exit_code == 7
    assert pointer.is_symlink() and pointer.read_bytes() == before
    assert list(outside.iterdir()) == [pointer]


def test_idle_time_cannot_create_or_revise_a_rate_without_another_sample():
    now = 0
    progress = Progress(lambda: now)
    with observe(progress), phase('profiles', 8):
        for count in (1, 2, 3):
            now += 1
            progress.confirm('profiles', count)
        now += 24 * 3600 * 10**9
        view = progress.snapshot()
        assert 'estimated_remaining_ns' not in view['active'][0]
        assert view['last_progress_ns'] == 3
        progress.confirm('profiles', 4)
        sampled = progress.snapshot()
        assert sampled['active'][0]['estimated_remaining_ns'] == now
        now += 10**10
        assert progress.snapshot()['active'] == sampled['active']


def test_rejected_evidence_partition_and_cache_hits_count_the_same_two_records(tmp_path, monkeypatch):
    from specroad.qualification import _evidence_jobs as workers
    from support.reference_project import records, write
    from test_evidence_jobs import _sample
    from test_validation_cache import _validate, _phase

    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))
    project, cache = tmp_path / 'project', tmp_path / 'cache'
    monitor = tmp_path / 'monitor'
    monitor.mkdir(mode=0o700)
    write(project, [*records(0)[:2], *_sample()])
    expected, _ = _validate(project)
    assert expected[:2] == (0, True)
    attempts = []

    def reject(documents, state, order, ids):
        attempts.extend(ids)
        return False

    monkeypatch.setattr(workers, '_cpu_count', lambda: 2)
    monkeypatch.setattr(workers, '_check_partition', reject)
    for mode, hits in [('read-write', 0), ('read', 2)]:
        path = monitor / mode
        report, counters = _validate(project, '--jobs', '2', '--cache', mode, '--cache-dir',
                                     str(cache), '--status-file', str(path))
        assert report == expected
        end = _phase(counters, 'evidence')
        assert len(attempts) == len(set(attempts)) == 2
        assert end['hits'] == hits and end['recomputed'] == 2 - hits
        assert end['fallback'] == ('worker_fallback' if not hits else None)
        final = json.loads(path.read_bytes())
        assert final['completed']['evidence'] == end['done'] == 2
        assert final['state'] == 'succeeded' and not final['active_jobs']


def test_negative_and_forced_delivery_preserve_diagnostics_and_machine_bytes(tmp_path):
    from specroad.cli import main
    from specroad.cli.application import execute
    from specroad.cli.serialization import serialize_result
    from support.production_validation import inputs, write_project
    from support.languages import small_restore_registry
    from support.domain import domain_value

    project, monitor = tmp_path / 'project', tmp_path / 'monitor'
    monitor.mkdir(mode=0o700)
    write_project(project, inputs([domain_value('requirement', language='de')],
                                  supplied_registry=small_restore_registry()))
    original = None
    for extra, state, expected in [([], 'failed', 1), (['--force'], 'forced', 0)]:
        flags = ['validate', '--project', str(project), *extra, '--format']
        reference = execute([*flags, 'json', '--progress', 'off']).result
        assert reference.complete and reference.exit_code == expected
        assert reference.diagnostics
        if extra:
            assert reference.validation_status == 'invalid' and reference.force['used']
        if original is None:
            original = reference
        assert reference.diagnostics == original.diagnostics and reference.result == original.result
        for fmt in ('json', 'sarif'):
            output = StringIO()
            path = monitor / (state + '.' + fmt)
            code = main([*flags, fmt, '--status-file', str(path), '--progress', 'always'],
                        stdout=output, stderr=StringIO())
            assert code == expected and output.getvalue() == serialize_result(reference, fmt) + '\n'
            final = json.loads(path.read_bytes())
            assert (final['state'], final['exit_code']) == (state, expected)
