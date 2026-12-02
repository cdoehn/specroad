"""Standard reference cases and independently checked cold-process observations.

This is explicit test infrastructure. Reference runs remain deferred to the
final build; an observation or target comparison is never release acceptance.
"""
import json
import os
from pathlib import Path
import shutil
import statistics
import sys

from analyzer_benchmark.records import TRIALS, number, object_bytes, time_values
from .files import destination, digest, encoded, inventory, regular, require, write
from .fixtures import PRESETS, identity
from .measurement import prepare, check_preparation, method_inventory
from .observation import observe_command
from .platform import capture, platform_reasons

from .invocation import profile_binding, resource_arguments

MIB = 1024**2
# This driver loads only the bound portable distribution. Authority is confined
# to one freshly copied synthetic project, never a user's source project.
WRITE_DRIVER = '''import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from specroad.changes import PublicationAuthority
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.cli import main
root=Path(sys.argv[2]).resolve(strict=True)
assert root.name == 'project' and root.parent.name == 'scratch'
assert Path.cwd() == root.parent
builder=InvocationContextBuilder(publication_authority=PublicationAuthority(
    'owned-synthetic-benchmark','1',lambda request: True))
raise SystemExit(main(sys.argv[3:],context_builder=builder))
'''


def cases_for(preset):
    require(preset in PRESETS, 'unknown_benchmark_fixture')
    target = identity('REQ', 1)
    operators = [ ('validate', ['validate']), ('show', ['show',target]),
        ('query', ['query','--type','requirement','--limit',str(PRESETS[preset]['artifacts'])]),
        ('trace', ['trace',target,'--direction','both','--depth','3']),
        ('impact', ['impact',target]) ]
    if PRESETS[preset].get('plans'):
        operators += [('plan-'+name, ['plan',name,identity('IPLAN',1)])
                      for name in ('progress','coverage','impact')]
        operators += [('plan-parse', ['show',identity('IPLAN',1)])]
        operators += [('plan-write', ['plan','update',identity('IPLAN',1),
            '--input','{fields}','--actor-type','human','--actor-id','synthetic-benchmark'])]
    result = []
    for name, operator in operators:
        for force in (False, True):
            wall = 10 if preset == 'standard-large' and name == 'validate' else (
                2 if preset == 'standard-small' and name == 'validate' or
                preset == 'standard-large' and name in ('show','query','trace','impact') else None)
            # The normative numbers apply to the existing normal commands.
            # Additional plan/Force rows retain all metrics without inventing targets.
            limits = dict(wall_ns=int(wall*1e9) if wall is not None and not force else None,
                cpu_seconds=10 if preset == 'standard-large' and name == 'validate' and not force else None,
                rss_bytes=1024*MIB if preset == 'standard-large' and name == 'validate' and not force else None)
            result.append(dict(case_id=name+('-force' if force else '-normal'),
                operator=operator+(['--force','--force-reason','Synthetic benchmark comparison'] if force else [])+['--format','json'],
                writes=name == 'plan-write', limits=limits, resource_profile=profile_binding(operator, 'standard')))
    return result


def prepare_performance(root, output, preset):
    with destination(output) as stage:
        prepared = prepare(root,stage/'workspace',preset)
        plan = dict(format_version=1,kind='specroad-standard-performance-plan',preset=preset,
            preparation_sha256=digest(regular(stage/'workspace/preparation.json')),
            fixture_sha256=prepared['fixture_sha256'], cases=cases_for(preset),
            method=method_inventory(), trials=list(TRIALS), profile='standard',
            measurement_status='not_run', final_acceptance='pending', release_accepted=False)
        write(stage,'performance.json',encoded(plan))
    return plan


def check_plan(directory):
    directory = Path(directory)
    raw = regular(directory/'performance.json'); plan = object_bytes(raw)
    recipe,binding = check_preparation(directory/'workspace')
    require(plan['format_version'] == 1 and plan['kind'] == 'specroad-standard-performance-plan', 'unknown_performance_plan')
    require(plan['preset'] == recipe['fixture'] and plan['preparation_sha256'] == binding
        and plan['fixture_sha256'] == recipe['fixture_sha256'], 'performance_input_binding')
    require(plan['cases'] == cases_for(plan['preset']) and plan['method'] == method_inventory()
        and plan['trials'] == list(TRIALS) and plan['profile'] == 'standard', 'performance_method_binding')
    require(plan['measurement_status'] == 'not_run' and plan['final_acceptance'] == 'pending'
        and plan['release_accepted'] is False, 'unexecuted_plan_required')
    return plan,recipe,digest(raw)


