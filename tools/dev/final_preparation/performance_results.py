"""Pure result and numeric-boundary evaluation, separate from execution."""
from pathlib import Path
import statistics
from analyzer_benchmark.records import TRIALS, number, object_bytes
from .files import regular, require
from .fixtures import identity

def complete_result(raw):
    value = object_bytes(raw)
    from specroad.cli.result_schemas import validate_result_document
    validate_result_document('json-envelope-v2', value)
    require(value['summary']['complete'] is True and value['status'] in ('success','forced')
        and value['result_ref'] is None, 'incomplete_benchmark_result')
    return value


def check_output(case, raw, project):
    value = complete_result(raw)
    name = case['case_id'].rsplit('-',1)[0]
    command = 'artifact.show' if name in ('show','plan-parse') else 'plan.update' if name == 'plan-write' else name.replace('-','.')
    require(value['command'] == command and value['summary']['force']['requested'] == case['case_id'].endswith('-force'), 'wrong_benchmark_command')
    if case['writes']:
        from specroad.model.paths import artifact_path
        from specroad.storage.plan_markdown import parse_plan
        path = artifact_path('implementation_plan',identity('IPLAN',1),'SR')
        parsed = parse_plan(regular(Path(project)/path),path=path,id_prefix='SR')
        plan = parsed.projections[0].data
        require(plan['title'] == 'Measured synthetic plan write' and plan['revision'] == 2
            and value['result']['outcome']['audit']['write_state'] == 'committed', 'benchmark_write_not_committed')
    return value


def assess(rows, limits):
    require(type(rows) is list and [r['trial'] for r in rows] == list(TRIALS), 'six_ordered_trials_required')
    require(set(limits) == {'wall_ns','cpu_seconds','rss_bytes'}, 'unknown_numeric_target')
    for value in limits.values():
        if value is not None: require(number(value) > 0, 'positive_numeric_target_required')
    failures = []
    for row in rows:
        for key in ('cpu_seconds','wall_ns','maxrss_bytes'): number(row[key])
        require(type(row['exit_code']) is int and type(row['complete']) is bool
            and type(row['invalid_window_reasons']) is list and all(type(r) is str for r in row['invalid_window_reasons'])
            and type(row['output_bytes']) is int and row['output_bytes'] >= 0, 'invalid_observation_fields')
        if row['exit_code'] != 0 or row['invalid_window_reasons'] or not row['complete']:
            failures.append('invalid_or_incomplete_observation')
    measured = rows[1:]
    metrics = dict(median_wall_ns=statistics.median(r['wall_ns'] for r in measured),
        median_cpu_seconds=statistics.median(r['cpu_seconds'] for r in measured),
        maximum_rss_bytes=max(r['maxrss_bytes'] for r in rows),
        output_bytes=[r['output_bytes'] for r in rows])
    for source,median,limit in (('wall_ns','median_wall_ns','wall_ns'),('cpu_seconds','median_cpu_seconds','cpu_seconds')):
        bound = limits[limit]
        if bound is not None:
            if metrics[median] > bound: failures.append('median_'+source)
            if any(r[source] > 2*bound for r in rows): failures.append('individual_'+source)
    if limits['rss_bytes'] is not None and metrics['maximum_rss_bytes'] > limits['rss_bytes']:
        failures.append('peak_rss')
    return dict(**metrics, failures=sorted(set(failures)),
        target_status='failed' if failures else 'within_targets' if any(v is not None for v in limits.values()) else 'observed_without_numeric_target',
        final_acceptance='pending',release_accepted=False)
