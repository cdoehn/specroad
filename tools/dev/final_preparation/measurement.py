"""Explicit serial cold-process measurements; raw data do not imply acceptance."""
import ast
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

from build_core import build_core
from analyzer_benchmark.records import time_values, TRIALS
from .files import destination, digest, encoded, inventory, regular, require, write
from .fixtures import PRESETS, generate, identity


def prepare(root, output, preset):
    root = Path(root)
    require(preset in PRESETS, 'unknown_benchmark_fixture')
    with destination(output) as stage:
        fixture = generate(stage/'fixture', **PRESETS[preset])
        build_core(root/'src', stage/'distribution')
        record = ast.literal_eval(ast.parse(regular(stage/'distribution/module/specroad/_build.py')).body[1].value)
        operators = [['validate', '--format', 'json']]
        if PRESETS[preset].get('plans'):
            operators += [['plan', name, identity('IPLAN', 1), '--format', 'json']
                          for name in ('progress','coverage','impact')]
        recipe = dict(format_version=1, kind='specroad-measurement-preparation', fixture=preset,
            fixture_sha256=fixture['fixture_sha256'], build=record,
            inputs=inventory(stage), operators=operators,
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
    start = time.monotonic_ns()
    with (directory/'stdout').open('xb') as stdout, (directory/'stderr').open('xb') as stderr:
        result = subprocess.run(['/usr/bin/time','-v','-o',str(directory/'time.txt'),*command],
            env=environment, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, check=False)
    elapsed = time.monotonic_ns()-start
    metrics = time_values(regular(directory/'time.txt'))
    return dict(exit_code=result.returncode, wall_ns=elapsed,
        cpu_seconds=metrics['user_seconds']+metrics['system_seconds'],
        maxrss_bytes=metrics['maxrss_bytes'], files=inventory(directory))


def measure(workspace, output, *, python=sys.executable, distribution='module', profile='standard'):
    workspace = Path(workspace).resolve()
    recipe, binding = check_preparation(workspace)
    require(distribution in recipe['distributions'] and profile in recipe['profiles'], 'unprepared_measurement_mode')
    python = Path(python).resolve(strict=True)
    runtime = digest(regular(python))
    require(Path('/usr/bin/time').is_file(), 'gnu_time_required')
    environment = dict(os.environ, LC_ALL='C', TZ='UTC', PYTHONDONTWRITEBYTECODE='1')
    reports = []
    with destination(output) as stage:
        for index, operator in enumerate(recipe['operators']):
            rows = []
            for trial in TRIALS:
                relative = str(index)+'/'+trial
                directory = stage/relative
                directory.mkdir(parents=True)
                command = launch(python, workspace, distribution, profile, operator)
                observation = observe_command(command, directory, environment)
                _, after = check_preparation(workspace)
                require(after == binding and digest(regular(python)) == runtime, 'measurement_input_changed')
                row = dict(trial=trial, **observation)
                rows.append(row)
                write(directory, 'observation.json', encoded(row))
                # A failed command is retained, never retried or silently omitted.
                if observation['exit_code']:
                    break
            measured = rows[1:]
            reports.append(dict(operator=operator, trials=rows, complete=len(rows) == 6 and all(r['exit_code'] == 0 for r in rows),
                median_wall_ns=statistics.median(r['wall_ns'] for r in measured) if len(measured) == 5 else None))
        summary = dict(format_version=1, kind='specroad-product-resource-observations',
            preparation_sha256=binding, runtime_sha256=runtime, distribution=distribution, profile=profile,
            reports=reports, measurement_status='unverified_environment', final_acceptance='pending', release_accepted=False)
        write(stage,'summary.json',encoded(summary))
    return summary
