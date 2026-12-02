"""Bound preparation of §14.6 cold starts, preflight and complete validation.

Execution is explicit and deferred to the final build. Ordinary tests use tiny
native inputs; reference preparation retains the exact 1000/5000/10 MiB case.
"""
import json
import os
from pathlib import Path

from analyzer_benchmark.records import TRIALS, number, object_bytes
from .files import destination, digest, encoded, inventory, regular, require, write
from .measurement import prepare, check_preparation, method_inventory
from .observation import observe_command
from .performance_results import assess, complete_result
from .platform import capture, platform_reasons

MIB = 1024**2
HISTORY_COUNTS = (0, 100000)
BOOTSTRAP = {'version':['version','--format','json'], 'help':['--help'],
             'capabilities':['capabilities','--format','json']}


def cases():
    return [dict(case_id=name, kind='bootstrap', history=None,
                 limits=dict(wall_ns=300_000_000,cpu_seconds=.2,rss_bytes=64*MIB))
            for name in BOOTSTRAP] + [dict(case_id='preflight-'+str(n), kind='preflight', history=n,
                 limits=dict(wall_ns=150_000_000,cpu_seconds=.1,rss_bytes=16*MIB))
            for n in HISTORY_COUNTS] + [dict(case_id='validate',kind='validation',history=None,
                 limits=dict(wall_ns=3_000_000_000,cpu_seconds=2,rss_bytes=256*MIB))]


def prepare_low_resource(root, output):
    with destination(output) as stage:
        prepared = prepare(root, stage/'workspace', 'standard-small')
        configuration = regular(stage/'workspace/fixture/project/specroad.json')
        require(len(configuration) <= 65536, 'bounded_reference_metadata_required')
        # Keep history outside the full validation fixture. Only startup may ignore it.
        for count in HISTORY_COUNTS:
            project = stage/'history'/str(count)
            write(project,'specroad.json',configuration)
            receipts = project/'.specroad/transactions/receipts'; receipts.mkdir(parents=True)
            for index in range(count):
                (receipts/(str(index)+'.json')).write_bytes(b'{"completed":true}\n')
        plan = dict(format_version=1,kind='specroad-low-resource-plan',cases=cases(),
            preparation_sha256=digest(regular(stage/'workspace/preparation.json')),
            fixture_sha256=prepared['fixture_sha256'],history_counts=list(HISTORY_COUNTS),
            history_inventory=inventory(stage/'history'), method=method_inventory(),
            profile='constrained', trials=list(TRIALS),measurement_status='not_run',
            final_acceptance='pending',release_accepted=False)
        write(stage,'low-resource.json',encoded(plan))
    return plan


def check_plan(directory):
    directory = Path(directory)
    raw = regular(directory/'low-resource.json'); plan=object_bytes(raw)
    recipe,binding=check_preparation(directory/'workspace')
    require(plan['format_version']==1 and plan['kind']=='specroad-low-resource-plan', 'unknown_low_resource_plan')
    require(plan['preparation_sha256']==binding and plan['fixture_sha256']==recipe['fixture_sha256']
        and recipe['fixture']=='standard-small', 'low_resource_input_binding')
    require(plan['cases']==cases() and plan['history_counts']==list(HISTORY_COUNTS)
        and plan['history_inventory']==inventory(directory/'history')
        and plan['method']==method_inventory() and plan['trials']==list(TRIALS)
        and plan['profile']=='constrained', 'low_resource_method_binding')
    require(plan['measurement_status']=='not_run' and plan['final_acceptance']=='pending'
        and plan['release_accepted'] is False, 'unexecuted_low_resource_plan_required')
    return plan,recipe,digest(raw)


def command_for(python, directory, distribution, case):
    directory=Path(directory)
    target=directory/'workspace/distribution'/('module' if distribution=='module' else 'specroad.pyz')
    prefix=[str(python),'-I','-B']
    if case['kind']=='preflight':
        return prefix+[str(Path(__file__).with_name('preflight_probe.py')),str(target),str(directory/'history'/str(case['history']))]
    operator=BOOTSTRAP[case['case_id']] if case['kind']=='bootstrap' else [
        'validate','--project',str(directory/'workspace/fixture/project'),
        '--resource-profile','constrained','--metrics','--format','json']
    return prefix+[str(target),*operator]


