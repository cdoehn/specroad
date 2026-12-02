"""Read original profiling snapshots and compare only equal measured selections."""
import json
from pathlib import Path
import tempfile
import re

from dev.profiling.artifacts import export
from dev.profiling.common import digest as profile_digest
from dev.profiling.store import reader
from .files import digest, encoded, require

PHASES = ('setup', 'call', 'teardown')


def host_bound(value):
    return (type(value) is dict and set(value) == {'host_sha256','kernel','machine','python_build','python_sha256','tracer_sha256'}
        and all(type(value[k]) is str and re.fullmatch('[0-9a-f]{64}', value[k]) for k in ('host_sha256','python_sha256','tracer_sha256'))
        and all(type(value[k]) is str and value[k] for k in ('kernel','machine'))
        and type(value['python_build']) is list and len(value['python_build']) == 2
        and all(type(v) is str and v for v in value['python_build']))


def snapshot(database, identifier):
    with reader(database) as db:
        run = db.execute('SELECT * FROM runs WHERE id=?', (identifier,)).fetchone()
        require(run is not None, 'missing_profile_run')
        require(run['status'] == 'passed' and run['exit_code'] == 0 and run['finished'], 'incomplete_profile_run')
        tests = [dict(row) for row in db.execute('SELECT * FROM tests WHERE run_id=? ORDER BY ordinal', (identifier,))]
        require(tests and all(t['status'] == t['outcome'] == 'passed' for t in tests), 'incomplete_profile_tests')
        pairs = {t['nodeid']:t['test_id'] for t in tests}
        require(len(set(pairs.values())) == len(tests) and profile_digest(pairs) == run['selection_sha256'],
                'profile_selection_changed')
        timings = {}
        for test in tests:
            phases = [dict(row) for row in db.execute('SELECT * FROM phases WHERE run_id=? AND nodeid=?', (identifier,test['nodeid']))]
            require(len(phases) == 3 and {p['phase'] for p in phases} == set(PHASES)
                and all(p['outcome'] == 'passed' and type(p['elapsed_ns']) is int and p['elapsed_ns'] >= 0 for p in phases),
                'incomplete_profile_phases')
            timings[test['test_id']] = dict(nodeid=test['nodeid'], phase_ns={p['phase']:p['elapsed_ns'] for p in phases})
        artifacts = [dict(row) for row in db.execute('SELECT * FROM artifacts WHERE run_id=? ORDER BY path', (identifier,))]
        require(artifacts and {'cprofile','strace','resources','metadata'} <= {a['kind'] for a in artifacts},
                'missing_profile_originals')
        require(all(any(a['kind'] == 'cprofile' and a['nodeid'] == t['nodeid'] for a in artifacts) for t in tests),
                'missing_test_profile')
        # Lossless native export checks every chunk, length and final SHA in the
        # same read-only SQLite transaction. Originals are never rewritten.
        with tempfile.TemporaryDirectory(prefix='specroad-profile-verify-') as name:
            for i, artifact in enumerate(artifacts):
                path = Path(name) / str(i)
                export(db, artifact['id'], path)
                path.unlink()
        originals = {a['path']:dict(kind=a['kind'],sha256=a['sha256'],size=a['byte_count']) for a in artifacts}
        settings = json.loads(run['settings_json'])
        require(type(run['source_sha256']) is str and re.fullmatch('[0-9a-f]{64}',run['source_sha256'])
                and type(run['workers']) is int and run['workers'] > 0, 'unbound_profile')
        comparable = {k:settings.get(k) for k in ('platform','python','traced','profiler','line_events','worker_limit')}
        require(all(value is not None for value in comparable.values()), 'missing_profile_environment')
        return dict(source_sha256=run['source_sha256'], selection_sha256=run['selection_sha256'],
            workers=run['workers'], environment=comparable, tests=timings, originals=originals,
            original_inventory_sha256=digest(encoded(originals)), instrumented=True,
            measurement_environment=settings.get('measurement_environment'))


def comparison_plan(before):
    return dict(format_version=1, kind='specroad-test-profile-comparison-plan',
        before=before, selection=[r['nodeid'] for _,r in sorted(before['tests'].items())],
        command=['python', '-I', '-B', 'tools/profile_tests.py', 'run',
                 '--selection', '<selection.json>', '--worker-limit', str(before['environment']['worker_limit']),
                 '--database', '<new-private-profile-database>'],
        measurement_status='pending_authorized_run', speedup_percent=None, release_accepted=False,
        requirements=['same_host', 'same_runtime', 'same_workers', 'same_instrumentation',
                      'same_test_identities', 'complete_setup_call_teardown', 'preserve_originals'])


def compare(before, after):
    reasons = []
    if not all(host_bound(v.get('measurement_environment')) for v in (before,after)):
        reasons.append('missing_original_host_runtime_binding')
    elif before['measurement_environment'] != after['measurement_environment']:
        reasons.append('different_host_runtime')
    for field in ('selection_sha256','workers','environment'):
        if before[field] != after[field]:
            reasons.append('different_' + field)
    if {t:r['nodeid'] for t,r in before['tests'].items()} != {t:r['nodeid'] for t,r in after['tests'].items()}:
        reasons.append('different_test_identities')
    rows = []
    if not reasons:
        for identity in sorted(before['tests']):
            old, new = before['tests'][identity]['phase_ns'], after['tests'][identity]['phase_ns']
            rows.append(dict(test_id=identity, before_ns=old, after_ns=new,
                delta_ns={p:new[p]-old[p] for p in PHASES},
                speedup_percent=None if sum(old.values()) == 0 else
                    100 * (sum(old.values())-sum(new.values()))/sum(old.values())))
    return dict(format_version=1, kind='specroad-instrumented-profile-comparison',
        comparable=not reasons, reasons=reasons, before=before, after=after, tests=rows,
        uninstrumented_benchmark=False, release_accepted=False)
