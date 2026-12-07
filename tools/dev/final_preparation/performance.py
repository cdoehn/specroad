"""Standard reference cases and independently checked cold-process observations.

This is explicit test infrastructure. Reference runs remain deferred to the
final build; an observation or target comparison is never release acceptance.
"""
import json
import os
from pathlib import Path

from analyzer_benchmark.records import TRIALS, number, object_bytes, time_values
from .files import destination, digest, encoded, inventory, regular, require, write
from .fixtures import PRESETS, identity
from .measurement import prepare, check_preparation, method_inventory, reference_binding
from .observation import observe_command
from .platform import capture, platform_reasons
from .performance_cases import MIB, WRITE_DRIVER, cases_for, command_for
from .performance_results import assess, check_output, complete_result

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
        reference_binding=reference_binding(plan['preset'], plan, platform, summary),
        failures=sorted(set(failures)),measurement_status='invalid' if failures else 'verified_observations',
        final_acceptance='pending',release_accepted=False)
