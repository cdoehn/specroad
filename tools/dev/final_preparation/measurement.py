"""Explicit serial cold-process measurements; raw data do not imply acceptance."""
import ast
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import threading
import time

from build_core import build_core
from analyzer_benchmark.records import time_values, TRIALS
from .files import destination, digest, encoded, inventory, regular, require, write
from .fixtures import PRESETS, generate, identity


def method_inventory():
    directory = Path(__file__).parent
    return {p.name:digest(regular(p)) for p in sorted(directory.glob('*.py'))}


def operators_for(preset):
    operators = [['validate', '--format', 'json']]
    if PRESETS[preset].get('plans'):
        operators += [['plan', name, identity('IPLAN', 1), '--format', 'json']
                      for name in ('progress','coverage','impact')]
    return operators


def prepare(root, output, preset):
    root = Path(root)
    require(preset in PRESETS, 'unknown_benchmark_fixture')
    with destination(output) as stage:
        fixture = generate(stage/'fixture', **PRESETS[preset])
        build_core(root/'src', stage/'distribution')
        record = ast.literal_eval(ast.parse(regular(stage/'distribution/module/specroad/_build.py')).body[1].value)
        operators = operators_for(preset)
        recipe = dict(format_version=1, kind='specroad-measurement-preparation', fixture=preset,
            fixture_sha256=fixture['fixture_sha256'], build=record,
            inputs=inventory(stage), operators=operators, method=method_inventory(),
            profiles=['standard','constrained'] if preset == 'standard-small' else ['standard'],
            runtimes=['3.10','3.11','3.12','3.13','3.14'], distributions=['module','pyz'],
            trials=list(TRIALS), cache_policy='native_default_off_empty_persistent_cache',
            measurement_status='not_run', final_acceptance='pending',
            release_accepted=False)
        write(stage, 'preparation.json', encoded(recipe))
    return recipe


def check_preparation(workspace):
    workspace = Path(workspace)
    raw = regular(workspace/'preparation.json')
    recipe = json.loads(raw)
    require(recipe['format_version'] == 1 and recipe['kind'] == 'specroad-measurement-preparation', 'unknown_preparation')
    require(recipe['fixture'] in PRESETS and recipe['operators'] == operators_for(recipe['fixture']), 'unprepared_operator')
    require(recipe['method'] == method_inventory(), 'measurement_method_changed')
    require(recipe['distributions'] == ['module','pyz'] and recipe['runtimes'] == ['3.10','3.11','3.12','3.13','3.14']
        and recipe['profiles'] == (['standard','constrained'] if recipe['fixture'] == 'standard-small' else ['standard']),
        'measurement_matrix_changed')
    actual = inventory(workspace)
    actual.pop('preparation.json')
    require(recipe['inputs'] == actual, 'measurement_input_changed')
    require(recipe['trials'] == list(TRIALS), 'complete_measurement_trials_required')
    return recipe, digest(raw)


def launch(python, workspace, distribution, profile, operator):
    workspace = Path(workspace)
    target = workspace / 'distribution' / ('module' if distribution == 'module' else 'specroad.pyz')
    return [str(python), '-I', '-B', str(target), *operator,
            '--project', str(workspace/'fixture/project'), '--resource-profile', profile]


def observe_command(command, directory, environment):
    """One actual child, complete outputs, no timeout or automatic retry."""
    directory = Path(directory)
    from .platform import sample, window_reasons
    samples = [sample()]
    monitor_errors = []
    start = time.monotonic_ns()
    with (directory/'stdout').open('xb') as stdout, (directory/'stderr').open('xb') as stderr:
        with subprocess.Popen(['/usr/bin/time','-v','-o',str(directory/'time.txt'),*command],
                env=environment, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr) as result:
            finished = threading.Event()
            def observe():
                try:
                    while not finished.wait(0.05):
                        samples.append(sample())
                except (OSError,ValueError,TypeError) as error:
                    monitor_errors.append(type(error).__name__)
            monitor = threading.Thread(target=observe)
            monitor.start()
            try:
                child, code = result.pid, result.wait()
                elapsed = time.monotonic_ns()-start
            finally:
                finished.set()
                monitor.join()
    samples.append(sample())
    metrics = time_values(regular(directory/'time.txt'))
    reasons = sorted({reason for before,after in zip(samples,samples[1:])
                      for reason in window_reasons(before,after,os.getpid(),child)})
    if monitor_errors: reasons.append('incomplete_environment_observation')
    if metrics['exit_status'] != code: reasons.append('inconsistent_process_exit')
    write(directory,'environment-samples.json',encoded(samples))
    return dict(exit_code=code, wall_ns=elapsed, invalid_window_reasons=reasons,
        cpu_seconds=metrics['user_seconds']+metrics['system_seconds'],
        maxrss_bytes=metrics['maxrss_bytes'], files=inventory(directory))


