"""Machine records and the write budget, independent of presentation."""
from specroad.validation._progress import Progress
from specroad.validation._progress_delivery import Delivery


class Clock:
    now = 0

    def __call__(self):
        return self.now


def _observe(monkeypatch, events, *, state='succeeded', code=0):
    """Advance the real heartbeat through a finite schedule without sleeping."""
    clock = Clock()
    records = []
    # The wall clock goes backwards while the monotonic clock advances.
    delivery = Delivery(records.append, clock=clock, wall=lambda: 10**18 - clock.now)
    schedule = events(delivery.progress, clock)

    def advance(_interval):
        try:
            next(schedule)
        except StopIteration:
            return True
        return False

    monkeypatch.setattr(delivery.stop, 'wait', advance)
    delivery.start()
    delivery.finish(state, code)
    return records


def test_delivery_writes_only_start_one_sample_per_second_and_the_final_state(monkeypatch):
    def events(progress, clock):
        progress.boundary(dict(phase='documents', event='start', total=10))
        for count in range(1, 11):
            clock.now += 250_000_000
            progress.confirm('documents', count)
            yield
        progress.boundary(dict(phase='documents', event='end', done=10))

    records = _observe(monkeypatch, events)
    assert [r['elapsed_ns'] for r in records] == [0, 10**9, 2 * 10**9, 2_500_000_000]
    assert len({r['run_id'] for r in records}) == 1
    assert records[1]['active'][0]['done'] == 4
    assert records[1]['active'][0]['estimated_remaining_ns'] == 1_500_000_000
    assert records[-1]['completed'] == {'documents': 10}
    assert all(r['state'] == 'running' and r['exit_code'] is None for r in records[:-1])
    assert records[-1]['state'] == 'succeeded' and records[-1]['exit_code'] == 0


def test_idle_heartbeat_never_advances_work_or_uses_wall_time_for_estimates(monkeypatch):
    def events(progress, clock):
        progress.boundary(dict(phase='evidence', event='start', total=4))
        progress.confirm('evidence', 1)
        for now in (999_999_999, 10**9, 1_999_999_999, 10**12, 10**12 + 1):
            clock.now = now
            yield
        progress.boundary(dict(phase='evidence', event='end', done=0, fallback='discarded'))

    states = _observe(monkeypatch, events, state='interrupted', code=130)
    assert [s['elapsed_ns'] for s in states] == [0, 10**9, 10**12, 10**12 + 1]
    assert states[0]['last_progress_ns'] is None
    for s in states[1:-1]:
        assert s['heartbeat_unix_ns'] == 10**18 - s['elapsed_ns']
        assert s['last_progress_ns'] == 0
        assert s['active'] == [dict(phase='evidence', done=1, total=4, percent=25)]
    assert states[-1]['state'] == 'interrupted' and states[-1]['exit_code'] == 130
    assert states[-1]['last_progress_ns'] is None and not states[-1]['completed']


def test_third_advance_and_elapsed_second_are_both_required_for_a_phase_estimate():
    clock = Clock()
    progress = Progress(clock)
    progress.boundary(dict(phase='profiles', event='start', total=6))
    for count in (1, 2):
        progress.confirm('profiles', count)
    clock.now = 10**9
    progress.confirm('profiles', 2)
    assert 'estimated_remaining_ns' not in progress.snapshot()['active'][0]
    progress.confirm('profiles', 3)
    assert progress.snapshot()['active'][0]['estimated_remaining_ns'] == 10**9
    progress.confirm('profiles', 6)
    assert 'estimated_remaining_ns' not in progress.snapshot()['active'][0]
    progress.boundary(dict(phase='profiles', event='end', done=6))
    progress.boundary(dict(phase='gates', event='start', total=6))
    clock.now += 1
    for count in (1, 2, 3):
        progress.confirm('gates', count)
    assert 'estimated_remaining_ns' not in progress.snapshot()['active'][0]


def test_publication_budget_is_per_invocation_even_with_overlapping_phases(monkeypatch):
    phases = ('artifacts', 'contexts', 'evidence')

    def events(progress, clock):
        for phase in phases:
            progress.boundary(dict(phase=phase, event='start', total=4))
        for n in range(1, 5):
            clock.now += 500_000_000
            for phase in phases:
                progress.confirm(phase, n)
                yield
        for phase in phases:
            progress.boundary(dict(phase=phase, event='end', done=4))

    published = _observe(monkeypatch, events)
    assert [r['elapsed_ns'] for r in published] == [0, 10**9, 2 * 10**9, 2 * 10**9]
    assert published[-2]['state'] == 'running' and published[-1]['state'] == 'succeeded'
    assert published[-1]['completed'] == dict.fromkeys(phases, 4)
    assert published[-1]['active'] == []


def test_six_job_cli_preserves_the_report_across_all_three_publication_modes(tmp_path, monkeypatch):
    from io import StringIO
    import json

    from specroad.cli import main
    from specroad.validation import _progress_delivery
    from support.read_only import inventory
    from support.reference_project import records, write

    project, external = tmp_path / 'project', tmp_path / 'outside'
    write(project, records(0))
    before = inventory(project)
    external.mkdir(mode=0o700)
    path = external / 'status.json'
    flags = ['validate', '--project', str(project), '--jobs', '6', '--cache', 'off',
             '--strict', '--format', 'json']
    publications = []

    def controlled_delivery(publish, **options):
        clock = Clock()
        ticks = iter((1, 999_999_999, 10**9, 10**9 + 1, 2 * 10**9))

        def advance(_interval):
            step = next(ticks, None)
            if step is None:
                return True
            clock.now = step
            return False

        def observe(record):
            publish(record)
            if path.exists():
                assert json.loads(path.read_bytes()) == record
            publications.append((record['elapsed_ns'], record['state']))

        delivery = Delivery(observe, clock=clock, **options)
        monkeypatch.setattr(delivery.stop, 'wait', advance)
        return delivery

    monkeypatch.setattr(_progress_delivery, 'Delivery', controlled_delivery)
    expected = [(0, 'running'), (10**9, 'running'), (2 * 10**9, 'running'), (2 * 10**9, 'succeeded')]
    reports = []
    for mode, extra in [('off', []), ('always', []), ('off', ['--status-file', str(path)])]:
        publications.clear()
        out = StringIO()
        code = main([*flags, '--progress', mode, *extra], stdout=out, stderr=StringIO())
        assert code == 0
        assert publications == (expected if extra or mode == 'always' else [])
        assert path.exists() == bool(extra)
        reports.append(out.getvalue())
    assert reports[0] == reports[1] == reports[2]
    assert json.loads(reports[0])['summary']['complete']
    assert inventory(project) == before