def command_for(python, workspace, distribution, case, directory):
    """Prepare private write inputs before the timed child, never warm the Core."""
    workspace, directory = Path(workspace), Path(directory)
    target = workspace/'distribution'/('module' if distribution == 'module' else 'specroad.pyz')
    project = workspace/'fixture/project'
    operator = case['operator']
    prefix = [str(python),'-I','-B',str(target)]
    cwd = directory
    if case['writes']:
        cwd = directory/'scratch'; cwd.mkdir()
        shutil.copytree(project,cwd/'project')
        require(inventory(cwd/'project') == inventory(project), 'write_copy_changed')
        project = cwd/'project'
        write(cwd,'fields.json',encoded(dict(title='Measured synthetic plan write')))
        operator = [str(cwd/'fields.json') if v == '{fields}' else v for v in operator]
        prefix = [str(python),'-I','-B','-c',WRITE_DRIVER,str(target),str(project)]
    return [*prefix,*operator,'--project',str(project),*resource_arguments(operator,'standard')],cwd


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


def run_performance(directory, output, *, expected_plan_sha256, python, distribution):
    directory = Path(directory).resolve(); python = Path(python).resolve(strict=True)
    plan,recipe,binding = check_plan(directory)
    require(binding == expected_plan_sha256, 'performance_plan_binding')
    require(distribution in recipe['distributions'], 'unprepared_distribution')
    runtime = digest(regular(python)); workspace = directory/'workspace'
    reports = []
    environment = dict(os.environ,LC_ALL='C',TZ='UTC',PYTHONDONTWRITEBYTECODE='1')
    with destination(output) as stage:
        platform = capture(workspace/'fixture/project',python,recipe['build'],recipe['fixture_sha256'])
        write(stage,'benchmark-platform.json',encoded(platform))
        invalid = platform_reasons(platform)
        for case in plan['cases']:
            rows = []
            for trial in TRIALS:
                current = stage/case['case_id']/trial; current.mkdir(parents=True)
                command,cwd = command_for(python,workspace,distribution,case,current)
                observation = observe_command(command,current,environment,cwd=cwd)
                samples = json.loads(regular(current/'environment-samples.json'))
                if any(s['governors'] != platform['governors'] for s in samples):
                    observation['invalid_window_reasons'].append('platform_governor_changed')
                if not case['resource_profile']['verified']:
                    observation['invalid_window_reasons'].append('runtime_profile_unverified')
                raw = regular(current/'stdout'); complete = False
                try:
                    check_output(case,raw,cwd/'project' if case['writes'] else workspace/'fixture/project')
                    complete = True
                    require(check_plan(directory)[2] == binding and digest(regular(python)) == runtime, 'performance_inputs_changed')
                except (ValueError,KeyError,TypeError,OSError) as error:
                    observation['invalid_window_reasons'].append(str(error))
                row = dict(trial=trial,complete=complete,output_bytes=len(raw),output_sha256=digest(raw),**observation)
                write(current,'observation.json',encoded(row)); rows.append(row)
                # Preserve failures and raw files without retry or truncation.
                if row['exit_code'] or row['invalid_window_reasons'] or not complete: break
            result = assess(rows,case['limits']) if len(rows) == 6 else dict(target_status='incomplete',final_acceptance='pending',release_accepted=False)
            reports.append(dict(case_id=case['case_id'],resource_profile=case['resource_profile'],rows=rows,assessment=result))
        summary = dict(format_version=1,kind='specroad-standard-performance-observations',plan_sha256=binding,
            runtime_sha256=runtime,distribution=distribution,profile='standard',platform_sha256=digest(encoded(platform)),
            fixture_sha256=recipe['fixture_sha256'],method_sha256=digest(encoded(plan['method'])),
            environment=dict(LC_ALL='C',TZ='UTC'),invalid_platform_reasons=invalid,reports=reports,
            files=inventory(stage),final_acceptance='pending',release_accepted=False)
        write(stage,'performance-results.json',encoded(summary))
    return summary


