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
from .fixtures import PRESETS, generate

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
                 limits=dict(wall_ns=3_000_000_000,cpu_seconds=2,rss_bytes=256*MIB)),
                 dict(case_id='functions',kind='functions',history=None,limits=dict(wall_ns=None,cpu_seconds=None,rss_bytes=256*MIB))]


def prepare_low_resource(root, output):
    with destination(output) as stage:
        prepared = prepare(root, stage/'workspace', 'standard-small')
        functional=generate(stage/'functions',**PRESETS['standard-small'],plans=2,depth=2,overlap=2)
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
            fixture_sha256=prepared['fixture_sha256'],function_fixture_sha256=functional['fixture_sha256'],
            function_inputs=inventory(stage/'functions'),history_counts=list(HISTORY_COUNTS),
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
    require(plan['function_inputs']==inventory(directory/'functions') and plan['function_fixture_sha256']==
        object_bytes(regular(directory/'functions/fixture.json'))['fixture_sha256'], 'functional_fixture_binding')
    require(plan['measurement_status']=='not_run' and plan['final_acceptance']=='pending'
        and plan['release_accepted'] is False, 'unexecuted_low_resource_plan_required')
    return plan,recipe,digest(raw)


def command_for(python, directory, distribution, case, observation_directory=None):
    directory=Path(directory)
    target=directory/'workspace/distribution'/('module' if distribution=='module' else 'specroad.pyz')
    prefix=[str(python),'-I','-B']
    if case['kind']=='functions':
        import shutil
        require(observation_directory is not None, 'private_function_directory_required')
        scratch=Path(observation_directory)/'scratch';scratch.mkdir()
        shutil.copytree(directory/'functions/project',scratch/'project')
        require(inventory(scratch/'project')==inventory(directory/'functions/project'), 'functional_copy_changed')
        return prefix+[str(Path(__file__).with_name('limit_exec.py')),str(Path(observation_directory)/'process-limits.json'),
            *prefix,str(Path(__file__).with_name('low_functions.py')),str(target),str(scratch/'project')]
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
        directories={'.','.specroad','.specroad/locks','.specroad/transactions','.specroad/recovery','.specroad/write-state'}
        files=directories|{'specroad.json','.specroad/locks/project.json','.specroad/write-state/pending.json'}
        require(value['accesses'] and all(event in ('open','os.listdir','os.scandir') and path in
            (files if event=='open' else directories-{'.'}) for event,path in value['accesses']), 'history_or_model_accessed')
        for name in ('cpu_ns','wall_ns','bootstrap_rss_bytes','maxrss_bytes','additional_rss_bytes'): number(value[name])
        require(value['additional_rss_bytes']==max(0,value['maxrss_bytes']-value['bootstrap_rss_bytes']), 'preflight_rss_baseline')
        result=dict(cpu_seconds=value['cpu_ns']/1e9,wall_ns=value['wall_ns'],maxrss_bytes=value['additional_rss_bytes'])
    elif case['kind']=='functions':
        value=object_bytes(raw)
        from specroad.model.plan_command_ids import COMMANDS
        require(value['format_version']==1 and value['kind']=='specroad-low-resource-functions' and value['complete'] is True
            and value['plan_write_commands']==sorted(COMMANDS) and value['final_acceptance']=='pending'
            and value['release_accepted'] is False, 'incomplete_low_resource_functions')
        require(type(value['requirement_count']) is int and value['requirement_count']>0, 'full_requirement_inventory_required')
        limits=value['process_limits']
        require(len(limits['cpu_affinity'])==1 and all(type(n) is int and n>=0 for n in limits['cpu_affinity'])
            and limits['address_space_limit_bytes']==[512*MIB]*2, 'missing_native_process_limits')
        require(number(observation['maxrss_bytes'])<=256*MIB, 'low_resource_memory_target_exceeded')
        from specroad.cli.result_schemas import validate_result_document
        require(set(COMMANDS)=={r['result']['command'] for r in value['results'] if r['result']['command'] in COMMANDS}, 'missing_plan_write_function')
        required={('environment','check'),('validate',),('query','--type'),('proposal','check'),('render',),
            ('plan','progress'),('plan','coverage'),('plan','impact'),('plan','context'),
            ('bundle','create'),('bundle','verify'),('bundle','extract')}
        origins={tuple(r['command'][:1] if r['command'][0]=='render' else r['command']) for r in value['results']}
        require(required<=origins, 'missing_low_resource_function')
        resumed=set()
        for row in value['results']:
            validate_result_document('json-envelope-v2',row['result'])
            require(row['result']['status']=='success' and row['result']['summary']['complete'] is True
                and row['result']['summary']['runtime']['profile']=='constrained'
                and row['result']['summary']['runtime']['effective_budgets']['memory']['value']==256*MIB
                and row['delivered'] is not None, 'incomplete_function_result')
            if row['checkpoints']:
                require(row['result']['command']=='work.resume', 'unfinished_native_work')
                resumed.add(tuple(row['command']))
                for left,right in zip(row['checkpoints'],row['checkpoints'][1:]):
                    require(right['generation']>left['generation'] and right['completed_units']>left['completed_units'], 'nonadvancing_work')
            if row['command'][0]=='query':
                q=row['delivered']
                require(q['total']==q['returned']==len(q['items'])==value['requirement_count']
                    and q['truncated'] is False, 'partial_function_query')
            if row['command']==['proposal','check']:
                p=row['delivered'];validate_result_document('proposal-check-v1',p)
                require(p['passed'] is True and p['full_semantic_validation'] is True
                    and p['approval_granted'] is False and p['write_authorized'] is False, 'partial_function_proposal')
        require({('plan','context'),('proposal','check')}<=resumed,'real_native_continuations_required')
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
            for trial in (('functional',) if case['kind']=='functions' else TRIALS):
                current=stage/case['case_id']/trial;current.mkdir(parents=True)
                command=command_for(python,directory,distribution,case,current)
                observation=observe_command(command,current,environment,cwd=current/'scratch' if case['kind']=='functions' else None)
                samples=json.loads(regular(current/'environment-samples.json'))
                if any(sample['governors']!=platform['governors'] for sample in samples):
                    observation['invalid_window_reasons'].append('platform_governor_changed')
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
            assessment=assess_case(case,rows)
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