def output_metrics(case, raw, observation):
    result=dict(cpu_seconds=observation['cpu_seconds'],wall_ns=observation['wall_ns'],maxrss_bytes=observation['maxrss_bytes'])
    if case['kind']=='preflight':
        value=object_bytes(raw)
        require(value['format_version']==1 and value['kind']=='specroad-preflight-observation'
            and value['complete'] is True and value['handler_executed'] is False
            and value['release_accepted'] is False, 'invalid_preflight_observation')
        p=value['preflight']
        require(p['preflight_passed'] is True and p['model_loaded'] is False
            and p['normal_operation_started'] is False and p['write_authorized'] is False, 'impure_preflight')
        require(value['accesses'] and not any('receipts' in path.split('/') for _,path in value['accesses']), 'history_accessed')
        for name in ('cpu_ns','wall_ns','bootstrap_rss_bytes','maxrss_bytes','additional_rss_bytes'): number(value[name])
        require(value['additional_rss_bytes']==max(0,value['maxrss_bytes']-value['bootstrap_rss_bytes']), 'preflight_rss_baseline')
        result=dict(cpu_seconds=value['cpu_ns']/1e9,wall_ns=value['wall_ns'],maxrss_bytes=value['additional_rss_bytes'])
    elif case['kind']=='validation':
        value=complete_result(raw)
        runtime=value['summary']['runtime']
        require(value['command']=='validate' and runtime['profile']=='constrained'
            and runtime['effective_budgets']['memory']['value']==256*MIB, 'constrained_validation_required')
    # Help is intentionally judged by process success, never human output text.
    elif case['case_id']!='help':
        value=complete_result(raw)
        require(value['command']==case['case_id'], 'wrong_bootstrap_command')
    return result


def run_low_resource(directory, output, *, expected_plan_sha256, python, distribution):
    directory=Path(directory).resolve(); python=Path(python).resolve(strict=True)
    plan,recipe,binding=check_plan(directory)
    require(binding==expected_plan_sha256 and distribution in recipe['distributions'], 'low_resource_run_binding')
    runtime=digest(regular(python)); reports=[]
    environment=dict(os.environ,LC_ALL='C',TZ='UTC',PYTHONDONTWRITEBYTECODE='1')
    with destination(output) as stage:
        platform=capture(directory/'workspace/fixture/project',python,recipe['build'],recipe['fixture_sha256'])
        write(stage,'benchmark-platform.json',encoded(platform))
        for case in plan['cases']:
            rows=[]
            for trial in TRIALS:
                current=stage/case['case_id']/trial;current.mkdir(parents=True)
                observation=observe_command(command_for(python,directory,distribution,case),current,environment)
                raw=regular(current/'stdout'); complete=False
                measured=dict(cpu_seconds=observation['cpu_seconds'],wall_ns=observation['wall_ns'],maxrss_bytes=observation['maxrss_bytes'])
                try:
                    measured=output_metrics(case,raw,observation);complete=observation['exit_code']==0
                    require(digest(regular(python))==runtime, 'runtime_changed')
                except (ValueError,TypeError,KeyError,OSError) as error:
                    observation['invalid_window_reasons'].append(str(error))
                row=dict(trial=trial,complete=complete,output_bytes=len(raw),output_sha256=digest(raw),
                    process_observation=observation,**observation)
                row.update(measured)
                write(current,'observation.json',encoded(row));rows.append(row)
                if row['exit_code'] or row['invalid_window_reasons'] or not complete:break
            assessment=assess(rows,case['limits']) if len(rows)==6 else dict(target_status='incomplete',final_acceptance='pending',release_accepted=False)
            reports.append(dict(case_id=case['case_id'],rows=rows,assessment=assessment))
        try:
            unchanged=check_plan(directory)[2]==binding and digest(regular(python))==runtime
        except (ValueError,TypeError,KeyError,OSError):
            unchanged=False  # Keep the actual failed window and every original.
        summary=dict(format_version=1,kind='specroad-low-resource-observations',plan_sha256=binding,
            runtime_sha256=runtime,distribution=distribution,profile='constrained',
            platform_sha256=digest(encoded(platform)),invalid_platform_reasons=platform_reasons(platform),
            inputs_unchanged=unchanged,reports=reports,files=inventory(stage),
            final_acceptance='pending',release_accepted=False)
        write(stage,'low-resource-results.json',encoded(summary))
    return summary