def measure(workspace, output, *, expected_preparation_sha256, python=sys.executable, distribution='module', profile='standard'):
    workspace = Path(workspace).resolve()
    recipe, binding = check_preparation(workspace)
    require(binding == expected_preparation_sha256, 'preparation_binding_mismatch')
    require(distribution in recipe['distributions'] and profile in recipe['profiles'], 'unprepared_measurement_mode')
    python = Path(python).resolve(strict=True)
    runtime = digest(regular(python))
    require(Path('/usr/bin/time').is_file(), 'gnu_time_required')
    environment = dict(os.environ, LC_ALL='C', TZ='UTC', PYTHONDONTWRITEBYTECODE='1')
    reports = []
    with destination(output) as stage:
        from .platform import capture, platform_reasons
        platform = capture(workspace/'fixture/project',python,recipe['build'],recipe['fixture_sha256'])
        write(stage,'benchmark-platform.json',encoded(platform))
        invalid = platform_reasons(platform)
        try:
            method_identity = digest(encoded(recipe['method']))
            observer_start = __import__('resource').getrusage(__import__('resource').RUSAGE_SELF)
        except AttributeError as error:
            raise ValueError('Linux resource accounting required') from error
        for index, operator in enumerate(recipe['operators']):
            rows = []
            for trial in TRIALS:
                relative = str(index)+'/'+trial
                directory = stage/relative
                directory.mkdir(parents=True)
                command = launch(python, workspace, distribution, profile, operator)
                observation = observe_command(command, directory, environment)
                try:
                    _, after = check_preparation(workspace)
                    require(after == binding and digest(regular(python)) == runtime, 'measurement_input_changed')
                except (ValueError,OSError) as error:
                    observation['invalid_window_reasons'].append(str(error))
                row = dict(trial=trial, **observation)
                rows.append(row)
                write(directory, 'observation.json', encoded(row))
                # A failed command is retained, never retried or silently omitted.
                if observation['exit_code'] or observation['invalid_window_reasons']:
                    break
            measured = rows[1:]
            reports.append(dict(operator=operator, trials=rows, complete=len(rows) == 6 and all(r['exit_code'] == 0 for r in rows),
                median_wall_ns=statistics.median(r['wall_ns'] for r in measured) if len(measured) == 5 else None,
                median_cpu_seconds=statistics.median(r['cpu_seconds'] for r in measured) if len(measured) == 5 else None,
                maximum_rss_bytes=max((r['maxrss_bytes'] for r in measured),default=None)))
        invalid.extend(reason for report in reports for row in report['trials'] for reason in row['invalid_window_reasons'])
        if not all(report['complete'] for report in reports): invalid.append('incomplete_or_failed_command')
        observer_end = __import__('resource').getrusage(__import__('resource').RUSAGE_SELF)
        summary = dict(format_version=1, kind='specroad-product-resource-observations',
            preparation_sha256=binding, runtime_sha256=runtime, distribution=distribution, profile=profile,
            platform_sha256=digest(encoded(platform)), method_sha256=method_identity,
            raw_files=inventory(stage), observer_cpu_seconds=(observer_end.ru_utime+observer_end.ru_stime)-(
                observer_start.ru_utime+observer_start.ru_stime),
            reports=reports, invalid_reasons=sorted(set(invalid)),
            measurement_status='invalid' if invalid else 'observed', final_acceptance='pending', release_accepted=False)
        write(stage,'summary.json',encoded(summary))
    return summary