def assess_case(case, rows):
    if case['kind']=='functions':
        require(len(rows)==1 and rows[0]['trial']=='functional', 'single_complete_functional_trial_required')
        row=rows[0]
        ok=(type(row['exit_code']) is int and row['exit_code']==0 and row['complete'] is True
            and row['invalid_window_reasons']==[] and number(row['maxrss_bytes'])<=256*MIB)
        return dict(target_status='complete_functions' if ok else 'failed',final_acceptance='pending',release_accepted=False)
    return assess(rows,case['limits']) if len(rows)==6 else dict(target_status='incomplete',final_acceptance='pending',release_accepted=False)


def verify_low_resource(directory, results, *, expected_results_sha256):
    from analyzer_benchmark.records import time_values
    from .platform import window_reasons
    plan,recipe,binding=check_plan(directory);results=Path(results)
    raw=regular(results/'low-resource-results.json');summary=object_bytes(raw)
    require(digest(raw)==expected_results_sha256, 'low_resource_results_binding')
    require(summary['format_version']==1 and summary['kind']=='specroad-low-resource-observations'
        and summary['plan_sha256']==binding and summary['distribution'] in recipe['distributions']
        and summary['profile']=='constrained' and summary['final_acceptance']=='pending'
        and summary['release_accepted'] is False, 'low_resource_observation_binding')
    actual=inventory(results);actual.pop('low-resource-results.json')
    require(actual==summary['files'],'changed_low_resource_originals')
    platform_raw=regular(results/'benchmark-platform.json');platform=object_bytes(platform_raw)
    require(digest(platform_raw)==summary['platform_sha256'] and platform['specroad_build']==recipe['build']
        and platform['fixture_sha256']==recipe['fixture_sha256']
        and platform['runtime']['executable_sha256']==summary['runtime_sha256'], 'low_resource_platform_binding')
    require(summary['invalid_platform_reasons']==platform_reasons(platform), 'platform_assessment_changed')
    failures=list(summary['invalid_platform_reasons'])
    if summary['inputs_unchanged'] is not True:failures.append('changed_low_resource_inputs')
    require([r['case_id'] for r in summary['reports']]==[c['case_id'] for c in plan['cases']], 'complete_low_resource_case_inventory_required')
    histories={}
    for case,report in zip(plan['cases'],summary['reports']):
        rows=report['rows'];sequence=['functional'] if case['kind']=='functions' else list(TRIALS)
        require(rows and len(rows)<=len(sequence) and [r['trial'] for r in rows]==sequence[:len(rows)], 'invalid_low_resource_trial_sequence')
        for row in rows:
            prefix=case['case_id']+'/'+row['trial']+'/'
            require(object_bytes(regular(results/(prefix+'observation.json')))==row,'low_resource_trial_binding')
            observed=row['process_observation']
            for key in ('cpu_seconds','wall_ns','maxrss_bytes'):number(observed[key])
            expected={p[len(prefix):]:v for p,v in actual.items() if p.startswith(prefix) and p!=prefix+'observation.json'}
            require(row['files']==observed['files']==expected,'low_resource_trial_files')
            raw_time=time_values(regular(results/(prefix+'time.txt')))
            require(raw_time['exit_status']==row['exit_code']==observed['exit_code'] and raw_time['maxrss_bytes']==observed['maxrss_bytes']
                and raw_time['user_seconds']+raw_time['system_seconds']==observed['cpu_seconds'], 'low_resource_raw_metrics')
            out=regular(results/(prefix+'stdout'))
            require(len(out)==row['output_bytes'] and digest(out)==row['output_sha256'],'low_resource_output_binding')
            if row['complete']:
                measured=output_metrics(case,out,observed)
                require(all(row[k]==v for k,v in measured.items()), 'low_resource_internal_metrics')
                if case['kind']=='preflight':
                    value=object_bytes(out)
                    histories.setdefault(case['history'],[]).append(value['accesses'])
                if case['kind']=='functions':
                    value=object_bytes(out);proof=object_bytes(regular(results/(prefix+'process-limits.json')))
                    require(proof['method']=='sched_setaffinity_and_RLIMIT_AS' and proof['wall_timeout'] is None
                        and proof['cpu_affinity']==value['process_limits']['cpu_affinity']
                        and proof['address_space_limit_bytes']==value['process_limits']['address_space_limit_bytes'], 'process_limit_binding')
                    dimensions=object_bytes(regular(Path(directory)/'functions/fixture.json'))['dimensions']
                    require(value['requirement_count']==dimensions['artifacts']-1,'partial_low_resource_fixture')
            samples=json.loads(regular(results/(prefix+'environment-samples.json')))
            require(len(samples)>=2,'missing_low_resource_environment')
            for sample in samples:sample['processes']={int(k):v for k,v in sample['processes'].items()}
            reasons=set()
            if any(sample['governors']!=platform['governors'] for sample in samples):reasons.add('platform_governor_changed')
            for left,right in zip(samples,samples[1:]):
                require(number(left['monotonic_ns'])<=number(right['monotonic_ns']),'unordered_low_resource_samples')
                reasons.update(window_reasons(left,right,observed['observer_pid'],observed['measured_pid']))
            require(reasons<=set(row['invalid_window_reasons']) and row['invalid_window_reasons']==observed['invalid_window_reasons'],'hidden_low_resource_environment_failure')
            if row['exit_code']!=0 or row['complete'] is not True or row['invalid_window_reasons']:failures.append(case['case_id']+':invalid_observation')
        assessed=assess_case(case,rows)
        require(assessed==report['assessment'],'low_resource_assessment_changed')
        if assessed['target_status'] in ('failed','incomplete'):failures.append(case['case_id']+':'+assessed['target_status'])
    if set(histories)!=set(HISTORY_COUNTS) or any(row!=histories[HISTORY_COUNTS[0]][0] for rows in histories.values() for row in rows):
        failures.append('history_independence_unproven')
    return dict(format_version=1,kind='specroad-low-resource-check',results_sha256=digest(raw),
        failures=sorted(set(failures)),measurement_status='invalid' if failures else 'verified_observations',
        final_acceptance='pending',release_accepted=False)