def verify_performance(directory, results, *, expected_results_sha256):
    """Re-read originals and recompute targets; recorded pass labels are not proof."""
    plan,recipe,binding = check_plan(directory); results = Path(results)
    raw = regular(results/'performance-results.json')
    require(digest(raw) == expected_results_sha256, 'performance_results_binding')
    summary = object_bytes(raw)
    require(summary['format_version'] == 1 and summary['kind'] == 'specroad-standard-performance-observations'
        and summary['plan_sha256'] == binding and summary['fixture_sha256'] == recipe['fixture_sha256']
        and summary['method_sha256'] == digest(encoded(plan['method']))
        and summary['distribution'] in recipe['distributions'] and summary['profile'] == 'standard', 'observation_binding')
    require(summary['environment'] == dict(LC_ALL='C',TZ='UTC') and summary['final_acceptance'] == 'pending'
        and summary['release_accepted'] is False, 'invalid_acceptance_claim')
    actual = inventory(results); actual.pop('performance-results.json')
    require(actual == summary['files'], 'changed_raw_observations')
    raw_platform = regular(results/'benchmark-platform.json'); platform = object_bytes(raw_platform)
    require(digest(raw_platform) == summary['platform_sha256'] and platform['specroad_build'] == recipe['build']
        and platform['fixture_sha256'] == recipe['fixture_sha256']
        and platform['runtime']['executable_sha256'] == summary['runtime_sha256'], 'platform_binding')
    require(platform_reasons(platform) == summary['invalid_platform_reasons'], 'platform_assessment_changed')
    require([r['case_id'] for r in summary['reports']] == [c['case_id'] for c in plan['cases']], 'complete_case_inventory_required')
    failures = list(summary['invalid_platform_reasons'])
    for case,report in zip(plan['cases'],summary['reports']):
        require(report['resource_profile'] == case['resource_profile'], 'runtime_profile_binding')
        rows = report['rows']
        require(rows and [r['trial'] for r in rows] == list(TRIALS[:len(rows)]) and len(rows) <= 6, 'invalid_trial_sequence')
        for row in rows:
            prefix = case['case_id']+'/'+row['trial']+'/'
            require(object_bytes(regular(results/(prefix+'observation.json'))) == row, 'trial_binding')
            row_files = {p[len(prefix):]:v for p,v in actual.items() if p.startswith(prefix) and p != prefix+'observation.json'}
            require(row['files'] == row_files, 'trial_file_binding')
            metrics = time_values(regular(results/(prefix+'time.txt')))
            require(metrics['exit_status'] == row['exit_code'] and metrics['user_seconds']+metrics['system_seconds'] == row['cpu_seconds']
                and metrics['maxrss_bytes'] == row['maxrss_bytes'], 'raw_metric_mismatch')
            out = regular(results/(prefix+'stdout'))
            require(len(out) == row['output_bytes'] and digest(out) == row['output_sha256'], 'output_binding')
            if row['complete']: check_output(case,out,results/(prefix+'scratch/project') if case['writes'] else Path(directory)/'workspace/fixture/project')
            from .platform import window_reasons
            samples = json.loads(regular(results/(prefix+'environment-samples.json')))
            require(len(samples) >= 2, 'missing_environment_samples')
            for sample in samples:
                sample['processes'] = {int(k):v for k,v in sample['processes'].items()}
            reasons = set()
            if not case['resource_profile']['verified']: reasons.add('runtime_profile_unverified')
            if any(s['governors'] != platform['governors'] for s in samples):
                reasons.add('platform_governor_changed')
            for left,right in zip(samples,samples[1:]):
                require(number(left['monotonic_ns']) <= number(right['monotonic_ns']), 'unordered_environment_samples')
                reasons.update(window_reasons(left,right,row['observer_pid'],row['measured_pid']))
            require(reasons <= set(row['invalid_window_reasons']), 'hidden_environment_failure')
            if row['exit_code'] != 0 or not row['complete'] or row['invalid_window_reasons']: failures.append(case['case_id']+':invalid_observation')
        assessed = assess(rows,case['limits']) if len(rows) == 6 else dict(target_status='incomplete',final_acceptance='pending',release_accepted=False)
        require(assessed == report['assessment'], 'target_assessment_changed')
        if assessed['target_status'] in ('failed','incomplete'): failures.append(case['case_id']+':'+assessed['target_status'])
    return dict(format_version=1,kind='specroad-standard-performance-check',results_sha256=digest(raw),
        failures=sorted(set(failures)),measurement_status='invalid' if failures else 'verified_observations',
        final_acceptance='pending',release_accepted=False)
